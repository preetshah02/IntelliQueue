"""
IntelliQueue - Distributed Task Automation Platform
Main FastAPI application entry point
"""

import os
import asyncio
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import redis.asyncio as redis
from prometheus_client import Counter, Histogram, generate_latest
from prometheus_client.openmetrics.exposition import CONTENT_TYPE_LATEST

from models import Task, TaskStatus, TaskPriority, TaskCreate, TaskUpdate
from database import get_db, init_db, engine
from ml_optimizer import TaskPriorityPredictor
from task_queue import TaskQueue
from websocket_manager import ConnectionManager

# Metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration')
TASK_COUNTER = Counter('tasks_total', 'Total tasks created', ['priority', 'status'])

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize application components on startup"""
    # Initialize database
    await init_db()
    
    # Initialize Redis connection
    app.state.redis = redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379"),
        decode_responses=True
    )
    
    # Initialize task queue
    app.state.task_queue = TaskQueue(app.state.redis)
    
    # Initialize ML predictor
    app.state.ml_predictor = TaskPriorityPredictor()
    
    # Initialize WebSocket manager
    app.state.websocket_manager = ConnectionManager()
    
    print("🚀 IntelliQueue Backend Started")
    
    yield
    
    # Cleanup
    await app.state.redis.close()

app = FastAPI(
    title="IntelliQueue API",
    description="Distributed Task Automation Platform with ML-powered optimization",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def metrics_middleware(request, call_next):
    """Collect request metrics"""
    REQUEST_COUNT.labels(method=request.method, endpoint=request.url.path).inc()
    
    with REQUEST_DURATION.time():
        response = await call_next(request)
    
    return response

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "IntelliQueue API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        # Check Redis connection
        await app.state.redis.ping()
        redis_status = "healthy"
    except Exception:
        redis_status = "unhealthy"
    
    return {
        "status": "healthy",
        "services": {
            "redis": redis_status,
            "database": "healthy",
        }
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest().decode('utf-8')

@app.post("/tasks", response_model=Task)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new task with ML-powered priority prediction"""
    
    # Use ML to predict optimal priority if not specified
    if task_data.priority is None:
        predicted_priority = app.state.ml_predictor.predict_priority(
            task_data.title,
            task_data.description,
            task_data.estimated_duration
        )
        task_data.priority = predicted_priority
    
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
    await app.state.task_queue.enqueue_task(task.id, task.priority.value)
    
    # Update metrics
    TASK_COUNTER.labels(
        priority=task.priority.value,
        status=task.status.value
    ).inc()
    
    # Notify WebSocket clients
    await app.state.websocket_manager.broadcast({
        "type": "task_created",
        "data": task.model_dump()
    })
    
    return task

@app.get("/tasks", response_model=List[Task])
async def get_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Get tasks with optional filtering"""
    
    query = select(Task)
    
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    
    query = query.offset(offset).limit(limit).order_by(Task.created_at.desc())
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    return tasks

@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific task by ID"""
    
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task

@app.put("/tasks/{task_id}", response_model=Task)
async def update_task(
    task_id: int,
    task_update: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a task"""
    
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update fields
    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    
    await db.commit()
    await db.refresh(task)
    
    # Notify WebSocket clients
    await app.state.websocket_manager.broadcast({
        "type": "task_updated",
        "data": task.model_dump()
    })
    
    return task

@app.delete("/tasks/{task_id}")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a task"""
    
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    await db.delete(task)
    await db.commit()
    
    # Remove from queue if pending
    if task.status == TaskStatus.PENDING:
        await app.state.task_queue.remove_task(task_id)
    
    # Notify WebSocket clients
    await app.state.websocket_manager.broadcast({
        "type": "task_deleted",
        "data": {"id": task_id}
    })
    
    return {"message": "Task deleted successfully"}

@app.get("/analytics/dashboard")
async def get_dashboard_analytics(db: AsyncSession = Depends(get_db)):
    """Get dashboard analytics"""
    
    # Task counts by status
    status_counts = {}
    for status in TaskStatus:
        result = await db.execute(
            select(func.count(Task.id)).where(Task.status == status)
        )
        status_counts[status.value] = result.scalar()
    
    # Priority distribution
    priority_counts = {}
    for priority in TaskPriority:
        result = await db.execute(
            select(func.count(Task.id)).where(Task.priority == priority)
        )
        priority_counts[priority.value] = result.scalar()
    
    # Queue size
    queue_size = await app.state.task_queue.get_queue_size()
    
    return {
        "task_counts": status_counts,
        "priority_distribution": priority_counts,
        "queue_size": queue_size,
        "ml_accuracy": app.state.ml_predictor.get_accuracy(),
        "system_load": await get_system_metrics()
    }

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

async def get_system_metrics():
    """Get system performance metrics"""
    import psutil
    
    return {
        "cpu_percent": psutil.cpu_percent(),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_usage": psutil.disk_usage('/').percent
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
