"""
Neo4j client wrapper for the GMCP Knowledge Graph Service.

Provides a high-level interface for Neo4j operations with connection
pooling, transaction management, and error handling.
"""

import logging
from contextlib import asynccontextmanager, contextmanager
from typing import Any, AsyncGenerator, Dict, Generator, List, Optional

from neo4j import AsyncGraphDatabase, AsyncSession, GraphDatabase, Session
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from .config import Neo4jConfig

logger = logging.getLogger(__name__)


class Neo4jClientError(Exception):
    """Base exception for Neo4j client errors."""

    pass


class Neo4jConnectionError(Neo4jClientError):
    """Connection error to Neo4j."""

    pass


class Neo4jQueryError(Neo4jClientError):
    """Query execution error."""

    def __init__(self, message: str, query: Optional[str] = None):
        super().__init__(message)
        self.query = query


class Neo4jClient:
    """
    Synchronous Neo4j client wrapper.

    Provides connection management, query execution, and transaction
    handling for Neo4j operations.
    """

    def __init__(self, config: Neo4jConfig):
        """
        Initialize Neo4j client.

        Args:
            config: Neo4j configuration
        """
        self.config = config
        self._driver = None

    def connect(self) -> None:
        """Establish connection to Neo4j."""
        try:
            self._driver = GraphDatabase.driver(
                self.config.uri,
                auth=(self.config.user, self.config.password),
                max_connection_pool_size=self.config.max_connection_pool_size,
                connection_timeout=self.config.connection_timeout,
                connection_acquisition_timeout=self.config.connection_acquisition_timeout,
                encrypted=self.config.encrypted,
            )
            # Verify connectivity
            self._driver.verify_connectivity()
            logger.info(f"Connected to Neo4j at {self.config.uri}")
        except ServiceUnavailable as e:
            raise Neo4jConnectionError(f"Failed to connect to Neo4j: {e}")

    def close(self) -> None:
        """Close Neo4j connection."""
        if self._driver:
            self._driver.close()
            self._driver = None
            logger.info("Disconnected from Neo4j")

    @property
    def driver(self):
        """Get the Neo4j driver instance."""
        if not self._driver:
            raise Neo4jConnectionError("Not connected to Neo4j")
        return self._driver

    @contextmanager
    def session(self, database: Optional[str] = None) -> Generator[Session, None, None]:
        """
        Get a Neo4j session.

        Args:
            database: Optional database name override

        Yields:
            Neo4j session
        """
        db = database or self.config.database
        session = self.driver.session(database=db)
        try:
            yield session
        finally:
            session.close()

    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Execute a Cypher query and return results.

        Args:
            query: Cypher query string
            parameters: Query parameters
            database: Optional database name override

        Returns:
            List of result records as dictionaries
        """
        try:
            with self.session(database) as session:
                result = session.run(query, parameters or {})
                return [dict(record) for record in result]
        except Neo4jError as e:
            logger.error(f"Query execution failed: {e}\nQuery: {query}")
            raise Neo4jQueryError(str(e), query)

    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute a write query and return summary.

        Args:
            query: Cypher query string
            parameters: Query parameters
            database: Optional database name override

        Returns:
            Query execution summary
        """

        def write_tx(tx):
            result = tx.run(query, parameters or {})
            summary = result.consume()
            return {
                "nodes_created": summary.counters.nodes_created,
                "nodes_deleted": summary.counters.nodes_deleted,
                "relationships_created": summary.counters.relationships_created,
                "relationships_deleted": summary.counters.relationships_deleted,
                "properties_set": summary.counters.properties_set,
                "labels_added": summary.counters.labels_added,
                "labels_removed": summary.counters.labels_removed,
            }

        try:
            with self.session(database) as session:
                return session.execute_write(write_tx)
        except Neo4jError as e:
            logger.error(f"Write query failed: {e}\nQuery: {query}")
            raise Neo4jQueryError(str(e), query)

    def check_health(self) -> Dict[str, Any]:
        """
        Check Neo4j connection health.

        Returns:
            Health status dictionary
        """
        try:
            with self.session() as session:
                result = session.run("RETURN 1 AS ping")
                result.consume()
            return {"status": "healthy", "uri": self.config.uri}
        except Exception as e:
            return {"status": "unhealthy", "uri": self.config.uri, "error": str(e)}


