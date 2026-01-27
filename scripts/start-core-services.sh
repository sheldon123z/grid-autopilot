#!/bin/bash
# Grid AutoPilot - 核心服务启动脚本
# 只启动能正常运行的核心服务

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_ROOT="/home/zhengxiaodong/exps/grid-autopilot"
cd "$PROJECT_ROOT"

# 加载环境变量
source .env 2>/dev/null || true
source venv/bin/activate

# 设置必要的环境变量
export JWT_SECRET_KEY="dev_jwt_secret_key_for_local_development_only_2024_very_long_string"
export ENVIRONMENT=development
export PYTHONPATH="$PROJECT_ROOT:$PROJECT_ROOT/shared:$PYTHONPATH"

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           Grid AutoPilot - 核心服务启动                         ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# 创建日志目录
mkdir -p logs

# 启动函数
start_service() {
    local name=$1
    local dir=$2
    local port=$3
    local main_file=${4:-main}

    echo -n "  启动 $name (port $port)... "
    cd "$PROJECT_ROOT/$dir"
    nohup python -m uvicorn ${main_file}:app --host 0.0.0.0 --port $port > "$PROJECT_ROOT/logs/${name}.log" 2>&1 &
    sleep 0.5
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:$port 2>/dev/null | grep -qE "200|404|307|500|422"; then
        echo -e "${GREEN}✓${NC}"
    else
        echo -e "${YELLOW}启动中${NC}"
    fi
    cd "$PROJECT_ROOT"
}

# ==============================
# 核心服务（已验证可运行）
# ==============================
echo -e "${YELLOW}▶ 启动核心服务...${NC}"

# user-management - 用户认证服务
start_service "user-management" "services/user-management" 8000

# human-ai - 人机协同服务 (简单服务，能运行)
start_service "human-ai" "services/isdp/human-ai" 8112

# chat - 聊天服务 (使用 main_dev.py)
start_service "chat" "services/isdp/chat" 8113 "main_dev"

echo ""
echo -e "${YELLOW}▶ 启动前端服务...${NC}"
# 检查前端是否已在运行
if pgrep -f "vite.*grid-autopilot" > /dev/null 2>&1; then
    echo -e "  Vite Dev Server: ${GREEN}已在运行${NC}"
else
    cd frontend
    nohup npm run dev > "$PROJECT_ROOT/logs/frontend.log" 2>&1 &
    echo -e "  Vite Dev Server: ${GREEN}已启动${NC}"
    cd "$PROJECT_ROOT"
fi

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                     服务启动完成                               ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}访问地址:${NC}"
echo "  前端:     http://localhost:5173"
echo "  API:      http://localhost:8000"
echo "  API文档:  http://localhost:8000/docs"
echo "  Chat API: http://localhost:8113/docs"
echo ""
echo -e "${YELLOW}基础设施 (Docker):${NC}"
docker ps --format "  ✅ {{.Names}}" | grep grid-autopilot | head -5
echo ""
echo -e "${YELLOW}查看日志:${NC} tail -f logs/*.log"
echo ""
