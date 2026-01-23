#!/bin/bash
# Grid AutoPilot - User Management Kubernetes Rollback Script
# Comprehensive rollback strategy with database and deployment rollback
# Task: Phase 4.7 - Rollback preparation

set -e

# ============================================================================
# Configuration
# ============================================================================

NAMESPACE="${NAMESPACE:-grid-autopilot}"
SERVICE_NAME="${SERVICE_NAME:-user-management}"
ROLLBACK_TO_REVISION="${1:-}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# ============================================================================
# Utility Functions
# ============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# ============================================================================
# Prerequisites Check
# ============================================================================

check_prerequisites() {
    log_info "检查前置条件..."

    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl 未安装"
        exit 1
    fi

    # Check cluster connection
    if ! kubectl cluster-info &> /dev/null; then
        log_error "无法连接到 Kubernetes 集群"
        exit 1
    fi

    # Check namespace exists
    if ! kubectl get namespace "$NAMESPACE" &> /dev/null; then
        log_error "命名空间 $NAMESPACE 不存在"
        exit 1
    fi

    # Check deployment exists
    if ! kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" &> /dev/null; then
        log_error "Deployment $SERVICE_NAME 不存在"
        exit 1
    fi

    log_success "前置条件检查通过"
}

# ============================================================================
# Rollback Information
# ============================================================================

show_rollback_options() {
    echo "============================================================"
    echo "可用的回滚选项"
    echo "============================================================"
    echo ""

    # Show deployment rollout history
    log_info "Deployment 历史版本:"
    kubectl rollout history deployment/"$SERVICE_NAME" -n "$NAMESPACE"

    echo ""

    # Show available database backups
    log_info "可用的数据库备份:"
    if [ -d "$BACKUP_DIR" ]; then
        ls -lh "$BACKUP_DIR"/ | grep "^d" || echo "  (无可用备份)"
    else
        echo "  (备份目录不存在: $BACKUP_DIR)"
    fi

    echo ""
}

get_current_image() {
    kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" \
        -o jsonpath='{.spec.template.spec.containers[0].image}'
}

# ============================================================================
# Deployment Rollback
# ============================================================================

rollback_deployment() {
    local revision=$1

    log_info "================================================"
    log_info "步骤 1: 回滚 Kubernetes Deployment"
    log_info "================================================"

    if [ -z "$revision" ]; then
        # Rollback to previous revision
        log_info "回滚到上一个版本..."
        kubectl rollout undo deployment/"$SERVICE_NAME" -n "$NAMESPACE"
    else
        # Rollback to specific revision
        log_info "回滚到版本 $revision..."
        kubectl rollout undo deployment/"$SERVICE_NAME" -n "$NAMESPACE" \
            --to-revision="$revision"
    fi

    # Wait for rollout to complete
    log_info "等待 rollout 完成..."
    if kubectl rollout status deployment/"$SERVICE_NAME" -n "$NAMESPACE" \
        --timeout=300s; then
        log_success "Deployment 回滚完成"
    else
        log_error "Deployment 回滚失败"
        return 1
    fi

    # Verify deployment health
    verify_deployment_health
}

