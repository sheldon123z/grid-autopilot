#!/usr/bin/env python3
"""
Demo script for read-write split functionality.

Demonstrates:
1. Configuration setup
2. Write operations (always to primary)
3. Read operations (load balanced across replicas)
4. Statistics and monitoring
5. Graceful degradation

Usage:
    python scripts/demo_rw_split.py
"""

import asyncio
import sys
from pathlib import Path

from sqlalchemy import text

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.connection import (get_connection_stats, get_read_db,
                                 get_write_db, rw_manager)


async def demo_write_operations():
    """Demonstrate write operations (uses primary)."""
    print("\n" + "=" * 60)
    print("DEMO: Write Operations (Primary Database)")
    print("=" * 60)

    for i in range(3):
        async for session in get_write_db():
            result = await session.execute(text(f"SELECT {i+1} as write_op, 'primary' as db_type"))
            row = result.fetchone()
            print(f"Write operation {i+1}: {dict(row)}")
            break


async def demo_read_operations():
    """Demonstrate read operations (load balanced across replicas)."""
    print("\n" + "=" * 60)
    print("DEMO: Read Operations (Load Balanced)")
    print("=" * 60)

    for i in range(5):
        async for session in get_read_db():
            result = await session.execute(text(f"SELECT {i+1} as read_op, 'replica' as db_type"))
            row = result.fetchone()
            print(f"Read operation {i+1}: {dict(row)}")
            break


def display_statistics():
    """Display connection statistics."""
    print("\n" + "=" * 60)
    print("Connection Statistics")
    print("=" * 60)

    stats = get_connection_stats()

    if rw_manager:
        print("\nRead-Write Split: ENABLED")
        print(f"Replicas configured: {len(rw_manager.replica_engines)}")
        print("\nQuery Statistics:")
        query_stats = stats["query_stats"]
        print(f"  - Total read queries:  {query_stats['read_queries']}")
        print(f"  - Total write queries: {query_stats['write_queries']}")
        print(f"  - Primary reads:       {query_stats['primary_reads']}")
        print(f"  - Replica reads:       {query_stats['replica_reads']}")

        print("\nRead Distribution:")
        distribution = stats["read_distribution"]
        print(f"  - Primary: {distribution['primary']}%")
        print(f"  - Replicas: {distribution['replicas']}%")

        if rw_manager.replica_engines:
            print(f"\nLoad Balancing Strategy: {rw_manager.config.load_balance_strategy}")
        else:
            print("\nNote: No replicas configured, all reads use primary (graceful fallback)")

    else:
        print("\nRead-Write Split: DISABLED")
        print(f"Mode: {stats.get('mode', 'unknown')}")
        print("\nAll operations use single database connection.")


async def demo_concurrent_operations():
    """Demonstrate concurrent read/write operations."""
    print("\n" + "=" * 60)
    print("DEMO: Concurrent Read/Write Operations")
    print("=" * 60)

    async def write_task(task_id):
        async for session in get_write_db():
            result = await session.execute(text(f"SELECT 'write-{task_id}' as task"))
            row = result.fetchone()
            print(f"Write task {task_id}: {dict(row)}")
            break

    async def read_task(task_id):
        async for session in get_read_db():
            result = await session.execute(text(f"SELECT 'read-{task_id}' as task"))
            row = result.fetchone()
            print(f"Read task {task_id}: {dict(row)}")
            break

    # Run concurrent operations
    tasks = []
    tasks.extend([write_task(i) for i in range(2)])
    tasks.extend([read_task(i) for i in range(8)])

    await asyncio.gather(*tasks)


async def demo_health_check():
    """Demonstrate health check functionality."""
    print("\n" + "=" * 60)
    print("DEMO: Health Check")
    print("=" * 60)

    if rw_manager:
        health = rw_manager.health_check()

        print(f"\nPrimary Database: {'✓ Healthy' if health['primary'] else '✗ Unhealthy'}")

        if rw_manager.replica_engines:
            print("\nRead Replicas:")
            for replica in health["replicas"]:
                status = "✓ Healthy" if replica["healthy"] else "✗ Unhealthy"
                print(f"  - Replica {replica['index']}: {status}")
                if "error" in replica:
                    print(f"    Error: {replica['error']}")

        print(f"\nOverall Health: {'✓ System Healthy' if health['overall'] else '✗ System Issues'}")
    else:
        print("\nHealth check available only when read-write split is enabled.")
        print("Testing basic database connection...")

        try:
            async for session in get_write_db():
                await session.execute(text("SELECT 1"))
                print("✓ Database connection healthy")
                break
        except Exception as e:
            print(f"✗ Database connection failed: {e}")


async def main():
    """Run all demos."""
    print("\n" + "=" * 60)
    print("Read-Write Split Demo - User Management Service")
    print("=" * 60)

    # Display current configuration
    if rw_manager:
        print("\nConfiguration:")
        print(f"  - Primary URL: {rw_manager.config.primary_url}")
        print(f"  - Replica URLs: {len(rw_manager.config.replica_urls)} configured")
        for i, url in enumerate(rw_manager.config.replica_urls):
            print(f"    {i+1}. {url}")
    else:
        print("\nConfiguration: Single database mode (RW split disabled)")

    # Run demos
    await demo_write_operations()
    await demo_read_operations()
    await demo_concurrent_operations()
    display_statistics()
    await demo_health_check()

    print("\n" + "=" * 60)
    print("Demo Complete")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
