"""
API Response models and error handling for IntelliQueue
"""

from typing import Optional, Any, Dict, List
from pydantic import BaseModel
from fastapi import HTTPException, status
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class APIResponse(BaseModel):
    """Standard API response wrapper"""
    success: bool = True
    message: str = "Operation completed successfully"
    data: Optional[Any] = None
    errors: Optional[List[str]] = None

class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    message: str
    error_code: str
    details: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    timestamp: str
    services: Dict[str, str]
    version: str = "1.0.0"

class MetricsResponse(BaseModel):
    """System metrics response"""
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    active_connections: int
    tasks_processed: int
    uptime_seconds: float

class TaskStatsResponse(BaseModel):
    """Task statistics response"""
    total_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    failed_tasks: int
    average_completion_time: float
    ml_accuracy: float

# Custom exceptions
class IntelliQueueException(Exception):
    """Base exception for IntelliQueue"""
    def __init__(self, message: str, error_code: str = "UNKNOWN_ERROR", details: Dict = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

class TaskNotFoundError(IntelliQueueException):
    """Task not found exception"""
    def __init__(self, task_id: int):
        super().__init__(
            message=f"Task with ID {task_id} not found",
            error_code="TASK_NOT_FOUND",
            details={"task_id": task_id}
        )

class ValidationError(IntelliQueueException):
    """Validation error exception"""
    def __init__(self, field: str, message: str):
        super().__init__(
            message=f"Validation error in field '{field}': {message}",
            error_code="VALIDATION_ERROR",
            details={"field": field, "validation_message": message}
        )

class DatabaseError(IntelliQueueException):
    """Database operation error"""
    def __init__(self, operation: str, original_error: str):
        super().__init__(
            message=f"Database error during {operation}: {original_error}",
            error_code="DATABASE_ERROR",
            details={"operation": operation, "original_error": original_error}
        )

class QueueError(IntelliQueueException):
    """Task queue error"""
    def __init__(self, operation: str, details: str):
        super().__init__(
            message=f"Queue error during {operation}: {details}",
            error_code="QUEUE_ERROR",
            details={"operation": operation, "details": details}
        )

# Exception handlers
def create_error_response(error: IntelliQueueException) -> ErrorResponse:
    """Create standardized error response"""
    logger.error(f"API Error: {error.error_code} - {error.message}")
    
    return ErrorResponse(
        message=error.message,
        error_code=error.error_code,
        details=error.details
    )

def handle_unexpected_error(error: Exception) -> ErrorResponse:
    """Handle unexpected errors"""
    logger.error(f"Unexpected error: {str(error)}", exc_info=True)
    
    return ErrorResponse(
        message="An unexpected error occurred. Please try again later.",
        error_code="INTERNAL_SERVER_ERROR",
        details={"error_type": type(error).__name__}
    )

# Success response helpers
def success_response(data: Any = None, message: str = "Operation completed successfully") -> APIResponse:
    """Create success response"""
    return APIResponse(
        success=True,
        message=message,
        data=data
    )

def created_response(data: Any, message: str = "Resource created successfully") -> APIResponse:
    """Create 201 response"""
    return APIResponse(
        success=True,
        message=message,
        data=data
    )

def no_content_response(message: str = "Operation completed successfully") -> APIResponse:
    """Create 204 response"""
    return APIResponse(
        success=True,
        message=message,
        data=None
    )

