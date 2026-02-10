#!/bin/bash
# Grid AutoPilot - 启动所有服务（修复版）

set -e

PROJECT_ROOT="/home/zhengxiaodong/exps/grid-autopilot"
cd "$PROJECT_ROOT"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 加载环境
source .env 2>/dev/null || true
source venv/bin/activate

# 设置环境变量
export JWT_SECRET_KEY="dev_jwt_secret_key_for_local_development_only_2024_very_long_string"
export ENVIRONMENT=development

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           Grid AutoPilot - 启动所有微服务                       ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

mkdir -p logs

# 启动函数
start_service() {
    local name=$1
    local dir=$2
    local port=$3
    local main_file=${4:-main}

    echo -n "  $name (port $port)... "
    cd "$PROJECT_ROOT/$dir"
    nohup python -m uvicorn ${main_file}:app --host 0.0.0.0 --port $port > "$PROJECT_ROOT/logs/${name}.log" 2>&1 &
    cd "$PROJECT_ROOT"
    echo -e "${GREEN}启动${NC}"
}

# ==============================
# 基础服务
# ==============================
echo -e "${YELLOW}▶ 启动基础服务${NC}"
start_service "user-management" "services/user_management" 8000

# ==============================
# GMCP 服务 (8个)
# ==============================
echo ""
echo -e "${YELLOW}▶ 启动 GMCP - 电网多模态认知平台${NC}"
start_service "data-ingestion" "services/gmcp/data_ingestion" 8001
start_service "time-series" "services/gmcp/time_series" 8002
start_service "vision" "services/gmcp/vision" 8003
start_service "nlp" "services/gmcp/nlp" 8004
start_service "topology" "services/gmcp/topology" 8005
start_service "consistency" "services/gmcp/consistency" 8006
start_service "knowledge" "services/gmcp/knowledge" 8007
start_service "digital-twin" "services/gmcp/digital_twin" 8008

# ==============================
# ISDP 服务 (8个)
# ==============================
echo ""
echo -e "${YELLOW}▶ 启动 ISDP - 智能调度决策平台${NC}"
start_service "llm-engine" "services/isdp/llm_engine" 8101
start_service "retrieval" "services/isdp/retrieval" 8102
start_service "scheduling" "services/isdp/scheduling" 8103
start_service "risk-check" "services/isdp/risk_check" 8104
start_service "ticket-gen" "services/isdp/ticket_gen" 8105
start_service "task-graph" "services/isdp/task_graph" 8106
start_service "human-ai" "services/isdp/human_ai" 8112
start_service "chat" "services/isdp/chat" 8113 "main_dev"

# ==============================
# FCDS 服务 (6个)
# ==============================
echo ""
echo -e "${YELLOW}▶ 启动 FCDS - 故障协同处置系统${NC}"
start_service "alarm-fusion" "services/fcds/alarm_fusion" 8201
start_service "situation" "services/fcds/situation" 8202
start_service "diagnosis" "services/fcds/diagnosis" 8203
start_service "decision" "services/fcds/decision" 8204
start_service "explanation" "services/fcds/explanation" 8205
start_service "execution" "services/fcds/execution" 8206

# ==============================
# 前端
# ==============================
echo ""
echo -e "${YELLOW}▶ 启动前端服务${NC}"
if pgrep -f "vite" > /dev/null 2>&1; then
    echo -e "  Vite: ${GREEN}已在运行${NC}"
else
    cd frontend
    nohup npm run dev > "$PROJECT_ROOT/logs/frontend.log" 2>&1 &
    echo -e "  Vite: ${GREEN}已启动${NC}"
    cd "$PROJECT_ROOT"
fi

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                      启动完成                                  ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo "等待服务初始化 (10秒)..."
sleep 10

echo ""
echo "服务状态检查:"
for port in 8000 8001 8002 8003 8004 8005 8006 8007 8008 8101 8102 8103 8104 8105 8106 8112 8113 8201 8202 8203 8204 8205 8206; do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:$port 2>/dev/null | grep -qE "200|404|307|500|422"; then
        echo -e "  ✅ port $port"
    else
        echo -e "  ❌ port $port"
    fi
done

echo ""
echo "前端: http://localhost:5173"
echo "API文档: http://localhost:8000/docs"
