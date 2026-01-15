"""
Dependency health scanner using pip-audit.

Detects vulnerable and outdated package dependencies.
"""

import json
import subprocess
from typing import Optional

from shared.debt.models import (
    DebtCategory,
    DebtItem,
    DebtSeverity,
    EffortEstimate,
)


def get_severity_from_cvss(score: Optional[float]) -> DebtSeverity:
    """Map CVSS score to debt severity."""
    if score is None:
        return DebtSeverity.MEDIUM
    if score >= 9.0:
        return DebtSeverity.CRITICAL
    elif score >= 7.0:
        return DebtSeverity.HIGH
    elif score >= 4.0:
        return DebtSeverity.MEDIUM
    elif score >= 0.1:
        return DebtSeverity.LOW
    return DebtSeverity.INFO


class DependencyScanner:
    """Scanner for dependency vulnerabilities and health."""

    def __init__(
        self,
        check_outdated: bool = True,
        outdated_threshold_days: int = 180,
    ):
        """
        Initialize dependency scanner.

        Args:
            check_outdated: Whether to check for outdated packages
            outdated_threshold_days: Days after which a package is considered outdated
        """
        self.check_outdated = check_outdated
        self.outdated_threshold_days = outdated_threshold_days

    def scan_vulnerabilities(self) -> list[DebtItem]:
        """
        Scan for dependency vulnerabilities using pip-audit.

        Returns:
            List of DebtItem objects for found vulnerabilities
        """
        items = []

        try:
            # Run pip-audit with JSON output
            result = subprocess.run(
                ["pip-audit", "-f", "json", "--progress-spinner", "off"],
                capture_output=True,
                text=True,
                timeout=300,
            )

            # pip-audit returns non-zero if vulnerabilities found
            if result.stdout:
                data = json.loads(result.stdout)
                dependencies = data.get("dependencies", [])

                for dep in dependencies:
                    vulns = dep.get("vulns", [])
                    for vuln in vulns:
                        items.append(
                            self._create_vulnerability_item(dep, vuln)
                        )

        except FileNotFoundError:
            # pip-audit not installed
            pass
        except json.JSONDecodeError:
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _create_vulnerability_item(
        self,
        dep: dict,
        vuln: dict,
    ) -> DebtItem:
        """Create a DebtItem from a vulnerability report."""
        package_name = dep.get("name", "unknown")
        version = dep.get("version", "unknown")
        vuln_id = vuln.get("id", "unknown")
        fix_versions = vuln.get("fix_versions", [])
        description = vuln.get("description", "No description available")

        # Get CVSS score if available
        aliases = vuln.get("aliases", [])
        cvss_score = None
        for alias in aliases:
            if alias.startswith("CVE-"):
                # Would need to look up CVSS score
                break

        severity = get_severity_from_cvss(cvss_score)

        fix_info = ""
        if fix_versions:
            fix_info = f" Fix available in version(s): {', '.join(fix_versions)}"

        return DebtItem(
            file_path="pyproject.toml",  # Assume pyproject.toml for dependencies
            line_start=1,
            category=DebtCategory.DEPENDENCY,
            severity=severity,
            title=f"Vulnerable dependency: {package_name}=={version}",
            description=(
                f"Package {package_name} {version} has vulnerability {vuln_id}. "
                f"{description[:200]}{'...' if len(description) > 200 else ''}"
                f"{fix_info}"
            ),
            effort_estimate=EffortEstimate.S if fix_versions else EffortEstimate.M,
            detector="pip-audit",
            rule_id=vuln_id,
            auto_fixable=bool(fix_versions),
        )

    def scan_outdated(self) -> list[DebtItem]:
        """
        Scan for outdated dependencies.

        Returns:
            List of DebtItem objects for outdated packages
        """
        if not self.check_outdated:
            return []

        items = []

        try:
            # Run pip list --outdated with JSON output
            result = subprocess.run(
                ["pip", "list", "--outdated", "--format=json"],
                capture_output=True,
                text=True,
                timeout=120,
            )

            if result.returncode == 0 and result.stdout:
                packages = json.loads(result.stdout)

                for pkg in packages:
                    items.append(self._create_outdated_item(pkg))

        except FileNotFoundError:
            pass
        except json.JSONDecodeError:
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _create_outdated_item(self, pkg: dict) -> DebtItem:
        """Create a DebtItem for an outdated package."""
        name = pkg.get("name", "unknown")
        version = pkg.get("version", "unknown")
        latest_version = pkg.get("latest_version", "unknown")
        latest_filetype = pkg.get("latest_filetype", "wheel")

        return DebtItem(
            file_path="pyproject.toml",
            line_start=1,
            category=DebtCategory.DEPENDENCY,
            severity=DebtSeverity.LOW,
            title=f"Outdated dependency: {name}",
            description=(
                f"Package {name} is at version {version}, "
                f"but version {latest_version} is available ({latest_filetype})."
            ),
            effort_estimate=EffortEstimate.XS,
            detector="pip",
            rule_id="OUTDATED",
            auto_fixable=True,
        )

    def scan(self, paths: Optional[list[str]] = None) -> list[DebtItem]:
        """
        Run all dependency scans.

        Args:
            paths: Not used, but included for interface consistency

        Returns:
            Combined list of all dependency-related debt items
        """
        items = []
        items.extend(self.scan_vulnerabilities())
        items.extend(self.scan_outdated())
        return items
