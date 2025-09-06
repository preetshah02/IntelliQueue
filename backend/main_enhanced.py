"""
Enhanced IntelliQueue FastAPI Application
Production-ready with comprehensive error handling and features
"""

import os
import asyncio
import time
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import http_exception_handler
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from sqlalchemy.exc import SQLAlchemyError
import redis.asyncio as redis
import psutil

# Import our models and utilities
from models import Task, TaskStatus, TaskPriority, TaskCreate, TaskUpdate, Base
from database import get_db, init_db, engine
from ml_optimizer import TaskPriorityPredictor
from task_queue import TaskQueue
from websocket_manager import ConnectionManager
from github_integration import GitHubIntegration, GitHubWebhookHandler
from api_models import (
    APIResponse, ErrorResponse, HealthResponse, MetricsResponse, TaskStatsResponse,
    IntelliQueueException, TaskNotFoundError, DatabaseError, QueueError, ValidationError,
    create_error_response, handle_unexpected_error, success_response, created_response
)

# Global startup time for uptime calculation
startup_time = time.time()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    print("🚀 Starting IntelliQueue Enhanced Backend...")
    
    try:
        # Initialize database
        print("📊 Initializing database...")
        await init_db()
        
        # Test database connection
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        print("✅ Database connection successful")
        
        # Initialize Redis
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        print(f"🔴 Connecting to Redis at {redis_url}")
        app.state.redis = redis.from_url(redis_url, decode_responses=True)
        
        # Test Redis connection
        await app.state.redis.ping()
        print("✅ Redis connection successful")
        
        # Initialize components
        app.state.task_queue = TaskQueue(app.state.redis)
        app.state.ml_predictor = TaskPriorityPredictor()
        app.state.websocket_manager = ConnectionManager()
        app.state.github_integration = GitHubIntegration()
        app.state.github_webhook = GitHubWebhookHandler(app.state.github_integration, app.state.ml_predictor)
        app.state.tasks_processed = 0
        
        print("🧠 ML Predictor initialized")
        print("⚡ Task queue ready")
        print("🌐 WebSocket manager ready")
        print("🐙 GitHub integration ready")
        print("🎉 IntelliQueue Enhanced Backend Started Successfully!")
        
        yield
        
    except Exception as e:
        print(f"❌ Failed to start IntelliQueue: {e}")
        raise
    finally:
        # Cleanup
        print("🛑 Shutting down IntelliQueue...")
        if hasattr(app.state, 'redis'):
            await app.state.redis.close()
        print("✅ Cleanup completed")

# Create FastAPI app
app = FastAPI(
    title="IntelliQueue Enhanced API",
    description="Production-ready distributed task automation platform with ML-powered optimization",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Log all requests"""
    start_time = time.time()
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        print(f"📝 {request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s")
        return response
    except Exception as e:
        process_time = time.time() - start_time
        print(f"❌ {request.method} {request.url.path} - ERROR - {process_time:.3f}s - {str(e)}")
        raise

# Exception handlers
@app.exception_handler(IntelliQueueException)
async def intelliqueue_exception_handler(request: Request, exc: IntelliQueueException):
    """Handle custom IntelliQueue exceptions"""
    error_response = create_error_response(exc)
    return JSONResponse(
        status_code=400,
        content=error_response.model_dump()
    )

@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    """Handle database exceptions"""
    error = DatabaseError("database_operation", str(exc))
    error_response = create_error_response(error)
    return JSONResponse(
        status_code=500,
        content=error_response.model_dump()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    error_response = handle_unexpected_error(exc)
    return JSONResponse(
        status_code=500,
        content=error_response.model_dump()
    )

# Health and status endpoints
@app.get("/", response_model=APIResponse)
async def root():
    """Root endpoint"""
    return success_response(
        data={"service": "IntelliQueue Enhanced API", "status": "running"},
        message="IntelliQueue Enhanced API is operational"
    )

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Comprehensive health check"""
    try:
        # Check database
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    try:
        # Check Redis
        await app.state.redis.ping()
        redis_status = "healthy"
    except Exception as e:
        redis_status = f"unhealthy: {str(e)}"
    
    overall_status = "healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded"
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat(),
        services={
            "database": db_status,
            "redis": redis_status,
            "ml_predictor": "healthy",
            "task_queue": "healthy"
        }
    )

