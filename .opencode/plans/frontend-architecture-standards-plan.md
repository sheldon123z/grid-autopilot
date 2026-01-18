# 前端架构统一化详细计划

## 📋 概述

本计划为 Grid AutoPilot 前端建立完整的架构标准，采用 **OpenSpec 规范 + 详细文档** 的混合方案，通过渐进式迁移实现架构统一。

### 核心目标

1. ✅ **架构统一** - 所有模块统一使用 `features/` 模块化结构
2. ✅ **测试覆盖** - 强制执行 80%+ 测试覆盖率
3. ✅ **代码质量** - 自动化 linting、pre-commit hooks、架构检查
4. ✅ **性能监控** - 自动化性能基准测试和回归检测

### 实施策略

- **三阶段实施**：基础设施建立 → 渐进式迁移 → 全面强制执行
- **16周时间线**：共4个月完成
- **渐进式收紧**：先警告模式，再严格警告，最后完全强制执行

---

## 🏗️ 第一部分：OpenSpec 规范定义

### 规范位置
```
openspec/specs/frontend-architecture/spec.md
```

### 规范结构

#### 1. **目录结构要求**

```markdown
### Requirement: Feature Module Organization
所有新功能 SHALL 组织在 `features/[feature-name]/` 下，包含标准化的子目录。

#### Scenario: 创建新功能模块
- **WHEN** 开发者创建新功能模块
- **THEN** 目录结构 SHALL 包含：`stores/`, `services/`, `components/`, `hooks/`, `types/`, `index.ts`
- **AND** `index.ts` SHALL 导出所有公开 API

#### Scenario: 遗留模块迁移
- **WHEN** 迁移现有模块到 features/ 模式
- **THEN** 所有导入 SHALL 更新以引用新位置
- **AND** 迁移后 SHALL 删除旧文件

#### Scenario: 验证模块结构
- **WHEN** CI 检查模块结构
- **THEN** `features/*/` 目录 SHALL 包含必需的子目录
- **AND** `index.ts` SHALL 存在并导出公开 API
```

#### 2. **测试覆盖率要求**

```markdown
### Requirement: Test Coverage Threshold
所有代码更改 SHALL 维持最低 80% 的测试覆盖率。

#### Scenario: 新功能实现
- **WHEN** 实现新功能
- **THEN** 单元测试 SHALL 覆盖至少 80% 的代码
- **AND** 关键路径 SHALL 有 100% 覆盖率

#### Scenario: 检测到覆盖率回归
- **WHEN** PR 将覆盖率降低到 80% 以下
- **THEN** CI 流水线 SHALL 失败
- **AND** 覆盖率报告 SHALL 标识未覆盖的行

#### Scenario: 关键路径测试
- **WHEN** 定义模块的关键路径
- **THEN** 关键函数 SHALL 有专门的集成测试
- **AND** 这些测试 SHALL 在每次提交时运行
```

#### 3. **已弃用目录执行**

```markdown
### Requirement: Deprecated Directory Enforcement
新代码 SHALL 不应在已弃用目录 (`stores/`, `services/`, 根目录 `components/`) 中创建。

#### Scenario: 在已弃用位置添加 store
- **WHEN** 在根目录 `stores/` 中添加匹配 `*.store.ts` 的文件
- **THEN** CI SHALL 失败并显示错误消息
- **AND** 错误 SHALL 引用迁移指南

#### Scenario: 在已弃用位置的服务文件
- **WHEN** 在根目录 `services/` 中添加匹配 `*.api.ts` 或 `*Api.ts` 的文件
- **THEN** CI SHALL 失败并显示特定的架构规则违规
- **AND** 错误 SHALL 建议使用 `features/[module]/services/` 位置

#### Scenario: 导入检测
- **WHEN** 代码导入自已弃用目录
- **THEN** ESLint SHALL 报告架构违规
- **AND** 警告 SHALL 提供迁移到 features/ 模式的正确路径
```

#### 4. **性能基准要求**

```markdown
### Requirement: Performance Baseline
性能基准测试 SHALL 不比基准值回归超过 20%。

#### Scenario: 检测到性能回归
- **WHEN** 组件渲染时间增加超过 20%
- **THEN** CI SHALL 失败并显示基准对比
- **AND** 开发者 SHALL 提供理由或优化

#### Scenario: Bundle 大小检查
- **WHEN** 构建导致 bundle 大小增加超过 10%
- **THEN** CI SHALL 发出警告
- **AND** 报告 SHALL 显示每个 chunk 的大小变化

#### Scenario: 内存泄漏检测
- **WHEN** 运行性能基准测试
- **THEN** SHALL 检查内存泄漏
- **AND** 如果发现泄漏 SHALL 报告泄漏位置
```

#### 5. **组件结构标准**

```markdown
### Requirement: Component Structure Standards
组件 SHALL 遵循一致的结构，包含 TypeScript 类型、适当的导出和文档。

#### Scenario: 创建新组件
- **WHEN** 创建新组件
- **THEN** 它 SHALL 有适当的 TypeScript 类型
- **AND** 它 SHALL 为复杂的 props 包含 JSDoc 注释
- **AND** 导出 SHALL 有组织（主组件使用默认导出，辅助函数使用命名导出）

#### Scenario: 组件测试要求
- **WHEN** 创建新组件
- **THEN** SHALL 创建对应的测试文件
- **AND** 测试 SHALL 覆盖所有交互场景
- **AND** 测试文件 SHALL 与组件文件同级或同级 tests/ 目录下
```

#### 6. **状态管理规范**

```markdown
### Requirement: Zustand Store Organization
状态管理 SHALL 使用 Zustand，按功能域分割，避免单一巨型 Store。

#### Scenario: 创建新 Store
- **WHEN** 需要为新功能创建 store
- **THEN** store SHALL 位于 `features/[module]/stores/` 目录下
- **AND** store SHALL 按职责分割（每个状态一个 store）
- **AND** store SHALL 包含 actions 和 state 在同一文件中

#### Scenario: Store 类型定义
- **WHEN** 定义 store 类型
- **THEN** SHALL 使用 TypeScript 接口定义 state 和 actions
- **AND** SHALL 使用泛型确保类型安全
- **AND** SHALL 导出类型供组件使用

#### Scenario: Store 测试要求
- **WHEN** 创建 store
- **THEN** SHALL 为所有 actions 编写单元测试
- **AND** 测试 SHALL 验证不可变更新
```

#### 7. **服务层规范**

```markdown
### Requirement: API Service Layer
所有后端 API 调用 SHALL 通过服务层封装，避免在组件中直接调用 API。

#### Scenario: 创建新 API 服务
- **WHEN** 需要调用新的后端 API
- **THEN** SHALL 在 `features/[module]/services/` 创建服务文件
- **AND** 服务 SHALL 使用 HttpClient 实例
- **AND** 服务 SHALL 返回类型化的 TypeScript 对象

#### Scenario: 错误处理
- **WHEN** API 调用失败
- **THEN** 服务 SHALL 捕获并转换错误
- **AND** SHALL 返回统一的错误类型
- **AND** SHALL 包含适当的重试逻辑

#### Scenario: 数据转换
- **WHEN** API 返回 snake_case 数据
- **THEN** 服务 SHALL 转换为 camelCase
- **AND** SHALL 在服务层完成所有数据转换
```

#### 8. **国际化支持**

```markdown
### Requirement: Internationalization (i18n)
所有用户可见文本 SHALL 支持国际化，不硬编码文本。

#### Scenario: 新文本添加
- **WHEN** 添加新的用户可见文本
- **THEN** 文本 SHALL 在 `locales/` 文件中定义
- **AND** SHALL 同时提供中文和英文翻译
- **AND** 组件 SHALL 使用 `useTranslation()` hook

#### Scenario: 翻译键组织
- **WHEN** 添加翻译键
- **THEN** 键 SHALL 使用分层结构 (例如: `feature.module.key`)
- **AND** SHALL 与组件结构对应

#### Scenario: 文本验证
- **WHEN** 运行 linting
- **THEN** SHALL 检测硬编码的文本字符串
- **AND** SHALL 要求使用翻译键
```

### 规范验证方式

OpenSpec 规范将通过以下方式验证：

1. **CI/CD 自动化检查**
   - 目录结构检查（自定义脚本）
   - 测试覆盖率检查（Vitest coverage）
   - Bundle 大小检查（Webpack bundle analyzer）
   - 性能基准测试（Vitest benchmarks）

2. **ESLint 自定义规则**
   - 禁止导入自已弃用目录
   - 强制组件文件命名规范
   - 检测硬编码的文本字符串
   - 验证 store/service 文件位置

3. **Pre-commit Hooks**
   - 代码格式化（Prettier）
   - 语法检查（ESLint）
   - 类型检查（TypeScript）
   - 快速测试运行（相关测试）

---

## 📚 第二部分：详细文档体系

### 文档结构

```
frontend/docs/
├── ARCHITECTURE_STANDARDS.md        # 完整架构标准文档（约 5000 字）
├── MIGRATION_GUIDE.md              # 详细迁移指南（约 3000 字）
├── DEVELOPMENT_GUIDE.md            # 开发者指南（约 4000 字）
└── TEMPLATES/
    ├── FEATURE_MODULE.md           # 新功能模块模板
    ├── COMPONENT_TEMPLATE.md        # 组件模板
    ├── STORE_TEMPLATE.md          # Store 模板
    ├── SERVICE_TEMPLATE.md        # 服务模板
    └── HOOK_TEMPLATE.md          # Hook 模板
```

### 1. ARCHITECTURE_STANDARDS.md 内容大纲

```markdown
# 前端架构标准文档

## 1. 概述
- 1.1 设计目标
- 1.2 技术栈
- 1.3 核心原则

## 2. 目录结构
- 2.1 完整目录树
- 2.2 各目录职责说明
- 2.3 文件命名规范

## 3. 功能模块组织
- 3.1 模块结构详解
- 3.2 模块间通信方式
- 3.3 公开 API 设计
- 3.4 依赖管理

## 4. 组件设计模式
- 4.1 组件分类（页面、功能、UI、业务）
- 4.2 组件生命周期
- 4.3 Props 设计原则
- 4.4 状态管理策略
- 4.5 性能优化技巧

## 5. 状态管理
- 5.1 Zustand Store 组织
- 5.2 状态持久化策略
- 5.3 跨 Store 通信
- 5.4 异步操作处理

## 6. 服务层设计
- 6.1 API 服务封装
- 6.2 错误处理策略
- 6.3 数据转换规则
- 6.4 重试机制

## 7. 测试策略
- 7.1 测试金字塔（单元、集成、E2E）
- 7.2 测试覆盖率要求
- 7.3 测试最佳实践
- 7.4 Mocking 策略

## 8. 性能优化
- 8.1 代码分割和懒加载
- 8.2 Bundle 优化
- 8.3 渲染性能优化
- 8.4 内存管理

## 9. 代码风格
- 9.1 TypeScript 规范
- 9.2 命名约定
- 9.3 注释规范
- 9.4 文件组织

## 10. 国际化
- 10.1 翻译文件组织
- 10.2 翻译键命名
- 10.3 使用指南

## 附录
- A. 常见问题解答
- B. 反模式示例
- C. 参考资源
```

### 2. MIGRATION_GUIDE.md 内容大纲

```markdown
# 前端模块迁移指南

## 1. 迁移概述
- 1.1 为什么需要迁移
- 1.2 迁移收益
- 1.3 迁移策略（渐进式）

## 2. 迁移准备
- 2.1 识别迁移模块
- 2.2 分析依赖关系
- 2.3 评估测试覆盖
- 2.4 创建迁移分支

## 3. 详细迁移步骤
### 步骤 1：分析（1天）
- 3.1.1 映射所有导入和导出
- 3.1.2 识别外部依赖
- 3.1.3 记录破坏性变更
- 3.1.4 创建迁移文档模板

### 步骤 2：创建结构（1天）
- 3.2.1 创建 `features/[module]/` 目录
- 3.2.2 设置子目录（stores, services, components, hooks, types）
- 3.2.3 创建 `index.ts` 公开 API
- 3.2.4 设置基础测试结构

### 步骤 3：迁移代码（2-3天）
- 3.3.1 移动文件到新结构
- 3.3.2 更新导入语句
- 3.3.3 重构以遵循新模式
- 3.3.4 添加缺失的测试
- 3.3.5 更新类型定义

### 步骤 4：验证（1天）
- 3.4.1 运行所有测试
- 3.4.2 验证 CI/CD 通过
- 3.4.3 手动测试受影响功能
- 3.4.4 性能基准测试

### 步骤 5：清理（0.5天）
- 3.5.1 删除旧文件
- 3.5.2 更新文档
- 3.5.3 提交迁移并附带详细消息
- 3.5.4 更新迁移跟踪仪表板

## 4. 模块迁移清单
- 4.1 模块优先级排序
- 4.2 每个模块的迁移检查清单
- 4.3 迁移跟踪表

## 5. 常见问题和解决方案
- 5.1 导入路径问题
- 5.2 类型错误
- 5.3 测试失败
- 5.4 性能回归
- 5.5 环环依赖

## 6. 回滚策略
- 6.1 何时回滚
- 6.2 回滚步骤
- 6.3 回滚后检查
```

### 3. DEVELOPMENT_GUIDE.md 内容大纲

```markdown
# 前端开发指南

## 1. 快速开始
- 1.1 环境设置
- 1.2 安装依赖
- 1.3 运行开发服务器
- 1.4 运行测试

## 2. 创建新功能模块
- 2.1 使用模板创建
- 2.2 模块结构
- 2.3 公开 API
- 2.4 添加测试

## 3. 创建新组件
- 3.1 选择组件类型
- 3.2 使用组件模板
- 3.3 添加 TypeScript 类型
- 3.4 编写测试
- 3.5 添加文档

## 4. 创建新 Store
- 4.1 使用 Store 模板
- 4.2 定义 State 和 Actions
- 4.3 添加 TypeScript 类型
- 4.4 编写单元测试
- 4.5 集成到组件

## 5. 创建新 API 服务
- 5.1 使用服务模板
- 5.2 定义 API 端点
- 5.3 添加类型定义
- 5.4 实现错误处理
- 5.5 添加测试

## 6. 最佳实践
- 6.1 代码组织
- 6.2 命名约定
- 6.3 性能优化
- 6.4 错误处理
- 6.5 测试策略

## 7. 工具使用
- 7.1 Pre-commit hooks
- 7.2 ESLint 自定义规则
- 7.3 TypeScript 检查
- 7.4 测试运行
- 7.5 性能基准测试

## 8. 故障排查
- 8.1 常见错误
- 8.2 调试技巧
- 8.3 性能分析
- 8.4 获取帮助

## 附录
- A. 速查表
- B. 快捷键
- C. 推荐资源
```

### 4. TEMPLATES 目录内容

#### FEATURE_MODULE.md 模板

```markdown
# [Feature Name] 功能模块

## 概述
简要描述功能模块的目的和职责

## 结构
```
features/[feature-name]/
├── stores/          # Zustand stores
├── services/        # API services
├── components/      # React components
│   ├── core/        # 主要组件
│   ├── shared/      # 共享子组件
│   └── tests/       # 组件测试
├── hooks/          # 自定义 hooks
├── types/          # TypeScript types
└── index.ts        # 公开 API
```

## 公开 API
- `[Store1]` - 描述
- `[Service1]` - 描述
- `[Component1]` - 描述

## 依赖
- 外部依赖：[列出]
- 内部依赖：[列出]

## 使用示例
```typescript
import { useFeatureStore, featureService, FeatureComponent } from '@/features/[feature-name]';

// Store 使用
const store = useFeatureStore();
store.action();

// Service 使用
const data = await featureService.getData();

// Component 使用
<FeatureComponent prop={value} />
```
```

#### COMPONENT_TEMPLATE.md 模板

```typescript
/**
 * ComponentName 组件
 *
 * @description 组件的详细描述
 * @example
 * ```tsx
 * <ComponentName prop1="value1" prop2={value2} />
 * ```
 */

