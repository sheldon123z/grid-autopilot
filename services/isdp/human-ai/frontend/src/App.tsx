// ============================================
// Grid AutoPilot - Application Entry
// ============================================

import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Layout } from "./components/layout";
import { Dashboard } from "./pages/Dashboard";
import {
  ChatProvider,
  ChatToggleButton,
  CursorAssistant,
  GlobalChatSidebar,
  QuickChatDialog,
  TextSelectionPopover,
} from "./components/Chat";

// GMCP Pages
import { DataSourceManager } from "./pages/gmcp/DataSourceManager";

// ISDP Pages
import { LLMAssistant } from "./pages/isdp/LLMAssistant";

// FCDS Pages
import { AlarmCenter } from "./pages/fcds/AlarmCenter";

import "./styles/globals.css";

// ============================================
// Placeholder Pages (to be implemented)
// ============================================

function PlaceholderPage({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-[60vh] text-center">
      <div className="w-16 h-16 rounded-2xl bg-grid-panel flex items-center justify-center mb-6">
        <span className="text-2xl">🚧</span>
      </div>
      <h1 className="text-2xl font-display font-bold text-grid-text mb-2">{title}</h1>
      <p className="text-grid-muted max-w-md">{description}</p>
    </div>
  );
}

// GMCP Placeholder Pages
const TimeSeriesAnalyzer = () => (
  <PlaceholderPage
    title="时序分析"
    description="时序数据可视化、异常检测、特征提取分析页面"
  />
);

const TopologyViewer = () => (
  <PlaceholderPage
    title="拓扑可视化"
    description="电网拓扑图展示、GNN嵌入可视化、链路预测"
  />
);

const KnowledgeGraphExplorer = () => (
  <PlaceholderPage
    title="知识图谱浏览器"
    description="Neo4j知识图谱交互式浏览、Cypher查询界面"
  />
);

const ConsistencyChecker = () => (
  <PlaceholderPage
    title="图实校验"
    description="模型与实际状态一致性校验结果、差异报告"
  />
);

// ISDP Placeholder Pages
const SchedulingPanel = () => (
  <PlaceholderPage
    title="调度计划"
    description="调度任务列表、约束验证、Agent会话交互"
  />
);

const RetrievalSearch = () => (
  <PlaceholderPage
    title="知识检索"
    description="RAG检索界面、向量搜索、知识问答"
  />
);

const RiskAssessment = () => (
  <PlaceholderPage
    title="风险评估"
    description="潮流计算可视化、N-1分析、风险热力图"
  />
);

const TicketManager = () => (
  <PlaceholderPage
    title="票据管理"
    description="票据生成、模板编辑、验证反馈"
  />
);

// FCDS Placeholder Pages
const DiagnosisPanel = () => (
  <PlaceholderPage
    title="故障诊断"
    description="故障诊断结果、定位可视化、历史追踪"
  />
);

const SituationAwareness = () => (
  <PlaceholderPage
    title="态势感知"
    description="全网态势概览、ST-GNN预测、风险区域标注"
  />
);

const DecisionCenter = () => (
  <PlaceholderPage
    title="处置决策"
    description="MAPPO决策展示、决策解释、执行监控"
  />
);

// ============================================
// App Component
// ============================================

export default function App() {
  return (
    <BrowserRouter>
      <ChatProvider>
        <Routes>
          <Route path="/" element={<Layout />}>
            {/* Dashboard */}
            <Route index element={<Dashboard />} />

            {/* GMCP Routes */}
            <Route path="gmcp">
              <Route index element={<Navigate to="data-sources" replace />} />
              <Route path="data-sources" element={<DataSourceManager />} />
              <Route path="time-series" element={<TimeSeriesAnalyzer />} />
              <Route path="topology" element={<TopologyViewer />} />
              <Route path="knowledge" element={<KnowledgeGraphExplorer />} />
              <Route path="consistency" element={<ConsistencyChecker />} />
            </Route>

            {/* ISDP Routes */}
            <Route path="isdp">
              <Route index element={<Navigate to="llm-assistant" replace />} />
              <Route path="llm-assistant" element={<LLMAssistant />} />
              <Route path="scheduling" element={<SchedulingPanel />} />
              <Route path="retrieval" element={<RetrievalSearch />} />
              <Route path="risk" element={<RiskAssessment />} />
              <Route path="tickets" element={<TicketManager />} />
            </Route>

            {/* FCDS Routes */}
            <Route path="fcds">
              <Route index element={<Navigate to="alarms" replace />} />
              <Route path="alarms" element={<AlarmCenter />} />
              <Route path="diagnosis" element={<DiagnosisPanel />} />
              <Route path="situation" element={<SituationAwareness />} />
              <Route path="decision" element={<DecisionCenter />} />
            </Route>

            {/* 404 */}
            <Route
              path="*"
              element={
                <PlaceholderPage
                  title="页面未找到"
                  description="您访问的页面不存在，请检查URL或返回首页"
                />
              }
            />
          </Route>
        </Routes>

        {/* Global Chat UI */}
        <GlobalChatSidebar />
        <ChatToggleButton />
        <TextSelectionPopover />
        <CursorAssistant />
        <QuickChatDialog />
      </ChatProvider>
    </BrowserRouter>
  );
}
