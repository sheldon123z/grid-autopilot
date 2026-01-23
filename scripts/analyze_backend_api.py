#!/usr/bin/env python3
"""
Backend API endpoints analyzer
Extracts all API endpoints from backend services
"""

import ast
import os
import re
import json
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


class APIDetector(ast.NodeVisitor):
    """Detect FastAPI route decorators and endpoints"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.endpoints = []
        self.imports = set()
        self.router_name = None

    def visit_ImportFrom(self, node):
        """Track imports from fastapi"""
        if node.module and "fastapi" in node.module:
            for alias in node.names:
                if alias.name in ["APIRouter", "app", "router"]:
                    self.imports.add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_Import(self, node):
        """Track imports from fastapi"""
        for alias in node.names:
            if "fastapi" in alias.name and alias.name in ["APIRouter", "app", "router"]:
                self.imports.add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        """Extract endpoint information from decorated functions"""
        if not node.decorator_list:
            self.generic_visit(node)
            return

        for decorator in node.decorator_list:
            # Handle @router.get/post/put/delete/patch
            if isinstance(decorator, ast.Call):
                func = decorator.func
                if isinstance(func, ast.Attribute):
                    if func.attr in ["get", "post", "put", "delete", "patch", "options", "head"]:
                        method = func.attr.upper()
                        path = self._extract_string_arg(decorator)
                        if path:
                            endpoint = {
                                "method": method,
                                "path": path,
                                "function_name": node.name,
                                "file": self.file_path,
                                "line": node.lineno,
                                "params": self._extract_params(node),
                                "response_model": self._extract_response_model(decorator),
                            }
                            self.endpoints.append(endpoint)
            # Handle @router.get/post/put/delete/patch without args (rare)
            elif isinstance(decorator, ast.Attribute):
                if decorator.attr in ["get", "post", "put", "delete", "patch", "options", "head"]:
                    endpoint = {
                        "method": decorator.attr.upper(),
                        "path": "/",  # Default path
                        "function_name": node.name,
                        "file": self.file_path,
                        "line": node.lineno,
                        "params": self._extract_params(node),
                        "response_model": None,
                    }
                    self.endpoints.append(endpoint)

        self.generic_visit(node)

    def _extract_string_arg(self, call_node) -> str:
        """Extract string argument from decorator call"""
        if call_node.args and isinstance(call_node.args[0], (ast.Str, ast.Constant)):
            return (
                call_node.args[0].s
                if isinstance(call_node.args[0], ast.Str)
                else call_node.args[0].value
            )
        return ""

    def _extract_params(self, node) -> List[str]:
        """Extract function parameters"""
        params = []
        for arg in node.args.args:
            if arg.arg not in ["self", "cls"]:
                params.append(arg.arg)
        return params

    def _extract_response_model(self, decorator) -> str:
        """Extract response_model from decorator"""
        for keyword in decorator.keywords:
            if keyword.arg == "response_model" and isinstance(
                keyword.value, (ast.Name, ast.Attribute)
            ):
                if isinstance(keyword.value, ast.Name):
                    return keyword.value.id
                elif isinstance(keyword.value, ast.Attribute):
                    return f"{keyword.value.value.id}.{keyword.value.attr}"
        return None


def extract_router_prefix(file_path: str) -> str:
    """Extract router prefix from file"""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
        # Match router = APIRouter(prefix="/...")
        match = re.search(r'APIRouter\([^)]*prefix=["\']([^"\']+)["\']', content)
        if match:
            return match.group(1)
    return ""


def analyze_backend_api(root_dir: str) -> Dict[str, Any]:
    """Analyze all backend API endpoints"""
    services_dir = Path(root_dir) / "services"
    results = {"services": {}, "total_endpoints": 0}

    if not services_dir.exists():
        print(f"Services directory not found: {services_dir}")
        return results

    for service_dir in services_dir.iterdir():
        if not service_dir.is_dir() or service_dir.name.startswith("."):
            continue

        api_dirs = list(service_dir.glob("**/api"))
        if not api_dirs:
            continue

        service_name = service_dir.name
        service_endpoints = []

        for api_dir in api_dirs:
            for py_file in api_dir.rglob("*.py"):
                if "__pycache__" in str(py_file) or "__init__" in py_file.name:
                    continue

                try:
                    with open(py_file, "r", encoding="utf-8") as f:
                        content = f.read()
                        # Skip files without router decorators
                        if "@router" not in content and "@app" not in content:
                            continue

                        tree = ast.parse(content)
                        detector = APIDetector(str(py_file.relative_to(root_dir)))
                        detector.visit(tree)

                        if detector.endpoints:
                            prefix = extract_router_prefix(py_file)
                            for endpoint in detector.endpoints:
                                endpoint["prefix"] = prefix
                                endpoint["full_path"] = f"{prefix}{endpoint['path']}"
                                service_endpoints.append(endpoint)
                except Exception as e:
                    print(f"Error analyzing {py_file}: {e}")

        if service_endpoints:
            results["services"][service_name] = {
                "endpoints": service_endpoints,
                "count": len(service_endpoints),
            }
            results["total_endpoints"] += len(service_endpoints)

    return results


if __name__ == "__main__":
    root_dir = Path(__file__).parent.parent
    results = analyze_backend_api(root_dir)

    # Save to JSON
    output_file = Path(__file__).parent / "backend_api_analysis.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Print summary
    print(f"\n=== Backend API Analysis ===")
    print(f"Total services analyzed: {len(results['services'])}")
    print(f"Total endpoints found: {results['total_endpoints']}")
    print(f"\nResults saved to: {output_file}")

    for service, data in results["services"].items():
        print(f"\n{service}: {data['count']} endpoints")
        for endpoint in data["endpoints"][:3]:  # Show first 3
            print(f"  - {endpoint['method']} {endpoint['full_path']}")
        if data["count"] > 3:
            print(f"  ... and {data['count'] - 3} more")
