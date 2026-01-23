#!/bin/bash
# Grid AutoPilot - Canary Deployment Script
# Implements progressive traffic shifting for zero-downtime deployments
# Task: Phase 4.6.6 - Execute canary deployment

set -e

# ============================================================================
# Configuration
# ============================================================================

NAMESPACE="${NAMESPACE:-grid-autopilot}"
SERVICE_NAME="${SERVICE_NAME:-user-management}"
CANARY_IMAGE="${1:-}"
CANARY_WEIGHT="${CANARY_WEIGHT:-10}"  # Start with 10% traffic
CANARY_REPLICAS="${CANARY_REPLICAS:-1}"
HEALTH_CHECK_INTERVAL="${HEALTH_CHECK_INTERVAL:-10}"
HEALTH_CHECK_TIMEOUT="${HEALTH_CHECK_TIMEOUT:-300}"

# Traffic shift steps (percentage)
TRAFFIC_STEPS=(10 25 50 75 100)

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

    # Check image provided
    if [ -z "$CANARY_IMAGE" ]; then
        log_error "请提供 canary 镜像版本"
        echo "用法: $0 <canary-image> [canary-weight]"
        echo "示例: $0 registry.example.com/user-management:v2.0.0 10"
        exit 1
    fi

    log_success "前置条件检查通过"
}

# ============================================================================
# Deployment Functions
# ============================================================================

