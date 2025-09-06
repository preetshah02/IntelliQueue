"""
Distributed task queue implementation using Redis
"""

import json
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import redis.asyncio as redis

class TaskQueue:
    """Redis-based distributed task queue with priority support"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.queue_key = "intelliqueue:tasks"
        self.processing_key = "intelliqueue:processing"
        self.completed_key = "intelliqueue:completed"
        self.failed_key = "intelliqueue:failed"
        self.worker_key = "intelliqueue:workers"
        
        # Priority weights for queue ordering
        self.priority_weights = {
            "critical": 1000,
            "high": 100,
            "medium": 10,
            "low": 1
        }
    
    async def enqueue_task(self, task_id: int, priority: str = "medium") -> bool:
        """Add task to priority queue"""
        
        task_data = {
            "id": task_id,
            "priority": priority,
            "enqueued_at": datetime.utcnow().isoformat(),
            "attempts": 0
        }
        
        # Use priority as score for sorted set
        score = self.priority_weights.get(priority.lower(), 10)
        
        # Add timestamp to ensure FIFO within same priority
        timestamp_score = datetime.utcnow().timestamp() / 1000000  # Microsecond precision
        final_score = score + timestamp_score
        
        # Add to Redis sorted set
        await self.redis.zadd(
            self.queue_key,
            {json.dumps(task_data): final_score}
        )
        
        print(f"📥 Task {task_id} enqueued with priority {priority}")
        return True
    
    async def dequeue_task(self, worker_id: str) -> Optional[Dict[Any, Any]]:
        """Get highest priority task from queue"""
        
        # Get highest priority task (highest score)
        result = await self.redis.zpopmax(self.queue_key)
        
        if not result:
            return None
        
        task_json, score = result[0]
        task_data = json.loads(task_json)
        
        # Move to processing queue
        task_data["worker_id"] = worker_id
        task_data["started_at"] = datetime.utcnow().isoformat()
        
        processing_key = f"{self.processing_key}:{task_data['id']}"
        await self.redis.setex(
            processing_key,
            timedelta(hours=2),  # 2 hour timeout
            json.dumps(task_data)
        )
        
        # Update worker status
        await self._update_worker_status(worker_id, task_data["id"], "busy")
        
        print(f"📤 Task {task_data['id']} dequeued by worker {worker_id}")
        return task_data
    
    async def complete_task(self, task_id: int, worker_id: str, result: Dict = None) -> bool:
        """Mark task as completed"""
        
        processing_key = f"{self.processing_key}:{task_id}"
        
        # Get task data from processing queue
        task_json = await self.redis.get(processing_key)
        if not task_json:
            return False
        
        task_data = json.loads(task_json)
        task_data["completed_at"] = datetime.utcnow().isoformat()
        task_data["result"] = result or {}
        task_data["status"] = "completed"
        
        # Move to completed queue
        completed_key = f"{self.completed_key}:{task_id}"
        await self.redis.setex(
            completed_key,
            timedelta(days=7),  # Keep for 7 days
            json.dumps(task_data)
        )
        
        # Remove from processing queue
        await self.redis.delete(processing_key)
        
        # Update worker status
        await self._update_worker_status(worker_id, None, "idle")
        
        print(f"✅ Task {task_id} completed by worker {worker_id}")
        return True
    
    async def fail_task(self, task_id: int, worker_id: str, error: str, retry: bool = True) -> bool:
        """Mark task as failed and optionally retry"""
        
        processing_key = f"{self.processing_key}:{task_id}"
        
        # Get task data from processing queue
        task_json = await self.redis.get(processing_key)
        if not task_json:
            return False
        
        task_data = json.loads(task_json)
        task_data["attempts"] += 1
        task_data["last_error"] = error
        task_data["failed_at"] = datetime.utcnow().isoformat()
        
        # Remove from processing queue
        await self.redis.delete(processing_key)
        
        # Retry logic
        if retry and task_data["attempts"] < 3:
            # Re-queue with lower priority for retry
            await self.enqueue_task(task_id, task_data["priority"])
            print(f"🔄 Task {task_id} failed, retrying (attempt {task_data['attempts']})")
        else:
            # Move to failed queue
            failed_key = f"{self.failed_key}:{task_id}"
            task_data["status"] = "failed"
            await self.redis.setex(
                failed_key,
                timedelta(days=7),  # Keep for 7 days
                json.dumps(task_data)
            )
            print(f"❌ Task {task_id} failed permanently after {task_data['attempts']} attempts")
        
        # Update worker status
        await self._update_worker_status(worker_id, None, "idle")
        
        return True
    
    async def get_queue_size(self) -> int:
        """Get number of tasks in queue"""
        return await self.redis.zcard(self.queue_key)
    
    async def get_queue_stats(self) -> Dict[str, Any]:
        """Get comprehensive queue statistics"""
        
        # Queue sizes
        pending_count = await self.redis.zcard(self.queue_key)
        processing_count = len(await self.redis.keys(f"{self.processing_key}:*"))
        completed_count = len(await self.redis.keys(f"{self.completed_key}:*"))
        failed_count = len(await self.redis.keys(f"{self.failed_key}:*"))
        
        # Priority distribution in queue
        all_tasks = await self.redis.zrange(self.queue_key, 0, -1)
        priority_dist = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        
        for task_json in all_tasks:
            task_data = json.loads(task_json)
            priority = task_data.get("priority", "medium")
            priority_dist[priority] = priority_dist.get(priority, 0) + 1
        
        # Worker stats
        worker_count = len(await self.redis.keys(f"{self.worker_key}:*"))
        
        return {
            "pending_tasks": pending_count,
            "processing_tasks": processing_count,
            "completed_tasks": completed_count,
            "failed_tasks": failed_count,
            "active_workers": worker_count,
            "priority_distribution": priority_dist
        }
    
    async def remove_task(self, task_id: int) -> bool:
        """Remove task from queue if it exists"""
        
        # Get all tasks in queue
        all_tasks = await self.redis.zrange(self.queue_key, 0, -1)
        
        for task_json in all_tasks:
            task_data = json.loads(task_json)
            if task_data["id"] == task_id:
                await self.redis.zrem(self.queue_key, task_json)
                print(f"🗑️ Task {task_id} removed from queue")
                return True
        
        return False
    
    async def peek_next_tasks(self, count: int = 10) -> List[Dict]:
        """Peek at next tasks without dequeuing them"""
        
        # Get highest priority tasks
        tasks_json = await self.redis.zrevrange(self.queue_key, 0, count - 1)
        
        tasks = []
        for task_json in tasks_json:
            task_data = json.loads(task_json)
            tasks.append(task_data)
        
        return tasks
    
    async def _update_worker_status(self, worker_id: str, task_id: Optional[int], status: str):
        """Update worker status in Redis"""
        
        worker_data = {
            "id": worker_id,
            "status": status,
            "current_task_id": task_id,
            "last_heartbeat": datetime.utcnow().isoformat()
        }
        
        worker_key = f"{self.worker_key}:{worker_id}"
        await self.redis.setex(
            worker_key,
            timedelta(minutes=5),  # Worker timeout
            json.dumps(worker_data)
        )
    
    async def register_worker(self, worker_id: str) -> bool:
        """Register a new worker"""
        
        await self._update_worker_status(worker_id, None, "idle")
        print(f"👷 Worker {worker_id} registered")
        return True
    
    async def unregister_worker(self, worker_id: str) -> bool:
        """Unregister a worker"""
        
        worker_key = f"{self.worker_key}:{worker_id}"
        await self.redis.delete(worker_key)
        print(f"👋 Worker {worker_id} unregistered")
        return True
    
    async def get_active_workers(self) -> List[Dict]:
        """Get list of active workers"""
        
        worker_keys = await self.redis.keys(f"{self.worker_key}:*")
        workers = []
        
        for key in worker_keys:
            worker_json = await self.redis.get(key)
            if worker_json:
                worker_data = json.loads(worker_json)
                workers.append(worker_data)
        
        return workers
    
    async def cleanup_stale_tasks(self):
        """Cleanup stale tasks in processing queue"""
        
        processing_keys = await self.redis.keys(f"{self.processing_key}:*")
        current_time = datetime.utcnow()
        
        for key in processing_keys:
            task_json = await self.redis.get(key)
            if task_json:
                task_data = json.loads(task_json)
                started_at = datetime.fromisoformat(task_data["started_at"])
                
                # If task has been processing for more than 2 hours, move back to queue
                if current_time - started_at > timedelta(hours=2):
                    task_id = task_data["id"]
                    await self.fail_task(
                        task_id,
                        task_data["worker_id"],
                        "Task timeout - processing too long",
                        retry=True
                    )
                    print(f"⏰ Stale task {task_id} moved back to queue")
