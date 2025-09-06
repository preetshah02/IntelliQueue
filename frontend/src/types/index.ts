export type TaskStatus = 'pending' | 'in_progress' | 'completed' | 'failed' | 'cancelled'

export type TaskPriority = 'low' | 'medium' | 'high' | 'critical'

export interface Task {
  id: number
  title: string
  description?: string
  priority: TaskPriority
  status: TaskStatus
  estimated_duration?: number
  actual_duration?: number
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
  assigned_worker?: string
  error_message?: string
}

export interface TaskCreate {
  title: string
  description?: string
  priority?: TaskPriority
  estimated_duration?: number
}

export interface TaskUpdate {
  title?: string
  description?: string
  priority?: TaskPriority
  status?: TaskStatus
  estimated_duration?: number
  actual_duration?: number
  assigned_worker?: string
  error_message?: string
}

export interface Analytics {
  task_counts: Record<TaskStatus, number>
  priority_distribution: Record<TaskPriority, number>
  queue_size: number
  ml_accuracy: number
  system_load: SystemMetrics
}

export interface SystemMetrics {
  cpu_percent: number
  memory_percent: number
  disk_usage: number
  active_workers?: number
  queue_size?: number
  average_response_time?: number
}

export interface WorkerInfo {
  id: string
  status: 'idle' | 'busy' | 'offline'
  current_task_id?: number
  last_heartbeat: string
  cpu_usage: number
  memory_usage: number
  tasks_completed: number
  tasks_failed: number
}

export interface QueueStats {
  pending_tasks: number
  processing_tasks: number
  completed_tasks: number
  failed_tasks: number
  active_workers: number
  priority_distribution: Record<TaskPriority, number>
}

export interface WebSocketMessage {
  type: 'task_created' | 'task_updated' | 'task_deleted' | 'system_metrics' | 'queue_stats' | 'connection_established'
  timestamp?: number
  data?: any
  message?: string
  client_id?: string
}

export interface ApiResponse<T = any> {
  data?: T
  message?: string
  error?: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}
