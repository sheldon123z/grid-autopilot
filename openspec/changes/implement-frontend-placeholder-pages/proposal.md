# Change: Implement Frontend Placeholder Pages Redesign & i18n

## Why

The 11 placeholder pages in the frontend (GMCP, ISDP, FCDS modules) have basic layouts that lack visual hierarchy, have cramped designs, and don't support proper internationalization. This change will improve UX through better layouts and add complete i18n support.

## What Changes

- Create shared UI components (PageHeader, StatCard, FilterBar, EmptyState, LoadingState)
- Redesign all 11 placeholder pages with improved layouts and visual hierarchy
- Implement complete i18n support with translation files for zh-CN and en-US
- Add page-specific translations for all UI text, labels, and messages

## Impact

- Affected specs: frontend-pages (new capability)
- Affected code:
  - `frontend/src/components/ui/` - New shared components
  - `frontend/src/pages/gmcp/` - 4 pages (TimeSeriesAnalyzer, TopologyViewer, KnowledgeGraphExplorer, ConsistencyChecker)
  - `frontend/src/pages/isdp/` - 4 pages (SchedulingPanel, RetrievalSearch, RiskAssessment, TicketManager)
  - `frontend/src/pages/fcds/` - 3 pages (DiagnosisPanel, SituationAwareness, DecisionCenter)
  - `frontend/src/locales/` - Translation files
  - `frontend/src/hooks/useTranslation.ts` - i18n hook
