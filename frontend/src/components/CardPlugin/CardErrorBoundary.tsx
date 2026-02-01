/**
 * CardErrorBoundary
 *
 * Error boundary for card rendering.
 * Falls back to GenericCard when a plugin component throws.
 *
 * Design System: Electric Control Room v3.0
 */

import { Component, ErrorInfo, ReactNode } from "react";
import { Card } from "./types";
import { GenericCard } from "./GenericCard";

interface Props {
  children: ReactNode;
  card: Card;
  className?: string;
}

interface State {
  hasError: boolean;
  error?: Error;
}

/**
 * Error boundary for card rendering
 * Falls back to GenericCard when a plugin component throws
 */
export class CardErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error(
      `[CardErrorBoundary] Error rendering card type "${this.props.card.card_type}":`,
      error,
      errorInfo
    );
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className={this.props.className}>
          <div className="p-4 border border-grid-danger/50 rounded-lg bg-grid-danger/10 shadow-[0_0_15px_rgba(255,55,90,0.15)]">
            <p className="text-sm text-grid-danger font-mono mb-2">
              Error rendering card: {this.props.card.card_type}
            </p>
            {this.state.error && (
              <p className="text-xs text-grid-danger/70 font-mono mb-3">
                {this.state.error.message}
              </p>
            )}
            <GenericCard card={this.props.card} />
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default CardErrorBoundary;
