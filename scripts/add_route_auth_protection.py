#!/usr/bin/env python3
"""
Batch script to add authentication protection to API routes.

This script automates adding:
1. current_user: TokenData = Depends(get_current_user_with_org) parameter
2. Audit logging (add_span_attribute)
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple


def add_auth_to_route(
    content: str,
    route_line: int,
    is_get_with_query: bool = False
) -> str:
    """
    Add authentication to a specific route.

    Args:
        content: File content
        route_line: Line number of the route function (1-indexed)
        is_get_with_query: If True, add current_user as first param

    Returns:
        Modified content
    """
    lines = content.split('\n')

    # Find the function definition line
    func_line_idx = route_line - 1  # Convert to 0-indexed

    # Find the opening parenthesis and closing parenthesis
    func_def_start = func_line_idx
    while func_def_start < len(lines) and 'async def' not in lines[func_def_start]:
        func_def_start += 1

    if func_def_start >= len(lines):
        print(f"Warning: Could not find function at line {route_line}")
        return content

    # Find closing ) of function signature
    paren_count = 0
    current_line = func_def_start
    start_counting = False
    signature_end = func_def_start

    while current_line < len(lines):
        line = lines[current_line]
        for char in line:
            if char == '(':
                paren_count += 1
                start_counting = True
            elif char == ')' and start_counting:
                paren_count -= 1
                if paren_count == 0:
                    signature_end = current_line
                    break
        if paren_count == 0 and start_counting:
            break
        current_line += 1

    # Extract the function signature
    signature_lines = lines[func_def_start:signature_end + 1]

    # Check if current_user already exists
    full_signature = '\n'.join(signature_lines)
    if 'current_user' in full_signature:
        print(f"  Already has current_user at line {route_line}")
        return content

    # Determine where to insert current_user
    auth_param = "    current_user: TokenData = Depends(get_current_user_with_org),"

    if is_get_with_query:
        # Insert as first parameter (after function name)
        insert_line = func_def_start + 1
        if insert_line < len(lines):
            lines.insert(insert_line, auth_param)
    else:
        # Insert before closing ) - find last parameter
        insert_line = signature_end
        # Go back to find last parameter line
        while insert_line > func_def_start and lines[insert_line].strip() in [')', ') ->']:
            insert_line -= 1
        insert_line += 1
        lines.insert(insert_line, auth_param)

    # Now add audit logging at the start of the function body
    # Find the docstring end or function body start
    body_start = signature_end + 1
    while body_start < len(lines):
        line = lines[body_start].strip()
        if line and not line.startswith('"""') and not line.startswith("'''"):
            # Check if we're past the docstring
            prev_lines = '\n'.join(lines[func_def_start:body_start])
            if '"""' in prev_lines:
                # Count quotes
                quote_count = prev_lines.count('"""')
                if quote_count >= 2 or (quote_count == 1 and '"""' in line):
                    # Past docstring
                    break
        body_start += 1

    # Add audit logging
    audit_lines = [
        '    add_span_attribute("user_id", current_user.user_id)',
        '    add_span_attribute("organization_id", str(current_user.organization_id))',
        ''
    ]

    # Check if audit logging already exists
    if body_start < len(lines) and 'add_span_attribute("user_id"' not in '\n'.join(lines[body_start:body_start+5]):
        for audit_line in reversed(audit_lines):
            lines.insert(body_start, audit_line)

    return '\n'.join(lines)


# Service routes to protect (from migration guide)
SERVICES_TO_PROTECT = {
    "services/fcds/diagnosis/main.py": [
        (230, False),  # POST /v1/diagnose
        (297, False),  # POST /v1/locate
        (354, True),   # GET /v1/history (has query params)
        (427, True),   # GET /v1/statistics (has query params)
        (460, False),  # POST /v1/history/{event_id}/outcome
    ],
    "services/fcds/situation/main.py": [
        (246, False),  # POST /v1/evaluate
        (309, True),   # GET /v1/status
        (333, False),  # POST /v1/predict
    ],
}


def main():
    """Main execution."""
    base_path = Path(__file__).parent.parent

    print("=" * 70)
    print("Adding Authentication Protection to API Routes")
    print("=" * 70)
    print()

    total_routes = 0
    protected_routes = 0

    for service_path, routes in SERVICES_TO_PROTECT.items():
        full_path = base_path / service_path
        if not full_path.exists():
            print(f"❌ Service not found: {service_path}")
            continue

        print(f"📝 Processing: {service_path}")
        content = full_path.read_text()
        original_content = content

        # Sort routes by line number (descending) to avoid line number shifts
        for route_line, is_get_with_query in sorted(routes, reverse=True):
            total_routes += 1
            print(f"  Adding auth to route at line {route_line}...", end=" ")
            content = add_auth_to_route(content, route_line, is_get_with_query)
            if content != original_content:
                protected_routes += 1
                print("✅")
                original_content = content
            else:
                print("⏭️  (skipped)")

        # Write back
        full_path.write_text(content)
        print(f"  ✅ Updated {service_path}")
        print()

    print("=" * 70)
    print(f"Summary: Protected {protected_routes}/{total_routes} routes")
    print("=" * 70)

    return 0 if protected_routes == total_routes else 1


if __name__ == "__main__":
    sys.exit(main())