class AsyncNeo4jClient:
    """
    Asynchronous Neo4j client wrapper.

    Provides async connection management, query execution, and transaction
    handling for Neo4j operations.
    """

    def __init__(self, config: Neo4jConfig):
        """
        Initialize async Neo4j client.

        Args:
            config: Neo4j configuration
        """
        self.config = config
        self._driver = None

    async def connect(self) -> None:
        """Establish connection to Neo4j."""
        try:
            self._driver = AsyncGraphDatabase.driver(
                self.config.uri,
                auth=(self.config.user, self.config.password),
                max_connection_pool_size=self.config.max_connection_pool_size,
                connection_timeout=self.config.connection_timeout,
                connection_acquisition_timeout=self.config.connection_acquisition_timeout,
                encrypted=self.config.encrypted,
            )
            # Verify connectivity
            await self._driver.verify_connectivity()
            logger.info(f"Connected to Neo4j at {self.config.uri}")
        except ServiceUnavailable as e:
            raise Neo4jConnectionError(f"Failed to connect to Neo4j: {e}")

    async def close(self) -> None:
        """Close Neo4j connection."""
        if self._driver:
            await self._driver.close()
            self._driver = None
            logger.info("Disconnected from Neo4j")

    @property
    def driver(self):
        """Get the Neo4j driver instance."""
        if not self._driver:
            raise Neo4jConnectionError("Not connected to Neo4j")
        return self._driver

    @asynccontextmanager
    async def session(
        self, database: Optional[str] = None
    ) -> AsyncGenerator[AsyncSession, None]:
        """
        Get an async Neo4j session.

        Args:
            database: Optional database name override

        Yields:
            Async Neo4j session
        """
        db = database or self.config.database
        session = self.driver.session(database=db)
        try:
            yield session
        finally:
            await session.close()

    async def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Execute a Cypher query and return results.

        Args:
            query: Cypher query string
            parameters: Query parameters
            database: Optional database name override

        Returns:
            List of result records as dictionaries
        """
        try:
            async with self.session(database) as session:
                result = await session.run(query, parameters or {})
                records = await result.data()
                return records
        except Neo4jError as e:
            logger.error(f"Query execution failed: {e}\nQuery: {query}")
            raise Neo4jQueryError(str(e), query)

    async def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute a write query and return summary.

        Args:
            query: Cypher query string
            parameters: Query parameters
            database: Optional database name override

        Returns:
            Query execution summary
        """

        async def write_tx(tx):
            result = await tx.run(query, parameters or {})
            summary = await result.consume()
            return {
                "nodes_created": summary.counters.nodes_created,
                "nodes_deleted": summary.counters.nodes_deleted,
                "relationships_created": summary.counters.relationships_created,
                "relationships_deleted": summary.counters.relationships_deleted,
                "properties_set": summary.counters.properties_set,
                "labels_added": summary.counters.labels_added,
                "labels_removed": summary.counters.labels_removed,
            }

        try:
            async with self.session(database) as session:
                return await session.execute_write(write_tx)
        except Neo4jError as e:
            logger.error(f"Write query failed: {e}\nQuery: {query}")
            raise Neo4jQueryError(str(e), query)

    async def check_health(self) -> Dict[str, Any]:
        """
        Check Neo4j connection health.

        Returns:
            Health status dictionary
        """
        try:
            async with self.session() as session:
                result = await session.run("RETURN 1 AS ping")
                await result.consume()
            return {"status": "healthy", "uri": self.config.uri}
        except Exception as e:
            return {"status": "unhealthy", "uri": self.config.uri, "error": str(e)}
