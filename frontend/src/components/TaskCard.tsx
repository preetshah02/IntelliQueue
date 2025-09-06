import { motion } from 'framer-motion'
import { Clock, CheckCircle, AlertCircle, XCircle, MoreVertical, Play } from 'lucide-react'
import { Task } from '@/types'
import { cn } from '@/utils/cn'

interface TaskCardProps {
  task: Task
}

const statusConfig = {
  pending: { icon: Clock, color: 'text-yellow-600', bg: 'bg-yellow-100 dark:bg-yellow-900/20' },
  in_progress: { icon: Play, color: 'text-blue-600', bg: 'bg-blue-100 dark:bg-blue-900/20' },
  completed: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-100 dark:bg-green-900/20' },
  failed: { icon: XCircle, color: 'text-red-600', bg: 'bg-red-100 dark:bg-red-900/20' },
  cancelled: { icon: AlertCircle, color: 'text-gray-600', bg: 'bg-gray-100 dark:bg-gray-900/20' },
}

export default function TaskCard({ task }: TaskCardProps) {
  const config = statusConfig[task.status]
  const Icon = config.icon

  return (
    <motion.div
      whileHover={{ scale: 1.01 }}
      className="bg-card rounded-lg border border-border p-6 hover:shadow-md transition-all duration-200"
    >
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-4 flex-1">
          <div className={cn("p-2 rounded-full", config.bg)}>
            <Icon className={cn("h-5 w-5", config.color)} />
          </div>
          
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-lg mb-1">{task.title}</h3>
            {task.description && (
              <p className="text-muted-foreground text-sm mb-3 line-clamp-2">
                {task.description}
              </p>
            )}
            
            <div className="flex items-center flex-wrap gap-2 text-xs text-muted-foreground">
              <span>ID: {task.id}</span>
              <span>•</span>
              <span>Created: {new Date(task.created_at).toLocaleDateString()}</span>
              {task.assigned_worker && (
                <>
                  <span>•</span>
                  <span>Worker: {task.assigned_worker}</span>
                </>
              )}
              {task.estimated_duration && (
                <>
                  <span>•</span>
                  <span>Est: {task.estimated_duration}min</span>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          {/* Priority Badge */}
          <div className={cn(
            "inline-flex items-center px-2 py-1 rounded-full text-xs font-medium",
            {
              'bg-red-100 text-red-700 dark:bg-red-900/20 dark:text-red-300': task.priority === 'critical',
              'bg-orange-100 text-orange-700 dark:bg-orange-900/20 dark:text-orange-300': task.priority === 'high',
              'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/20 dark:text-yellow-300': task.priority === 'medium',
              'bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-300': task.priority === 'low',
            }
          )}>
            {task.priority}
          </div>

          {/* Status Badge */}
          <div className={cn(
            "inline-flex items-center px-3 py-1 rounded-full text-xs font-medium capitalize",
            config.bg,
            config.color
          )}>
            {task.status.replace('_', ' ')}
          </div>

          {/* Actions */}
          <button className="p-2 rounded-md hover:bg-accent">
            <MoreVertical className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Error Message */}
      {task.error_message && (
        <div className="mt-4 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
          <p className="text-sm text-red-700 dark:text-red-300">
            <strong>Error:</strong> {task.error_message}
          </p>
        </div>
      )}

      {/* Progress Info */}
      {task.status === 'completed' && task.actual_duration && (
        <div className="mt-4 flex items-center justify-between text-sm">
          <span className="text-muted-foreground">
            Completed in {task.actual_duration.toFixed(1)} minutes
          </span>
          {task.estimated_duration && (
            <span className={cn(
              "font-medium",
              task.actual_duration <= task.estimated_duration ? "text-green-600" : "text-orange-600"
            )}>
              {task.actual_duration <= task.estimated_duration ? "On time" : "Overdue"}
            </span>
          )}
        </div>
      )}
    </motion.div>
  )
}
