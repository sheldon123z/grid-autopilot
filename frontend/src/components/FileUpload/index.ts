/**
 * FileUpload Components
 *
 * File upload zone and preview components.
 */

export { FileUploadZone } from "./FileUploadZone";
export { FilePreview } from "./FilePreview";

export type {
  FileCategory,
  SupportedFileType,
  UploadState,
  UploadFile,
  FileUploadZoneProps,
  FilePreviewProps,
} from "./types";

export {
  SUPPORTED_FILE_TYPES,
  getAcceptString,
  getFileCategory,
  validateFile,
} from "./types";
