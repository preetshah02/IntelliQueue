import axios from 'axios'
import { Task, TaskCreate, TaskUpdate, Analytics, QueueStats } from '@/types'

// Create axios instance
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized
      localStorage.removeItem('auth_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Task API
export const taskApi = {
  // Get all tasks
  getTasks: async (params?: {
    status?: string
    priority?: string
    limit?: number
    offset?: number
  }): Promise<Task[]> => {
    const response = await api.get('/tasks', { params })
    return response.data
  },

  // Get task by ID
  getTask: async (id: number): Promise<Task> => {
    const response = await api.get(`/tasks/${id}`)
    return response.data
  },

  // Create new task
  createTask: async (task: TaskCreate): Promise<Task> => {
    const response = await api.post('/tasks', task)
    return response.data
  },

  // Update task
  updateTask: async (id: number, updates: TaskUpdate): Promise<Task> => {
    const response = await api.put(`/tasks/${id}`, updates)
    return response.data
  },

  // Delete task
  deleteTask: async (id: number): Promise<void> => {
    await api.delete(`/tasks/${id}`)
  },
}

// Analytics API
export const analyticsApi = {
  // Get dashboard analytics
  getDashboard: async (): Promise<Analytics> => {
    const response = await api.get('/analytics/dashboard')
    return response.data
  },

  // Get queue statistics
  getQueueStats: async (): Promise<QueueStats> => {
    const response = await api.get('/queue/stats')
    return response.data
  },
}

// System API
export const systemApi = {
  // Health check
  health: async (): Promise<{ status: string; services: Record<string, string> }> => {
    const response = await api.get('/health')
    return response.data
  },

  // Get metrics
  metrics: async (): Promise<string> => {
    const response = await api.get('/metrics')
    return response.data
  },
}

export default api
