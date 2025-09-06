import { Routes, Route } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Activity, Zap } from 'lucide-react'

// Pages
import Dashboard from '@/pages/Dashboard'
import TaskList from '@/pages/TaskList'
import Analytics from '@/pages/Analytics'
import Settings from '@/pages/Settings'

// Components
import Sidebar from '@/components/Sidebar'
import Header from '@/components/Header'
import { useWebSocket } from '@/hooks/useWebSocket'
import { websocketService } from '@/services/websocket'

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [connectionStatus, setConnectionStatus] = useState('disconnected')
  
  // Initialize WebSocket connection
  const { isConnected, lastMessage } = useWebSocket()

  useEffect(() => {
    setConnectionStatus(websocketService.getConnectionState())
    
    const handleConnectionChange = () => {
      setConnectionStatus(websocketService.getConnectionState())
    }

    websocketService.on('connection', handleConnectionChange)
    websocketService.on('disconnection', handleConnectionChange)

    return () => {
      websocketService.off('connection', handleConnectionChange)
      websocketService.off('disconnection', handleConnectionChange)
    }
  }, [])

  return (
    <div className="flex h-screen bg-background text-foreground">
      {/* Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ x: -280 }}
            animate={{ x: 0 }}
            exit={{ x: -280 }}
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
            className="fixed inset-y-0 left-0 z-50 w-70 bg-card border-r border-border lg:relative lg:translate-x-0"
          >
            <Sidebar onClose={() => setSidebarOpen(false)} />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Desktop Sidebar */}
      <div className="hidden lg:flex lg:w-70 lg:flex-col">
        <Sidebar />
      </div>

      {/* Main Content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Header */}
        <Header
          onMenuClick={() => setSidebarOpen(!sidebarOpen)}
          connectionStatus={connectionStatus}
        />

        {/* Page Content */}
        <main className="flex-1 overflow-auto bg-background">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="p-6"
          >
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/tasks" element={<TaskList />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </motion.div>
        </main>

        {/* Connection Status Indicator */}
        <AnimatePresence>
          {connectionStatus !== 'connected' && (
            <motion.div
              initial={{ y: 100 }}
              animate={{ y: 0 }}
              exit={{ y: 100 }}
              className="fixed bottom-4 right-4 bg-card border border-border rounded-lg p-3 shadow-lg"
            >
              <div className="flex items-center space-x-2">
                {connectionStatus === 'connecting' ? (
                  <>
                    <Activity className="h-4 w-4 text-yellow-500 animate-pulse" />
                    <span className="text-sm text-muted-foreground">Connecting...</span>
                  </>
                ) : (
                  <>
                    <Zap className="h-4 w-4 text-red-500" />
                    <span className="text-sm text-muted-foreground">Disconnected</span>
                  </>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Real-time updates indicator */}
        {isConnected && lastMessage && (
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            exit={{ scale: 0 }}
            className="fixed top-20 right-4 bg-green-100 dark:bg-green-900/20 border border-green-200 dark:border-green-700 rounded-lg p-2 shadow-sm"
          >
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-green-500 rounded-full pulse-dot"></div>
              <span className="text-xs text-green-700 dark:text-green-300">Live</span>
            </div>
          </motion.div>
        )}
      </div>

      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </div>
  )
}

export default App
