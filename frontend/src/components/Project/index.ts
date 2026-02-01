/**
 * Project Components
 *
 * Components for project workspace management.
 */

export { ProjectSidebar } from "./ProjectSidebar";

// Re-export types and store hooks
export type {
  Project,
  ProjectSummary,
  ProjectDocument,
  ProjectMemory,
  ProjectSession,
  ProjectSettings,
  ContentStrategy,
  ProcessingStatus,
  MemoryType,
} from "../../stores/projectStore";

export {
  useProjectStore,
  useCurrentProject,
  useProjects,
  useProjectDocuments,
  useProjectMemories,
  useProjectSessions,
  useProjectLoading,
  useProjectError,
  useProjectSidebar,
} from "../../stores/projectStore";