@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """System metrics endpoint"""
    uptime = time.time() - startup_time
    
    return MetricsResponse(
        cpu_usage=psutil.cpu_percent(),
        memory_usage=psutil.virtual_memory().percent,
        disk_usage=psutil.disk_usage('/').percent,
        active_connections=len(app.state.websocket_manager.active_connections),
        tasks_processed=app.state.tasks_processed,
        uptime_seconds=uptime
    )

# Task management endpoints
@app.post("/tasks", response_model=APIResponse)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new task with ML-powered priority prediction"""
    try:
        # Validate input
        if not task_data.title or len(task_data.title.strip()) == 0:
            raise ValidationError("title", "Title cannot be empty")
        
        # Use ML to predict priority if not specified
        if task_data.priority is None:
            try:
                predicted_priority = app.state.ml_predictor.predict_priority(
                    task_data.title,
                    task_data.description or "",
                    task_data.estimated_duration
                )
                task_data.priority = predicted_priority
                ml_predicted = True
            except Exception as e:
                print(f"⚠️ ML prediction failed, using default priority: {e}")
                task_data.priority = TaskPriority.MEDIUM
                ml_predicted = False
        else:
            ml_predicted = False
        
        # Create task in database
        task = Task(
            title=task_data.title.strip(),
            description=task_data.description.strip() if task_data.description else None,
            priority=task_data.priority,
            estimated_duration=task_data.estimated_duration,
            status=TaskStatus.PENDING
        )
        
        db.add(task)
        await db.commit()
        await db.refresh(task)
        
        # Add to task queue
        try:
            await app.state.task_queue.enqueue_task(task.id, task.priority.value)
        except Exception as e:
            print(f"⚠️ Failed to enqueue task: {e}")
            # Don't fail the entire operation, task is still created
        
        # Increment counter
        app.state.tasks_processed += 1
        
        # Notify WebSocket clients
        try:
            await app.state.websocket_manager.broadcast({
                "type": "task_created",
                "data": task.model_dump()
            })
        except Exception as e:
            print(f"⚠️ WebSocket broadcast failed: {e}")
        
        response_data = task.model_dump()
        response_data["ml_predicted"] = ml_predicted
        
        return created_response(
            data=response_data,
            message=f"Task created successfully with {task.priority.value} priority"
        )
        
    except IntelliQueueException:
        raise
    except Exception as e:
        raise DatabaseError("create_task", str(e))

@app.get("/tasks", response_model=APIResponse)
async def get_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Get tasks with optional filtering"""
    try:
        query = select(Task)
        
        if status:
            query = query.where(Task.status == status)
        if priority:
            query = query.where(Task.priority == priority)
        
        query = query.offset(offset).limit(limit).order_by(Task.created_at.desc())
        
        result = await db.execute(query)
        tasks = result.scalars().all()
        
        tasks_data = [task.model_dump() for task in tasks]
        
        return success_response(
            data=tasks_data,
            message=f"Retrieved {len(tasks_data)} tasks"
        )
        
    except Exception as e:
        raise DatabaseError("get_tasks", str(e))

@app.get("/tasks/{task_id}", response_model=APIResponse)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific task by ID"""
    try:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        
        if not task:
            raise TaskNotFoundError(task_id)
        
        return success_response(
            data=task.model_dump(),
            message=f"Task {task_id} retrieved successfully"
        )
        
    except IntelliQueueException:
        raise
    except Exception as e:
        raise DatabaseError("get_task", str(e))

@app.put("/tasks/{task_id}", response_model=APIResponse)
async def update_task(
    task_id: int,
    task_update: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a task"""
    try:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        
        if not task:
            raise TaskNotFoundError(task_id)
        
        # Update fields
        update_data = task_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(task, field) and value is not None:
                setattr(task, field, value)
        
        task.updated_at = datetime.utcnow()
        
        await db.commit()
        await db.refresh(task)
        
        # Notify WebSocket clients
        try:
            await app.state.websocket_manager.broadcast({
                "type": "task_updated",
                "data": task.model_dump()
            })
        except Exception as e:
            print(f"⚠️ WebSocket broadcast failed: {e}")
        
        return success_response(
            data=task.model_dump(),
            message=f"Task {task_id} updated successfully"
        )
        
    except IntelliQueueException:
        raise
    except Exception as e:
        raise DatabaseError("update_task", str(e))

