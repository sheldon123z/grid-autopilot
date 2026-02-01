/**
 * Type declaration for mermaid library (optional dependency)
 *
 * This declares the mermaid module as optional to avoid TypeScript errors
 * when the library is not installed. The actual mermaid library will be
 * dynamically imported at runtime if available.
 */

declare module "mermaid" {
  interface MermaidConfig {
    startOnLoad?: boolean;
    theme?: string;
    securityLevel?: string;
    fontFamily?: string;
    [key: string]: unknown;
  }

  interface RenderResult {
    svg: string;
    bindFunctions?: (element: Element) => void;
  }

  interface MermaidAPI {
    initialize: (config: MermaidConfig) => void;
    parse: (text: string) => Promise<boolean>;
    render: (id: string, text: string) => Promise<RenderResult>;
    run: (options?: { querySelector?: string }) => Promise<void>;
  }

  const mermaid: MermaidAPI;
  export default mermaid;
}