import { ReactNode } from 'react';

// ============================================
// Props 类型定义
// ============================================

interface ComponentNameProps {
  /** prop1 的描述 */
  prop1: string;
  /** prop2 的描述（可选） */
  prop2?: number;
  /** 子元素 */
  children?: ReactNode;
  /** 事件处理器 */
  onAction?: () => void;
}

// ============================================
// 组件实现
// ============================================

export function ComponentName({
  prop1,
  prop2 = 0,
  children,
  onAction,
}: ComponentNameProps): JSX.Element {
  // 组件逻辑
  const handleClick = () => {
    onAction?.();
  };

  return (
    <div className="component-wrapper">
      {/* JSX */}
    </div>
  );
}

// ============================================
// 默认导出
// ============================================

export default ComponentName;

// ============================================
// 命名导出（辅助函数或子组件）
// ============================================

export function ComponentNameHelper() {
  // 辅助函数实现
}
```

---

## 🔧 第三部分：工具配置

### 1. Pre-commit Hooks 配置

**文件位置**: `.husky/pre-commit`

```bash
#!/bin/sh
. "$(dirname "$0")/_/husky.sh"

echo "🔍 运行 pre-commit 检查..."

# 运行 lint-staged（格式化和 linting）
echo "📝 运行 lint-staged..."
npx lint-staged

