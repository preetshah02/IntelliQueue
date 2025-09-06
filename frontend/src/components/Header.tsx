import { Menu, Bell, Search, User, Wifi, WifiOff } from 'lucide-react'
import { motion } from 'framer-motion'
import { cn } from '@/utils/cn'

interface HeaderProps {
  onMenuClick: () => void
  connectionStatus: string
}

export default function Header({ onMenuClick, connectionStatus }: HeaderProps) {
  const isConnected = connectionStatus === 'connected'

  return (
    <header className="flex h-16 items-center justify-between border-b border-border bg-card px-6">
      {/* Left side */}
      <div className="flex items-center space-x-4">
        <button
          onClick={onMenuClick}
          className="lg:hidden p-2 rounded-md hover:bg-accent"
        >
          <Menu className="h-5 w-5" />
        </button>

        {/* Search */}
        <div className="hidden sm:flex items-center space-x-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="Search tasks..."
              className="w-80 pl-10 pr-4 py-2 text-sm bg-background border border-input rounded-lg focus:outline-none focus:ring-2 focus:ring-ring focus:border-transparent"
            />
          </div>
        </div>
      </div>

      {/* Right side */}
      <div className="flex items-center space-x-4">
        {/* Connection Status */}
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          className={cn(
            'flex items-center space-x-2 px-3 py-1 rounded-full text-xs font-medium',
            isConnected
              ? 'bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-300'
              : 'bg-red-100 text-red-700 dark:bg-red-900/20 dark:text-red-300'
          )}
        >
          {isConnected ? (
            <>
              <Wifi className="h-3 w-3" />
              <span>Live</span>
            </>
          ) : (
            <>
              <WifiOff className="h-3 w-3" />
              <span className="capitalize">{connectionStatus}</span>
            </>
          )}
        </motion.div>

        {/* Notifications */}
        <button className="relative p-2 rounded-md hover:bg-accent">
          <Bell className="h-5 w-5" />
          <span className="absolute -top-1 -right-1 h-4 w-4 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">
            3
          </span>
        </button>

        {/* User menu */}
        <button className="flex items-center space-x-2 p-2 rounded-md hover:bg-accent">
          <div className="h-8 w-8 bg-primary rounded-full flex items-center justify-center">
            <User className="h-4 w-4 text-primary-foreground" />
          </div>
          <div className="hidden sm:block text-left">
            <p className="text-sm font-medium">Admin User</p>
            <p className="text-xs text-muted-foreground">admin@intelliqueue.com</p>
          </div>
        </button>
      </div>
    </header>
  )
}
