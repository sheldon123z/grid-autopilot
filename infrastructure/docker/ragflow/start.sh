#!/bin/bash
# RAGFlow 启动脚本
# Grid AutoPilot 知识库集成

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查 Docker 是否安装
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    log_info "Docker 环境检查通过"
}

# 检查环境变量文件
check_env() {
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            log_warn ".env 文件不存在，从 .env.example 复制"
            cp .env.example .env
            log_warn "请编辑 .env 文件配置 RAGFLOW_API_KEY"
        else
            log_error ".env 文件不存在"
            exit 1
        fi
    fi
}

# 启动 RAGFlow
start() {
    log_info "启动 RAGFlow 服务..."

    # 使用新版 docker compose 或旧版 docker-compose
    if docker compose version &> /dev/null; then
        docker compose up -d
    else
        docker-compose up -d
    fi

    log_info "等待服务启动..."
    sleep 10

    # 健康检查
    health_check
}

# 停止 RAGFlow
stop() {
    log_info "停止 RAGFlow 服务..."
    if docker compose version &> /dev/null; then
        docker compose down
    else
        docker-compose down
    fi
    log_info "RAGFlow 服务已停止"
}

# 重启 RAGFlow
restart() {
    stop
    start
}

# 健康检查
health_check() {
    log_info "执行健康检查..."

    local max_attempts=30
    local attempt=1
    local url="http://localhost:9380/api/v1/datasets?page=1&page_size=1"

    while [ $attempt -le $max_attempts ]; do
        if curl -s -o /dev/null -w "%{http_code}" "$url" | grep -q "200\|401"; then
            log_info "RAGFlow 服务健康 ✓"
            log_info "Web UI: http://localhost:9380"
            log_info "API:    http://localhost:9380/api/v1"
            return 0
        fi
        log_info "等待服务就绪... ($attempt/$max_attempts)"
        sleep 2
        ((attempt++))
    done

    log_error "健康检查失败，服务可能未正常启动"
    log_info "查看日志: docker logs ragflow"
    return 1
}

# 查看日志
logs() {
    local service="${1:-ragflow}"
    if docker compose version &> /dev/null; then
        docker compose logs -f "$service"
    else
        docker-compose logs -f "$service"
    fi
}

# 状态检查
status() {
    log_info "RAGFlow 服务状态:"
    if docker compose version &> /dev/null; then
        docker compose ps
    else
        docker-compose ps
    fi
}

# 清理数据
clean() {
    log_warn "此操作将删除所有 RAGFlow 数据!"
    read -p "确认删除? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        stop
        log_info "删除数据卷..."
        if docker compose version &> /dev/null; then
            docker compose down -v
        else
            docker-compose down -v
        fi
        log_info "数据已清理"
    else
        log_info "取消操作"
    fi
}

# 使用帮助
usage() {
    echo "RAGFlow 管理脚本"
    echo ""
    echo "用法: $0 <command>"
    echo ""
    echo "命令:"
    echo "  start     启动 RAGFlow 服务"
    echo "  stop      停止 RAGFlow 服务"
    echo "  restart   重启 RAGFlow 服务"
    echo "  status    查看服务状态"
    echo "  health    执行健康检查"
    echo "  logs      查看服务日志 (可选: logs <service>)"
    echo "  clean     清理所有数据 (慎用)"
    echo "  help      显示此帮助信息"
}

# 主入口
main() {
    check_docker
    check_env

    case "${1:-}" in
        start)
            start
            ;;
        stop)
            stop
            ;;
        restart)
            restart
            ;;
        status)
            status
            ;;
        health)
            health_check
            ;;
        logs)
            logs "${2:-}"
            ;;
        clean)
            clean
            ;;
        help|--help|-h)
            usage
            ;;
        *)
            usage
            exit 1
            ;;
    esac
}

main "$@"
