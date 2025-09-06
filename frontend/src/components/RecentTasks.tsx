import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Clock, CheckCircle, AlertCircle, XCircle } from 'lucide-react'
import { taskApi } from '@/services/api'
import { Task, TaskStatus } from '@/types'
import { cn } from '@/utils/cn'
import LoadingSpinner from './LoadingSpinner'

const statusConfig = {
  pending: { icon: Clock, color: 'text-yellow-600', bg: 'bg-yellow-100 dark:bg-yellow-900/20' },
  in_progress: { icon: Clock, color: 'text-blue-600', bg: 'bg-blue-100 dark:bg-blue-900/20' },
  completed: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-100 dark:bg-green-900/20' },
  failed: { icon: XCircle, color: 'text-red-600', bg: 'bg-red-100 dark:bg-red-900/20' },
  cancelled: { icon: AlertCircle, color: 'text-gray-600', bg: 'bg-gray-100 dark:bg-gray-900/20' },
}

export default function RecentTasks() {
  const { data: tasks, isLoading } = useQuery<Task[]>({
    queryKey: ['tasks', 'recent'],
    queryFn: () => taskApi.getTasks({ limit: 5 }),
    refetchInterval: 10000, // Refresh every 10 seconds
  })

  return (
    <div className="bg-card rounded-lg border border-border p-6">
      <h3 className="text-lg font-semibold mb-4">Recent Tasks</h3>
      
      <div className="space-y-3">
        {isLoading ? (
          <div className="flex justify-center py-8">
            <LoadingSpinner />
          </div>
        ) : tasks && tasks.length > 0 ? (
          tasks.map((task, index) => {
            const config = statusConfig[task.status]
            const Icon = config.icon
            
            return (
              <motion.div
                key={task.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
                className="flex items-center space-x-3 p-3 rounded-lg hover:bg-accent/50 transition-colors"
              >
                <div className={cn("p-2 rounded-full", config.bg)}>
                  <Icon className={cn("h-4 w-4", config.color)} />
                </div>
                
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{task.title}</p>
                  <div className="flex items-center space-x-2 text-xs text-muted-foreground">
                    <span className="capitalize">{task.status.replace('_', ' ')}</span>
                    {task.assigned_worker && (
                      <>
                        <span>•</span>
                        <span>{task.assigned_worker}</span>
                      </>
                    )}
                  </div>
                </div>
                
                <div className="text-right">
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
                  <p className="text-xs text-muted-foreground mt-1">
                    {new Date(task.created_at).toLocaleDateString()}
                  </p>
                </div>
              </motion.div>
            )
          })
        ) : (
          <div className="text-center py-8">
            <Clock className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
            <p className="text-sm text-muted-foreground">No recent tasks</p>
          </div>
        )}
      </div>
      
      {tasks && tasks.length > 0 && (
        <div className="mt-4 pt-4 border-t border-border">
          <button className="w-full text-sm text-primary hover:text-primary/80 font-medium">
            View all tasks →
          </button>
        </div>
      )}
    </div>
  )
}
