import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import {
  Activity,
  CheckCircle,
  Clock,
  AlertCircle,
  TrendingUp,
  Users,
  Zap,
  Brain
} from 'lucide-react'
import { analyticsApi } from '@/services/api'
import { useWebSocket } from '@/hooks/useWebSocket'
import { Analytics } from '@/types'
import DashboardCard from '@/components/DashboardCard'
import TaskChart from '@/components/TaskChart'
import RecentTasks from '@/components/RecentTasks'
import LoadingSpinner from '@/components/LoadingSpinner'

export default function Dashboard() {
  const { lastMessage } = useWebSocket()

  // Fetch dashboard analytics
  const { data: analytics, isLoading, error } = useQuery<Analytics>({
    queryKey: ['analytics', 'dashboard'],
    queryFn: analyticsApi.getDashboard,
    refetchInterval: 30000, // Refresh every 30 seconds
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-medium mb-2">Failed to load dashboard</h3>
          <p className="text-muted-foreground">Please try refreshing the page</p>
        </div>
      </div>
    )
  }

  const taskCounts = analytics?.task_counts || {}
  const systemLoad = analytics?.system_load || {}
  const priorityDist = analytics?.priority_distribution || {}

  return (
    <div className="space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-3xl font-bold">Dashboard</h1>
          <p className="text-muted-foreground">
            Real-time overview of your distributed task automation platform
          </p>
        </div>
        
        {lastMessage && (
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="bg-green-100 dark:bg-green-900/20 px-3 py-1 rounded-full text-xs text-green-700 dark:text-green-300"
          >
            Last update: {new Date().toLocaleTimeString()}
          </motion.div>
        )}
      </motion.div>

      {/* Stats Cards */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
      >
        <DashboardCard
          title="Total Tasks"
          value={Object.values(taskCounts).reduce((a, b) => a + b, 0)}
          icon={Activity}
          trend="+12%"
          trendUp={true}
          description="Total tasks processed"
        />
        
        <DashboardCard
          title="Completed"
          value={taskCounts.completed || 0}
          icon={CheckCircle}
          trend="+8%"
          trendUp={true}
          description="Successfully completed tasks"
          className="text-green-600"
        />
        
        <DashboardCard
          title="In Progress"
          value={taskCounts.in_progress || 0}
          icon={Clock}
          trend="2"
          trendUp={false}
          description="Currently processing"
          className="text-blue-600"
        />
        
        <DashboardCard
          title="Queue Size"
          value={analytics?.queue_size || 0}
          icon={AlertCircle}
          trend="-5%"
          trendUp={false}
          description="Tasks waiting in queue"
          className="text-orange-600"
        />
      </motion.div>

      {/* System Metrics */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-6"
      >
        <DashboardCard
          title="Active Workers"
          value={systemLoad.active_workers || 0}
          icon={Users}
          description="Distributed workers online"
          className="text-purple-600"
        />
        
        <DashboardCard
          title="System Load"
          value={`${systemLoad.cpu_percent?.toFixed(1) || 0}%`}
          icon={TrendingUp}
          description="Average CPU usage"
          className="text-indigo-600"
        />
        
        <DashboardCard
          title="ML Accuracy"
          value={`${(analytics?.ml_accuracy * 100)?.toFixed(1) || 0}%`}
          icon={Brain}
          description="Priority prediction accuracy"
          className="text-emerald-600"
        />
      </motion.div>

      {/* Charts and Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Task Priority Distribution Chart */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.3 }}
        >
          <TaskChart data={priorityDist} />
        </motion.div>

        {/* Recent Tasks */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.4 }}
        >
          <RecentTasks />
        </motion.div>
      </div>

      {/* Performance Metrics */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="bg-card rounded-lg border border-border p-6"
      >
        <h3 className="text-lg font-semibold mb-4 flex items-center">
          <Zap className="h-5 w-5 mr-2" />
          Real-time Performance
        </h3>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* CPU Usage */}
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>CPU Usage</span>
              <span>{systemLoad.cpu_percent?.toFixed(1) || 0}%</span>
            </div>
            <div className="w-full bg-secondary rounded-full h-2">
              <div
                className="bg-blue-500 h-2 rounded-full transition-all duration-500"
                style={{ width: `${systemLoad.cpu_percent || 0}%` }}
              />
            </div>
          </div>

          {/* Memory Usage */}
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Memory Usage</span>
              <span>{systemLoad.memory_percent?.toFixed(1) || 0}%</span>
            </div>
            <div className="w-full bg-secondary rounded-full h-2">
              <div
                className="bg-green-500 h-2 rounded-full transition-all duration-500"
                style={{ width: `${systemLoad.memory_percent || 0}%` }}
              />
            </div>
          </div>

          {/* Disk Usage */}
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Disk Usage</span>
              <span>{systemLoad.disk_usage?.toFixed(1) || 0}%</span>
            </div>
            <div className="w-full bg-secondary rounded-full h-2">
              <div
                className="bg-orange-500 h-2 rounded-full transition-all duration-500"
                style={{ width: `${systemLoad.disk_usage || 0}%` }}
              />
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  )
}
