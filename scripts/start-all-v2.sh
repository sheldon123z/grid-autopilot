#!/bin/bash
# Grid AutoPilot - 启动所有服务（V2 - 直接在服务目录运行）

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
export PYTHONPATH="$PROJECT_ROOT/shared:$PYTHONPATH"

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           Grid AutoPilot - 启动所有微服务 (V2)                  ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

mkdir -p logs

# 启动函数 - 在服务目录中直接运行
start_service() {
    local name=$1
    local dir=$2
    local port=$3
    local main_file=${4:-main}

    echo -n "  $name (port $port)... "

    # 进入服务目录运行，确保本地模块优先
    (
        cd "$PROJECT_ROOT/$dir"
        export PYTHONPATH="$(pwd):$PROJECT_ROOT/shared:$PYTHONPATH"
        nohup python -c "
import uvicorn
uvicorn.run('${main_file}:app', host='0.0.0.0', port=${port}, log_level='warning')
" > "$PROJECT_ROOT/logs/${name}.log" 2>&1 &
    )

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
echo -e "${BLUE}启动完成，等待服务初始化 (15秒)...${NC}"
sleep 15

# 检查状态
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "                    服务状态检查"
echo "═══════════════════════════════════════════════════════════"

running=0
failed=0

check_service() {
    local name=$1
    local port=$2
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:$port 2>/dev/null | grep -qE "200|404|307|500|422"; then
        echo -e "  ✅ $name (port $port)"
        ((running++))
    else
        echo -e "  ❌ $name (port $port)"
        ((failed++))
    fi
}

echo ""
echo "▶ 基础服务"
check_service "user-management" 8000

echo ""
echo "▶ GMCP (8个服务)"
check_service "data-ingestion" 8001
check_service "time-series" 8002
check_service "vision" 8003
check_service "nlp" 8004
check_service "topology" 8005
check_service "consistency" 8006
check_service "knowledge" 8007
check_service "digital-twin" 8008

echo ""
echo "▶ ISDP (8个服务)"
check_service "llm-engine" 8101
check_service "retrieval" 8102
check_service "scheduling" 8103
check_service "risk-check" 8104
check_service "ticket-gen" 8105
check_service "task-graph" 8106
check_service "human-ai" 8112
check_service "chat" 8113

echo ""
echo "▶ FCDS (6个服务)"
check_service "alarm-fusion" 8201
check_service "situation" 8202
check_service "diagnosis" 8203
check_service "decision" 8204
check_service "explanation" 8205
check_service "execution" 8206

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "统计: 运行中 $running 个 | 启动失败 $failed 个"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "前端: http://localhost:5173"
echo "API文档: http://localhost:8000/docs"
