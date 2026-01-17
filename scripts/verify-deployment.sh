#!/bin/bash
# 部署验证脚本
# 任务来源: tasks.md Phase 4.6.4 验证部署

set -e

echo "=================================================="
echo "Grid AutoPilot - 部署验证"
echo "=================================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查函数
check_service() {
    local service_name=$1
    local url=$2
    local expected_status=$3

    echo -n "检查 $service_name... "

    status_code=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "000")

    if [ "$status_code" == "$expected_status" ]; then
        echo -e "${GREEN}✓ 通过${NC} (HTTP $status_code)"
        return 0
    else
        echo -e "${RED}✗ 失败${NC} (HTTP $status_code, 期望 $expected_status)"
        return 1
    fi
}

# 配置
BACKEND_URL=${BACKEND_URL:-"http://localhost:8001"}
FRONTEND_URL=${FRONTEND_URL:-"http://localhost:5173"}

echo ""
echo "配置:"
echo "  后端URL: $BACKEND_URL"
echo "  前端URL: $FRONTEND_URL"
echo ""

# 计数器
PASSED=0
FAILED=0

# 1. 执行Smoke测试
echo "=================================================="
echo "1. Smoke测试"
echo "=================================================="

# 1.1 检查后端健康状态
if check_service "后端健康检查" "$BACKEND_URL/health" "200"; then
    ((PASSED++))
else
    ((FAILED++))
fi

# 1.2 检查后端API文档
if check_service "后端API文档" "$BACKEND_URL/docs" "200"; then
    ((PASSED++))
else
    ((FAILED++))
fi

# 1.3 检查前端首页
if check_service "前端首页" "$FRONTEND_URL" "200"; then
    ((PASSED++))
else
    ((FAILED++))
fi

echo ""
echo "=================================================="
echo "2. 认证API测试"
echo "=================================================="

# 2.1 测试登录API
echo -n "测试登录API... "
login_response=$(curl -s -X POST "$BACKEND_URL/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"Admin123!@#","organization_slug":"default"}' \
    -w "\n%{http_code}")

status_code=$(echo "$login_response" | tail -1)
response_body=$(echo "$login_response" | sed '$d')

if [ "$status_code" == "200" ]; then
    access_token=$(echo "$response_body" | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)
    if [ -n "$access_token" ]; then
        echo -e "${GREEN}✓ 通过${NC} (获取到access_token)"
        ((PASSED++))

        # 2.2 使用token访问受保护资源
        echo -n "测试受保护资源访问... "
        protected_response=$(curl -s -o /dev/null -w "%{http_code}" "$BACKEND_URL/api/v1/users" \
            -H "Authorization: Bearer $access_token")

        if [ "$protected_response" == "200" ] || [ "$protected_response" == "403" ]; then
            echo -e "${GREEN}✓ 通过${NC} (HTTP $protected_response)"
            ((PASSED++))
        else
            echo -e "${RED}✗ 失败${NC} (HTTP $protected_response)"
            ((FAILED++))
        fi
    else
        echo -e "${RED}✗ 失败${NC} (未获取到access_token)"
        ((FAILED++))
    fi
else
    echo -e "${RED}✗ 失败${NC} (HTTP $status_code)"
    ((FAILED++))
fi

echo ""
echo "=================================================="
echo "3. 数据库连接验证"
echo "=================================================="

# 3.1 检查数据库连接（通过API）
echo -n "验证数据库连接... "
db_check=$(curl -s "$BACKEND_URL/health" | grep -o '"database":"[^"]*"' | cut -d'"' -f4 || echo "unknown")

if [ "$db_check" == "healthy" ] || [ "$db_check" == "ok" ]; then
    echo -e "${GREEN}✓ 通过${NC} (数据库状态: $db_check)"
    ((PASSED++))
else
    echo -e "${YELLOW}⚠ 警告${NC} (数据库状态: $db_check)"
fi

echo ""
echo "=================================================="
echo "4. 日志输出验证"
echo "=================================================="

# 4.1 检查Docker容器日志（如果使用Docker）
if command -v docker &> /dev/null; then
    echo "检查Docker容器日志..."

    # 检查user-management容器
    if docker ps --format '{{.Names}}' | grep -q "user-management"; then
        echo -n "  user-management容器日志... "
        log_errors=$(docker logs user-management 2>&1 | grep -i "error\|exception" | head -5)
        if [ -z "$log_errors" ]; then
            echo -e "${GREEN}✓ 无错误${NC}"
            ((PASSED++))
        else
            echo -e "${YELLOW}⚠ 发现错误${NC}"
            echo "$log_errors" | sed 's/^/    /'
        fi
    fi

    # 检查frontend容器
    if docker ps --format '{{.Names}}' | grep -q "frontend"; then
        echo -n "  frontend容器日志... "
        log_errors=$(docker logs frontend 2>&1 | grep -i "error\|exception" | head -5)
        if [ -z "$log_errors" ]; then
            echo -e "${GREEN}✓ 无错误${NC}"
            ((PASSED++))
        else
            echo -e "${YELLOW}⚠ 发现错误${NC}"
            echo "$log_errors" | sed 's/^/    /'
        fi
    fi
else
    echo "  Docker未安装，跳过容器日志检查"
fi

echo ""
echo "=================================================="
echo "验证结果汇总"
echo "=================================================="
echo -e "通过: ${GREEN}$PASSED${NC}"
echo -e "失败: ${RED}$FAILED${NC}"
echo "总计: $((PASSED + FAILED))"

if [ $FAILED -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ 所有验证通过！系统部署成功。${NC}"
    exit 0
else
    echo ""
    echo -e "${RED}❌ 部分验证失败，请检查日志。${NC}"
    exit 1
fi
