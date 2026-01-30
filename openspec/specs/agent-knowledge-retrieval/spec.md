# Agent Knowledge Retrieval Specification

## ADDED Requirements

### Requirement: Knowledge Agent SHALL be implemented using create_react_agent
The Knowledge Agent SHALL be implemented using LangGraph's `create_react_agent()` function with appropriate tools.

#### Scenario: Initialize Knowledge Agent
- **WHEN** Knowledge Agent is instantiated
- **THEN** system SHALL use `create_react_agent(model=llm, tools=[...], prompt=KNOWLEDGE_AGENT_PROMPT)`

#### Scenario: Configure agent tools
- **WHEN** Knowledge Agent is created
- **THEN** it SHALL have access to: query_knowledge_graph, vector_similarity_search, search_regulations, search_cases, search_papers, search_standards, web_search

#### Scenario: Set agent parameters
- **WHEN** Knowledge Agent is configured
- **THEN** max_iterations SHALL be 3
- **AND** timeout SHALL be 30 seconds
- **AND** max_results_per_source SHALL be 10

### Requirement: Knowledge Agent SHALL support Neo4j knowledge graph queries
The Knowledge Agent SHALL query the Neo4j knowledge graph service for structured domain knowledge.

#### Scenario: Query equipment relationships
- **WHEN** user asks "主变和哪些保护关联？"
- **THEN** Agent SHALL query Neo4j for equipment-protection relationships

#### Scenario: Query fault patterns
- **WHEN** user asks about fault cause patterns
- **THEN** Agent SHALL traverse knowledge graph for fault-cause-symptom relationships

#### Scenario: Query topology paths
- **WHEN** user asks about equipment connectivity
- **THEN** Agent SHALL use Cypher query to find shortest paths between nodes

#### Scenario: Query hierarchical relationships
- **WHEN** user asks about substation structure
- **THEN** Agent SHALL query parent-child relationships (变电站→母线→线路→设备)

#### Scenario: Handle complex graph patterns
- **WHEN** query requires multi-hop traversal (> 3 hops)
- **THEN** Agent SHALL use optimized Cypher with LIMIT to prevent timeout

#### Scenario: Knowledge graph update detection
- **WHEN** graph data has been updated since last query
- **THEN** Agent SHALL include data freshness timestamp in response

### Requirement: Knowledge Agent SHALL support Milvus vector search
The Knowledge Agent SHALL use Milvus vector database for semantic similarity search.

#### Scenario: Search similar documents
- **WHEN** user asks "类似的故障案例有哪些？"
- **THEN** Agent SHALL embed query and search Milvus for similar case documents

#### Scenario: Search regulations
- **WHEN** user asks about operation procedures
- **THEN** Agent SHALL search regulation documents by semantic similarity

#### Scenario: Configure search parameters
- **WHEN** performing vector search
- **THEN** Agent SHALL use top_k=20, similarity_threshold=0.7

#### Scenario: Multi-collection search
- **WHEN** query spans multiple domains
- **THEN** Agent SHALL search across collections: cases, regulations, papers, standards

#### Scenario: Metadata filtering
- **WHEN** query contains time constraints
- **THEN** Agent SHALL apply metadata filter (e.g., date > 2020-01-01)

#### Scenario: Result deduplication
- **WHEN** same document appears in multiple chunks
- **THEN** Agent SHALL deduplicate and return document-level results

### Requirement: Knowledge Agent SHALL support specialized search tools
The Knowledge Agent SHALL have dedicated tools for different knowledge domains.

#### Scenario: Search regulations tool
- **WHEN** user asks about operation rules
- **THEN** Agent SHALL use search_regulations tool targeting 规程/规范 collection

#### Scenario: Search cases tool
- **WHEN** user asks about historical incidents
- **THEN** Agent SHALL use search_cases tool targeting 故障案例 collection

#### Scenario: Search papers tool
- **WHEN** user asks about research or theory
- **THEN** Agent SHALL use search_papers tool targeting 技术论文 collection

#### Scenario: Search standards tool
- **WHEN** user asks about IEC/GB standards
- **THEN** Agent SHALL use search_standards tool targeting 行业标准 collection

### Requirement: Knowledge Agent SHALL support web search for external knowledge
The Knowledge Agent SHALL search external sources when internal knowledge is insufficient.

#### Scenario: Search academic papers
- **WHEN** user asks about latest research
- **THEN** Agent SHALL use web search to find relevant papers

#### Scenario: Search industry standards
- **WHEN** user asks about standards (e.g., IEC, GB)
- **THEN** Agent SHALL search for official standard documents

#### Scenario: Fallback to web search
- **WHEN** internal knowledge returns no results (empty or low relevance)
- **THEN** Agent SHALL automatically fall back to web search

