#!/bin/bash

# IntelliQueue Deployment Script
# Automated deployment for production environments

set -e

echo "🚀 Starting IntelliQueue deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="intelliqueue"
NETWORK_NAME="${PROJECT_NAME}_network"
BACKUP_DIR="./backups"
LOG_DIR="./logs"

# Create directories
mkdir -p $BACKUP_DIR $LOG_DIR

# Functions
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
    exit 1
}

# Check dependencies
check_dependencies() {
    log "Checking dependencies..."
    
    command -v docker >/dev/null 2>&1 || error "Docker is required but not installed"
    command -v docker-compose >/dev/null 2>&1 || error "Docker Compose is required but not installed"
    
    log "Dependencies check passed ✅"
}

# Environment validation
validate_environment() {
    log "Validating environment..."
    
    if [ ! -f ".env" ]; then
        warn ".env file not found, creating from template..."
        cat > .env << EOF
# Database Configuration
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/intelliqueue
POSTGRES_DB=intelliqueue
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Redis Configuration
REDIS_URL=redis://redis:6379

# Application Configuration
DEBUG=false
SECRET_KEY=your-secret-key-here
ENVIRONMENT=production

# Frontend Configuration
REACT_APP_API_URL=http://localhost:8000
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
EOF
        warn "Please update .env file with your configuration"
    fi
    
    log "Environment validation completed ✅"
}

# Database backup
backup_database() {
    if [ "$1" = "--backup" ]; then
        log "Creating database backup..."
        
        BACKUP_FILE="$BACKUP_DIR/backup_$(date +%Y%m%d_%H%M%S).sql"
        
        docker-compose exec -T postgres pg_dump -U postgres intelliqueue > "$BACKUP_FILE" 2>/dev/null || {
            warn "Database backup failed or database doesn't exist yet"
        }
        
        log "Database backup created: $BACKUP_FILE ✅"
    fi
}

# Build and deploy
deploy_services() {
    log "Building and deploying services..."
    
    # Create Docker network if it doesn't exist
    docker network create $NETWORK_NAME 2>/dev/null || true
    
    # Pull latest images
    log "Pulling latest base images..."
    docker-compose pull
    
    # Build services
    log "Building application services..."
    docker-compose build --no-cache
    
    # Deploy services
    log "Starting services..."
    docker-compose up -d
    
    log "Services deployed successfully ✅"
}

# Health check
health_check() {
    log "Performing health checks..."
    
    # Wait for services to start
    sleep 10
    
    # Check backend health
    for i in {1..30}; do
        if curl -f http://localhost:8000/health >/dev/null 2>&1; then
            log "Backend health check passed ✅"
            break
        fi
        
        if [ $i -eq 30 ]; then
            error "Backend health check failed after 30 attempts"
        fi
        
        sleep 2
    done
    
    # Check frontend
    for i in {1..30}; do
        if curl -f http://localhost:3000 >/dev/null 2>&1; then
            log "Frontend health check passed ✅"
            break
        fi
        
        if [ $i -eq 30 ]; then
            error "Frontend health check failed after 30 attempts"
        fi
        
        sleep 2
    done
    
    log "All health checks passed ✅"
}

# Show status
show_status() {
    log "Deployment Status:"
    echo ""
    docker-compose ps
    echo ""
    
    log "Service URLs:"
    echo "🌐 Frontend: http://localhost:3000"
    echo "⚡ Backend API: http://localhost:8000"
    echo "📊 API Docs: http://localhost:8000/docs"
    echo "💾 Database: localhost:5432"
    echo "🔴 Redis: localhost:6379"
    echo ""
    
    log "Logs:"
    echo "📝 View logs: docker-compose logs -f [service_name]"
    echo "📝 All logs: docker-compose logs -f"
    echo ""
}

# Cleanup function
cleanup() {
    if [ "$1" = "--cleanup" ]; then
        log "Cleaning up..."
        
        docker-compose down -v
        docker system prune -f
        docker volume prune -f
        
        log "Cleanup completed ✅"
    fi
}

# Main deployment flow
main() {
    log "IntelliQueue Deployment Started"
    
    # Parse arguments
    BACKUP=false
    CLEANUP=false
    
    for arg in "$@"; do
        case $arg in
            --backup)
                BACKUP=true
                ;;
            --cleanup)
                CLEANUP=true
                ;;
        esac
    done
    
    # Execute cleanup if requested
    if [ "$CLEANUP" = true ]; then
        cleanup --cleanup
        return 0
    fi
    
    # Main deployment steps
    check_dependencies
    validate_environment
    
    # Backup if requested
    if [ "$BACKUP" = true ]; then
        backup_database --backup
    fi
    
    deploy_services
    health_check
    show_status
    
    log "🎉 IntelliQueue deployment completed successfully!"
    log "Visit http://localhost:3000 to access the application"
}

# Handle script arguments
case "$1" in
    "start")
        main "${@:2}"
        ;;
    "stop")
        log "Stopping IntelliQueue services..."
        docker-compose down
        log "Services stopped ✅"
        ;;
    "restart")
        log "Restarting IntelliQueue services..."
        docker-compose restart
        log "Services restarted ✅"
        ;;
    "logs")
        docker-compose logs -f "${@:2}"
        ;;
    "status")
        show_status
        ;;
    "cleanup")
        cleanup --cleanup
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|status|cleanup} [options]"
        echo ""
        echo "Commands:"
        echo "  start [--backup]    Start all services (optionally backup database)"
        echo "  stop               Stop all services"
        echo "  restart            Restart all services"
        echo "  logs [service]     View logs for all or specific service"
        echo "  status             Show service status and URLs"
        echo "  cleanup            Stop services and cleanup Docker resources"
        echo ""
        echo "Options:"
        echo "  --backup           Create database backup before deployment"
        echo "  --cleanup          Remove all containers and volumes"
        exit 1
        ;;
esac