verify_deployment_health() {
    log_info "验证 deployment 健康状态..."

    local ready_replicas=$(kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" \
        -o jsonpath='{.status.readyReplicas}' || echo "0")
    local desired_replicas=$(kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" \
        -o jsonpath='{.spec.replicas}' || echo "0")

    if [ "$ready_replicas" == "$desired_replicas" ]; then
        log_success "所有 pods 已就绪 ($ready_replicas/$desired_replicas)"
    else
        log_error "Pods 未全部就绪 ($ready_replicas/$desired_replicas)"
        return 1
    fi

    # Test health endpoint
    log_info "测试健康检查端点..."
    local pod_name=$(kubectl get pods -n "$NAMESPACE" \
        -l "app=${SERVICE_NAME}" \
        -o jsonpath='{.items[0].metadata.name}')

    if kubectl exec "$pod_name" -n "$NAMESPACE" -- \
        curl -f -s http://localhost:8000/health > /dev/null 2>&1; then
        log_success "健康检查通过"
    else
        log_error "健康检查失败"
        return 1
    fi
}

# ============================================================================
# Database Rollback
# ============================================================================

rollback_database() {
    local backup_version=$1

    log_info "================================================"
    log_info "步骤 2: 回滚数据库 (可选)"
    log_info "================================================"

    if [ -z "$backup_version" ]; then
        log_warning "未指定数据库备份版本，跳过数据库回滚"
        return 0
    fi

    local backup_path="$BACKUP_DIR/$backup_version/database.sql.gz"

    if [ ! -f "$backup_path" ]; then
        log_error "数据库备份不存在: $backup_path"
        return 1
    fi

    log_warning "注意: 数据库回滚会覆盖当前数据！"
    read -p "确认要回滚数据库吗? (yes/no): " confirm_db

    if [ "$confirm_db" != "yes" ]; then
        log_warning "跳过数据库回滚"
        return 0
    fi

    # Get PostgreSQL pod
    local pg_pod=$(kubectl get pods -n "$NAMESPACE" \
        -l "app=postgres" \
        -o jsonpath='{.items[0].metadata.name}')

    if [ -z "$pg_pod" ]; then
        log_error "未找到 PostgreSQL pod"
        return 1
    fi

    # Create backup of current state
    log_info "创建当前数据库备份..."
    local current_backup="backup-before-rollback-$(date +%Y%m%d-%H%M%S).sql.gz"
    kubectl exec "$pg_pod" -n "$NAMESPACE" -- \
        pg_dump -U grid_user grid_autopilot | gzip > "$BACKUP_DIR/$current_backup"
    log_success "当前数据库已备份到: $BACKUP_DIR/$current_backup"

    # Restore database from backup
    log_info "恢复数据库备份..."
    gunzip -c "$backup_path" | kubectl exec -i "$pg_pod" -n "$NAMESPACE" -- \
        psql -U grid_user -d grid_autopilot

    if [ $? -eq 0 ]; then
        log_success "数据库回滚完成"
    else
        log_error "数据库回滚失败"
        log_warning "可以使用以下备份恢复: $BACKUP_DIR/$current_backup"
        return 1
    fi
}

# ============================================================================
# Canary Cleanup
# ============================================================================

cleanup_canary() {
    log_info "================================================"
    log_info "步骤 3: 清理 Canary Deployment (如果存在)"
    log_info "================================================"

    if kubectl get deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE" &> /dev/null; then
        log_info "发现 canary deployment，正在删除..."
        kubectl delete deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE"
        log_success "Canary deployment 已清理"
    else
        log_info "未发现 canary deployment，跳过"
    fi
}

# ============================================================================
# Verification
# ============================================================================

verify_rollback() {
    log_info "================================================"
    log_info "步骤 4: 验证回滚结果"
    log_info "================================================"

    # 1. Check deployment status
    log_info "1. 检查 deployment 状态..."
    kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE"

    # 2. Check pod status
    log_info "2. 检查 pod 状态..."
    kubectl get pods -n "$NAMESPACE" -l "app=${SERVICE_NAME}"

    # 3. Test API endpoints
    log_info "3. 测试 API 端点..."

    local pod_name=$(kubectl get pods -n "$NAMESPACE" \
        -l "app=${SERVICE_NAME}" \
        -o jsonpath='{.items[0].metadata.name}')

    # Test health endpoint
    if kubectl exec "$pod_name" -n "$NAMESPACE" -- \
        curl -f -s http://localhost:8000/health > /dev/null 2>&1; then
        log_success "健康检查通过"
    else
        log_error "健康检查失败"
        return 1
    fi

    # Test API docs endpoint
    if kubectl exec "$pod_name" -n "$NAMESPACE" -- \
        curl -f -s http://localhost:8000/docs > /dev/null 2>&1; then
        log_success "API 文档可访问"
    else
        log_warning "API 文档不可访问"
    fi

    # 4. Check logs for errors
    log_info "4. 检查最近日志..."
    kubectl logs -n "$NAMESPACE" "$pod_name" --tail=20

    log_success "回滚验证完成"
}

# ============================================================================
# Backup Current State
# ============================================================================

backup_current_state() {
    log_info "================================================"
    log_info "备份当前状态"
    log_info "================================================"

    local backup_version="backup-$(date +%Y%m%d-%H%M%S)"
    local backup_path="$BACKUP_DIR/$backup_version"

    mkdir -p "$backup_path"

    # 1. Backup deployment config
    log_info "备份 deployment 配置..."
    kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" -o yaml \
        > "$backup_path/deployment.yaml"

    # 2. Backup service config
    log_info "备份 service 配置..."
    kubectl get service "$SERVICE_NAME" -n "$NAMESPACE" -o yaml \
        > "$backup_path/service.yaml"

    # 3. Record current image
    log_info "记录当前镜像版本..."
    echo "user-management:$(get_current_image)" > "$backup_path/service-versions.txt"

    # 4. Backup database (if postgres is available)
    if kubectl get pods -n "$NAMESPACE" -l "app=postgres" &> /dev/null; then
        log_info "备份数据库..."
        local pg_pod=$(kubectl get pods -n "$NAMESPACE" \
            -l "app=postgres" \
            -o jsonpath='{.items[0].metadata.name}')

        kubectl exec "$pg_pod" -n "$NAMESPACE" -- \
            pg_dump -U grid_user grid_autopilot | gzip > "$backup_path/database.sql.gz"
    fi

    log_success "当前状态已备份到: $backup_path"
    echo "$backup_version"
}

# ============================================================================
# Main Function
# ============================================================================

main() {
    echo "============================================================"
    echo "Grid AutoPilot - User Management Rollback"
    echo "============================================================"
    echo "Service: $SERVICE_NAME"
    echo "Namespace: $NAMESPACE"
    echo "============================================================"
    echo ""

    # Check prerequisites
    check_prerequisites

    # Show rollback options
    show_rollback_options

    # Confirm rollback
    echo ""
    log_warning "当前镜像: $(get_current_image)"
    echo ""

    if [ -z "$ROLLBACK_TO_REVISION" ]; then
        echo "选项:"
        echo "  1) 回滚 deployment 到上一个版本"
        echo "  2) 回滚 deployment 到指定版本"
        echo "  3) 回滚 deployment + 数据库"
        echo "  4) 取消"
        echo ""
        read -p "请选择 (1-4): " choice

        case $choice in
            1)
                # Backup current state
                backup_version=$(backup_current_state)

                # Rollback deployment only
                rollback_deployment ""
                cleanup_canary
                verify_rollback

                echo ""
                log_success "================================================"
                log_success "回滚完成！"
                log_success "================================================"
                log_info "回滚前状态已备份到: $BACKUP_DIR/$backup_version"
                ;;

            2)
                read -p "请输入要回滚到的版本号: " revision

                # Backup current state
                backup_version=$(backup_current_state)

                # Rollback to specific revision
                rollback_deployment "$revision"
                cleanup_canary
                verify_rollback

                echo ""
                log_success "================================================"
                log_success "回滚完成！"
                log_success "================================================"
                log_info "回滚前状态已备份到: $BACKUP_DIR/$backup_version"
                ;;

            3)
                read -p "请输入要回滚到的版本号 (留空回滚到上一版本): " revision
                read -p "请输入数据库备份版本 (格式: YYYYMMDD-HHMMSS): " db_version

                # Backup current state
                backup_version=$(backup_current_state)

                # Rollback deployment
                if [ -z "$revision" ]; then
                    rollback_deployment ""
                else
                    rollback_deployment "$revision"
                fi

                # Rollback database
                rollback_database "$db_version"

                cleanup_canary
                verify_rollback

                echo ""
                log_success "================================================"
                log_success "完整回滚完成！"
                log_success "================================================"
                log_info "回滚前状态已备份到: $BACKUP_DIR/$backup_version"
                ;;

            4)
                log_info "取消回滚"
                exit 0
                ;;

            *)
                log_error "无效选项"
                exit 1
                ;;
        esac
    else
        # Non-interactive mode - rollback to specified revision
        log_info "非交互模式: 回滚到版本 $ROLLBACK_TO_REVISION"

        # Backup current state
        backup_version=$(backup_current_state)

        # Rollback
        rollback_deployment "$ROLLBACK_TO_REVISION"
        cleanup_canary
        verify_rollback

        echo ""
        log_success "================================================"
        log_success "回滚完成！"
        log_success "================================================"
        log_info "回滚前状态已备份到: $BACKUP_DIR/$backup_version"
    fi

    # Show next steps
    echo ""
    echo "后续步骤:"
    echo "  1. 检查应用日志: kubectl logs -n $NAMESPACE -l app=$SERVICE_NAME -f"
    echo "  2. 监控指标: kubectl top pods -n $NAMESPACE -l app=$SERVICE_NAME"
    echo "  3. 查看事件: kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp'"
    echo ""
}

# ============================================================================
# Run
# ============================================================================

main
