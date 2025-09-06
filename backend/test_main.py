"""
Comprehensive tests for IntelliQueue backend
"""

import pytest
import asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.testclient import TestClient

from main import app
from database import get_db, init_db
from models import Task, TaskStatus, TaskPriority

# Test configuration
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

@pytest.fixture
async def client():
    """Create test client"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.fixture
async def db_session():
    """Create test database session"""
    await init_db()
    async with AsyncSession() as session:
        yield session

class TestTasks:
    """Test task management endpoints"""

    async def test_create_task(self, client):
        """Test task creation"""
        task_data = {
            "title": "Test Task",
            "description": "Test Description",
            "priority": "high",
            "estimated_duration": 60
        }
        
        response = await client.post("/tasks", json=task_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["title"] == task_data["title"]
        assert data["description"] == task_data["description"]
        assert data["priority"] == task_data["priority"]
        assert data["status"] == "pending"

    async def test_get_tasks(self, client):
        """Test task retrieval"""
        response = await client.get("/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_get_task_by_id(self, client):
        """Test individual task retrieval"""
        # First create a task
        task_data = {
            "title": "Test Task for ID",
            "description": "Test Description"
        }
        
        create_response = await client.post("/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Then get it by ID
        response = await client.get(f"/tasks/{task_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == task_id
        assert data["title"] == task_data["title"]

    async def test_update_task(self, client):
        """Test task updates"""
        # Create a task
        task_data = {
            "title": "Original Title",
            "description": "Original Description"
        }
        
        create_response = await client.post("/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Update the task
        update_data = {
            "title": "Updated Title",
            "status": "in_progress"
        }
        
        response = await client.put(f"/tasks/{task_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["title"] == update_data["title"]
        assert data["status"] == update_data["status"]

    async def test_delete_task(self, client):
        """Test task deletion"""
        # Create a task
        task_data = {
            "title": "Task to Delete",
            "description": "Will be deleted"
        }
        
        create_response = await client.post("/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Delete the task
        response = await client.delete(f"/tasks/{task_id}")
        assert response.status_code == 200
        
        # Verify it's gone
        get_response = await client.get(f"/tasks/{task_id}")
        assert get_response.status_code == 404

class TestAnalytics:
    """Test analytics endpoints"""

    async def test_dashboard_analytics(self, client):
        """Test dashboard analytics"""
        response = await client.get("/analytics/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "task_counts" in data
        assert "priority_distribution" in data
        assert "queue_size" in data
        assert "ml_accuracy" in data
        assert "system_load" in data

class TestSystem:
    """Test system endpoints"""

    async def test_health_check(self, client):
        """Test health check endpoint"""
        response = await client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "services" in data

    async def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = await client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "status" in data

class TestMLOptimizer:
    """Test ML optimization functionality"""

    def test_priority_prediction(self):
        """Test ML priority prediction"""
        from ml_optimizer import TaskPriorityPredictor
        
        predictor = TaskPriorityPredictor()
        
        # Test critical priority prediction
        critical_priority = predictor.predict_priority(
            "urgent bug fix production down",
            "critical system failure database",
            30
        )
        assert critical_priority == TaskPriority.CRITICAL
        
        # Test low priority prediction
        low_priority = predictor.predict_priority(
            "research new technology",
            "low priority investigation future planning",
            480
        )
        assert low_priority == TaskPriority.LOW

    def test_model_accuracy(self):
        """Test ML model accuracy"""
        from ml_optimizer import TaskPriorityPredictor
        
        predictor = TaskPriorityPredictor()
        accuracy = predictor.get_accuracy()
        
        assert isinstance(accuracy, float)
        assert 0.0 <= accuracy <= 1.0

class TestTaskQueue:
    """Test distributed task queue"""

    async def test_queue_operations(self):
        """Test basic queue operations"""
        import redis.asyncio as redis
        from task_queue import TaskQueue
        
        # Create Redis client (use test database)
        redis_client = redis.from_url("redis://localhost:6379/1", decode_responses=True)
        queue = TaskQueue(redis_client)
        
        # Test enqueue
        success = await queue.enqueue_task(1, "high")
        assert success
        
        # Test queue size
        size = await queue.get_queue_size()
        assert size >= 1
        
        # Test dequeue
        task_data = await queue.dequeue_task("test-worker")
        assert task_data is not None
        assert task_data["id"] == 1
        
        # Cleanup
        await redis_client.close()

    async def test_queue_stats(self):
        """Test queue statistics"""
        import redis.asyncio as redis
        from task_queue import TaskQueue
        
        redis_client = redis.from_url("redis://localhost:6379/1", decode_responses=True)
        queue = TaskQueue(redis_client)
        
        stats = await queue.get_queue_stats()
        
        assert "pending_tasks" in stats
        assert "processing_tasks" in stats
        assert "completed_tasks" in stats
        assert "failed_tasks" in stats
        assert "active_workers" in stats
        assert "priority_distribution" in stats
        
        await redis_client.close()

# Pytest configuration
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
