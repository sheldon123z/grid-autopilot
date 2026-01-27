#!/bin/bash
# detect-changes.sh - Detect code-documentation discrepancies
# Usage: ./detect-changes.sh [--ports|--commands|--all]

set -e

PROJECT_ROOT="${CLAUDE_PROJECT_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$PROJECT_ROOT"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=========================================="
echo "Grid AutoPilot Documentation Sync Check"
echo "=========================================="
echo ""

# Function to extract ports from Python config files
extract_code_ports() {
    echo "## Extracting ports from code..."
    echo ""

    # Find all config.py files and extract port definitions
    grep -r "port.*=.*[0-9]\{4\}" services/*/config.py services/*/*/config.py 2>/dev/null | \
        grep -E "default=|port.*=" | \
        sed 's/.*services\/\([^/]*\)\/\([^/]*\)\/config.py.*/\1-\2/' | \
        while read line; do
            service=$(echo "$line" | cut -d: -f1 | sed 's/services\///' | tr '/' '-')
            port=$(echo "$line" | grep -oE '[0-9]{4,5}' | head -1)
            if [ -n "$port" ]; then
                echo "  $service: $port"
            fi
        done
}

# Function to extract ports from documentation
extract_doc_ports() {
    echo ""
    echo "## Extracting ports from service-ports.md..."
    echo ""

    if [ -f "docs/reference/service-ports.md" ]; then
        grep -E "^\| [0-9]" docs/reference/service-ports.md | \
            while read line; do
                port=$(echo "$line" | cut -d'|' -f2 | tr -d ' ')
                service=$(echo "$line" | cut -d'|' -f3 | tr -d ' ')
                echo "  $service: $port"
            done
    else
        echo "  WARNING: docs/reference/service-ports.md not found"
    fi
}

# Function to check CLAUDE.md service list
check_claude_md() {
    echo ""
    echo "## Checking CLAUDE.md service list..."
    echo ""

    if [ -f "CLAUDE.md" ]; then
        count=$(grep -c "| 8[0-9]\{3\} |" CLAUDE.md 2>/dev/null || echo "0")
        echo "  Found $count services with ports in CLAUDE.md"
    else
        echo "  WARNING: CLAUDE.md not found"
    fi
}

# Function to find potential mismatches
find_mismatches() {
    echo ""
    echo "## Potential Discrepancies..."
    echo ""

    # Check for operations manual with outdated ports (9000 series)
    if [ -f "docs/operations/operations-manual.md" ]; then
        old_ports=$(grep -c "90[0-9][0-9]" docs/operations/operations-manual.md 2>/dev/null || echo "0")
        if [ "$old_ports" -gt 0 ]; then
            echo -e "  ${YELLOW}WARNING${NC}: operations-manual.md contains $old_ports references to 9000-series ports (outdated)"
        fi
    fi

    # Check for config files with non-standard ports
    non_standard=$(grep -rE "port.*default=80[0-9][0-9](?!0[0-9])" services/*/config.py 2>/dev/null | wc -l || echo "0")
    if [ "$non_standard" -gt 0 ]; then
        echo -e "  ${YELLOW}INFO${NC}: Found $non_standard config files with 80XX ports (check if documented)"
    fi
}

# Main execution
case "${1:-all}" in
    --ports)
        extract_code_ports
        extract_doc_ports
        ;;
    --commands)
        echo "## Checking startup commands..."
        echo "  Makefile targets:"
        grep -E "^[a-z].*:" Makefile 2>/dev/null | head -10 || echo "  No Makefile found"
        ;;
    --all|*)
        extract_code_ports
        extract_doc_ports
        check_claude_md
        find_mismatches
        ;;
esac

echo ""
echo "=========================================="
echo "Check complete. Review discrepancies above."
echo "=========================================="
