"""
Database models and Pydantic schemas for IntelliQueue
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Text, Float
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, Field

Base = declarative_base()

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

# SQLAlchemy Models
class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    priority = Column(ENUM(TaskPriority), nullable=False, default=TaskPriority.MEDIUM)
    status = Column(ENUM(TaskStatus), nullable=False, default=TaskStatus.PENDING)
    estimated_duration = Column(Float)  # in minutes
    actual_duration = Column(Float)  # in minutes
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    assigned_worker = Column(String(100))
    error_message = Column(Text)
    
    def model_dump(self):
        """Convert SQLAlchemy model to dict for JSON serialization"""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value if self.priority else None,
            "status": self.status.value if self.status else None,
            "estimated_duration": self.estimated_duration,
            "actual_duration": self.actual_duration,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "assigned_worker": self.assigned_worker,
            "error_message": self.error_message,
        }

# Pydantic Schemas
class TaskBase(BaseModel):
    
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    estimated_duration: Optional[float] = Field(None, gt=0, description="Estimated duration in minutes")

class TaskCreate(TaskBase):
    priority: Optional[TaskPriority] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    estimated_duration: Optional[float] = Field(None, gt=0)
    actual_duration: Optional[float] = Field(None, gt=0)
    assigned_worker: Optional[str] = None
    error_message: Optional[str] = None

class TaskResponse(TaskBase):
    id: int
    priority: TaskPriority
    status: TaskStatus
    actual_duration: Optional[float]
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    assigned_worker: Optional[str]
    error_message: Optional[str]
    
    class Config:
        from_attributes = True

# Worker Models
class WorkerStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"

class WorkerInfo(BaseModel):
    id: str
    status: WorkerStatus
    current_task_id: Optional[int]
    last_heartbeat: datetime
    cpu_usage: float
    memory_usage: float
    tasks_completed: int
    tasks_failed: int

# Analytics Models
class TaskAnalytics(BaseModel):
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    average_completion_time: float
    priority_distribution: dict[str, int]
    status_distribution: dict[str, int]
    throughput_per_hour: float

class SystemMetrics(BaseModel):
    cpu_percent: float
    memory_percent: float
    disk_usage: float
    active_workers: int
    queue_size: int
    average_response_time: float
