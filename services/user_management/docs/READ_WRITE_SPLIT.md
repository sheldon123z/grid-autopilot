# Read-Write Split Configuration Guide

## Overview

Phase 2.8.5 implements read-write splitting for horizontal scaling of database operations.

### Key Features

- **Write Operations**: Always directed to primary database
- **Read Operations**: Load balanced across read replicas
- **Load Balancing**: Support for random and round-robin strategies
- **Graceful Fallback**: Automatically uses primary if no replicas configured
- **Connection Pooling**: Separate pools for primary and replicas
- **Monitoring**: Built-in statistics and health checks

## Architecture

```
┌─────────────────────────────────────────────────┐
│         User Management Service                  │
├─────────────────────────────────────────────────┤
│                                                  │
│  Write Operations  ──────────►  Primary DB      │
│                                      │           │
│                                      │           │
│  Read Operations   ──┐               │           │
│                      ├──►  Replica 1 │ (Sync)    │
│                      │               │           │
│                      └──►  Replica 2 │ (Sync)    │
│                                                  │
│  Load Balancing: Random / Round-Robin            │
└─────────────────────────────────────────────────┘
```

## Configuration

### Environment Variables

Add to `.env` file:

```bash
# Enable read-write split
RW_ENABLE=true

# Primary database (for writes)
DATABASE_URL=postgresql+asyncpg://user:pass@primary-host:5432/grid_autopilot

# Read replicas (comma-separated if multiple)
READ_REPLICA_URLS=["postgresql+asyncpg://user:pass@replica1:5432/grid_autopilot","postgresql+asyncpg://user:pass@replica2:5432/grid_autopilot"]

# Load balancing strategy: "random" or "round_robin"
RW_LOAD_BALANCE_STRATEGY=random

# Connection pool settings (per database)
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

### Single Database Mode (Default)

If `RW_ENABLE=false` or `READ_REPLICA_URLS` is not set:

```bash
# Standard single database setup
RW_ENABLE=false
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/grid_autopilot
```

All operations will use the primary database.

## Usage in Code

### FastAPI Dependency Injection

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.connection import get_read_db, get_write_db

# Read operation (uses replica)
@app.get("/users")
async def get_users(db: AsyncSession = Depends(get_read_db)):
    result = await db.execute(select(User))
    return result.scalars().all()

# Write operation (uses primary)
@app.post("/users")
async def create_user(
    user: UserCreate,
    db: AsyncSession = Depends(get_write_db)
):
    db_user = User(**user.dict())
    db.add(db_user)
    await db.commit()
    return db_user

# Mixed operation (uses primary for safety)
@app.put("/users/{user_id}")
async def update_user(
    user_id: int,
    user: UserUpdate,
    db: AsyncSession = Depends(get_write_db)
):
    # Always use write db for consistency
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    db_user = result.scalar_one_or_none()

    if db_user:
        for key, value in user.dict(exclude_unset=True).items():
            setattr(db_user, key, value)
        await db.commit()

    return db_user
```

### Direct Session Usage

```python
from database.connection import get_read_db, get_write_db

# Write operation
async for session in get_write_db():
    user = User(name="Alice")
    session.add(user)
    await session.commit()

# Read operation
async for session in get_read_db():
    result = await session.execute(select(User))
    users = result.scalars().all()
```

## Load Balancing Strategies

### Random (Default)

Each read operation randomly selects a replica:

```bash
RW_LOAD_BALANCE_STRATEGY=random
```

**Pros:**
- Simple and stateless
- Good for most use cases
- Natural load distribution

**Cons:**
- May have slight imbalance in short term

### Round-Robin

Each read operation cycles through replicas sequentially:

```bash
RW_LOAD_BALANCE_STRATEGY=round_robin
```

**Pros:**
- Guaranteed even distribution
- Predictable pattern

**Cons:**
- Maintains state (counter)
- May not account for replica health

## Monitoring

### Get Connection Statistics

```python
from database.connection import get_connection_stats

stats = get_connection_stats()
print(stats)
```

Output:
```python
{
    "query_stats": {
        "read_queries": 150,
        "write_queries": 30,
        "primary_reads": 5,    # Fallback reads
        "replica_reads": 145   # Replica reads
    },
    "read_distribution": {
        "primary": 3.33,    # % of reads from primary
        "replicas": 96.67   # % of reads from replicas
    }
}
```

### Health Check

```python
from database.connection import rw_manager

if rw_manager:
    health = rw_manager.health_check()
    print(health)
```

Output:
```python
{
    "primary": True,
    "replicas": [
        {"index": 0, "healthy": True},
        {"index": 1, "healthy": True}
    ],
    "overall": True
}
```

## Migration Strategy

### Phase 1: Setup Read Replicas (Infrastructure)

1. Configure database replication:
   - Set up streaming replication
   - Configure replica lag monitoring
   - Test failover procedures

2. Update application config:
   ```bash
   RW_ENABLE=false  # Keep disabled initially
   READ_REPLICA_URLS=[...]
   ```

### Phase 2: Testing (Current Phase)

1. Enable read-write split in development:
   ```bash
   RW_ENABLE=true
   ```

2. Run integration tests:
   ```bash
   pytest services/user-management/tests/test_rw_split_integration.py -v
   ```

