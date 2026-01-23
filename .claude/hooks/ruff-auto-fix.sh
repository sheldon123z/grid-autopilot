#!/bin/bash
# Ruff Auto-Fix Hook
# Triggered after file edits to automatically fix style issues

# Get the file path from hook context (passed as argument or environment variable)
FILE_PATH="${1:-$HOOK_FILE_PATH}"

# Only process Python files
if [[ ! "$FILE_PATH" =~ \.py$ ]]; then
    exit 0
fi

# Skip test files, migrations, and generated files
if [[ "$FILE_PATH" =~ (test_|_test\.py|migrations/|__pycache__|\.eggs) ]]; then
    exit 0
fi

# Check if ruff is available
if ! command -v ruff &> /dev/null; then
    echo '{"result": "warn", "message": "ruff not found, skipping auto-fix"}'
    exit 0
fi

# Run ruff check with fix
RUFF_OUTPUT=$(ruff check "$FILE_PATH" --fix --select=E,W,F,I,B,C4,UP --ignore=E501,B008,C901 2>&1)
RUFF_EXIT=$?

# Run ruff format for consistent formatting
ruff format "$FILE_PATH" --line-length=100 2>/dev/null

# If there were fixes applied
if [[ $RUFF_EXIT -eq 0 ]]; then
    echo '{"result": "pass"}'
else
    # Extract number of issues
    ISSUES=$(echo "$RUFF_OUTPUT" | grep -c ":")
    echo "{\"result\": \"warn\", \"message\": \"Ruff found $ISSUES issues in $FILE_PATH\"}"
fi
