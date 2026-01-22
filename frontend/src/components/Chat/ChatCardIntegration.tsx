/**
 * Chat Card Integration
 *
 * Integrates the CardPlugin system with the Chat interface.
 * Provides utilities for rendering cards and opening artifacts.
 */

import { useCallback, useEffect } from "react";
import {
  CardRenderer,
  registerAllCardPlugins,
  cardPluginRegistry,
} from "../CardPlugin";
import { useArtifactStore, type ArtifactData } from "../../stores/artifactStore";
import type { Card } from "../CardPlugin/types";

// Register all card plugins on module load
let pluginsRegistered = false;
function ensurePluginsRegistered() {
  if (!pluginsRegistered) {
    registerAllCardPlugins();
    pluginsRegistered = true;
  }
}

/**
 * Hook to render cards from message data
 */
export function useChatCardRenderer() {
  const addArtifact = useArtifactStore((s) => s.addArtifact);
  const openArtifact = useArtifactStore((s) => s.openArtifact);

  // Ensure plugins are registered
  useEffect(() => {
    ensurePluginsRegistered();
  }, []);

  // Handle card actions
  const handleCardAction = useCallback(
    (actionId: string, cardId: string, data?: unknown) => {
      // Log action for debugging
      console.info("[ChatCardIntegration] Card action:", { actionId, cardId, data });

      // Handle common actions
      switch (actionId) {
        case "view_chart":
        case "view_artifact":
        case "open_artifact":
          // These actions should trigger artifact opening
          if (data && typeof data === "object") {
            const artifactData = data as ArtifactData;
            const artifactId = addArtifact({
              title: `Artifact from ${cardId}`,
              type: artifactData.type as "chart" | "code" | "table" | "json" | "markdown" | "image" | "custom",
              data: artifactData,
              sourceCardId: cardId,
            });
            openArtifact(artifactId);
          }
          break;

        default:
          // Other actions are handled by the specific card or parent component
          break;
      }
    },
    [addArtifact, openArtifact]
  );

  // Handle artifact open from card
  const handleArtifactOpen = useCallback(
    (artifact: { type: string; title?: string; content: unknown; metadata?: Record<string, unknown> }) => {
      // Map the artifact data to our store format
      let artifactType: "chart" | "code" | "table" | "json" | "markdown" | "image" | "custom" = "json";
      let artifactData: ArtifactData;

      switch (artifact.type) {
        case "chart":
          artifactType = "chart";
          artifactData = {
            type: "chart",
            options: artifact.content as Record<string, unknown>,
            interactive: true,
          };
          break;

        case "code":
          artifactType = "code";
          artifactData = {
            type: "code",
            language: (artifact.metadata?.language as string) || "typescript",
            code: artifact.content as string,
          };
          break;

        case "table":
          artifactType = "table";
          artifactData = {
            type: "table",
            columns: (artifact.metadata?.columns as { key: string; label: string }[]) || [],
            rows: artifact.content as Record<string, unknown>[],
          };
          break;

        case "markdown":
          artifactType = "markdown";
          artifactData = {
            type: "markdown",
            content: artifact.content as string,
          };
          break;

        case "image":
          artifactType = "image";
          artifactData = {
            type: "image",
            src: artifact.content as string,
            alt: artifact.title,
          };
          break;

        default:
          artifactType = "json";
          artifactData = {
            type: "json",
            data: artifact.content,
          };
      }

      const artifactId = addArtifact({
        title: artifact.title || "Artifact",
        type: artifactType,
        data: artifactData,
      });
      openArtifact(artifactId);
    },
    [addArtifact, openArtifact]
  );

  // Render a single card
  const renderCard = useCallback(
    (card: Card, className?: string) => {
      return (
        <CardRenderer
          card={card}
          onAction={handleCardAction}
          onArtifactOpen={handleArtifactOpen}
          className={className}
        />
      );
    },
    [handleCardAction, handleArtifactOpen]
  );

  // Render multiple cards
  const renderCards = useCallback(
    (cards: Card[], className?: string) => {
      return cards.map((card, index) => (
        <div key={card.id || index} className={className}>
          {renderCard(card)}
        </div>
      ));
    },
    [renderCard]
  );

  return {
    renderCard,
    renderCards,
    handleCardAction,
    handleArtifactOpen,
    isPluginRegistered: (cardType: string) => cardPluginRegistry.has(cardType),
  };
}

/**
 * Component to render a card in a message
 */
interface ChatCardProps {
  card: Card;
  className?: string;
}

export function ChatCard({ card, className }: ChatCardProps) {
  const { renderCard } = useChatCardRenderer();
  return renderCard(card, className);
}

/**
 * Component to render multiple cards
 */
interface ChatCardsProps {
  cards: Card[];
  className?: string;
}

export function ChatCards({ cards, className }: ChatCardsProps) {
  const { renderCards } = useChatCardRenderer();
  return <>{renderCards(cards, className)}</>;
}

export default useChatCardRenderer;
