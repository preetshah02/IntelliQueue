import { NavLink, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  LayoutDashboard,
  CheckSquare,
  BarChart3,
  Settings,
  Zap,
  X,
  Brain,
  Activity
} from 'lucide-react'
import { cn } from '@/utils/cn'

interface SidebarProps {
  onClose?: () => void
}

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'Tasks', href: '/tasks', icon: CheckSquare },
  { name: 'Analytics', href: '/analytics', icon: BarChart3 },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export default function Sidebar({ onClose }: SidebarProps) {
  const location = useLocation()

  return (
    <div className="flex h-full w-70 flex-col bg-card border-r border-border">
      {/* Header */}
      <div className="flex h-16 items-center justify-between px-6 border-b border-border">
        <div className="flex items-center space-x-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
            <Zap className="h-5 w-5 text-primary-foreground" />
          </div>
          <div>
            <h1 className="text-lg font-semibold">IntelliQueue</h1>
            <p className="text-xs text-muted-foreground">Task Automation</p>
          </div>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="lg:hidden p-1 rounded-md hover:bg-accent"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 py-6 space-y-2">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href
          
          return (
            <NavLink
              key={item.name}
              to={item.href}
              onClick={onClose}
              className={cn(
                'flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-all duration-200 group relative',
                isActive
                  ? 'bg-primary text-primary-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground hover:bg-accent'
              )}
            >
              {isActive && (
                <motion.div
                  layoutId="activeTab"
                  className="absolute inset-0 bg-primary rounded-lg"
                  transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                />
              )}
              <item.icon className={cn('h-5 w-5 mr-3 relative z-10')} />
              <span className="relative z-10">{item.name}</span>
              
              {/* Active indicator */}
              {isActive && (
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  className="absolute right-2 w-2 h-2 bg-primary-foreground rounded-full z-10"
                />
              )}
            </NavLink>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="border-t border-border p-4 space-y-4">
        {/* System Status */}
        <div className="rounded-lg bg-accent/50 p-3">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-foreground">System Status</span>
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-green-500 rounded-full pulse-dot"></div>
              <span className="text-xs text-green-600 dark:text-green-400">Online</span>
            </div>
          </div>
          
          <div className="space-y-2 text-xs text-muted-foreground">
            <div className="flex items-center justify-between">
              <span className="flex items-center">
                <Activity className="h-3 w-3 mr-1" />
                Workers
              </span>
              <span className="font-medium">3 active</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center">
                <Brain className="h-3 w-3 mr-1" />
                ML Accuracy
              </span>
              <span className="font-medium">95.2%</span>
            </div>
          </div>
        </div>

        {/* Version */}
        <div className="text-center">
          <p className="text-xs text-muted-foreground">
            Version 1.0.0
          </p>
          <p className="text-xs text-muted-foreground">
            © 2024 IntelliQueue
          </p>
        </div>
      </div>
    </div>
  )
}