#### Scenario: Web search source filtering
- **WHEN** performing web search
- **THEN** Agent SHALL prefer authoritative sources: 国网, 南网, ieee.org, iec.ch

#### Scenario: Web search result verification
- **WHEN** using web search results
- **THEN** Agent SHALL cross-reference with internal knowledge when possible

### Requirement: Knowledge Agent SHALL implement hybrid retrieval strategy
The Knowledge Agent SHALL use a semantic router to determine optimal retrieval source and combine results.

#### Scenario: Grid-specific query prioritization
- **WHEN** query contains grid domain keywords (保护、变压器、断路器)
- **THEN** Agent SHALL prioritize Neo4j KG → Milvus → Web Search

#### Scenario: General technical query
- **WHEN** query is about general technology
- **THEN** Agent SHALL prioritize Milvus → Web Search

#### Scenario: Time-sensitive query
- **WHEN** query contains time-sensitive indicators (最新、最近、2024)
- **THEN** Agent SHALL prioritize Web Search

#### Scenario: Regulatory query
- **WHEN** query contains regulatory keywords (规程、规定、要求)
- **THEN** Agent SHALL prioritize Regulations collection → Standards collection → KG

#### Scenario: Case-based query
- **WHEN** query asks about examples or incidents
- **THEN** Agent SHALL prioritize Cases collection → KG → Web Search

#### Scenario: Semantic router implementation
- **WHEN** determining retrieval strategy
- **THEN** Agent SHALL use lightweight classifier to score query against domain categories

### Requirement: Knowledge Agent SHALL return structured results
The Knowledge Agent SHALL return results in a structured format with source attribution.

#### Scenario: Return with sources
- **WHEN** retrieval is complete
- **THEN** Agent SHALL return results with source type (KG/Vector/Web), relevance score, and original reference

#### Scenario: Fused ranking
- **WHEN** results come from multiple sources
- **THEN** Agent SHALL apply reciprocal rank fusion and return top-K results

#### Scenario: Result format specification
- **WHEN** returning results
- **THEN** each result SHALL include: content, source_type, source_id, relevance_score, metadata

#### Scenario: Include citation format
- **WHEN** returning results
- **THEN** Agent SHALL include formatted citation for each source

#### Scenario: Highlight matched terms
- **WHEN** returning text results
- **THEN** Agent SHALL mark query-matched terms for frontend highlighting

### Requirement: Knowledge Agent SHALL support caching and performance optimization
The Knowledge Agent SHALL implement caching to improve response time for repeated queries.

#### Scenario: Cache query results
- **WHEN** query is executed
- **THEN** results SHALL be cached with TTL of 1 hour

#### Scenario: Cache key design
- **WHEN** generating cache key
- **THEN** key SHALL be hash of (query_text, filters, retrieval_strategy)

#### Scenario: Cache invalidation
- **WHEN** underlying data source is updated
- **THEN** affected cache entries SHALL be invalidated

#### Scenario: Warm up common queries
- **WHEN** system starts
- **THEN** Agent MAY pre-warm cache with common query patterns

### Requirement: Knowledge Agent SHALL handle edge cases gracefully
The Knowledge Agent SHALL handle error conditions and edge cases robustly.

#### Scenario: Handle empty results
- **WHEN** no results found for query
- **THEN** Agent SHALL suggest alternative query terms or broaden search

#### Scenario: Handle service timeout
- **WHEN** knowledge service times out
- **THEN** Agent SHALL return partial results with timeout indicator

#### Scenario: Handle malformed queries
- **WHEN** query is too vague or too short
- **THEN** Agent SHALL ask for clarification or expand query using synonyms

#### Scenario: Handle very long queries
- **WHEN** query exceeds 500 characters
- **THEN** Agent SHALL extract key terms and use focused search

#### Scenario: Handle multilingual queries
- **WHEN** query contains mixed Chinese/English terms
- **THEN** Agent SHALL normalize and search across language variants

### Requirement: Knowledge Agent SHALL support answer synthesis
The Knowledge Agent SHALL synthesize retrieved information into coherent answers.

#### Scenario: Generate synthesized answer
- **WHEN** multiple sources provide relevant information
- **THEN** Agent SHALL synthesize into unified answer with proper attribution

#### Scenario: Handle conflicting information
- **WHEN** sources provide contradictory information
- **THEN** Agent SHALL present both views with source attribution and confidence

#### Scenario: Indicate knowledge gaps
- **WHEN** query cannot be fully answered
- **THEN** Agent SHALL indicate what is known vs unknown

#### Scenario: Provide follow-up suggestions
- **WHEN** query is partially answered
- **THEN** Agent SHALL suggest related queries for further exploration