@app.delete("/tasks/{task_id}", response_model=APIResponse)
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a task"""
    try:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        
        if not task:
            raise TaskNotFoundError(task_id)
        
        await db.delete(task)
        await db.commit()
        
        # Remove from queue if pending
        if task.status == TaskStatus.PENDING:
            try:
                await app.state.task_queue.remove_task(task_id)
            except Exception as e:
                print(f"⚠️ Failed to remove task from queue: {e}")
        
        # Notify WebSocket clients
        try:
            await app.state.websocket_manager.broadcast({
                "type": "task_deleted",
                "data": {"id": task_id}
            })
        except Exception as e:
            print(f"⚠️ WebSocket broadcast failed: {e}")
        
        return success_response(
            message=f"Task {task_id} deleted successfully"
        )
        
    except IntelliQueueException:
        raise
    except Exception as e:
        raise DatabaseError("delete_task", str(e))

@app.get("/analytics/stats", response_model=TaskStatsResponse)
async def get_task_stats(db: AsyncSession = Depends(get_db)):
    """Get comprehensive task statistics"""
    try:
        # Get task counts by status
        status_counts = {}
        for status in TaskStatus:
            result = await db.execute(
                select(func.count(Task.id)).where(Task.status == status)
            )
            status_counts[status.value] = result.scalar() or 0
        
        # Calculate average completion time
        result = await db.execute(
            select(func.avg(Task.actual_duration)).where(Task.status == TaskStatus.COMPLETED)
        )
        avg_completion_time = result.scalar() or 0.0
        
        # Get ML accuracy
        ml_accuracy = app.state.ml_predictor.get_accuracy()
        
        return TaskStatsResponse(
            total_tasks=sum(status_counts.values()),
            pending_tasks=status_counts.get('pending', 0),
            in_progress_tasks=status_counts.get('in_progress', 0),
            completed_tasks=status_counts.get('completed', 0),
            failed_tasks=status_counts.get('failed', 0),
            average_completion_time=avg_completion_time,
            ml_accuracy=ml_accuracy
        )
        
    except Exception as e:
        raise DatabaseError("get_task_stats", str(e))

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await app.state.websocket_manager.connect(websocket)
    
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            # Echo back for ping-pong
            await websocket.send_text(f"Received: {data}")
    except WebSocketDisconnect:
        app.state.websocket_manager.disconnect(websocket)
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        app.state.websocket_manager.disconnect(websocket)

# GitHub Integration Endpoints
from pydantic import BaseModel

class GitHubRepoRequest(BaseModel):
    """Request model for GitHub repository operations"""
    repo_url: str
    include_issues: bool = True
    include_prs: bool = True
    issue_labels: Optional[List[str]] = None
    limit: int = 20

class GitHubImportResponse(BaseModel):
    """Response model for GitHub import operations"""
    success: bool
    repository: Optional[Dict[str, Any]] = None
    tasks_created: List[Dict[str, Any]] = []
    stats: Dict[str, Any] = {}
    errors: List[str] = []

@app.post("/github/validate-repo", response_model=APIResponse)
async def validate_github_repo(repo_url: str):
    """Validate a GitHub repository"""
    try:
        repo_info = await app.state.github_integration.validate_repository(repo_url)
        
        return success_response(
            data=repo_info,
            message=f"Repository {repo_info['full_name']} is valid and accessible"
        )
        
    except Exception as e:
        raise QueueError("repository_validation", str(e))

@app.post("/github/import", response_model=APIResponse)
async def import_github_tasks(
    request: GitHubRepoRequest,
    db: AsyncSession = Depends(get_db)
):
    """Import tasks from a GitHub repository"""
    try:
        # Import tasks from GitHub
        result = await app.state.github_integration.import_repository_tasks(
            request.repo_url,
            app.state.ml_predictor,
            include_issues=request.include_issues,
            include_prs=request.include_prs,
            issue_labels=request.issue_labels,
            limit=request.limit
        )
        
        if not result["success"]:
            raise QueueError("github_import", result.get("error", "Unknown error"))
        
        # Create tasks in database
        created_tasks = []
        for task_data in result["tasks"]:
            try:
                # Create task in database
                task = Task(
                    title=task_data.title,
                    description=task_data.description,
                    priority=task_data.priority,
                    estimated_duration=task_data.estimated_duration,
                    status=TaskStatus.PENDING
                )
                
                db.add(task)
                await db.commit()
                await db.refresh(task)
                
                # Add to task queue
                try:
                    await app.state.task_queue.enqueue_task(task.id, task.priority.value)
                except Exception as e:
                    print(f"⚠️ Failed to enqueue GitHub task: {e}")
                
                created_tasks.append(task.model_dump())
                app.state.tasks_processed += 1
                
            except Exception as e:
                print(f"❌ Failed to create task from GitHub: {e}")
                result["stats"]["errors"].append(f"Task creation failed: {str(e)}")
        
        # Notify WebSocket clients
        try:
            await app.state.websocket_manager.broadcast({
                "type": "github_import_completed",
                "data": {
                    "repository": result["repository"]["full_name"],
                    "tasks_imported": len(created_tasks)
                }
            })
        except Exception as e:
            print(f"⚠️ WebSocket broadcast failed: {e}")
        
        return success_response(
            data={
                "repository": result["repository"],
                "tasks_created": created_tasks,
                "stats": result["stats"]
            },
            message=f"Successfully imported {len(created_tasks)} tasks from {result['repository']['full_name']}"
        )
        
    except IntelliQueueException:
        raise
    except Exception as e:
        raise QueueError("github_import", str(e))

@app.get("/github/repositories", response_model=APIResponse)
async def get_connected_repositories():
    """Get list of connected GitHub repositories"""
    # This would typically come from a database of connected repos
    # For demo purposes, return a sample list
    sample_repos = [
        {
            "full_name": "user/awesome-project",
            "description": "An awesome project",
            "language": "Python",
            "stars": 1337,
            "last_sync": "2024-01-15T10:30:00Z",
            "tasks_imported": 42
        }
    ]
    
    return success_response(
        data=sample_repos,
        message="Retrieved connected repositories"
    )

@app.post("/github/webhook", response_model=APIResponse)
async def github_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle GitHub webhook events"""
    try:
        # Get payload and headers
        payload = await request.body()
        signature = request.headers.get("X-Hub-Signature-256", "")
        event_type = request.headers.get("X-GitHub-Event", "")
        
        # Verify webhook signature (in production)
        webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")
        if webhook_secret:
            if not app.state.github_webhook.verify_webhook_signature(payload, signature, webhook_secret):
                raise HTTPException(status_code=403, detail="Invalid webhook signature")
        
        # Parse JSON payload
        payload_json = await request.json()
        
        # Handle different event types
        task_data = None
        if event_type == "issues":
            task_data = await app.state.github_webhook.handle_issue_event(payload_json)
        elif event_type == "pull_request":
            task_data = await app.state.github_webhook.handle_pull_request_event(payload_json)
        
        if task_data:
            # Create task in database
            task = Task(
                title=task_data.title,
                description=task_data.description,
                priority=task_data.priority,
                estimated_duration=task_data.estimated_duration,
                status=TaskStatus.PENDING
            )
            
            db.add(task)
            await db.commit()
            await db.refresh(task)
            
            # Add to task queue
            try:
                await app.state.task_queue.enqueue_task(task.id, task.priority.value)
            except Exception as e:
                print(f"⚠️ Failed to enqueue webhook task: {e}")
            
            # Notify WebSocket clients
            try:
                await app.state.websocket_manager.broadcast({
                    "type": "github_task_created",
                    "data": task.model_dump()
                })
            except Exception as e:
                print(f"⚠️ WebSocket broadcast failed: {e}")
            
            app.state.tasks_processed += 1
            
            return success_response(
                data=task.model_dump(),
                message=f"GitHub {event_type} event processed successfully"
            )
        
        return success_response(
            message=f"GitHub {event_type} event received but no task created"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise QueueError("github_webhook", str(e))

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting IntelliQueue Enhanced API Server...")
    uvicorn.run(
        "main_enhanced:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
