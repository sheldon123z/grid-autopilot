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
  PlatformChatProvider,
} from "./components/Chat";

// GMCP Pages
import { DataSourceManager } from "./pages/gmcp/DataSourceManager";
import { DigitalTwin } from "./pages/gmcp/DigitalTwin";
import { GMCPAIAssistant } from "./pages/gmcp/AIAssistant";
import { TimeSeriesAnalyzer } from "./pages/gmcp/TimeSeriesAnalyzer";
import { TopologyViewer } from "./pages/gmcp/TopologyViewer";
import { KnowledgeGraphExplorer } from "./pages/gmcp/KnowledgeGraphExplorer";
import { ConsistencyChecker } from "./pages/gmcp/ConsistencyChecker";

// ISDP Pages
import { LLMAssistant } from "./pages/isdp/LLMAssistant";
import { TaskGraph } from "./pages/isdp/TaskGraph";
import { ComplianceDashboard } from "./pages/isdp/ComplianceDashboard";
import { ExecutionCenter } from "./pages/isdp/ExecutionCenter";
import { SchedulingPanel } from "./pages/isdp/SchedulingPanel";
import { RetrievalSearch } from "./pages/isdp/RetrievalSearch";
import { RiskAssessment } from "./pages/isdp/RiskAssessment";
import { TicketManager } from "./pages/isdp/TicketManager";

// FCDS Pages
import { AlarmCenter } from "./pages/fcds/AlarmCenter";
import { FCDSAIAssistant } from "./pages/fcds/AIAssistant";
import { DiagnosisPanel } from "./pages/fcds/DiagnosisPanel";
import { SituationAwareness } from "./pages/fcds/SituationAwareness";
import { DecisionCenter } from "./pages/fcds/DecisionCenter";

// Help Page
import { HelpPage } from "./pages/HelpPage";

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

// ============================================
// App Component
// ============================================

export default function App() {
  return (
    <BrowserRouter>
      <ChatProvider>
        <PlatformChatProvider enabledPlatforms={["gmcp", "fcds"]}>
          <Routes>
            <Route path="/" element={<Layout />}>
              {/* Dashboard */}
              <Route index element={<Dashboard />} />

              {/* GMCP Routes */}
              <Route path="gmcp">
                <Route index element={<Navigate to="ai-assistant" replace />} />
                <Route path="ai-assistant" element={<GMCPAIAssistant />} />
                <Route path="data-sources" element={<DataSourceManager />} />
                <Route path="time-series" element={<TimeSeriesAnalyzer />} />
                <Route path="topology" element={<TopologyViewer />} />
                <Route path="knowledge" element={<KnowledgeGraphExplorer />} />
                <Route path="consistency" element={<ConsistencyChecker />} />
                <Route path="digital-twin" element={<DigitalTwin />} />
              </Route>

              {/* ISDP Routes */}
              <Route path="isdp">
                <Route index element={<Navigate to="llm-assistant" replace />} />
                <Route path="llm-assistant" element={<LLMAssistant />} />
                <Route path="task-graph" element={<TaskGraph />} />
                <Route path="executions" element={<ExecutionCenter />} />
                <Route path="scheduling" element={<SchedulingPanel />} />
                <Route path="retrieval" element={<RetrievalSearch />} />
                <Route path="risk" element={<RiskAssessment />} />
                <Route path="tickets" element={<TicketManager />} />
                <Route path="compliance" element={<ComplianceDashboard />} />
              </Route>

              {/* FCDS Routes */}
              <Route path="fcds">
                <Route index element={<Navigate to="ai-assistant" replace />} />
                <Route path="ai-assistant" element={<FCDSAIAssistant />} />
                <Route path="alarms" element={<AlarmCenter />} />
                <Route path="diagnosis" element={<DiagnosisPanel />} />
                <Route path="situation" element={<SituationAwareness />} />
                <Route path="decision" element={<DecisionCenter />} />
              </Route>

              {/* Help & Documentation */}
              <Route path="help" element={<HelpPage />} />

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
        </PlatformChatProvider>
      </ChatProvider>
    </BrowserRouter>
  );
}
