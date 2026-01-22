/**
 * ProjectSidebar Component
 *
 * Sidebar for project workspace management.
 * Shows project list, documents, memories, and sessions.
 */

import type { ReactNode } from "react";
import { useCallback, useEffect, useState } from "react";
import {
  FolderPlus,
  FileText,
  Brain,
  MessageSquare,
  ChevronDown,
  ChevronRight,
  Trash2,
  Upload,
  RefreshCw,
  Archive,
  Settings,
  X,
} from "lucide-react";
import {
  useProjectStore,
  useCurrentProject,
  useProjects,
  useProjectDocuments,
  useProjectMemories,
  useProjectSessions,
} from "../../stores/projectStore";
import { projectApi } from "../../services/projectApi";
import type { ProjectSummary, ProjectDocument } from "../../stores/projectStore";

// ============================================
// Sub-components
// ============================================

interface CollapsibleSectionProps {
  title: string;
  icon: ReactNode;
  count?: number;
  defaultOpen?: boolean;
  children: ReactNode;
  action?: ReactNode;
}

function CollapsibleSection({
  title,
  icon,
  count,
  defaultOpen = true,
  children,
  action,
}: CollapsibleSectionProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  return (
    <div className="mb-2">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 text-sm font-medium text-grid-text/80 hover:bg-grid-surface/30 rounded-md transition-colors"
      >
        <div className="flex items-center gap-2">
          {isOpen ? (
            <ChevronDown className="w-4 h-4" />
          ) : (
            <ChevronRight className="w-4 h-4" />
          )}
          {icon}
          <span>{title}</span>
          {count !== undefined && (
            <span className="text-xs text-grid-muted bg-grid-surface/50 px-1.5 py-0.5 rounded">
              {count}
            </span>
          )}
        </div>
        {action && (
          <div onClick={(e) => e.stopPropagation()}>{action}</div>
        )}
      </button>
      {isOpen && <div className="pl-4 pr-2 py-1">{children}</div>}
    </div>
  );
}

interface ProjectItemProps {
  project: ProjectSummary;
  isActive: boolean;
  onSelect: () => void;
  onArchive: () => void;
}

function ProjectItem({ project, isActive, onSelect, onArchive }: ProjectItemProps) {
  return (
    <div
      className={`
        group flex items-center gap-2 px-3 py-2 rounded-md cursor-pointer
        transition-colors
        ${isActive
          ? "bg-cyan-500/20 text-cyan-400"
          : "hover:bg-grid-surface/30 text-grid-text/70 hover:text-grid-text"
        }
      `}
      onClick={onSelect}
    >
      <span className="text-lg">{project.icon}</span>
      <div className="flex-1 min-w-0">
        <div className="text-sm font-medium truncate">{project.name}</div>
        <div className="flex gap-2 text-2xs text-grid-muted">
          <span>{project.document_count} 文档</span>
          <span>{project.session_count} 会话</span>
        </div>
      </div>
      <button
        onClick={(e) => {
          e.stopPropagation();
          onArchive();
        }}
        className="opacity-0 group-hover:opacity-100 p-1 hover:bg-grid-surface/50 rounded transition-opacity"
        title="归档项目"
      >
        <Archive className="w-3 h-3" />
      </button>
    </div>
  );
}

interface DocumentItemProps {
  document: ProjectDocument;
  onDelete: () => void;
}