# 检查禁止的模式（已弃用目录导入）
echo "🏗️ 检查架构合规性..."
node scripts/check-architecture.js

# TypeScript 类型检查
echo "🔎 运行 TypeScript 类型检查..."
npm run type-check

# 快速测试运行（仅相关测试）
echo "🧪 运行相关测试..."
npm run test -- --run --changed

echo "✅ Pre-commit 检查通过"
```

**文件位置**: `.lintstagedrc`

```json
{
  "*.{ts,tsx}": [
    "eslint --fix",
    "prettier --write",
    "vitest related --run"
  ],
  "*.{js,jsx}": [
    "eslint --fix",
    "prettier --write"
  ],
  "*.{json,md}": [
    "prettier --write"
  ]
}
```

### 2. ESLint 自定义架构规则

**文件位置**: `frontend/eslint-rules/architecture-rules.ts`

```typescript
import { Rule } from 'eslint';

const noDeprecatedStoresImport: Rule.RuleModule = {
  meta: {
    type: 'problem',
    docs: {
      description: '禁止从已弃用的 /stores 目录导入',
      category: 'Best Practices',
      recommended: true,
    },
    schema: [],
  },
  create: (context) => ({
    ImportDeclaration(node) {
      const importPath = node.source.value;

      if (importPath.startsWith('@/stores/')) {
        context.report({
          node,
          message: `
禁止从已弃用的 /stores 目录导入。
请使用 features/[module]/stores 代替。

参考迁移指南: frontend/docs/MIGRATION_GUIDE.md
          `.trim(),
          fix: (fixer) => {
            // 提供自动修复建议
            const moduleName = importPath.replace('@/stores/', '').replace('.ts', '');
            const newPath = `@/features/${moduleName.toLowerCase()}/stores/${moduleName}`;
            return fixer.replaceText(node.source, `'${newPath}'`);
          },
        });
      }
    },
  }),
};

