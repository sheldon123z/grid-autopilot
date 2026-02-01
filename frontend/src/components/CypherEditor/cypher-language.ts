/**
 * Cypher Language Definition for Monaco Editor
 *
 * This module provides syntax highlighting, token definitions,
 * and autocompletion for Neo4j's Cypher query language.
 */

import type { Monaco } from '@monaco-editor/react';
import type { editor, languages, IRange } from 'monaco-editor';

// ============================================
// Cypher Keywords & Tokens
// ============================================

export const CYPHER_KEYWORDS = [
  'MATCH', 'WHERE', 'RETURN', 'WITH', 'OPTIONAL', 'CREATE', 'DELETE',
  'SET', 'REMOVE', 'MERGE', 'ON', 'LIMIT', 'SKIP', 'ORDER',
  'BY', 'ASC', 'DESC', 'UNION', 'ALL', 'DISTINCT', 'AS', 'AND', 'OR', 'NOT',
  'XOR', 'NULL', 'TRUE', 'FALSE', 'IN', 'STARTS', 'ENDS', 'CONTAINS', 'IS',
  'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
  'COLLECT', 'UNWIND', 'CALL', 'YIELD', 'FOREACH', 'DETACH', 'EXISTS',
];

export const CYPHER_FUNCTIONS = [
  'id', 'labels', 'type', 'properties', 'keys', 'nodes', 'relationships',
  'length', 'size', 'head', 'last', 'tail', 'range', 'reduce', 'abs',
  'ceil', 'floor', 'round', 'sign', 'sqrt', 'toInteger', 'toFloat',
  'toString', 'coalesce', 'timestamp', 'date', 'datetime', 'time',
  'duration', 'point', 'distance', 'startNode', 'endNode', 'split', 'trim',
  'toLower', 'toUpper', 'replace', 'substring', 'left', 'right',
];

export const ENTITY_TYPES = ['Device', 'Station', 'Person', 'Event', 'Rule'];

export const RELATION_TYPES = [
  'LOCATED_IN', 'PROTECTED_BY', 'EXECUTED', 'TARGET',
  'APPLIES_TO', 'CONNECTED_TO', 'DEPENDS_ON',
];

export const ENTITY_PROPERTIES = [
  'id', 'type', 'name', 'status', 'voltage', 'capacity', 'level', 'area',
  'role', 'cert', 'duration', 'priority', 'rating', 'createdAt', 'updatedAt',
];

// ============================================
// Monarch Token Provider
// ============================================

