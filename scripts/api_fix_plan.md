# 前后端API不一致修复计划

## 问题分析

### 关键发现

根据API对比分析，发现以下关键问题：

#### 1. 测试文件中的方法不匹配（优先级：P0）
测试文件大量使用了GET方法，但后端使用POST：
- `GET /api/v1/auth/login` → 应该是 `POST`
- `GET /api/v1/auth/logout` → 应该是 `POST`
- `GET /api/v1/auth/refresh` → 应该是 `POST`

#### 2. 未实现的后端服务（优先级：P1）
前端代码调用了大量未实现的服务：
- GMCP data-ingestion API
- GMCP time-series API
- GMCP topology API
- GMCP knowledge API
- GMCP consistency API
- ISDP scheduling API
- ISDP risk API
- ISDP ticket API
- FCDS alarm API
- FCDS diagnosis API
- FCDS decision API

#### 3. User Management端点不匹配（优先级：P0）
前端调用的某些端点后端未实现：
- `GET /api/v1/organizations` - 后端没有
- `GET /api/v1/organizations/{id}` - 后端没有
- 用户管理部分端点需要实现

## 修复优先级

### 第一阶段：修复User Management服务（最成熟）

#### 1.1 修复测试文件中的HTTP方法不匹配
- `frontend/src/api/__tests__/authApi.test.ts`
- `frontend/src/api/__tests__/orgApi.test.ts`
- `frontend/src/api/__tests__/roleApi.test.ts`
- `frontend/src/api/__tests__/userApi.test.ts`

#### 1.2 实现缺失的User Management后端端点
- Organizations: GET (list), GET (detail), PUT, DELETE
- 用户端点的补充

### 第二阶段：移除/标记未实现服务的代码

#### 2.1 添加服务可用性检查
- 在调用未实现API前检查服务是否可用
- 添加优雅的错误处理

#### 2.2 更新API客户端
- 添加注释说明哪些服务未实现
- 返回mock数据或提示用户

### 第三阶段：补充测试覆盖

- 为实际实现的端点添加集成测试
- 确保前后端契约一致

## 执行计划

立即开始修复User Management服务的问题，因为这是最成熟且最重要的服务。
