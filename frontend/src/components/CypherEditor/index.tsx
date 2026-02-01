/**
 * CypherEditor Component
 *
 * An async-loading Monaco Editor configured for Cypher query language.
 * Uses React.lazy for bundle splitting and deferred loading.
 */

import { Suspense, lazy, memo, useCallback, useState } from 'react';
import type { Monaco } from '@monaco-editor/react';
import type { editor } from 'monaco-editor';

// ============================================
// Types
// ============================================

export interface CypherEditorProps {
  /** Current value of the editor */
  value: string;
  /** Callback when value changes */
  onChange?: (value: string) => void;
  /** Height of the editor (default: '180px') */
  height?: string | number;
  /** Whether the editor is read-only */
  readOnly?: boolean;
  /** Placeholder text when empty */
  placeholder?: string;
  /** Additional CSS classes */
  className?: string;
  /** Called when editor is mounted */
  onMount?: (editor: editor.IStandaloneCodeEditor, monaco: Monaco) => void;
}

// ============================================
// Lazy-loaded Monaco Editor
// ============================================

// Lazy load the Monaco Editor component
const MonacoEditor = lazy(() =>
  import('@monaco-editor/react').then((module) => ({
    default: module.default,
  }))
);

// Lazy load the Cypher language registration
const loadCypherLanguage = () =>
  import('./cypher-language').then((module) => module.registerCypherLanguage);

// ============================================
// Loading Skeleton
// ============================================

function EditorSkeleton({ height }: { height: string | number }) {
  const heightStyle = typeof height === 'number' ? `${height}px` : height;

  return (
    <div
      className="relative overflow-hidden bg-[#1e1e1e] rounded-lg"
      style={{ height: heightStyle }}
    >
      {/* Shimmer effect */}
      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent animate-shimmer" />

      {/* Fake line numbers */}
      <div className="absolute left-0 top-0 bottom-0 w-10 bg-[#1e1e1e] border-r border-white/10">
        <div className="flex flex-col gap-1 p-2">
          {[1, 2, 3, 4, 5].map((n) => (
            <div
              key={n}
              className="w-4 h-3 bg-white/10 rounded"
              style={{ opacity: 1 - n * 0.15 }}
            />
          ))}
        </div>
      </div>

      {/* Fake code lines */}
      <div className="absolute left-12 top-0 right-0 p-3">
        <div className="flex flex-col gap-2">
          <div className="flex gap-2">
            <div className="w-16 h-3 bg-[#569cd6]/30 rounded" />
            <div className="w-8 h-3 bg-white/20 rounded" />
            <div className="w-12 h-3 bg-[#4ec9b0]/30 rounded" />
          </div>
          <div className="flex gap-2">
            <div className="w-14 h-3 bg-[#569cd6]/30 rounded" />
            <div className="w-20 h-3 bg-white/20 rounded" />
          </div>
          <div className="flex gap-2">
            <div className="w-10 h-3 bg-[#569cd6]/30 rounded" />
            <div className="w-6 h-3 bg-white/20 rounded" />
          </div>
        </div>
      </div>

      {/* Loading indicator */}
      <div className="absolute inset-0 flex items-center justify-center">
        <div className="flex items-center gap-2 px-4 py-2 rounded-lg bg-black/60 backdrop-blur-sm">
          <div className="w-4 h-4 border-2 border-grid-accent/30 border-t-grid-accent rounded-full animate-spin" />
          <span className="text-sm text-grid-muted">加载编辑器...</span>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Editor Core Component
// ============================================

const CypherEditorCore = memo(function CypherEditorCore({
  value,
  onChange,
  height = '180px',
  readOnly = false,
  onMount,
}: CypherEditorProps) {
  const [isLanguageLoaded, setIsLanguageLoaded] = useState(false);

  const handleBeforeMount = useCallback(async (monaco: Monaco) => {
    // Async load and register Cypher language
    const registerCypher = await loadCypherLanguage();
    registerCypher(monaco);
    setIsLanguageLoaded(true);
  }, []);

  const handleMount = useCallback(
    (editor: editor.IStandaloneCodeEditor, monaco: Monaco) => {
      onMount?.(editor, monaco);
    },
    [onMount]
  );

  const handleChange = useCallback(
    (newValue: string | undefined) => {
      onChange?.(newValue || '');
    },
    [onChange]
  );

  const heightStyle = typeof height === 'number' ? `${height}px` : height;

  return (
    <div style={{ height: heightStyle }}>
      <MonacoEditor
        height="100%"
        language={isLanguageLoaded ? 'cypher' : 'plaintext'}
        value={value}
        onChange={handleChange}
        beforeMount={handleBeforeMount}
        onMount={handleMount}
        theme="vs-dark"
        options={{
          minimap: { enabled: false },
          fontSize: 13,
          fontFamily: "'JetBrains Mono', monospace",
          lineNumbers: 'on',
          scrollBeyondLastLine: false,
          wordWrap: 'on',
          padding: { top: 12 },
          quickSuggestions: true,
          suggestOnTriggerCharacters: true,
          readOnly,
          automaticLayout: true,
          tabSize: 2,
          renderLineHighlight: 'line',
          cursorBlinking: 'smooth',
          smoothScrolling: true,
        }}
      />
    </div>
  );
});

// ============================================
// Main Component with Suspense
// ============================================

/**
 * CypherEditor - Async-loading Monaco Editor for Cypher queries
 *
 * @example
 * ```tsx
 * function QueryPanel() {
 *   const [query, setQuery] = useState('MATCH (n) RETURN n LIMIT 10');
 *
 *   return (
 *     <CypherEditor
 *       value={query}
 *       onChange={setQuery}
 *       height={200}
 *     />
 *   );
 * }
 * ```
 */
export const CypherEditor = memo(function CypherEditor(
  props: CypherEditorProps
) {
  const { height = '180px', className = '' } = props;

  return (
    <div className={`overflow-hidden ${className}`}>
      <Suspense fallback={<EditorSkeleton height={height} />}>
        <CypherEditorCore {...props} />
      </Suspense>
    </div>
  );
});

export default CypherEditor;