3. Monitor statistics:
   ```bash
   python services/user-management/scripts/demo_rw_split.py
   ```

### Phase 3: Gradual Rollout

1. **Staging environment** (Week 1):
   - Enable RW split
   - Monitor for 1 week
   - Check for replication lag issues

2. **Canary deployment** (Week 2):
   - Enable for 10% of production traffic
   - Monitor error rates and latency
   - Compare primary vs replica query performance

3. **Full rollout** (Week 3):
   - Enable for 100% of traffic
   - Monitor continuously
   - Have rollback plan ready

### Phase 4: Optimization

1. Tune connection pool sizes
2. Optimize load balancing strategy
3. Implement replica lag detection
4. Add automatic failover to primary

## Best Practices

### 1. Read-After-Write Consistency

For operations requiring immediate consistency:

```python
# After write, read from primary (write db)
async for session in get_write_db():
    # Create user
    user = User(name="Alice")
    session.add(user)
    await session.commit()
    await session.refresh(user)

    # Read immediately from same session
    result = await session.execute(
        select(User).where(User.id == user.id)
    )
    fresh_user = result.scalar_one()
```

### 2. Report Generation

For long-running reports, prefer read replicas:

```python
@app.get("/reports/user-analytics")
async def get_analytics(db: AsyncSession = Depends(get_read_db)):
    # Complex analytics query on replica
    result = await db.execute("""
        SELECT
            date_trunc('day', created_at) as date,
            count(*) as user_count
        FROM users
        GROUP BY date
        ORDER BY date DESC
    """)
    return result.fetchall()
```

### 3. Transaction Management

Always use write DB for transactions:

```python
async for session in get_write_db():
    async with session.begin():
        # All operations in transaction
        user = User(name="Alice")
        session.add(user)

        role = Role(name="admin")
        session.add(role)

        # Commit handled automatically
```

### 4. Monitoring Replication Lag

Add health check endpoint:

```python
@app.get("/health/replication")
async def check_replication():
    if not rw_manager:
        return {"status": "single_db", "lag": 0}

    health = rw_manager.health_check()
    stats = get_connection_stats()

    return {
        "status": "ok" if health["overall"] else "degraded",
        "replicas_healthy": sum(
            1 for r in health["replicas"] if r["healthy"]
        ),
        "total_replicas": len(health["replicas"]),
        "stats": stats
    }
```

## Troubleshooting

### Issue: All reads going to primary

**Cause**: No replicas configured or replicas unreachable

**Solution**:
1. Check `READ_REPLICA_URLS` in config
2. Verify replica connectivity
3. Check health endpoint

```python
from database.connection import rw_manager

if rw_manager:
    print(f"Replicas configured: {len(rw_manager.replica_engines)}")
    print(rw_manager.health_check())
```

### Issue: Stale data in reads

**Cause**: Replication lag between primary and replicas

**Solution**:
1. Check replica lag: `SELECT now() - pg_last_xact_replay_timestamp() AS lag;`
2. Use write DB for read-after-write:
   ```python
   async for session in get_write_db():
       # Read from primary for consistency
       result = await session.execute(select(User))
   ```

### Issue: Connection pool exhaustion

**Cause**: Too many concurrent connections

**Solution**:
1. Increase pool size:
   ```bash
   DB_POOL_SIZE=50
   DB_MAX_OVERFLOW=20
   ```

2. Check connection statistics:
   ```python
   stats = rw_manager.get_pool_stats()
   print(f"Primary pool: {stats['primary']}")
   print(f"Replica pools: {stats['replicas']}")
   ```

## Performance Considerations

### Connection Pool Sizing

Recommended settings based on workload:

| Workload Type | Pool Size | Max Overflow | Replicas |
|--------------|-----------|--------------|----------|
| Low (< 100 RPS) | 10 | 5 | 1 |
| Medium (< 1000 RPS) | 20 | 10 | 2 |
| High (< 5000 RPS) | 50 | 20 | 3+ |

### Query Routing Guidelines

| Operation Type | Database | Reason |
|---------------|----------|---------|
| SELECT (general) | Replica | Reduce primary load |
| INSERT/UPDATE/DELETE | Primary | Data consistency |
| SELECT (after write) | Primary | Read-after-write consistency |
| Complex analytics | Replica | Avoid primary impact |
| Transaction | Primary | Consistency guarantee |

## Rollback Plan

If issues occur in production:

1. **Immediate rollback**:
   ```bash
   # Set in environment
   RW_ENABLE=false

   # Restart service
   kubectl rollout restart deployment/user-management
   ```

2. **Verify rollback**:
   ```bash
   curl http://service/health/replication
   # Should show: {"status": "single_db"}
   ```

3. **Investigate and fix** in lower environments

4. **Re-enable gradually** following migration strategy

## Future Enhancements

- [ ] Automatic replica lag detection
- [ ] Intelligent routing based on query complexity
- [ ] Write-through caching layer
- [ ] Read replica priority/weighting
- [ ] Automatic failover to primary on replica failure
- [ ] Query performance comparison (primary vs replica)

## References

- [PostgreSQL Streaming Replication](https://www.postgresql.org/docs/current/warm-standby.html)
- [SQLAlchemy Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)
- [FastAPI Async SQL](https://fastapi.tiangolo.com/advanced/async-sql-databases/)