function DocumentItem({ document, onDelete }: DocumentItemProps) {
  const statusColors = {
    pending: "text-yellow-500",
    processing: "text-blue-500",
    completed: "text-green-500",
    failed: "text-red-500",
  };

  const statusLabels = {
    pending: "待处理",
    processing: "处理中",
    completed: "已完成",
    failed: "失败",
  };

  return (
    <div className="group flex items-center gap-2 px-3 py-2 hover:bg-grid-surface/30 rounded-md">
      <FileText className="w-4 h-4 text-grid-muted" />
      <div className="flex-1 min-w-0">
        <div className="text-sm truncate">{document.filename}</div>
        <div className="flex gap-2 text-2xs">
          <span className={statusColors[document.processing_status]}>
            {statusLabels[document.processing_status]}
          </span>
          <span className="text-grid-muted">
            {(document.file_size / 1024).toFixed(1)} KB
          </span>
        </div>
      </div>
      <button
        onClick={(e) => {
          e.stopPropagation();
          onDelete();
        }}
        className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 text-red-400 rounded transition-opacity"
        title="删除文档"
      >
        <Trash2 className="w-3 h-3" />
      </button>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

interface ProjectSidebarProps {
  className?: string;
  onCreateProject?: () => void;
}

export function ProjectSidebar({ className = "", onCreateProject }: ProjectSidebarProps) {
  const projects = useProjects();
  const currentProject = useCurrentProject();
  const documents = useProjectDocuments();
  const memories = useProjectMemories();
  const sessions = useProjectSessions();

  const {
    setProjects,
    setCurrentProject,
    setDocuments,
    setMemories,
    setSessions,
    removeProject,
    removeDocument,
    removeMemory,
    setLoading,
    setError,
    addDocument,
    setUploadProgress,
  } = useProjectStore();

  const [isCreating, setIsCreating] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");

  // Load projects on mount
  useEffect(() => {
    loadProjects();
  }, []);

  // Load project details when project changes
  useEffect(() => {
    if (currentProject) {
      loadProjectDetails(currentProject.id);
    }
  }, [currentProject?.id]);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    try {
      const data = await projectApi.list();
      setProjects(data);
    } catch (error) {
      setError(error instanceof Error ? error.message : "加载项目失败");
    } finally {
      setLoading(false);
    }
  }, [setProjects, setLoading, setError]);

  const loadProjectDetails = useCallback(async (projectId: string) => {
    try {
      const [docs, mems, sess] = await Promise.all([
        projectApi.listDocuments(projectId),
        projectApi.listMemories(projectId),
        projectApi.listSessions(projectId),
      ]);
      setDocuments(docs);
      setMemories(mems);
      setSessions(sess);
    } catch (error) {
      console.error("Failed to load project details:", error);
    }
  }, [setDocuments, setMemories, setSessions]);

  const handleSelectProject = useCallback(async (project: ProjectSummary) => {
    try {
      const fullProject = await projectApi.get(project.id);
      setCurrentProject(fullProject);
    } catch (error) {
      setError(error instanceof Error ? error.message : "加载项目失败");
    }
  }, [setCurrentProject, setError]);

  const handleArchiveProject = useCallback(async (projectId: string) => {
    try {
      await projectApi.archive(projectId);
      removeProject(projectId);
    } catch (error) {
      setError(error instanceof Error ? error.message : "归档项目失败");
    }
  }, [removeProject, setError]);

  const handleCreateProject = useCallback(async () => {
    if (!newProjectName.trim()) return;

    try {
      const project = await projectApi.create({ name: newProjectName });
      setCurrentProject(project);
      await loadProjects();
      setNewProjectName("");
      setIsCreating(false);
    } catch (error) {
      setError(error instanceof Error ? error.message : "创建项目失败");
    }
  }, [newProjectName, setCurrentProject, loadProjects, setError]);

  const handleUploadDocument = useCallback(async (file: File) => {
    if (!currentProject) return;

    try {
      const document = await projectApi.uploadDocument(
        currentProject.id,
        file,
        {
          onProgress: setUploadProgress,
        }
      );
      addDocument(document);
      setUploadProgress(0);
    } catch (error) {
      setError(error instanceof Error ? error.message : "上传文档失败");
      setUploadProgress(0);
    }
  }, [currentProject, addDocument, setUploadProgress, setError]);

  const handleDeleteDocument = useCallback(async (documentId: string) => {
    if (!currentProject) return;

    try {
      await projectApi.deleteDocument(currentProject.id, documentId);
      removeDocument(documentId);
    } catch (error) {
      setError(error instanceof Error ? error.message : "删除文档失败");
    }
  }, [currentProject, removeDocument, setError]);

  const handleDeleteMemory = useCallback(async (memoryId: string) => {
    if (!currentProject) return;

    try {
      await projectApi.deleteMemory(currentProject.id, memoryId);
      removeMemory(memoryId);
    } catch (error) {
      setError(error instanceof Error ? error.message : "删除记忆失败");
    }
  }, [currentProject, removeMemory, setError]);

  // File input ref for upload
  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      handleUploadDocument(file);
    }
    e.target.value = ""; // Reset input
  }, [handleUploadDocument]);

  return (
    <div className={`flex flex-col h-full bg-grid-bg border-r border-grid-border ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-grid-border">
        <h2 className="font-semibold text-grid-text">项目工作空间</h2>
        <button
          onClick={() => onCreateProject?.() || setIsCreating(true)}
          className="p-1.5 hover:bg-grid-surface/30 rounded-md transition-colors"
          title="新建项目"
        >
          <FolderPlus className="w-5 h-5 text-cyan-400" />
        </button>
      </div>

      {/* Create Project Form */}
      {isCreating && (
        <div className="px-4 py-3 border-b border-grid-border bg-grid-surface/20">
          <div className="flex gap-2">
            <input
              type="text"
              value={newProjectName}
              onChange={(e) => setNewProjectName(e.target.value)}
              placeholder="项目名称"
              className="flex-1 px-3 py-1.5 text-sm bg-grid-surface/30 border border-grid-border rounded-md focus:outline-none focus:border-cyan-500"
              autoFocus
              onKeyDown={(e) => {
                if (e.key === "Enter") handleCreateProject();
                if (e.key === "Escape") setIsCreating(false);
              }}
            />
            <button
              onClick={handleCreateProject}
              className="px-3 py-1.5 bg-cyan-500/20 text-cyan-400 rounded-md hover:bg-cyan-500/30 transition-colors"
            >
              创建
            </button>
            <button
              onClick={() => setIsCreating(false)}
              className="p-1.5 hover:bg-grid-surface/30 rounded-md"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-y-auto">
        {/* Projects Section */}
        <CollapsibleSection
          title="项目"
          icon={<FolderPlus className="w-4 h-4" />}
          count={projects.length}
          action={
            <button
              onClick={loadProjects}
              className="p-1 hover:bg-grid-surface/50 rounded"
              title="刷新"
            >
              <RefreshCw className="w-3 h-3" />
            </button>
          }
        >
          {projects.length === 0 ? (
            <div className="text-sm text-grid-muted px-3 py-2">
              暂无项目，点击 + 创建
            </div>
          ) : (
            <div className="space-y-1">
              {projects.map((project) => (
                <ProjectItem
                  key={project.id}
                  project={project}
                  isActive={currentProject?.id === project.id}
                  onSelect={() => handleSelectProject(project)}
                  onArchive={() => handleArchiveProject(project.id)}
                />
              ))}
            </div>
          )}
        </CollapsibleSection>

        {/* Documents Section (only when project selected) */}
        {currentProject && (
          <>
            <CollapsibleSection
              title="文档"
              icon={<FileText className="w-4 h-4" />}
              count={documents.length}
              action={
                <label className="p-1 hover:bg-grid-surface/50 rounded cursor-pointer">
                  <Upload className="w-3 h-3" />
                  <input
                    type="file"
                    className="hidden"
                    onChange={handleFileSelect}
                    accept=".pdf,.doc,.docx,.xlsx,.xls,.csv,.json,.txt,.md,.dxf,.svg"
                  />
                </label>
              }
            >
              {documents.length === 0 ? (
                <div className="text-sm text-grid-muted px-3 py-2">
                  暂无文档，点击上传
                </div>
              ) : (
                <div className="space-y-1">
                  {documents.map((doc) => (
                    <DocumentItem
                      key={doc.id}
                      document={doc}
                      onDelete={() => handleDeleteDocument(doc.id)}
                    />
                  ))}
                </div>
              )}
            </CollapsibleSection>

            <CollapsibleSection
              title="记忆"
              icon={<Brain className="w-4 h-4" />}
              count={memories.length}
              defaultOpen={false}
            >
              {memories.length === 0 ? (
                <div className="text-sm text-grid-muted px-3 py-2">
                  暂无记忆
                </div>
              ) : (
                <div className="space-y-1">
                  {memories.map((memory) => (
                    <div
                      key={memory.id}
                      className="group flex items-start gap-2 px-3 py-2 hover:bg-grid-surface/30 rounded-md"
                    >
                      <div className="flex-1 min-w-0">
                        <div className="text-sm truncate">{memory.content}</div>
                        <div className="text-2xs text-grid-muted">
                          {memory.memory_type}
                        </div>
                      </div>
                      <button
                        onClick={() => handleDeleteMemory(memory.id)}
                        className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 text-red-400 rounded"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </CollapsibleSection>

            <CollapsibleSection
              title="会话"
              icon={<MessageSquare className="w-4 h-4" />}
              count={sessions.length}
              defaultOpen={false}
            >
              {sessions.length === 0 ? (
                <div className="text-sm text-grid-muted px-3 py-2">
                  暂无会话
                </div>
              ) : (
                <div className="space-y-1">
                  {sessions.map((session) => (
                    <div
                      key={session.id}
                      className="px-3 py-2 hover:bg-grid-surface/30 rounded-md cursor-pointer"
                    >
                      <div className="text-sm truncate">{session.title}</div>
                      <div className="text-2xs text-grid-muted">
                        {new Date(session.updated_at).toLocaleDateString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CollapsibleSection>
          </>
        )}
      </div>

      {/* Footer */}
      {currentProject && (
        <div className="px-4 py-3 border-t border-grid-border">
          <div className="flex items-center gap-2">
            <span className="text-lg">{currentProject.icon}</span>
            <div className="flex-1 min-w-0">
              <div className="text-sm font-medium truncate">
                {currentProject.name}
              </div>
            </div>
            <button
              className="p-1.5 hover:bg-grid-surface/30 rounded-md"
              title="项目设置"
            >
              <Settings className="w-4 h-4 text-grid-muted" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default ProjectSidebar;