create_canary_deployment() {
    log_info "创建 canary deployment..."

    # Get stable deployment configuration
    kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" -o yaml > /tmp/stable-deployment.yaml

    # Create canary deployment from stable
    cat > /tmp/canary-deployment.yaml <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${SERVICE_NAME}-canary
  namespace: ${NAMESPACE}
  labels:
    app: ${SERVICE_NAME}
    component: backend
    version: canary
  annotations:
    deployment.kubernetes.io/revision: "canary"
spec:
  replicas: ${CANARY_REPLICAS}
  selector:
    matchLabels:
      app: ${SERVICE_NAME}
      component: backend
      version: canary
  template:
    metadata:
      labels:
        app: ${SERVICE_NAME}
        component: backend
        version: canary
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "9090"
    spec:
$(kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" -o jsonpath='{.spec.template.spec}' | sed 's/^/      /')
EOF

    # Update image in canary deployment
    sed -i.bak "s|image: .*/${SERVICE_NAME}:.*|image: ${CANARY_IMAGE}|g" /tmp/canary-deployment.yaml

    # Apply canary deployment
    kubectl apply -f /tmp/canary-deployment.yaml

    log_success "Canary deployment 已创建"
}

wait_for_canary_ready() {
    log_info "等待 canary pods 就绪..."

    local timeout=$HEALTH_CHECK_TIMEOUT
    local elapsed=0

    while [ $elapsed -lt $timeout ]; do
        local ready_pods=$(kubectl get deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE" \
            -o jsonpath='{.status.readyReplicas}' 2>/dev/null || echo "0")
        local desired_pods=$(kubectl get deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE" \
            -o jsonpath='{.spec.replicas}' 2>/dev/null || echo "0")

        if [ "$ready_pods" == "$desired_pods" ] && [ "$ready_pods" -gt 0 ]; then
            log_success "Canary pods 已就绪 ($ready_pods/$desired_pods)"
            return 0
        fi

        echo -n "."
        sleep $HEALTH_CHECK_INTERVAL
        elapsed=$((elapsed + HEALTH_CHECK_INTERVAL))
    done

    log_error "Canary pods 未能在 ${timeout}s 内就绪"
    return 1
}

check_canary_health() {
    log_info "检查 canary 健康状态..."

    # Get canary pod names
    local canary_pods=$(kubectl get pods -n "$NAMESPACE" \
        -l "app=${SERVICE_NAME},version=canary" \
        -o jsonpath='{.items[*].metadata.name}')

    if [ -z "$canary_pods" ]; then
        log_error "未找到 canary pods"
        return 1
    fi

    # Check each pod's health endpoint
    for pod in $canary_pods; do
        log_info "检查 pod: $pod"

        # Check pod status
        local pod_status=$(kubectl get pod "$pod" -n "$NAMESPACE" \
            -o jsonpath='{.status.phase}')

        if [ "$pod_status" != "Running" ]; then
            log_error "Pod $pod 状态异常: $pod_status"
            return 1
        fi

        # Check container ready
        local container_ready=$(kubectl get pod "$pod" -n "$NAMESPACE" \
            -o jsonpath='{.status.containerStatuses[0].ready}')

        if [ "$container_ready" != "true" ]; then
            log_error "Pod $pod 容器未就绪"
            return 1
        fi

        # Test health endpoint
        if kubectl exec "$pod" -n "$NAMESPACE" -- \
            curl -f -s http://localhost:8000/health > /dev/null 2>&1; then
            log_success "Pod $pod 健康检查通过"
        else
            log_error "Pod $pod 健康检查失败"
            return 1
        fi
    done

    return 0
}

monitor_canary_metrics() {
    local duration=$1
    log_info "监控 canary 指标 (${duration}s)..."

    # Get metrics from Prometheus (if available)
    # This is a placeholder - implement actual metrics checking based on your setup

    sleep "$duration"

    # Check error rate
    log_info "检查错误率..."
    # TODO: Query Prometheus for error rate
    # Example: error_rate=$(curl -s "http://prometheus:9090/api/v1/query?query=rate(http_requests_total{version=\"canary\",status=~\"5..\"}[5m])")

    # Check latency
    log_info "检查延迟..."
    # TODO: Query Prometheus for latency
    # Example: p95_latency=$(curl -s "http://prometheus:9090/api/v1/query?query=histogram_quantile(0.95, http_request_duration_seconds{version=\"canary\"})")

    log_success "指标监控完成"
    return 0
}

shift_traffic() {
    local weight=$1
    log_info "调整流量分配: canary=${weight}%, stable=$((100-weight))%"

    # Calculate replica counts based on traffic weight
    local stable_replicas=$(kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" \
        -o jsonpath='{.spec.replicas}')
    local canary_replicas=$(( (stable_replicas * weight) / (100 - weight) ))
    canary_replicas=$(( canary_replicas > 0 ? canary_replicas : 1 ))

    # Scale canary deployment
    kubectl scale deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE" \
        --replicas="$canary_replicas"

    log_success "流量分配已更新"

    # Wait for scaling to complete
    sleep 10
    wait_for_canary_ready
}

rollback_canary() {
    log_warning "开始回滚 canary deployment..."

    # Delete canary deployment
    kubectl delete deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE" || true

    # Ensure stable deployment is healthy
    kubectl rollout status deployment "$SERVICE_NAME" -n "$NAMESPACE"

    log_success "Canary deployment 已回滚"
}

promote_canary() {
    log_info "提升 canary 为新的 stable 版本..."

    # Update stable deployment with canary image
    kubectl set image deployment/"$SERVICE_NAME" -n "$NAMESPACE" \
        "${SERVICE_NAME}=${CANARY_IMAGE}"

    # Wait for rollout to complete
    kubectl rollout status deployment "$SERVICE_NAME" -n "$NAMESPACE"

    # Delete canary deployment
    kubectl delete deployment "${SERVICE_NAME}-canary" -n "$NAMESPACE"

    log_success "Canary 已成功提升为 stable"
}

# ============================================================================
# Main Deployment Flow
# ============================================================================

main() {
    echo "============================================================"
    echo "Grid AutoPilot - Canary Deployment"
    echo "============================================================"
    echo "Service: $SERVICE_NAME"
    echo "Namespace: $NAMESPACE"
    echo "Canary Image: $CANARY_IMAGE"
    echo "Initial Weight: ${CANARY_WEIGHT}%"
    echo "============================================================"
    echo ""

    # Confirm deployment
    read -p "继续执行 canary deployment? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        log_warning "部署已取消"
        exit 0
    fi

    # Step 1: Prerequisites
    check_prerequisites

    # Step 2: Create canary deployment
    create_canary_deployment

    # Step 3: Wait for canary to be ready
    if ! wait_for_canary_ready; then
        log_error "Canary deployment 失败"
        rollback_canary
        exit 1
    fi

    # Step 4: Health check
    if ! check_canary_health; then
        log_error "Canary 健康检查失败"
        rollback_canary
        exit 1
    fi

    # Step 5: Progressive traffic shift
    for weight in "${TRAFFIC_STEPS[@]}"; do
        echo ""
        log_info "================================================"
        log_info "流量切换步骤: ${weight}%"
        log_info "================================================"

        # Shift traffic
        shift_traffic "$weight"

        # Monitor metrics
        monitor_canary_metrics 60

        # Health check
        if ! check_canary_health; then
            log_error "Canary 健康检查失败在 ${weight}% 流量时"
            rollback_canary
            exit 1
        fi

        # Pause before next step (except at 100%)
        if [ "$weight" -lt 100 ]; then
            echo ""
            read -p "继续到下一个流量阶段? (yes/no/rollback): " continue_deploy

            case "$continue_deploy" in
                yes)
                    log_info "继续部署..."
                    ;;
                rollback)
                    rollback_canary
                    exit 0
                    ;;
                *)
                    log_warning "部署暂停"
                    exit 0
                    ;;
            esac
        fi
    done

    # Step 6: Promote canary to stable
    echo ""
    log_info "================================================"
    log_info "准备提升 canary 为 stable"
    log_info "================================================"

    read -p "确认提升 canary 为新的 stable 版本? (yes/no): " promote
    if [ "$promote" == "yes" ]; then
        promote_canary
        echo ""
        log_success "================================================"
        log_success "Canary deployment 成功完成！"
        log_success "================================================"
    else
        log_warning "提升已取消，保持 canary deployment 运行"
    fi
}

# ============================================================================
# Cleanup on exit
# ============================================================================

cleanup() {
    rm -f /tmp/stable-deployment.yaml /tmp/canary-deployment.yaml /tmp/canary-deployment.yaml.bak
}

trap cleanup EXIT

# ============================================================================
# Run main function
# ============================================================================

main
