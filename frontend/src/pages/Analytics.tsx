import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { BarChart3, TrendingUp, Clock, Target } from 'lucide-react'
import { analyticsApi } from '@/services/api'
import LoadingSpinner from '@/components/LoadingSpinner'

export default function Analytics() {
  const { data: analytics, isLoading } = useQuery({
    queryKey: ['analytics', 'dashboard'],
    queryFn: analyticsApi.getDashboard,
    refetchInterval: 60000, // Refresh every minute
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <h1 className="text-3xl font-bold">Analytics</h1>
        <p className="text-muted-foreground">
          Detailed insights and performance metrics for your task automation platform
        </p>
      </motion.div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <LoadingSpinner size="lg" />
        </div>
      ) : (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Performance Overview */}
          <div className="bg-card rounded-lg border border-border p-6">
            <h2 className="text-xl font-semibold mb-6 flex items-center">
              <BarChart3 className="h-5 w-5 mr-2" />
              Performance Overview
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <div className="text-center">
                <div className="text-3xl font-bold text-green-600 mb-2">
                  {analytics?.ml_accuracy ? (analytics.ml_accuracy * 100).toFixed(1) : 0}%
                </div>
                <p className="text-sm text-muted-foreground">ML Accuracy</p>
                <div className="flex items-center justify-center mt-1">
                  <TrendingUp className="h-3 w-3 text-green-600 mr-1" />
                  <span className="text-xs text-green-600">+2.3%</span>
                </div>
              </div>
              
              <div className="text-center">
                <div className="text-3xl font-bold text-blue-600 mb-2">
                  {analytics?.queue_size || 0}
                </div>
                <p className="text-sm text-muted-foreground">Queue Size</p>
                <div className="flex items-center justify-center mt-1">
                  <Clock className="h-3 w-3 text-blue-600 mr-1" />
                  <span className="text-xs text-blue-600">Real-time</span>
                </div>
              </div>
              
              <div className="text-center">
                <div className="text-3xl font-bold text-purple-600 mb-2">
                  {analytics?.system_load?.active_workers || 0}
                </div>
                <p className="text-sm text-muted-foreground">Active Workers</p>
                <div className="flex items-center justify-center mt-1">
                  <Target className="h-3 w-3 text-purple-600 mr-1" />
                  <span className="text-xs text-purple-600">Optimal</span>
                </div>
              </div>
              
              <div className="text-center">
                <div className="text-3xl font-bold text-orange-600 mb-2">
                  {analytics?.system_load?.cpu_percent?.toFixed(1) || 0}%
                </div>
                <p className="text-sm text-muted-foreground">CPU Usage</p>
                <div className="flex items-center justify-center mt-1">
                  <TrendingUp className="h-3 w-3 text-orange-600 mr-1" />
                  <span className="text-xs text-orange-600">Normal</span>
                </div>
              </div>
            </div>
          </div>

          {/* Task Statistics */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-card rounded-lg border border-border p-6">
              <h3 className="text-lg font-semibold mb-4">Task Status Distribution</h3>
              <div className="space-y-3">
                {analytics?.task_counts && Object.entries(analytics.task_counts).map(([status, count]) => (
                  <div key={status} className="flex items-center justify-between">
                    <span className="capitalize text-sm">{status.replace('_', ' ')}</span>
                    <div className="flex items-center space-x-2">
                      <div className="w-20 bg-secondary rounded-full h-2">
                        <div
                          className="h-2 rounded-full bg-primary"
                          style={{
                            width: `${(count / Math.max(...Object.values(analytics.task_counts))) * 100}%`
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium w-8">{count}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-card rounded-lg border border-border p-6">
              <h3 className="text-lg font-semibold mb-4">Priority Distribution</h3>
              <div className="space-y-3">
                {analytics?.priority_distribution && Object.entries(analytics.priority_distribution).map(([priority, count]) => (
                  <div key={priority} className="flex items-center justify-between">
                    <span className="capitalize text-sm">{priority}</span>
                    <div className="flex items-center space-x-2">
                      <div className="w-20 bg-secondary rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            priority === 'critical' ? 'bg-red-500' :
                            priority === 'high' ? 'bg-orange-500' :
                            priority === 'medium' ? 'bg-yellow-500' :
                            'bg-green-500'
                          }`}
                          style={{
                            width: `${(count / Math.max(...Object.values(analytics.priority_distribution))) * 100}%`
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium w-8">{count}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* System Metrics */}
          <div className="bg-card rounded-lg border border-border p-6">
            <h3 className="text-lg font-semibold mb-4">System Metrics</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div>
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm">CPU Usage</span>
                  <span className="text-sm font-medium">
                    {analytics?.system_load?.cpu_percent?.toFixed(1) || 0}%
                  </span>
                </div>
                <div className="w-full bg-secondary rounded-full h-2">
                  <div
                    className="bg-blue-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${analytics?.system_load?.cpu_percent || 0}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm">Memory Usage</span>
                  <span className="text-sm font-medium">
                    {analytics?.system_load?.memory_percent?.toFixed(1) || 0}%
                  </span>
                </div>
                <div className="w-full bg-secondary rounded-full h-2">
                  <div
                    className="bg-green-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${analytics?.system_load?.memory_percent || 0}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm">Disk Usage</span>
                  <span className="text-sm font-medium">
                    {analytics?.system_load?.disk_usage?.toFixed(1) || 0}%
                  </span>
                </div>
                <div className="w-full bg-secondary rounded-full h-2">
                  <div
                    className="bg-orange-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${analytics?.system_load?.disk_usage || 0}%` }}
                  />
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      )}
    </div>
  )
}