const noDeprecatedServicesImport: Rule.RuleModule = {
  meta: {
    type: 'problem',
    docs: {
      description: '禁止从已弃用的 /services 目录导入',
      category: 'Best Practices',
      recommended: true,
    },
    schema: [],
  },
  create: (context) => ({
    ImportDeclaration(node) {
      const importPath = node.source.value;

      if (importPath.startsWith('@/services/')) {
        context.report({
          node,
          message: `
禁止从已弃用的 /services 目录导入。
请使用 features/[module]/services 代替。

参考迁移指南: frontend/docs/MIGRATION_GUIDE.md
          `.trim(),
        fix: (fixer) => {
          const moduleName = importPath
            .replace('@/services/', '')
            .replace('Api.ts', '')
            .replace('api.ts', '')
            .toLowerCase();
          const newPath = `@/features/${moduleName}/services/${moduleName}Api`;
          return fixer.replaceText(node.source, `'${newPath}'`);
          },
        });
      }
    },
  }),
};

const noHardcodedText: Rule.RuleModule = {
  meta: {
    type: 'suggestion',
    docs: {
      description: '检测用户可见的硬编码文本',
      category: 'Best Practices',
      recommended: false,
    },
    schema: [
      {
        type: 'object',
        properties: {
          excludePatterns: {
            type: 'array',
            items: { type: 'string' },
          },
        },
      },
    ],
  },
  create: (context) => ({
    Literal(node) {
      const { value, parent } = node;

      // 排除属性名、键名等
      if (parent.type === 'Property' && parent.key === node) {
        return;
      }

      // 排除特定模式
      const excludePatterns = context.options[0]?.excludePatterns || [];
      for (const pattern of excludePatterns) {
        if (typeof value === 'string' && new RegExp(pattern).test(value)) {
          return;
        }
      }

      // 检测用户可见的硬编码文本（长度 > 5 且包含中文）
      if (typeof value === 'string' && value.length > 5 && /[\u4e00-\u9fa5]/.test(value)) {
        context.report({
          node,
          message: `
检测到硬编码的用户可见文本: "${value}"

请使用翻译键代替，例如:
- 在 locales/zh-CN.ts 中添加: 'key': '${value}'
- 在组件中使用: t('key')

参考开发指南: frontend/docs/DEVELOPMENT_GUIDE.md#国际化
          `.trim(),
        });
      }
    },
  }),
};

module.exports = {
  'no-deprecated-stores-import': noDeprecatedStoresImport,
  'no-deprecated-services-import': noDeprecatedServicesImport,
  'no-hardcoded-text': noHardcodedText,
};
```

**集成到 eslint.config.js**:

```javascript
import architectureRules from './eslint-rules/architecture-rules';

export default [
  // ... 现有配置
  {
    plugins: {
      'architecture-rules': architectureRules,
    },
    rules: {
      'architecture-rules/no-deprecated-stores-import': 'error',
      'architecture-rules/no-deprecated-services-import': 'error',
      'architecture-rules/no-hardcoded-text': 'warn',
    },
  },
];
```

### 3. 架构检查脚本

**文件位置**: `frontend/scripts/check-architecture.js`

```javascript
#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

console.log('🏗️ 检查架构合规性...\n');

// 检查 1: 验证 features/ 目录结构
console.log('📁 检查 features/ 目录结构...');
const featuresDir = path.join(__dirname, '../src/features');

if (!fs.existsSync(featuresDir)) {
  console.error('❌ features/ 目录不存在');
  process.exit(1);
}

const features = fs.readdirSync(featuresDir, { withFileTypes: true })
  .filter(dirent => dirent.isDirectory())
  .map(dirent => dirent.name);

let structureErrors = 0;

features.forEach(feature => {
  const featurePath = path.join(featuresDir, feature);
  const requiredDirs = ['stores', 'services', 'components'];

  requiredDirs.forEach(requiredDir => {
    const dirPath = path.join(featurePath, requiredDir);
    if (!fs.existsSync(dirPath)) {
      console.error(`  ❌ features/${feature}/ 缺少 ${requiredDir}/ 目录`);
      structureErrors++;
    }
  });

  const indexPath = path.join(featurePath, 'index.ts');
  if (!fs.existsSync(indexPath)) {
    console.error(`  ❌ features/${feature}/ 缺少 index.ts`);
    structureErrors++;
  }
});

