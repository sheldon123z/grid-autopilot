#!/bin/bash
# Verify database migration results

set -e

# Configuration
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-grid_autopilot}"
DB_USER="${DB_USER:-postgres}"

echo "=========================================="
echo "Database Migration Verification"
echo "=========================================="
echo "Database: ${DB_NAME}"
echo "Host: ${DB_HOST}:${DB_PORT}"
echo "=========================================="

# Check all required tables exist
echo "Checking tables..."
REQUIRED_TABLES=(
    "organizations"
    "users"
    "roles"
    "permissions"
    "role_permissions"
    "user_roles"
    "audit_logs"
    "password_reset_tokens"
)

for table in "${REQUIRED_TABLES[@]}"; do
    if psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -tAc "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '${table}');" | grep -q "t"; then
        echo "✓ Table '${table}' exists"
    else
        echo "✗ Table '${table}' NOT found"
        exit 1
    fi
done

echo ""
echo "Checking table row counts..."
for table in "${REQUIRED_TABLES[@]}"; do
    count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -tAc "SELECT COUNT(*) FROM ${table};")
    echo "  ${table}: ${count} rows"
done

# Check default organization
echo ""
echo "Checking default organization..."
org_count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -tAc "SELECT COUNT(*) FROM organizations WHERE slug = 'default';")
if [ "$org_count" -eq "1" ]; then
    echo "✓ Default organization exists"
else
    echo "✗ Default organization NOT found"
    exit 1
fi

# Check system roles
echo ""
echo "Checking system roles..."
role_count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -tAc "SELECT COUNT(*) FROM roles WHERE is_system = TRUE;")
if [ "$role_count" -ge "3" ]; then
    echo "✓ System roles exist (${role_count} roles)"
    psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -c "SELECT slug, name, is_system, is_default FROM roles WHERE is_system = TRUE;"
else
    echo "✗ System roles NOT found or incomplete"
    exit 1
fi

# Check permissions
echo ""
echo "Checking permissions..."
perm_count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -tAc "SELECT COUNT(*) FROM permissions;")
if [ "$perm_count" -ge "20" ]; then
    echo "✓ Permissions exist (${perm_count} permissions)"
else
    echo "✗ Permissions NOT found or incomplete"
    exit 1
fi

# Check indexes
echo ""
echo "Checking critical indexes..."
REQUIRED_INDEXES=(
    "idx_users_username"
    "idx_users_email"
    "idx_users_organization"
    "idx_roles_organization"
    "idx_audit_logs_user"
    "idx_audit_logs_org"
)

for index in "${REQUIRED_INDEXES[@]}"; do
    if psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -tAc "SELECT EXISTS (SELECT FROM pg_indexes WHERE indexname = '${index}');" | grep -q "t"; then
        echo "✓ Index '${index}' exists"
    else
        echo "✗ Index '${index}' NOT found"
        exit 1
    fi
done

# Check foreign key constraints
echo ""
echo "Checking foreign key constraints..."
fk_count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -tAc "SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY';")
if [ "$fk_count" -ge "10" ]; then
    echo "✓ Foreign key constraints exist (${fk_count} constraints)"
else
    echo "⚠ Warning: Expected more foreign key constraints"
fi

# Test query performance
echo ""
echo "Testing query performance..."
start_time=$(date +%s%N)
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -tAc "SELECT * FROM users LIMIT 10;" > /dev/null
end_time=$(date +%s%N)
elapsed=$((($end_time - $start_time) / 1000000))
echo "  Query time: ${elapsed}ms"
if [ "$elapsed" -lt "100" ]; then
    echo "✓ Query performance is good"
else
    echo "⚠ Warning: Query performance may need optimization"
fi

echo ""
echo "=========================================="
echo "✓ All verification checks passed!"
echo "=========================================="
echo ""
echo "Database is ready for use."
echo "=========================================="
