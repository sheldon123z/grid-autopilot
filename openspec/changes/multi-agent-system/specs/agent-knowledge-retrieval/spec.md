# Agent Knowledge Retrieval Specification

## ADDED Requirements

### Requirement: Knowledge Agent SHALL support Neo4j knowledge graph queries
The Knowledge Agent SHALL query the Neo4j knowledge graph service for structured domain knowledge.

#### Scenario: Query equipment relationships
- **WHEN** user asks "主变和哪些保护关联？"
- **THEN** Agent SHALL query Neo4j for equipment-protection relationships

#### Scenario: Query fault patterns
- **WHEN** user asks about fault cause patterns
- **THEN** Agent SHALL traverse knowledge graph for fault-cause-symptom relationships

### Requirement: Knowledge Agent SHALL support Milvus vector search
The Knowledge Agent SHALL use Milvus vector database for semantic similarity search.

#### Scenario: Search similar documents
- **WHEN** user asks "类似的故障案例有哪些？"
- **THEN** Agent SHALL embed query and search Milvus for similar case documents

#### Scenario: Search regulations
- **WHEN** user asks about operation procedures
- **THEN** Agent SHALL search regulation documents by semantic similarity

### Requirement: Knowledge Agent SHALL support web search for external knowledge
The Knowledge Agent SHALL search external sources when internal knowledge is insufficient.

#### Scenario: Search academic papers
- **WHEN** user asks about latest research
- **THEN** Agent SHALL use web search to find relevant papers

#### Scenario: Search industry standards
- **WHEN** user asks about standards (e.g., IEC, GB)
- **THEN** Agent SHALL search for official standard documents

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

### Requirement: Knowledge Agent SHALL return structured results
The Knowledge Agent SHALL return results in a structured format with source attribution.

#### Scenario: Return with sources
- **WHEN** retrieval is complete
- **THEN** Agent SHALL return results with source type (KG/Vector/Web), relevance score, and original reference

#### Scenario: Fused ranking
- **WHEN** results come from multiple sources
- **THEN** Agent SHALL apply reciprocal rank fusion and return top-K results