export const cypherTokensProvider: languages.IMonarchLanguage = {
  tokenizer: {
    root: [
      // Keywords (case-insensitive)
      [
        /\b(MATCH|WHERE|RETURN|WITH|OPTIONAL|CREATE|DELETE|SET|REMOVE|MERGE|ON|LIMIT|SKIP|ORDER|BY|ASC|DESC|UNION|ALL|DISTINCT|AS|AND|OR|NOT|XOR|NULL|TRUE|FALSE|IN|STARTS|ENDS|CONTAINS|IS|CASE|WHEN|THEN|ELSE|END|UNWIND|CALL|YIELD|FOREACH|DETACH|EXISTS)\b/i,
        'keyword',
      ],
      // Functions
      [
        /\b(id|labels|type|properties|keys|nodes|relationships|length|size|head|last|tail|range|reduce|abs|ceil|floor|round|sign|sqrt|toInteger|toFloat|toString|coalesce|timestamp|date|datetime|time|duration|point|distance|startNode|endNode|split|trim|toLower|toUpper|replace|substring|left|right|count|sum|avg|min|max|collect)\b/i,
        'function',
      ],
      // Node labels
      [/:\w+/, 'type'],
      // Relationship types
      [/\[:\w+\]/, 'annotation'],
      // Properties
      [/\{\s*\w+\s*:/, 'attribute'],
      // Variables
      [/\b[a-z_]\w*\b/, 'variable'],
      // Strings
      [/"[^"]*"/, 'string'],
      [/'[^']*'/, 'string'],
      // Numbers
      [/\d+\.?\d*/, 'number'],
      // Comments
      [/\/\/.*$/, 'comment'],
      // Operators
      [/[<>=!]+/, 'operator'],
      [/[\-\+\*\/]/, 'operator'],
      // Brackets
      [/[\[\]()]/, 'bracket'],
      [/[\{\}]/, 'delimiter.curly'],
    ],
  },
  ignoreCase: true,
};

// ============================================
// Completion Provider
// ============================================

export function createCompletionProvider(
  monaco: Monaco
): languages.CompletionItemProvider {
  return {
    provideCompletionItems: (
      model: editor.ITextModel,
      position: { lineNumber: number; column: number }
    ) => {
      const word = model.getWordUntilPosition(position);
      const range: IRange = {
        startLineNumber: position.lineNumber,
        endLineNumber: position.lineNumber,
        startColumn: word.startColumn,
        endColumn: word.endColumn,
      };

      const suggestions: languages.CompletionItem[] = [];

      // Add keywords
      CYPHER_KEYWORDS.forEach((keyword) => {
        suggestions.push({
          label: keyword,
          kind: monaco.languages.CompletionItemKind.Keyword,
          insertText: keyword + ' ',
          range,
          detail: 'Keyword',
        });
      });

      // Add functions
      CYPHER_FUNCTIONS.forEach((func) => {
        suggestions.push({
          label: func,
          kind: monaco.languages.CompletionItemKind.Function,
          insertText: func + '()',
          range,
          detail: 'Function',
        });
      });

      // Add entity labels
      ENTITY_TYPES.forEach((type) => {
        suggestions.push({
          label: `:${type}`,
          kind: monaco.languages.CompletionItemKind.Class,
          insertText: `:${type}`,
          range,
          detail: 'Entity Label',
          documentation: `Filter nodes by ${type} type`,
        });
      });

      // Add relationship types
      RELATION_TYPES.forEach((rel) => {
        suggestions.push({
          label: `[:${rel}]`,
          kind: monaco.languages.CompletionItemKind.Interface,
          insertText: `[:${rel}]`,
          range,
          detail: 'Relationship Type',
        });
      });

      // Add properties
      ENTITY_PROPERTIES.forEach((prop) => {
        suggestions.push({
          label: prop,
          kind: monaco.languages.CompletionItemKind.Property,
          insertText: prop,
          range,
          detail: 'Property',
        });
      });

      // Add snippets
      const snippets = [
        {
          label: 'MATCH node pattern',
          insertText: 'MATCH (n:${1:Label}) RETURN n',
          detail: 'Match all nodes of a label',
        },
        {
          label: 'MATCH relationship',
          insertText: 'MATCH (a)-[r:${1:TYPE}]->(b) RETURN a, r, b',
          detail: 'Match relationship pattern',
        },
        {
          label: 'WHERE clause',
          insertText: "WHERE n.${1:property} = '${2:value}'",
          detail: 'Add filter condition',
        },
        {
          label: 'CREATE node',
          insertText: "CREATE (n:${1:Label} {name: '${2:name}'})",
          detail: 'Create a new node',
        },
        {
          label: 'CREATE relationship',
          insertText:
            "MATCH (a), (b) WHERE a.id = '${1:id1}' AND b.id = '${2:id2}' CREATE (a)-[:${3:TYPE}]->(b)",
          detail: 'Create a relationship',
        },
      ];

      snippets.forEach((snippet) => {
        suggestions.push({
          label: snippet.label,
          kind: monaco.languages.CompletionItemKind.Snippet,
          insertText: snippet.insertText,
          insertTextRules:
            monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
          range,
          detail: snippet.detail,
        });
      });

      return { suggestions };
    },
  };
}

// ============================================
// Language Registration
// ============================================

let isRegistered = false;

/**
 * Registers the Cypher language with Monaco Editor.
 * This function is idempotent - it only registers once.
 */
export function registerCypherLanguage(monaco: Monaco): void {
  if (isRegistered) {
    return;
  }

  // Check if already registered by another instance
  const languages = monaco.languages.getLanguages();
  if (languages.some((lang: { id: string }) => lang.id === 'cypher')) {
    isRegistered = true;
    return;
  }

  // Register the language
  monaco.languages.register({ id: 'cypher' });

  // Define token provider for syntax highlighting
  monaco.languages.setMonarchTokensProvider('cypher', cypherTokensProvider);

  // Register completion provider
  monaco.languages.registerCompletionItemProvider(
    'cypher',
    createCompletionProvider(monaco)
  );

  isRegistered = true;
}

export default registerCypherLanguage;
