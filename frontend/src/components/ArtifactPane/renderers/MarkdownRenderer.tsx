/**
 * MarkdownRenderer Component
 *
 * Renders Markdown content with basic formatting support.
 */

import type { Artifact, MarkdownArtifactData } from "../../../stores/artifactStore";

interface MarkdownRendererProps {
  artifact: Artifact;
}

/**
 * Simple markdown to HTML converter
 * For production, use a library like react-markdown or marked
 */
function parseMarkdown(markdown: string): string {
  let html = markdown
    // Escape HTML
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    // Headers
    .replace(/^### (.*$)/gm, '<h3 class="text-lg font-semibold text-grid-text mt-4 mb-2">$1</h3>')
    .replace(/^## (.*$)/gm, '<h2 class="text-xl font-semibold text-grid-text mt-4 mb-2">$1</h2>')
    .replace(/^# (.*$)/gm, '<h1 class="text-2xl font-bold text-grid-text mt-4 mb-2">$1</h1>')
    // Bold
    .replace(/\*\*(.*?)\*\*/g, '<strong class="font-semibold text-grid-text">$1</strong>')
    // Italic
    .replace(/\*(.*?)\*/g, '<em class="italic">$1</em>')
    // Inline code
    .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 bg-grid-surface/50 rounded text-cyan-400 font-mono text-sm">$1</code>')
    // Code blocks
    .replace(/```(\w*)\n([\s\S]*?)```/g, (_, _lang, code) =>
      `<pre class="p-4 bg-grid-surface/30 rounded-lg overflow-auto my-3"><code class="text-sm font-mono text-grid-text">${code.trim()}</code></pre>`
    )
    // Blockquotes
    .replace(/^> (.*$)/gm, '<blockquote class="border-l-2 border-cyan-500/50 pl-4 my-2 text-grid-muted italic">$1</blockquote>')
    // Horizontal rule
    .replace(/^---$/gm, '<hr class="my-4 border-grid-border" />')
    // Unordered lists
    .replace(/^\* (.*$)/gm, '<li class="ml-4 list-disc">$1</li>')
    .replace(/^- (.*$)/gm, '<li class="ml-4 list-disc">$1</li>')
    // Ordered lists
    .replace(/^\d+\. (.*$)/gm, '<li class="ml-4 list-decimal">$1</li>')
    // Links
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" class="text-cyan-400 hover:underline" target="_blank" rel="noopener">$1</a>')
    // Line breaks
    .replace(/\n\n/g, '</p><p class="my-2 text-grid-text">')
    .replace(/\n/g, '<br />');

  // Wrap in paragraph
  html = `<p class="my-2 text-grid-text">${html}</p>`;

  // Clean up empty paragraphs
  html = html.replace(/<p class="my-2 text-grid-text"><\/p>/g, '');

  return html;
}

/**
 * MarkdownRenderer
 */
export function MarkdownRenderer({ artifact }: MarkdownRendererProps) {
  const data = artifact.data as MarkdownArtifactData;
  const html = parseMarkdown(data.content);

  return (
    <div
      className="prose prose-invert max-w-none"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

export default MarkdownRenderer;
