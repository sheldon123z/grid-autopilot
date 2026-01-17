/**
 * Type augmentation for framer-motion to fix AnimatePresence JSX return type
 * This addresses the "AnimatePresence cannot be used as a JSX component" error
 * caused by the return type 'Element | undefined' not being a valid JSX element
 */
import "framer-motion";

declare module "framer-motion" {
  export const AnimatePresence: React.FC<{
    children?: React.ReactNode;
    initial?: boolean;
    custom?: unknown;
    onExitComplete?: () => void;
    exitBeforeEnter?: boolean;
    presenceAffectsLayout?: boolean;
    mode?: "sync" | "wait" | "popLayout";
    propagate?: boolean;
  }>;
}
