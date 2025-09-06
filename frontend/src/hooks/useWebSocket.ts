import { useEffect, useState, useCallback } from 'react'
import { WebSocketMessage } from '@/types'
import { websocketService } from '@/services/websocket'

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null)
  const [connectionState, setConnectionState] = useState('disconnected')

  useEffect(() => {
    const updateConnectionState = () => {
      const state = websocketService.getConnectionState()
      setConnectionState(state)
      setIsConnected(state === 'connected')
    }

    const handleMessage = (message: WebSocketMessage) => {
      setLastMessage(message)
    }

    const handleConnection = () => {
      updateConnectionState()
    }

    const handleDisconnection = () => {
      updateConnectionState()
    }

    // Set initial state
    updateConnectionState()

    // Subscribe to events
    websocketService.on('message', handleMessage)
    websocketService.on('connection', handleConnection)
    websocketService.on('disconnection', handleDisconnection)

    return () => {
      websocketService.off('message', handleMessage)
      websocketService.off('connection', handleConnection)
      websocketService.off('disconnection', handleDisconnection)
    }
  }, [])

  const sendMessage = useCallback((message: any) => {
    websocketService.send(message)
  }, [])

  const subscribe = useCallback((event: string, handler: (message: WebSocketMessage) => void) => {
    websocketService.on(event, handler)
    
    return () => {
      websocketService.off(event, handler)
    }
  }, [])

  return {
    isConnected,
    lastMessage,
    connectionState,
    sendMessage,
    subscribe,
  }
}
