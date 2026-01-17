#!/bin/bash
# 用户管理系统回滚脚本
# 任务来源: tasks.md Phase 4.7 回滚准备

set -e

echo "=================================================="
echo "Grid AutoPilot - 用户管理系统回滚"
echo "=================================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 配置
BACKUP_DIR=${BACKUP_DIR:-"./backups"}
ROLLBACK_VERSION=${1:-""}

# 检查是否提供了回滚版本
if [ -z "$ROLLBACK_VERSION" ]; then
    echo -e "${RED}错误: 请提供回滚版本${NC}"
    echo "用法: $0 <version>"
    echo ""
    echo "可用版本:"
    ls -1 "$BACKUP_DIR" 2>/dev/null | grep -E "^[0-9]{8}-[0-9]{6}$" || echo "  (无可用备份)"
    exit 1
fi

BACKUP_PATH="$BACKUP_DIR/$ROLLBACK_VERSION"

# 检查备份是否存在
if [ ! -d "$BACKUP_PATH" ]; then
    echo -e "${RED}错误: 备份不存在: $BACKUP_PATH${NC}"
    exit 1
fi

echo ""
echo "回滚配置:"
echo "  备份目录: $BACKUP_DIR"
echo "  回滚版本: $ROLLBACK_VERSION"
echo "  备份路径: $BACKUP_PATH"
echo ""

# 确认回滚
read -p "确认要回滚到版本 $ROLLBACK_VERSION 吗? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "取消回滚"
    exit 0
fi

echo ""
echo "=================================================="
echo "步骤 1: 停止服务"
echo "=================================================="

# 1.1 停止Docker容器
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo "停止Docker服务..."
    docker-compose down || echo "  警告: docker-compose down失败"
    echo -e "${GREEN}✓ 服务已停止${NC}"
else
    echo "  跳过（Docker未安装）"
fi

echo ""
echo "=================================================="
echo "步骤 2: 回滚数据库"
echo "=================================================="

# 2.1 检查数据库备份
DB_BACKUP="$BACKUP_PATH/database.sql.gz"
if [ -f "$DB_BACKUP" ]; then
    echo "找到数据库备份: $DB_BACKUP"

    # 数据库配置（从环境变量读取）
    DB_HOST=${DB_HOST:-"localhost"}
    DB_PORT=${DB_PORT:-"5432"}
    DB_NAME=${DB_NAME:-"grid_autopilot"}
    DB_USER=${DB_USER:-"user"}
    DB_PASSWORD=${DB_PASSWORD:-"password"}

    echo -n "恢复数据库备份... "

    # 解压并恢复
    if command -v psql &> /dev/null; then
        gunzip -c "$DB_BACKUP" | PGPASSWORD="$DB_PASSWORD" psql \
            -h "$DB_HOST" \
            -p "$DB_PORT" \
            -U "$DB_USER" \
            -d "$DB_NAME" \
            > /dev/null 2>&1

        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✓ 完成${NC}"
        else
            echo -e "${RED}✗ 失败${NC}"
            echo "  请手动恢复数据库"
        fi
    else
        echo -e "${YELLOW}⚠ psql未安装，跳过${NC}"
        echo "  请使用以下命令手动恢复:"
        echo "  gunzip -c $DB_BACKUP | psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME"
    fi
else
    echo -e "${YELLOW}⚠ 未找到数据库备份${NC}"
fi

echo ""
echo "=================================================="
echo "步骤 3: 回滚服务版本"
echo "=================================================="

# 3.1 检查服务版本记录
SERVICE_VERSION="$BACKUP_PATH/service-versions.txt"
if [ -f "$SERVICE_VERSION" ]; then
    echo "服务版本信息:"
    cat "$SERVICE_VERSION" | sed 's/^/  /'

    # 3.2 回滚Docker镜像
    if command -v docker &> /dev/null; then
        echo ""
        echo "回滚Docker镜像..."

        # 读取版本信息
        USER_MGMT_TAG=$(grep "user-management" "$SERVICE_VERSION" | cut -d':' -f2)
        FRONTEND_TAG=$(grep "frontend" "$SERVICE_VERSION" | cut -d':' -f2)

        if [ -n "$USER_MGMT_TAG" ]; then
            echo -n "  user-management镜像 -> $USER_MGMT_TAG... "
            # 这里应该使用具体的镜像仓库地址
            # docker pull registry.example.com/user-management:$USER_MGMT_TAG
            echo -e "${YELLOW}⚠ 需要手动拉取镜像${NC}"
        fi

        if [ -n "$FRONTEND_TAG" ]; then
            echo -n "  frontend镜像 -> $FRONTEND_TAG... "
            # docker pull registry.example.com/frontend:$FRONTEND_TAG
            echo -e "${YELLOW}⚠ 需要手动拉取镜像${NC}"
        fi
    fi
else
    echo -e "${YELLOW}⚠ 未找到服务版本记录${NC}"
fi

echo ""
echo "=================================================="
echo "步骤 4: 回滚前端代码"
echo "=================================================="

# 4.1 检查前端备份
FRONTEND_BACKUP="$BACKUP_PATH/frontend-dist.tar.gz"
if [ -f "$FRONTEND_BACKUP" ]; then
    echo "找到前端备份: $FRONTEND_BACKUP"

    # 备份当前前端
    if [ -d "./frontend/dist" ]; then
        echo -n "备份当前前端... "
        mv ./frontend/dist "./frontend/dist.rollback-$(date +%Y%m%d-%H%M%S)"
        echo -e "${GREEN}✓ 完成${NC}"
    fi

    # 恢复前端
    echo -n "恢复前端文件... "
    mkdir -p ./frontend/dist
    tar -xzf "$FRONTEND_BACKUP" -C ./frontend/dist
    echo -e "${GREEN}✓ 完成${NC}"
else
    echo -e "${YELLOW}⚠ 未找到前端备份${NC}"
fi

echo ""
echo "=================================================="
echo "步骤 5: 重启服务"
echo "=================================================="

# 5.1 重启Docker服务
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo "启动Docker服务..."
    docker-compose up -d

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ 服务已启动${NC}"

        # 等待服务启动
        echo -n "等待服务启动..."
        sleep 5
        echo -e "${GREEN} 完成${NC}"
    else
        echo -e "${RED}✗ 启动失败${NC}"
        exit 1
    fi
else
    echo "  跳过（Docker未安装）"
fi

echo ""
echo "=================================================="
echo "步骤 6: 验证回滚"
echo "=================================================="

# 6.1 运行验证脚本
if [ -f "./scripts/verify-deployment.sh" ]; then
    echo "运行部署验证..."
    bash ./scripts/verify-deployment.sh

    if [ $? -eq 0 ]; then
        echo ""
        echo -e "${GREEN}✅ 回滚成功！系统已恢复到版本 $ROLLBACK_VERSION${NC}"
    else
        echo ""
        echo -e "${YELLOW}⚠️  回滚完成，但验证未全部通过${NC}"
        echo "  请手动检查系统状态"
    fi
else
    echo -e "${YELLOW}⚠ 验证脚本不存在，请手动验证${NC}"
fi

echo ""
echo "=================================================="
echo "回滚完成"
echo "=================================================="
echo "版本: $ROLLBACK_VERSION"
echo "时间: $(date)"
echo ""
echo "如需查看日志:"
echo "  docker-compose logs -f user-management"
echo "  docker-compose logs -f frontend"
