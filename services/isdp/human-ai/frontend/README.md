# Grid AutoPilot - 人机协同界面

电网自主巡航系统的人机协同前端界面。

## 技术栈

- **框架**: React 18 + TypeScript
- **构建**: Vite
- **样式**: Tailwind CSS
- **动画**: Framer Motion
- **图表**: Recharts
- **状态**: Zustand

## 功能模块

### 1. 调度任务管理 (TaskQueue)
- 任务列表展示与筛选
- 任务详情查看
- 待审批任务批准/驳回
- AI置信度和风险等级展示

### 2. 故障诊断面板 (FaultPanel)
- 实时故障展示
- 根因分析结果
- 建议处置措施
- 影响范围可视化

### 3. Agent监控 (AgentMonitor)
- 实时Agent状态追踪
- 工具调用日志
- 执行进度展示
- 多Agent并行监控

### 4. 决策解释 (DecisionExplainer)
- AI推理链路可视化
- 决策因素权重分析
- 备选方案对比
- 用户反馈机制

## 快速开始

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

## 设计风格

采用"电力控制室"美学风格：
- 深色主题 (#0a0e14)
- 电路板纹理背景
- 电力蓝/青色高亮 (#00d4ff)
- 工业化等宽字体 (JetBrains Mono, Fira Code)

## 目录结构

```
frontend/
├── src/
│   ├── components/     # React组件
│   ├── hooks/          # 自定义Hooks
│   ├── types/          # TypeScript类型
│   ├── utils/          # 工具函数
│   └── styles/         # 全局样式
├── public/             # 静态资源
└── package.json
```
