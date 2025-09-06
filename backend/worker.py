"""
Distributed worker implementation for processing tasks
"""

import os
import sys
import asyncio
import signal
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import redis.asyncio as redis
from task_queue import TaskQueue
from database import get_db, init_db
from models import TaskStatus
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

class TaskWorker:
    """Distributed task worker that processes tasks from the queue"""
    
    def __init__(self, worker_id: Optional[str] = None):
        self.worker_id = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
        self.redis_client = None
        self.task_queue = None
        self.running = False
        self.current_task = None
        
        # Performance metrics
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.start_time = datetime.utcnow()
    
    async def start(self):
        """Start the worker"""
        
        print(f"🚀 Starting worker: {self.worker_id}")
        
        # Initialize database
        await init_db()
        
        # Connect to Redis
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        
        # Initialize task queue
        self.task_queue = TaskQueue(self.redis_client)
        
        # Register worker
        await self.task_queue.register_worker(self.worker_id)
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.running = True
        print(f"✅ Worker {self.worker_id} started and ready for tasks")
        
        # Main work loop
        await self._work_loop()
    
    async def _work_loop(self):
        """Main worker loop"""
        
        while self.running:
            try:
                # Get next task from queue
                task_data = await self.task_queue.dequeue_task(self.worker_id)
                
                if task_data:
                    self.current_task = task_data
                    await self._process_task(task_data)
                    self.current_task = None
                else:
                    # No tasks available, wait before checking again
                    await asyncio.sleep(1)
                
                # Send heartbeat
                await self._send_heartbeat()
                
            except Exception as e:
                print(f"❌ Error in work loop: {e}")
                await asyncio.sleep(5)  # Back off on error
    
    async def _process_task(self, task_data: Dict[str, Any]):
        """Process a single task"""
        
        task_id = task_data["id"]
        start_time = datetime.utcnow()
        
        print(f"🔄 Processing task {task_id}")
        
        try:
            # Update task status in database
            await self._update_task_status(task_id, TaskStatus.IN_PROGRESS, self.worker_id)
            
            # Simulate task processing (replace with actual task logic)
            result = await self._execute_task(task_data)
            
            # Calculate duration
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds() / 60  # minutes
            
            # Mark task as completed
            await self.task_queue.complete_task(task_id, self.worker_id, result)
            await self._update_task_status(
                task_id, 
                TaskStatus.COMPLETED, 
                self.worker_id, 
                duration=duration
            )
            
            self.tasks_completed += 1
            print(f"✅ Task {task_id} completed in {duration:.2f} minutes")
            
        except Exception as e:
            error_message = str(e)
            print(f"❌ Task {task_id} failed: {error_message}")
            
            # Mark task as failed
            await self.task_queue.fail_task(task_id, self.worker_id, error_message)
            await self._update_task_status(
                task_id, 
                TaskStatus.FAILED, 
                self.worker_id, 
                error_message=error_message
            )
            
            self.tasks_failed += 1
    
    async def _execute_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the actual task logic"""
        
        task_id = task_data["id"]
        
        # Get task details from database
        async with AsyncSession(bind=None) as db:
            from database import engine
            db = AsyncSession(bind=engine)
            
            result = await db.execute(
                select(Task).where(Task.id == task_id)
            )
            task = result.scalar_one_or_none()
            
            if not task:
                raise Exception(f"Task {task_id} not found in database")
            
            await db.close()
        
        # Simulate different types of task processing
        task_type = self._determine_task_type(task.title, task.description)
        
        if task_type == "data_processing":
            return await self._process_data_task(task)
        elif task_type == "api_call":
            return await self._process_api_task(task)
        elif task_type == "file_operation":
            return await self._process_file_task(task)
        elif task_type == "computation":
            return await self._process_computation_task(task)
        else:
            return await self._process_generic_task(task)
    
    def _determine_task_type(self, title: str, description: str) -> str:
        """Determine task type based on title and description"""
        
        text = f"{title} {description or ''}".lower()
        
        if any(keyword in text for keyword in ["data", "process", "transform", "etl"]):
            return "data_processing"
        elif any(keyword in text for keyword in ["api", "request", "fetch", "http"]):
            return "api_call"
        elif any(keyword in text for keyword in ["file", "upload", "download", "backup"]):
            return "file_operation"
        elif any(keyword in text for keyword in ["calculate", "compute", "algorithm", "math"]):
            return "computation"
        else:
            return "generic"
    
    async def _process_data_task(self, task) -> Dict[str, Any]:
        """Process data-related tasks"""
        print(f"📊 Processing data task: {task.title}")
        
        # Simulate data processing
        await asyncio.sleep(2)  # Simulate work
        
        return {
            "type": "data_processing",
            "records_processed": 1000,
            "output_size": "2.5 MB",
            "status": "success"
        }
    
    async def _process_api_task(self, task) -> Dict[str, Any]:
        """Process API-related tasks"""
        print(f"🌐 Processing API task: {task.title}")
        
        # Simulate API call
        await asyncio.sleep(1)  # Simulate network latency
        
        return {
            "type": "api_call",
            "response_code": 200,
            "response_time": "250ms",
            "status": "success"
        }
    
    async def _process_file_task(self, task) -> Dict[str, Any]:
        """Process file-related tasks"""
        print(f"📁 Processing file task: {task.title}")
        
        # Simulate file operation
        await asyncio.sleep(3)  # Simulate I/O
        
        return {
            "type": "file_operation",
            "files_processed": 25,
            "total_size": "150 MB",
            "status": "success"
        }
    
    async def _process_computation_task(self, task) -> Dict[str, Any]:
        """Process computation-intensive tasks"""
        print(f"🧮 Processing computation task: {task.title}")
        
        # Simulate heavy computation
        await asyncio.sleep(5)  # Simulate CPU work
        
        return {
            "type": "computation",
            "iterations": 1000000,
            "result": 42.0,
            "status": "success"
        }
    
    async def _process_generic_task(self, task) -> Dict[str, Any]:
        """Process generic tasks"""
        print(f"⚙️ Processing generic task: {task.title}")
        
        # Simulate generic work
        duration = min(task.estimated_duration or 60, 300)  # Cap at 5 minutes
        await asyncio.sleep(duration / 30)  # Scale down for demo
        
        return {
            "type": "generic",
            "duration": duration,
            "status": "success"
        }
    
    async def _update_task_status(
        self, 
        task_id: int, 
        status: TaskStatus, 
        worker_id: str,
        duration: Optional[float] = None,
        error_message: Optional[str] = None
    ):
        """Update task status in database"""
        
        async with AsyncSession(bind=None) as db:
            from database import engine
            db = AsyncSession(bind=engine)
            
            update_data = {
                "status": status,
                "assigned_worker": worker_id,
                "updated_at": datetime.utcnow()
            }
            
            if status == TaskStatus.IN_PROGRESS:
                update_data["started_at"] = datetime.utcnow()
            elif status == TaskStatus.COMPLETED:
                update_data["completed_at"] = datetime.utcnow()
                if duration:
                    update_data["actual_duration"] = duration
            elif status == TaskStatus.FAILED:
                if error_message:
                    update_data["error_message"] = error_message
            
            await db.execute(
                update(Task)
                .where(Task.id == task_id)
                .values(**update_data)
            )
            
            await db.commit()
            await db.close()
    
    async def _send_heartbeat(self):
        """Send heartbeat to maintain worker registration"""
        
        if self.task_queue:
            current_task_id = self.current_task["id"] if self.current_task else None
            status = "busy" if self.current_task else "idle"
            
            await self.task_queue._update_worker_status(
                self.worker_id,
                current_task_id,
                status
            )
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print(f"\n🛑 Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    async def stop(self):
        """Stop the worker gracefully"""
        
        print(f"🛑 Stopping worker: {self.worker_id}")
        self.running = False
        
        # Unregister worker
        if self.task_queue:
            await self.task_queue.unregister_worker(self.worker_id)
        
        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()
        
        # Print final stats
        uptime = datetime.utcnow() - self.start_time
        print(f"📊 Worker {self.worker_id} final stats:")
        print(f"   - Uptime: {uptime}")
        print(f"   - Tasks completed: {self.tasks_completed}")
        print(f"   - Tasks failed: {self.tasks_failed}")
        print(f"   - Success rate: {self.tasks_completed / max(self.tasks_completed + self.tasks_failed, 1) * 100:.1f}%")

async def main():
    """Main entry point for worker"""
    
    # Get worker ID from environment or generate one
    worker_id = os.getenv("WORKER_ID")
    
    # Create and start worker
    worker = TaskWorker(worker_id)
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        print("\n⌨️ Keyboard interrupt received")
    finally:
        await worker.stop()

if __name__ == "__main__":
    # Import Task model here to avoid circular imports
    from models import Task
    
    asyncio.run(main())
