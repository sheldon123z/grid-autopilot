// ============================================
// Grid AutoPilot - Application Entry
// ============================================

import { Suspense, lazy, ErrorInfo } from "react";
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
import {
  NotificationProvider,
  NotificationToastContainer,
} from "./components/notifications";
import { Spinner } from "./components/ui/LoadingState";
import {
  AIAssistantSkeleton,
  DataSourceManagerSkeleton,
  GenericPageSkeleton,
} from "./components/ui/PageSkeleton";
import { RoutePreloader, Preload3DResources } from "./components/ui/Preload";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import { ErrorFallbackPage } from "./components/ui/ErrorFallbackPage";

// ============================================
// Lazy-loaded Pages for Bundle Optimization
// ============================================

// GMCP Pages - Lazy loaded
const DataSourceManager = lazy(() => import("./pages/gmcp/DataSourceManager").then(m => ({ default: m.DataSourceManager })));
const DigitalTwin = lazy(() => import("./pages/gmcp/DigitalTwin").then(m => ({ default: m.DigitalTwin })));
const GMCPAIAssistant = lazy(() => import("./pages/gmcp/AIAssistant").then(m => ({ default: m.GMCPAIAssistant })));
const TimeSeriesAnalyzer = lazy(() => import("./pages/gmcp/TimeSeriesAnalyzer").then(m => ({ default: m.TimeSeriesAnalyzer })));
const TopologyViewer = lazy(() => import("./pages/gmcp/TopologyViewer").then(m => ({ default: m.TopologyViewer })));
const KnowledgeGraphExplorer = lazy(() => import("./pages/gmcp/KnowledgeGraphExplorer").then(m => ({ default: m.KnowledgeGraphExplorer })));
const ConsistencyChecker = lazy(() => import("./pages/gmcp/ConsistencyChecker").then(m => ({ default: m.ConsistencyChecker })));

// ISDP Pages - Lazy loaded
const LLMAssistant = lazy(() => import("./pages/isdp/LLMAssistant").then(m => ({ default: m.LLMAssistant })));
const TaskGraph = lazy(() => import("./pages/isdp/TaskGraph").then(m => ({ default: m.TaskGraph })));
const ComplianceDashboard = lazy(() => import("./pages/isdp/ComplianceDashboard").then(m => ({ default: m.ComplianceDashboard })));
const ExecutionCenter = lazy(() => import("./pages/isdp/ExecutionCenter").then(m => ({ default: m.ExecutionCenter })));
const SchedulingPanel = lazy(() => import("./pages/isdp/SchedulingPanel").then(m => ({ default: m.SchedulingPanel })));
const RetrievalSearch = lazy(() => import("./pages/isdp/RetrievalSearch").then(m => ({ default: m.RetrievalSearch })));
const RiskAssessment = lazy(() => import("./pages/isdp/RiskAssessment").then(m => ({ default: m.RiskAssessment })));
const TicketManager = lazy(() => import("./pages/isdp/TicketManager").then(m => ({ default: m.TicketManager })));
const KnowledgeQuery = lazy(() => import("./pages/isdp/KnowledgeQuery").then(m => ({ default: m.KnowledgeQuery })));
const KnowledgeManage = lazy(() => import("./pages/isdp/KnowledgeManage").then(m => ({ default: m.KnowledgeManage })));

// FCDS Pages - Lazy loaded
const AlarmCenter = lazy(() => import("./pages/fcds/AlarmCenter").then(m => ({ default: m.AlarmCenter })));
const FCDSAIAssistant = lazy(() => import("./pages/fcds/AIAssistant").then(m => ({ default: m.FCDSAIAssistant })));
const DiagnosisPanel = lazy(() => import("./pages/fcds/DiagnosisPanel").then(m => ({ default: m.DiagnosisPanel })));
const SituationAwareness = lazy(() => import("./pages/fcds/SituationAwareness").then(m => ({ default: m.SituationAwareness })));
const DecisionCenter = lazy(() => import("./pages/fcds/DecisionCenter").then(m => ({ default: m.DecisionCenter })));

// Help Page - Lazy loaded
const HelpPage = lazy(() => import("./pages/HelpPage").then(m => ({ default: m.HelpPage })));

