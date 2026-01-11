#!/bin/bash
# 快速测试脚本 - 在提交前运行
# 用法: ./scripts/quick-test.sh

set -e

echo "🔍 Running quick tests..."
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. 基本语法检查
echo "📋 Step 1: Syntax check with Ruff..."
if ruff check . --select=E,F --ignore=E501 --quiet; then
    echo -e "${GREEN}✓ Syntax check passed${NC}"
else
    echo -e "${YELLOW}⚠ Syntax warnings found (non-blocking)${NC}"
fi
echo ""

# 2. 运行核心单元测试
echo "🧪 Step 2: Running core unit tests..."
if pytest tests/unit/test_*.py \
         tests/unit/shared \
         tests/unit/agent \
         tests/unit/feedback \
         tests/unit/evaluation \
         --ignore=tests/unit/shared/test_llm_factory.py \
         -v --tb=short -q; then
    echo -e "${GREEN}✓ Core tests passed${NC}"
else
    echo -e "${RED}✗ Core tests failed${NC}"
    exit 1
fi
echo ""

echo -e "${GREEN}🎉 All quick tests passed!${NC}"
echo "Ready to commit."
