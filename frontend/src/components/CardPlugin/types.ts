import { ComponentType } from "react";

/**
 * Card categories for organizing plugins
 */
export enum CardCategory {
  VISUALIZATION = "visualization",
  BUSINESS = "business",
  SYSTEM = "system",
}

/**
 * Base manifest for all card plugins
 */
export interface CardPluginManifest {
  /** Unique identifier for the card type */
  id: string;
  /** Plugin version following semver */
  version: string;
  /** Display name for the card type */
  name: string;
  /** Optional description of the card's purpose */
  description?: string;
  /** Category for organizing cards */
  category: CardCategory;
  /** Rendering mode: json template or react component */
  mode: "json" | "react";
}

/**
 * JSON-based card plugin using templates
 */
export interface JsonCardPlugin extends CardPluginManifest {
  mode: "json";
  /** JSON schema for validating card data */
  schema?: Record<string, unknown>;
  /** Template component for rendering the card */
  template: ComponentType<CardPluginProps>;
  /** Optional actions available for this card type */
  actions?: CardAction[];
}

/**
 * React component-based card plugin
 */
export interface ReactCardPlugin extends CardPluginManifest {
  mode: "react";
  /** React component for rendering the card */
  component: ComponentType<CardPluginProps>;
  /** Optional schema for data validation */
  schema?: Record<string, unknown>;
}

/**
 * Union type for all card plugin types
 */
export type CardPlugin = JsonCardPlugin | ReactCardPlugin;

/**
 * Props passed to card rendering components
 */
export interface CardPluginProps<T = unknown> {
  /** Unique identifier for this card instance */
  cardId: string;
  /** Card data conforming to the plugin's schema */
  data: T;
  /** Available actions for this card */
  actions?: CardAction[];
  /** Callback when an action is triggered */
  onAction?: (actionId: string, cardId: string, data?: unknown) => void;
  /** Callback to open artifact viewer (optional) */
  onArtifactOpen?: (artifact: ArtifactData) => void;
}

/**
 * Action definition for card interactions
 */
export interface CardAction {
  /** Unique identifier for the action */
  id: string;
  /** Display label for the action button */
  label: string;
  /** Optional icon name from lucide-react */
  icon?: string;
  /** Visual style of the action button */
  style?: "default" | "primary" | "danger" | "ghost";
  /** Whether to show a confirmation dialog */
  confirm?: {
    title: string;
    description: string;
  };
  /** Agent action to trigger when clicked */
  agentAction?: {
    type: string;
    payload?: Record<string, unknown>;
  };
}

/**
 * Data structure for artifacts (charts, files, etc.)
 */
export interface ArtifactData {
  /** Artifact type identifier */
  type: string;
  /** Display title */
  title?: string;
  /** Artifact content/data */
  content: unknown;
  /** Optional metadata */
  metadata?: Record<string, unknown>;
}

/**
 * Card data structure from backend
 */
export interface Card {
  /** Card type identifier matching plugin id */
  card_type: string;
  /** Card-specific data */
  data: Record<string, unknown>;
  /** Optional card ID */
  id?: string;
  /** Optional timestamp */
  timestamp?: string;
}

/**
 * Template props for JSON-based cards
 */
export interface TemplateProps<T = unknown> extends CardPluginProps<T> {
  /** Template-specific className */
  className?: string;
}