// Auth Pages - Lazy loaded
const LoginPage = lazy(() => import("./pages/auth/LoginPage"));
const RegisterPage = lazy(() => import("./pages/auth/RegisterPage"));
const UsersPage = lazy(() => import("./pages/admin/UsersPage").then(m => ({ default: m.default || m.UsersPage })));
const RolesPage = lazy(() => import("./pages/admin/RolesPage").then(m => ({ default: m.default || m.RolesPage })));
const OrganizationsPage = lazy(() => import("./pages/admin/OrganizationsPage").then(m => ({ default: m.default || m.OrganizationsPage })));
const ProfilePage = lazy(() => import("./pages/profile/ProfilePage").then(m => ({ default: m.default || m.ProfilePage })));
const AuditLogsPage = lazy(() => import("./pages/admin/AuditLogsPage").then(m => ({ default: m.default || m.AuditLogsPage })));

import { AuthGuard, PublicRoute } from "./components/auth/AuthGuard";
import "./styles/globals.css";

// ============================================
// Route Preload Configuration
// ============================================

// Route preload configuration with priorities
// Priority 1: AI Assistants (most frequently accessed)
// Priority 2: GMCP core pages (commonly accessed data pages)
// Priority 3: Heavy visualization pages (loaded last due to large dependencies)
const ROUTE_PRELOADS = [
  // Priority 1: AI Assistants - 最常访问
  { importFn: () => import("./pages/gmcp/AIAssistant"), key: "gmcp-ai" },
  { importFn: () => import("./pages/isdp/LLMAssistant"), key: "isdp-llm" },
  { importFn: () => import("./pages/fcds/AIAssistant"), key: "fcds-ai" },
  // Priority 2: GMCP 核心数据页面 - 提升 DataSourceManager 优先级
  { importFn: () => import("./pages/gmcp/DataSourceManager"), key: "gmcp-data-sources" },
  { importFn: () => import("./pages/gmcp/TimeSeriesAnalyzer"), key: "gmcp-time-series" },
  // Priority 3: 重型可视化页面 (依赖大型库如 Three.js, ECharts)
  { importFn: () => import("./pages/gmcp/KnowledgeGraphExplorer"), key: "gmcp-knowledge" },
  { importFn: () => import("./pages/gmcp/TopologyViewer"), key: "gmcp-topology" },
];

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
// Page Loading Fallback
// ============================================

function PageLoadingFallback() {
  return (
    <div className="flex items-center justify-center h-[60vh]">
      <div className="text-center">
        <Spinner size="lg" />
        <p className="text-grid-muted mt-4">Loading...</p>
      </div>
    </div>
  );
}

// ============================================
// Lazy Route Wrapper with Suspense + ErrorBoundary
// ============================================

/**
 * Route error handler - logs errors and can report to monitoring
 */
function handleRouteError(error: Error, errorInfo: ErrorInfo) {
  console.error('[Route Error]', error);
  console.error('[Route Error Info]', errorInfo);
  // TODO: Report to error monitoring service (e.g., Sentry)
}

/**
 * LazyRoute wraps lazy-loaded components with both ErrorBoundary and Suspense.
 * - ErrorBoundary catches render errors and shows ErrorFallbackPage
 * - Suspense handles loading state while the component is being loaded
 */
function LazyRoute({ element, skeleton }: { element: React.ReactNode; skeleton?: React.ReactNode }) {
  return (
    <ErrorBoundary
      onError={handleRouteError}
      fallback={(error, errorInfo, reset) => (
        <ErrorFallbackPage error={error} errorInfo={errorInfo} onReset={reset} />
      )}
    >
      <Suspense fallback={skeleton || <PageLoadingFallback />}>
        {element}
      </Suspense>
    </ErrorBoundary>
  );
}

// Route-specific lazy wrappers with appropriate skeletons
function AIAssistantRoute({ element }: { element: React.ReactNode }) {
  return <LazyRoute element={element} skeleton={<AIAssistantSkeleton />} />;
}

function DataSourceRoute({ element }: { element: React.ReactNode }) {
  return <LazyRoute element={element} skeleton={<DataSourceManagerSkeleton />} />;
}

function GenericRoute({ element }: { element: React.ReactNode }) {
  return <LazyRoute element={element} skeleton={<GenericPageSkeleton />} />;
}

// ============================================
// App Component
// ============================================

