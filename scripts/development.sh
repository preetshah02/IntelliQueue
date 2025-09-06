#!/bin/bash

# IntelliQueue Development Environment Setup
# Quick setup for local development

set -e

echo "🔧 Setting up IntelliQueue development environment..."

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[DEV] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[DEV] $1${NC}"
}

# Check if we're in the right directory
if [ ! -f "README.md" ] || [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo "❌ Please run this script from the IntelliQueue project root directory"
    exit 1
fi

# Install backend dependencies
setup_backend() {
    log "Setting up Python backend..."
    
    cd backend
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
        log "Creating Python virtual environment..."
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Install dependencies
    log "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    
    log "Backend setup completed ✅"
    cd ..
}

# Install frontend dependencies
setup_frontend() {
    log "Setting up React frontend..."
    
    cd frontend
    
    # Install dependencies
    log "Installing Node.js dependencies..."
    npm install
    
    log "Frontend setup completed ✅"
    cd ..
}

# Setup environment files
setup_environment() {
    log "Setting up environment configuration..."
    
    # Backend environment
    if [ ! -f "backend/.env" ]; then
        cat > backend/.env << EOF
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/intelliqueue
REDIS_URL=redis://localhost:6379
DEBUG=true
ENVIRONMENT=development
EOF
        log "Created backend/.env file"
    fi
    
    # Frontend environment
    if [ ! -f "frontend/.env" ]; then
        cat > frontend/.env << EOF
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
EOF
        log "Created frontend/.env file"
    fi
    
    log "Environment setup completed ✅"
}

# Start development services
start_dev_services() {
    log "Starting development services..."
    
    # Start Redis and PostgreSQL with Docker
    docker-compose up -d postgres redis
    
    # Wait for services to be ready
    log "Waiting for services to start..."
    sleep 5
    
    log "Development services started ✅"
    log "PostgreSQL: localhost:5432"
    log "Redis: localhost:6379"
}

# Run database migrations
setup_database() {
    log "Setting up database..."
    
    cd backend
    source venv/bin/activate
    
    # Create database tables
    python -c "
import asyncio
from database import init_db

async def setup():
    await init_db()
    print('Database initialized successfully')

asyncio.run(setup())
"
    
    log "Database setup completed ✅"
    cd ..
}

# Start development servers
start_dev_servers() {
    log "Starting development servers..."
    
    # Start backend in background
    cd backend
    source venv/bin/activate
    python main.py &
    BACKEND_PID=$!
    cd ..
    
    # Start frontend in background
    cd frontend
    npm run dev &
    FRONTEND_PID=$!
    cd ..
    
    # Start a worker in background
    cd backend
    source venv/bin/activate
    python worker.py &
    WORKER_PID=$!
    cd ..
    
    log "Development servers started ✅"
    log "Backend API: http://localhost:8000"
    log "Frontend: http://localhost:3000"
    log "API Docs: http://localhost:8000/docs"
    
    # Save PIDs for cleanup
    echo $BACKEND_PID > .backend.pid
    echo $FRONTEND_PID > .frontend.pid
    echo $WORKER_PID > .worker.pid
    
    log "Development environment is ready! 🎉"
    log "Press Ctrl+C to stop all services"
    
    # Wait for interrupt
    trap 'stop_dev_servers' INT
    wait
}

# Stop development servers
stop_dev_servers() {
    log "Stopping development servers..."
    
    # Kill processes if PID files exist
    [ -f .backend.pid ] && kill $(cat .backend.pid) 2>/dev/null && rm .backend.pid
    [ -f .frontend.pid ] && kill $(cat .frontend.pid) 2>/dev/null && rm .frontend.pid
    [ -f .worker.pid ] && kill $(cat .worker.pid) 2>/dev/null && rm .worker.pid
    
    # Stop Docker services
    docker-compose stop postgres redis
    
    log "Development servers stopped ✅"
}

# Run tests
run_tests() {
    log "Running tests..."
    
    # Backend tests
    log "Running backend tests..."
    cd backend
    source venv/bin/activate
    python -m pytest test_main.py -v
    cd ..
    
    # Frontend tests
    log "Running frontend tests..."
    cd frontend
    npm test
    cd ..
    
    log "Tests completed ✅"
}

# Show help
show_help() {
    echo "IntelliQueue Development Helper"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  setup      Set up development environment"
    echo "  start      Start development servers"
    echo "  stop       Stop development servers"
    echo "  restart    Restart development servers"
    echo "  test       Run all tests"
    echo "  clean      Clean development environment"
    echo "  status     Show service status"
    echo ""
}

# Main command handler
case "$1" in
    "setup")
        setup_backend
        setup_frontend
        setup_environment
        start_dev_services
        setup_database
        log "Setup completed! Run '$0 start' to start development servers"
        ;;
    "start")
        start_dev_services
        start_dev_servers
        ;;
    "stop")
        stop_dev_servers
        ;;
    "restart")
        stop_dev_servers
        sleep 2
        start_dev_services
        start_dev_servers
        ;;
    "test")
        run_tests
        ;;
    "clean")
        stop_dev_servers
        docker-compose down -v
        rm -rf backend/venv frontend/node_modules
        log "Development environment cleaned ✅"
        ;;
    "status")
        log "Service Status:"
        docker-compose ps
        echo ""
        if [ -f .backend.pid ]; then
            log "Backend: Running (PID: $(cat .backend.pid))"
        else
            log "Backend: Stopped"
        fi
        if [ -f .frontend.pid ]; then
            log "Frontend: Running (PID: $(cat .frontend.pid))"
        else
            log "Frontend: Stopped"
        fi
        if [ -f .worker.pid ]; then
            log "Worker: Running (PID: $(cat .worker.pid))"
        else
            log "Worker: Stopped"
        fi
        ;;
    *)
        show_help
        ;;
esac
