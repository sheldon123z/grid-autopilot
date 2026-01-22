/**
 * ArtifactPane Module
 *
 * Exports all ArtifactPane components and types.
 */

export { ArtifactPane } from "./ArtifactPane";
export { ArtifactRenderer } from "./ArtifactRenderer";

// Re-export store hooks for convenience
export {
  useArtifactStore,
  useArtifactPane,
  useChartSelection,
  type Artifact,
  type ArtifactType,
  type ArtifactData,
  type ChartArtifactData,
  type CodeArtifactData,
  type TableArtifactData,
  type JsonArtifactData,
  type MarkdownArtifactData,
  type ImageArtifactData,
  type CustomArtifactData,
  type ChartSelectionEvent,
} from "../../stores/artifactStore";