export default function App() {
  return (
    <BrowserRouter>
      <NotificationProvider>
        <ChatProvider>
          <PlatformChatProvider enabledPlatforms={["gmcp", "fcds"]}>
            {/* Preload common routes after initial render */}
            <RoutePreloader routes={ROUTE_PRELOADS} delay={3000} />

          {/* Preload 3D resources when idle (for Digital Twin page) */}
          <Preload3DResources />

          <Routes>
            {/* Public Routes - Not wrapped in Layout */}
            <Route path="/login" element={
              <GenericRoute element={
                <PublicRoute>
                  <LoginPage />
                </PublicRoute>
              } />
            } />
            <Route path="/register" element={
              <GenericRoute element={
                <PublicRoute>
                  <RegisterPage />
                </PublicRoute>
              } />
            } />

            {/* Protected Routes - Wrapped in Layout */}
            <Route path="/" element={<Layout />}>
              {/* Dashboard - Not lazy loaded for fast initial render */}
              <Route index element={
                <AuthGuard>
                  <Dashboard />
                </AuthGuard>
              } />

              {/* GMCP Routes - Lazy loaded */}
              <Route path="gmcp">
                <Route index element={<Navigate to="ai-assistant" replace />} />
                <Route path="ai-assistant" element={<AIAssistantRoute element={<GMCPAIAssistant />} />} />
                <Route path="data-sources" element={<DataSourceRoute element={<DataSourceManager />} />} />
                <Route path="time-series" element={<GenericRoute element={<TimeSeriesAnalyzer />} />} />
                <Route path="topology" element={<GenericRoute element={<TopologyViewer />} />} />
                <Route path="knowledge" element={<GenericRoute element={<KnowledgeGraphExplorer />} />} />
                <Route path="consistency" element={<GenericRoute element={<ConsistencyChecker />} />} />
                <Route path="digital-twin" element={<GenericRoute element={<DigitalTwin />} />} />
              </Route>

              {/* ISDP Routes - Lazy loaded */}
              <Route path="isdp">
                <Route index element={<Navigate to="llm-assistant" replace />} />
                <Route path="llm-assistant" element={<AIAssistantRoute element={<LLMAssistant />} />} />
                <Route path="task-graph" element={<GenericRoute element={<TaskGraph />} />} />
                <Route path="executions" element={<GenericRoute element={<ExecutionCenter />} />} />
                <Route path="scheduling" element={<GenericRoute element={<SchedulingPanel />} />} />
                <Route path="retrieval" element={<GenericRoute element={<RetrievalSearch />} />} />
                <Route path="knowledge-query" element={<GenericRoute element={<KnowledgeQuery />} />} />
                <Route path="knowledge-manage" element={<GenericRoute element={<KnowledgeManage />} />} />
                <Route path="risk" element={<GenericRoute element={<RiskAssessment />} />} />
                <Route path="tickets" element={<GenericRoute element={<TicketManager />} />} />
                <Route path="compliance" element={<GenericRoute element={<ComplianceDashboard />} />} />
              </Route>

              {/* FCDS Routes - Lazy loaded */}
              <Route path="fcds">
                <Route index element={<Navigate to="ai-assistant" replace />} />
                <Route path="ai-assistant" element={<AIAssistantRoute element={<FCDSAIAssistant />} />} />
                <Route path="alarms" element={<GenericRoute element={<AlarmCenter />} />} />
                <Route path="diagnosis" element={<GenericRoute element={<DiagnosisPanel />} />} />
                <Route path="situation" element={<GenericRoute element={<SituationAwareness />} />} />
                <Route path="decision" element={<GenericRoute element={<DecisionCenter />} />} />
              </Route>

              {/* User Profile - Lazy loaded */}
              <Route path="profile" element={
                <GenericRoute element={
                  <AuthGuard>
                    <ProfilePage />
                  </AuthGuard>
                } />
              } />

              {/* Admin Routes - Lazy loaded with permission checks */}
              <Route path="admin">
                <Route path="users" element={
                  <GenericRoute element={
                    <AuthGuard requiredPermissions={['users:read']}>
                      <UsersPage />
                    </AuthGuard>
                  } />
                } />
                <Route path="roles" element={
                  <GenericRoute element={
                    <AuthGuard requiredPermissions={['roles:read']}>
                      <RolesPage />
                    </AuthGuard>
                  } />
                } />
                <Route path="organizations" element={
                  <GenericRoute element={
                    <AuthGuard requiredPermissions={['organizations:read']}>
                      <OrganizationsPage />
                    </AuthGuard>
                  } />
                } />
                <Route path="audit-logs" element={
                  <GenericRoute element={
                    <AuthGuard requiredPermissions={['audit:read']}>
                      <AuditLogsPage />
                    </AuthGuard>
                  } />
                } />
              </Route>

              {/* Help & Documentation - Lazy loaded */}
              <Route path="help" element={<GenericRoute element={<HelpPage />} />} />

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

            {/* Global Notification Toasts */}
            <NotificationToastContainer position="top-right" />
          </PlatformChatProvider>
        </ChatProvider>
      </NotificationProvider>
    </BrowserRouter>
  );
}