if (structureErrors > 0) {
  console.error(`\n❌ 发现 ${structureErrors} 个结构错误`);
  process.exit(1);
}

console.log(`✅ ${features.length} 个功能模块结构正确\n`);

// 检查 2: 验证没有新文件在已弃用目录
console.log('🚫 检查已弃用目录中的新文件...');
const deprecatedDirs = [
  path.join(__dirname, '../src/stores'),
  path.join(__dirname, '../src/services'),
];

let deprecatedErrors = 0;

deprecatedDirs.forEach(deprecatedDir => {
  if (fs.existsSync(deprecatedDir)) {
    const files = fs.readdirSync(deprecatedDir);
    if (files.length > 0) {
      files.forEach(file => {
        const filePath = path.join(deprecatedDir, file);
        const stats = fs.statSync(filePath);
        const isRecent = (Date.now() - stats.mtimeMs) < 24 * 60 * 60 * 1000; // 24 小时内

        if (isRecent) {
          console.error(`  ❌ 检测到最近修改的文件: ${deprecatedDir}/${file}`);
          deprecatedErrors++;
        }
      });
    }
  }
});

if (deprecatedErrors > 0) {
  console.error(`\n❌ 发现 ${deprecatedErrors} 个文件在已弃用目录`);
  console.error('请将这些文件迁移到 features/ 目录\n');
  console.error('参考迁移指南: frontend/docs/MIGRATION_GUIDE.md\n');
  process.exit(1);
}

console.log('✅ 没有检测到已弃用目录中的新文件\n');

// 检查 3: 验证测试覆盖率（基于上次构建）
console.log('📊 检查测试覆盖率...');
try {
  const coverageDir = path.join(__dirname, '../coverage');
  if (fs.existsSync(coverageDir)) {
    const coverageJson = JSON.parse(
      fs.readFileSync(path.join(coverageDir, 'coverage-final.json'), 'utf8')
    );

    const totalLines = Object.values(coverageJson).reduce(
      (sum, file) => sum + (file.lines?.total || 0),
      0
    );
    const coveredLines = Object.values(coverageJson).reduce(
      (sum, file) => sum + (file.lines?.covered || 0),
      0
    );

    const coverage = (coveredLines / totalLines) * 100;

    console.log(`当前覆盖率: ${coverage.toFixed(2)}%`);

    if (coverage < 80) {
      console.error(`❌ 覆盖率 ${coverage.toFixed(2)}% 低于 80% 目标`);
      process.exit(1);
    }

    console.log('✅ 测试覆盖率达标\n');
  } else {
    console.log('⚠️  未找到覆盖率报告，跳过检查\n');
  }
} catch (error) {
  console.log('⚠️  覆盖率检查失败:', error.message, '\n');
}

console.log('✅ 所有架构检查通过');
```

### 4. CI/CD 质量门禁

**文件位置**: `.github/workflows/frontend-standards.yml`

```yaml
name: Frontend Architecture Standards

on:
  pull_request:
    paths:
      - 'frontend/**'
      - '.github/workflows/frontend-standards.yml'
  push:
    branches: [main, develop]
    paths:
      - 'frontend/**'

jobs:
  quality-checks:
    name: Quality Checks
    runs-on: ubuntu-latest
    timeout-minutes: 15

    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: 'frontend/package-lock.json'

      - name: Install dependencies
        working-directory: ./frontend
        run: npm ci

      - name: TypeScript strict check
        working-directory: ./frontend
        run: npm run type-check

      - name: ESLint with architecture rules
        working-directory: ./frontend
        run: npm run lint

      - name: Check architecture compliance
        working-directory: ./frontend
        run: node scripts/check-architecture.js

      - name: Run tests with coverage
        working-directory: ./frontend
        run: npm run test:ci

      - name: Upload coverage reports
        uses: codecov/codecov-action@v3
        with:
          files: ./frontend/coverage/lcov.info
          flags: frontend
          fail_ci_if_error: true

      - name: Check coverage threshold
        working-directory: ./frontend
        run: |
          COVERAGE=$(cat coverage/coverage-summary.json | jq '.total.lines.pct')
          echo "Coverage: $COVERAGE%"
          (( $(echo "$COVERAGE < 80" | bc -l) )) && (echo "❌ Coverage below 80%" && exit 1) || echo "✅ Coverage meets 80% threshold"

      - name: Build and analyze bundle size
        working-directory: ./frontend
        run: |
          npm run build
          npx bundlesize

      - name: Run performance benchmarks
        working-directory: ./frontend
        run: npm run benchmark:check

      - name: Generate performance report
        if: always()
        working-directory: ./frontend
        run: node scripts/generate-performance-report.js

      - name: Upload performance report
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: performance-report
          path: frontend/performance-report.json

  e2e-tests:
    name: E2E Tests
    runs-on: ubuntu-latest
    timeout-minutes: 30

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install dependencies
        working-directory: ./frontend
        run: npm ci

      - name: Install Playwright browsers
        working-directory: ./frontend
        run: npx playwright install --with-deps

      - name: Build application
        working-directory: ./frontend
        run: npm run build

      - name: Run E2E tests
        working-directory: ./frontend
        run: npm run test:e2e

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: playwright-report
          path: frontend/playwright-report/
