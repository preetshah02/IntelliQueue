"""
WebSocket connection manager for real-time updates
"""

import json
import asyncio
from typing import List, Dict, Any
from fastapi import WebSocket

class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_data: Dict[WebSocket, Dict] = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_data[websocket] = {
            "connected_at": asyncio.get_event_loop().time(),
            "client_id": id(websocket)
        }
        print(f"🔌 WebSocket connected: {id(websocket)}")
        
        # Send welcome message
        await self.send_personal_message({
            "type": "connection_established",
            "message": "Connected to IntelliQueue real-time updates",
            "client_id": id(websocket)
        }, websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            if websocket in self.connection_data:
                del self.connection_data[websocket]
            print(f"🔌 WebSocket disconnected: {id(websocket)}")
    
    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """Send message to a specific WebSocket connection"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            print(f"❌ Error sending message to {id(websocket)}: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        if not self.active_connections:
            return
        
        message_json = json.dumps(message)
        disconnected_clients = []
        
        for connection in self.active_connections:
            try:
                await connection.send_text(message_json)
            except Exception as e:
                print(f"❌ Error broadcasting to {id(connection)}: {e}")
                disconnected_clients.append(connection)
        
        # Clean up disconnected clients
        for client in disconnected_clients:
            self.disconnect(client)
    
    async def broadcast_task_update(self, task_data: Dict[str, Any], event_type: str = "task_updated"):
        """Broadcast task-specific updates"""
        message = {
            "type": event_type,
            "timestamp": asyncio.get_event_loop().time(),
            "data": task_data
        }
        await self.broadcast(message)
    
    async def broadcast_system_metrics(self, metrics: Dict[str, Any]):
        """Broadcast system metrics updates"""
        message = {
            "type": "system_metrics",
            "timestamp": asyncio.get_event_loop().time(),
            "data": metrics
        }
        await self.broadcast(message)
    
    async def broadcast_queue_stats(self, stats: Dict[str, Any]):
        """Broadcast queue statistics updates"""
        message = {
            "type": "queue_stats",
            "timestamp": asyncio.get_event_loop().time(),
            "data": stats
        }
        await self.broadcast(message)
    
    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)
    
    def get_connection_info(self) -> List[Dict]:
        """Get information about all active connections"""
        current_time = asyncio.get_event_loop().time()
        
        connections_info = []
        for websocket in self.active_connections:
            data = self.connection_data.get(websocket, {})
            connections_info.append({
                "client_id": data.get("client_id", id(websocket)),
                "connected_at": data.get("connected_at", 0),
                "uptime_seconds": current_time - data.get("connected_at", current_time)
            })
        
        return connections_info
