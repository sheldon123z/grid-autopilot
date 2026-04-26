#!/usr/bin/env python3
"""
Generate OpenAPI Schema for User Management Service

This script exports the OpenAPI (Swagger) schema to a JSON file
for documentation and API client generation purposes.

Usage:
    python scripts/generate_openapi_schema.py
"""

import json
import sys
from pathlib import Path

# Add parent directory to path to import main
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import app


def generate_openapi_schema():
    """Generate and save OpenAPI schema to file."""
    # Get OpenAPI schema
    openapi_schema = app.openapi()

    # Define output path
    output_dir = Path(__file__).parent.parent / "docs"
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / "openapi.json"

    # Write schema to file
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(openapi_schema, f, indent=2, ensure_ascii=False)

    print("✓ OpenAPI schema generated successfully")
    print(f"✓ Output file: {output_file}")
    print(f"✓ Schema version: {openapi_schema.get('openapi', 'unknown')}")
    print(f"✓ API version: {openapi_schema.get('info', {}).get('version', 'unknown')}")
    print(
        f"✓ Total endpoints: {sum(len(methods) for methods in openapi_schema.get('paths', {}).values())}"
    )

    # Print endpoint summary
    print("\n📋 Endpoint Summary:")
    paths = openapi_schema.get("paths", {})
    for path, methods in sorted(paths.items()):
        for method in methods.keys():
            if method.upper() in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
                print(f"  {method.upper():6s} {path}")

    print("\n✓ Swagger UI available at: http://localhost:8000/docs")
    print("✓ ReDoc available at: http://localhost:8000/redoc")

    return output_file


if __name__ == "__main__":
    try:
        output_file = generate_openapi_schema()
        print("\n✅ OpenAPI schema generation complete!")
    except Exception as e:
        print(f"\n❌ Error generating OpenAPI schema: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