```

### 5. 性能监控配置

**文件位置**: `frontend/config/performance-baselines.json`

```json
{
  "version": "1.0.0",
  "lastUpdated": "2024-01-17T00:00:00Z",
  "thresholds": {
    "bundleSizeIncreaseWarning": 0.10,
    "bundleSizeIncreaseFailure": 0.20,
    "renderTimeIncreaseWarning": 0.20,
    "renderTimeIncreaseFailure": 0.50,
    "memoryIncreaseWarning": 0.15,
    "memoryIncreaseFailure": 0.30
  },
  "baselines": {
    "bundleSize": {
      "total": 1024000,
      "chunks": {
        "react": 150000,
        "three": 300000,
        "ui": 100000,
        "charts": 80000,
        "utils": 50000
      }
    },
    "renderPerformance": {
      "dashboard": 50,
      "chat": 30,
      "digitalTwin": 100
    },
    "runtimePerformance": {
      "apiResponseTime": 200,
      "stateUpdate": 5,
      "eventHandler": 10
    }
  }
}
```

---

## 📊 第四部分：任务清单

### 阶段 1：基础设施建立（第 1-4 周）

#### Week 1-2: 规范定义与文档

- [ ] **1.1 创建 OpenSpec 规范**
  - [ ] 1.1.1 创建 `openspec/specs/frontend-architecture/spec.md`
  - [ ] 1.1.2 定义所有必需的需求和场景
  - [ ] 1.1.3 验证 OpenSpec 格式 (`openspec validate --strict`)
  - [ ] 1.1.4 提交并审查规范

- [ ] **1.2 编写架构标准文档**
  - [ ] 1.2.1 创建 `frontend/docs/ARCHITECTURE_STANDARDS.md`
  - [ ] 1.2.2 完成所有章节（10个章节）
  - [ ] 1.2.3 添加代码示例和图表
  - [ ] 1.2.4 内部审查和修订

- [ ] **1.3 创建开发指南**
  - [ ] 1.3.1 创建 `frontend/docs/DEVELOPMENT_GUIDE.md`
  - [ ] 1.3.2 编写快速开始部分
  - [ ] 1.3.3 添加最佳实践章节
  - [ ] 1.3.4 创建故障排查指南

- [ ] **1.4 创建模板**
  - [ ] 1.4.1 创建功能模块模板 (`TEMPLATES/FEATURE_MODULE.md`)
  - [ ] 1.4.2 创建组件模板 (`TEMPLATES/COMPONENT_TEMPLATE.md`)
  - [ ] 1.4.3 创建 Store 模板 (`TEMPLATES/STORE_TEMPLATE.md`)
  - [ ] 1.4.4 创建服务模板 (`TEMPLATES/SERVICE_TEMPLATE.md`)
  - [ ] 1.4.5 创建 Hook 模板 (`TEMPLATES/HOOK_TEMPLATE.md`)

#### Week 3: 工具配置

- [ ] **1.5 设置 Pre-commit Hooks**
  - [ ] 1.5.1 安装 Husky 和 lint-staged
  - [ ] 1.5.2 创建 `.husky/pre-commit` 脚本
  - [ ] 1.5.3 配置 `.lintstagedrc`
  - [ ] 1.5.4 测试 pre-commit hooks

- [ ] **1.6 创建 ESLint 架构规则**
  - [ ] 1.6.1 创建 `frontend/eslint-rules/` 目录
  - [ ] 1.6.2 实现 `no-deprecated-stores-import` 规则
  - [ ] 1.6.3 实现 `no-deprecated-services-import` 规则
  - [ ] 1.6.4 实现 `no-hardcoded-text` 规则
  - [ ] 1.6.5 集成到 `eslint.config.js`
  - [ ] 1.6.6 编写规则测试

- [ ] **1.7 创建架构检查脚本**
  - [ ] 1.7.1 创建 `scripts/check-architecture.js`
  - [ ] 1.7.2 实现目录结构检查
  - [ ] 1.7.3 实现已弃用目录检查
  - [ ] 1.7.4 实现覆盖率检查
  - [ ] 1.7.5 添加错误消息和修复建议

- [ ] **1.8 配置性能基准**
  - [ ] 1.8.1 创建 `config/performance-baselines.json`
  - [ ] 1.8.2 建立当前性能基准
  - [ ] 1.8.3 定义警告和失败阈值
  - [ ] 1.8.4 创建基准更新流程文档

#### Week 4: CI/CD 设置

- [ ] **1.9 创建 CI/CD 工作流**
  - [ ] 1.9.1 创建 `.github/workflows/frontend-standards.yml`
  - [ ] 1.9.2 配置质量检查任务
  - [ ] 1.9.3 配置 E2E 测试任务
  - [ ] 1.9.4 设置 Codecov 集成
  - [ ] 1.9.5 配置性能报告上传

- [ ] **1.10 设置性能监控**
  - [ ] 1.10.1 创建性能仪表板（简单版本）
  - [ ] 1.10.2 配置基准测试自动运行
  - [ ] 1.10.3 设置回归检测
  - [ ] 1.10.4 配置告警通知

- [ ] **1.11 创建迁移指南**
  - [ ] 1.11.1 创建 `frontend/docs/MIGRATION_GUIDE.md`
  - [ ] 1.11.2 编写详细的迁移步骤
  - [ ] 1.11.3 添加常见问题和解决方案
  - [ ] 1.11.4 创建回滚策略文档
  - [ ] 1.11.5 添加模块优先级和检查清单

- [ ] **1.12 团队培训**
  - [ ] 1.12.1 组织架构标准培训会议
  - [ ] 1.12.2 演示工具和工作流程
  - [ ] 1.12.3 分发文档和指南
  - [ ] 1.12.4 收集反馈并调整

**阶段 1 验收标准**：
- ✅ OpenSpec 规范已创建并验证
- ✅ 所有文档已完成并审查
- ✅ Pre-commit hooks 已配置并测试
- ✅ ESLint 架构规则已实现
- ✅ CI/CD 工作流已配置
- ✅ 性能基准已建立
- ✅ 团队已完成培训

---

### 阶段 2：渐进式迁移（第 5-12 周）

#### Week 5-7: 高优先级模块迁移

- [ ] **2.1 迁移 chat 模块**
  - [ ] 2.1.1 分析当前 chat 模块依赖（1天）
  - [ ] 2.1.2 创建 `features/chat/` 结构（1天）
  - [ ] 2.1.3 迁移代码到新结构（2-3天）
  - [ ] 2.1.4 验证和测试（1天）
  - [ ] 2.1.5 清理和文档更新（0.5天）
  - [ ] 2.1.6 提交迁移 PR

- [ ] **2.2 迁移 llm 模块**
  - [ ] 2.2.1 分析当前 llm 模块依赖（1天）
  - [ ] 2.2.2 整合现有的 `features/llm/` 结构（1天）
  - [ ] 2.2.3 迁移剩余代码（2天）
  - [ ] 2.2.4 验证和测试（1天）
  - [ ] 2.2.5 清理和文档更新（0.5天）
  - [ ] 2.2.6 提交迁移 PR

- [ ] **2.3 更新导入引用**
  - [ ] 2.3.1 更新所有引用 chat 模块的代码
  - [ ] 2.3.2 更新所有引用 llm 模块的代码
  - [ ] 2.3.3 运行完整测试套件
  - [ ] 2.3.4 修复导入问题

#### Week 8-10: 中优先级模块迁移

- [ ] **2.4 迁移 agent 模块**
  - [ ] 2.4.1 分析依赖（1天）
  - [ ] 2.4.2 创建结构（1天）
  - [ ] 2.4.3 迁移代码（2-3天）
  - [ ] 2.4.4 验证和测试（1天）
  - [ ] 2.4.5 清理和提交（0.5天）

- [ ] **2.5 迁移 execution 模块**
  - [ ] 2.5.1 分析依赖（1天）
  - [ ] 2.5.2 创建结构（1天）
  - [ ] 2.5.3 迁移代码（2-3天）
  - [ ] 2.5.4 验证和测试（1天）
  - [ ] 2.5.5 清理和提交（0.5天）

- [ ] **2.6 更新导入引用**
  - [ ] 2.6.1 更新 agent 模块引用
  - [ ] 2.6.2 更新 execution 模块引用
  - [ ] 2.6.3 完整测试运行
  - [ ] 2.6.4 修复问题

#### Week 11-12: 低优先级模块迁移

- [ ] **2.7 迁移 fault 模块**
  - [ ] 2.7.1 分析依赖（1天）
  - [ ] 2.7.2 创建结构（1天）
  - [ ] 2.7.3 迁移代码（3天）
  - [ ] 2.7.4 验证和测试（1天）
  - [ ] 2.7.5 清理和提交（0.5天）

- [ ] **2.8 迁移 decision 模块**
  - [ ] 2.8.1 分析依赖（1天）
  - [ ] 2.8.2 创建结构（1天）
  - [ ] 2.8.3 迁移代码（3天）
  - [ ] 2.8.4 验证和测试（1天）
  - [ ] 2.8.5 清理和提交（0.5天）

- [ ] **2.9 迁移 scheduling 模块**
  - [ ] 2.9.1 分析依赖（1天）
  - [ ] 2.9.2 创建结构（1天）
  - [ ] 2.9.3 迁移代码（3-4天）
  - [ ] 2.9.4 验证和测试（1天）
  - [ ] 2.9.5 清理和提交（0.5天）

- [ ] **2.10 迁移 digitalTwin 模块**
  - [ ] 2.10.1 分析依赖（1天）
  - [ ] 2.10.2 创建结构（1天）
  - [ ] 2.10.3 迁移代码（3-4天）
  - [ ] 2.10.4 验证和测试（1天）
  - [ ] 2.10.5 清理和提交（0.5天）

- [ ] **2.11 迁移剩余 stores**
  - [ ] 2.11.1 识别所有剩余 stores
  - [ ] 2.11.2 批量迁移小型 stores
  - [ ] 2.11.3 更新所有引用
  - [ ] 2.11.4 完整测试验证

- [ ] **2.12 迁移剩余 services**
  - [ ] 2.12.1 识别所有剩余 services
  - [ ] 2.12.2 批量迁移小型 services
  - [ ] 2.12.3 更新所有引用
  - [ ] 2.12.4 完整测试验证

**阶段 2 验收标准**：
- ✅ 所有模块已迁移到 `features/` 模式
- ✅ 测试覆盖率 >= 60%（阶段目标）
- ✅ 所有导入已更新
- ✅ 无代码在已弃用目录中

---

### 阶段 3：全面强制执行（第 13-16 周）

#### Week 13: 强制执行收紧

- [ ] **3.1 更新 CI/CD 阈值**
  - [ ] 3.1.1 将覆盖率阈值从 60% 提高到 70%
  - [ ] 3.1.2 将 Bundle 大小警告阈值从 20% 降低到 15%
  - [ ] 3.1.3 将性能回归阈值从 50% 降低到 30%
  - [ ] 3.1.4 更新文档以反映新阈值

- [ ] **3.2 强化架构检查**
  - [ ] 3.2.1 将架构违规从警告提升到错误
  - [ ] 3.2.2 添加更严格的结构验证
  - [ ] 3.2.3 增强错误消息和修复建议

- [ ] **3.3 代码质量提升**
  - [ ] 3.3.1 执行完整的代码审查
  - [ ] 3.3.2 修复剩余的架构违规
  - [ ] 3.3.3 重构复杂函数
  - [ ] 3.3.4 改进错误处理

#### Week 14-15: 性能优化和测试提升

- [ ] **3.4 提升测试覆盖率到 80%**
  - [ ] 3.4.1 分析当前覆盖率缺口
  - [ ] 3.4.2 优先覆盖关键路径
  - [ ] 3.4.3 为未测试的代码添加测试
  - [ ] 3.4.4 修复测试中的 Mock 问题
  - [ ] 3.4.5 验证所有测试通过

- [ ] **3.5 性能优化**
  - [ ] 3.5.1 分析性能基准结果
  - [ ] 3.5.2 优化慢渲染组件
  - [ ] 3.5.3 减少 Bundle 大小
  - [ ] 3.5.4 实现代码分割优化
  - [ ] 3.5.5 修复内存泄漏

- [ ] **3.6 稳定化测试**
  - [ ] 3.6.1 修复 flaky 测试
  - [ ] 3.6.2 优化测试执行时间
  - [ ] 3.6.3 添加缺失的集成测试
  - [ ] 3.6.4 验证 E2E 测试覆盖关键路径

#### Week 16: 最终验证和文档

- [ ] **3.7 最终全面检查**
  - [ ] 3.7.1 运行完整的测试套件
  - [ ] 3.7.2 执行完整的 lint 检查
  - [ ] 3.7.3 验证所有 CI/CD 检查通过
  - [ ] 3.7.4 手动测试关键用户流程
  - [ ] 3.7.5 性能基准验证

- [ ] **3.8 文档完善**
  - [ ] 3.8.1 更新所有文档以反映最终状态
  - [ ] 3.8.2 添加迁移完成摘要
  - [ ] 3.8.3 更新开发指南
  - [ ] 3.8.4 创建架构决策记录（ADR）

- [ ] **3.9 清理已弃用目录**
  - [ ] 3.9.1 删除根目录 `stores/`
  - [ ] 3.9.2 删除根目录 `services/`
  - [ ] 3.9.3 删除根目录 `components/`（已迁移）
  - [ ] 3.9.4 更新 ESLint 规则以完全禁止

- [ ] **3.10 团队交接**
  - [ ] 3.10.1 组织最终培训会议
  - [ ] 3.10.2 演示新的工作流程
  - [ ] 3.10.3 分发最终文档
  - [ ] 3.10.4 收集反馈
  - [ ] 3.10.5 创建维护计划

**阶段 3 验收标准**：
- ✅ 测试覆盖率 >= 80%
- ✅ 所有架构检查通过
- ✅ 已弃用目录已删除
- ✅ 性能基准达标
- ✅ 所有文档完整且最新
- ✅ 团队已完全培训

---

## 🎯 第五部分：成功指标和监控

### 关键绩效指标（KPI）

| 指标 | 基准值 | 目标值 | 当前值 | 状态 |
|------|--------|--------|--------|------|
| **测试覆盖率** | 14% | 80% | - | ⏳ |
| **架构合规率** | ~60% | 100% | - | ⏳ |
| **模块迁移进度** | 0/16 | 16/16 | 0/16 | ⏳ |
| **Bundle 大小** | ~1MB | ≤1MB | ~1MB | ✅ |
| **平均渲染时间** | ~50ms | ≤60ms | ~50ms | ✅ |
| **CI/CD 通过率** | ~70% | ≥95% | - | ⏳ |
| **PR 平均审查时间** | ~2天 | ≤1天 | - | ⏳ |
| **Bug 回归率** | ~5% | ≤2% | - | ⏳ |

### 监控仪表板

**每日更新**：
- 测试覆盖率趋势图
- 架构违规数量
- CI/CD 失败率
- PR 审查队列

**每周更新**：
- 模块迁移进度
- Bundle 大小变化
- 性能基准对比
- 文档完成度

**每月更新**：
- Bug 回归率
- 开发效率指标
- 团队满意度调查

---

## 📦 附录：快速参考

### A. OpenSpec 与文档对应关系

| OpenSpec 需求 | 详细文档章节 |
|---------------|-------------|
| Requirement: Feature Module Organization | ARCHITECTURE_STANDARDS.md §3 |
| Requirement: Test Coverage Threshold | ARCHITECTURE_STANDARDS.md §7 |
| Requirement: Deprecated Directory Enforcement | MIGRATION_GUIDE.md §2-5 |
| Requirement: Performance Baseline | ARCHITECTURE_STANDARDS.md §8 |
| Requirement: Component Structure Standards | ARCHITECTURE_STANDARDS.md §4 |
| Requirement: Zustand Store Organization | ARCHITECTURE_STANDARDS.md §5 |
| Requirement: API Service Layer | ARCHITECTURE_STANDARDS.md §6 |
| Requirement: Internationalization | ARCHITECTURE_STANDARDS.md §10 |

### B. 文件清单

**阶段 1 交付物**：
- `openspec/specs/frontend-architecture/spec.md`
- `frontend/docs/ARCHITECTURE_STANDARDS.md`
- `frontend/docs/MIGRATION_GUIDE.md`
- `frontend/docs/DEVELOPMENT_GUIDE.md`
- `frontend/docs/TEMPLATES/*.md` (5 个模板)
- `.husky/pre-commit`
- `.lintstagedrc`
- `frontend/eslint-rules/architecture-rules.ts`
- `frontend/scripts/check-architecture.js`
- `frontend/config/performance-baselines.json`
- `.github/workflows/frontend-standards.yml`

**阶段 2 交付物**：
- 16 个模块迁移到 `features/`
- 更新的导入引用
- 测试覆盖率提升到 60%+

**阶段 3 交付物**：
- 删除的已弃用目录
- 测试覆盖率提升到 80%+
- 完全强制执行的架构检查
- 性能优化完成
- 最终文档和培训

### C. 联系人

| 角色 | 姓名 | 职责 |
|------|------|------|
| 架构负责人 | TBD | OpenSpec 规范批准 |
| 技术负责人 | TBD | 迁移决策和审查 |
| DevOps 工程师 | TBD | CI/CD 配置和维护 |
| QA 负责人 | TBD | 测试策略和质量保证 |
| 文档负责人 | TBD | 文档编写和维护 |

---

## 总结

本详细计划提供了一个完整的、可执行的方案，用于统一 Grid AutoPilot 前端架构。通过：

1. **OpenSpec 规范** - 定义可验证的架构需求
2. **详细文档** - 提供完整的实施指南和最佳实践
3. **工具支持** - 自动化质量检查和架构合规性验证
4. **渐进式迁移** - 16周分阶段实施，降低风险
5. **全面监控** - 持续跟踪进度和质量指标

该方案确保在维持系统稳定性的同时，逐步实现架构统一，最终达到所有设计目标。

**下一步**：等待用户审查和批准，然后开始执行阶段 1 的任务。
