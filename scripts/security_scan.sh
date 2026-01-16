#!/bin/bash
# Security scanning script for Grid AutoPilot
# Runs multiple security scanners and generates reports
#
# Usage:
#   ./scripts/security_scan.sh [options]
#
# Options:
#   --all          Run all security scans (default)
#   --dependencies Scan Python dependencies for vulnerabilities
#   --code         Scan Python code for security issues
#   --secrets      Scan for hardcoded secrets
#   --containers   Scan Docker images
#   --iac          Scan Infrastructure as Code
#   --output DIR   Output directory for reports (default: security-reports/)

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default options
RUN_ALL=true
RUN_DEPS=false
RUN_CODE=false
RUN_SECRETS=false
RUN_CONTAINERS=false
RUN_IAC=false
OUTPUT_DIR="security-reports"

# Parse arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --all)
      RUN_ALL=true
      shift
      ;;
    --dependencies)
      RUN_ALL=false
      RUN_DEPS=true
      shift
      ;;
    --code)
      RUN_ALL=false
      RUN_CODE=true
      shift
      ;;
    --secrets)
      RUN_ALL=false
      RUN_SECRETS=true
      shift
      ;;
    --containers)
      RUN_ALL=false
      RUN_CONTAINERS=true
      shift
      ;;
    --iac)
      RUN_ALL=false
      RUN_IAC=true
      shift
      ;;
    --output)
      OUTPUT_DIR="$2"
      shift 2
      ;;
    *)
      echo "Unknown option: $1"
      exit 1
      ;;
  esac
done

# Create output directory
mkdir -p "$OUTPUT_DIR"

echo -e "${GREEN}Grid AutoPilot Security Scanner${NC}"
echo "================================"
echo ""
echo "Output directory: $OUTPUT_DIR"
echo ""

# Function to check if command exists
command_exists() {
  command -v "$1" >/dev/null 2>&1
}

# Function to print section header
print_header() {
  echo ""
  echo -e "${YELLOW}▶ $1${NC}"
  echo "----------------------------------------"
}

# Function to print success
print_success() {
  echo -e "${GREEN}✓ $1${NC}"
}

# Function to print error
print_error() {
  echo -e "${RED}✗ $1${NC}"
}

# 1. Dependency Vulnerability Scanning
if [[ "$RUN_ALL" == true ]] || [[ "$RUN_DEPS" == true ]]; then
  print_header "Scanning Python Dependencies"

  if ! command_exists safety; then
    echo "Installing safety..."
    pip install safety
  fi

  # Collect all requirements files
  find . -name 'requirements.txt' -not -path './venv/*' -not -path './.venv/*' -exec cat {} \; > "$OUTPUT_DIR/all-requirements.txt"

  # Run safety check
  if safety check --file "$OUTPUT_DIR/all-requirements.txt" --output json > "$OUTPUT_DIR/safety-report.json" 2>&1; then
    print_success "No vulnerabilities found in dependencies"
  else
    print_error "Vulnerabilities found in dependencies (see $OUTPUT_DIR/safety-report.json)"
  fi

  # Generate text report
  safety check --file "$OUTPUT_DIR/all-requirements.txt" --output text > "$OUTPUT_DIR/safety-report.txt" 2>&1 || true
fi

# 2. Static Code Analysis (SAST)
if [[ "$RUN_ALL" == true ]] || [[ "$RUN_CODE" == true ]]; then
  print_header "Running Static Code Analysis (Bandit)"

  if ! command_exists bandit; then
    echo "Installing bandit..."
    pip install bandit[toml]
  fi

  # Scan all Python code
  if bandit -r services/ shared/ -f json -o "$OUTPUT_DIR/bandit-report.json" 2>&1; then
    print_success "No security issues found in code"
  else
    print_error "Security issues found in code (see $OUTPUT_DIR/bandit-report.json)"
  fi

  # Generate text report
  bandit -r services/ shared/ -f txt > "$OUTPUT_DIR/bandit-report.txt" 2>&1 || true

  # Generate HTML report
  if command_exists bandit-html; then
    bandit -r services/ shared/ -f html -o "$OUTPUT_DIR/bandit-report.html" 2>&1 || true
  fi
fi

# 3. Secret Scanning
if [[ "$RUN_ALL" == true ]] || [[ "$RUN_SECRETS" == true ]]; then
  print_header "Scanning for Hardcoded Secrets"

  if ! command_exists gitleaks; then
    echo "gitleaks not found. Install from: https://github.com/gitleaks/gitleaks"
    echo "Skipping secret scanning..."
  else
    # Run gitleaks
    if gitleaks detect --source . --report-path "$OUTPUT_DIR/gitleaks-report.json" 2>&1; then
      print_success "No secrets found"
    else
      print_error "Secrets found (see $OUTPUT_DIR/gitleaks-report.json)"
    fi
  fi

  # Alternative: Use detect-secrets if gitleaks not available
  if ! command_exists gitleaks && command_exists detect-secrets; then
    if detect-secrets scan --all-files --force-use-all-plugins > "$OUTPUT_DIR/detect-secrets-report.json" 2>&1; then
      print_success "No secrets found (detect-secrets)"
    else
      print_error "Secrets found (see $OUTPUT_DIR/detect-secrets-report.json)"
    fi
  fi
fi

# 4. Container Image Scanning
if [[ "$RUN_ALL" == true ]] || [[ "$RUN_CONTAINERS" == true ]]; then
  print_header "Scanning Container Images"

  if ! command_exists trivy; then
    echo "trivy not found. Install from: https://aquasecurity.github.io/trivy"
    echo "Skipping container scanning..."
  else
    # Find Dockerfiles and build images for scanning
    while IFS= read -r dockerfile; do
      dir=$(dirname "$dockerfile")
      service=$(basename "$dir")

      echo "Scanning $service..."

      # Build image (if not already built)
      IMAGE="grid-autopilot/$service:latest"
      if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
        echo "Building $IMAGE..."
        docker build -t "$IMAGE" -f "$dockerfile" . 2>&1 || continue
      fi

      # Scan image
      trivy image --format json --output "$OUTPUT_DIR/trivy-$service.json" "$IMAGE" 2>&1 || true
    done < <(find services/ -name Dockerfile)

    print_success "Container scanning complete"
  fi
fi

# 5. Infrastructure as Code Scanning
if [[ "$RUN_ALL" == true ]] || [[ "$RUN_IAC" == true ]]; then
  print_header "Scanning Infrastructure as Code"

  if ! command_exists trivy; then
    echo "trivy not found. Install from: https://aquasecurity.github.io/trivy"
    echo "Skipping IaC scanning..."
  else
    # Scan Kubernetes manifests
    if [ -d "infrastructure/k8s" ]; then
      trivy config --format json --output "$OUTPUT_DIR/trivy-k8s.json" infrastructure/k8s/ 2>&1 || true
    fi

    # Scan Helm charts
    if [ -d "infrastructure/helm" ]; then
      trivy config --format json --output "$OUTPUT_DIR/trivy-helm.json" infrastructure/helm/ 2>&1 || true
    fi

    # Scan Docker Compose files
    if [ -f "docker-compose.yml" ]; then
      trivy config --format json --output "$OUTPUT_DIR/trivy-docker-compose.json" docker-compose.yml 2>&1 || true
    fi

    print_success "IaC scanning complete"
  fi
fi

# Generate summary report
print_header "Generating Summary Report"

cat > "$OUTPUT_DIR/security-summary.md" <<EOF
# Security Scan Summary

**Scan Date:** $(date -u +"%Y-%m-%d %H:%M:%S UTC")
**Repository:** Grid AutoPilot
**Branch:** $(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")
**Commit:** $(git rev-parse HEAD 2>/dev/null || echo "unknown")

## Scans Performed

EOF

if [[ "$RUN_ALL" == true ]] || [[ "$RUN_DEPS" == true ]]; then
  echo "- ✅ Dependency Vulnerability Scan (Safety)" >> "$OUTPUT_DIR/security-summary.md"
  if [ -f "$OUTPUT_DIR/safety-report.json" ]; then
    VULN_COUNT=$(jq '.vulnerabilities | length' "$OUTPUT_DIR/safety-report.json" 2>/dev/null || echo "0")
    echo "  - Vulnerabilities found: $VULN_COUNT" >> "$OUTPUT_DIR/security-summary.md"
  fi
fi

if [[ "$RUN_ALL" == true ]] || [[ "$RUN_CODE" == true ]]; then
  echo "- ✅ Static Code Analysis (Bandit)" >> "$OUTPUT_DIR/security-summary.md"
  if [ -f "$OUTPUT_DIR/bandit-report.json" ]; then
    ISSUE_COUNT=$(jq '.results | length' "$OUTPUT_DIR/bandit-report.json" 2>/dev/null || echo "0")
    echo "  - Security issues found: $ISSUE_COUNT" >> "$OUTPUT_DIR/security-summary.md"
  fi
fi

if [[ "$RUN_ALL" == true ]] || [[ "$RUN_SECRETS" == true ]]; then
  echo "- ✅ Secret Scanning (Gitleaks)" >> "$OUTPUT_DIR/security-summary.md"
fi

if [[ "$RUN_ALL" == true ]] || [[ "$RUN_CONTAINERS" == true ]]; then
  echo "- ✅ Container Image Scanning (Trivy)" >> "$OUTPUT_DIR/security-summary.md"
fi

if [[ "$RUN_ALL" == true ]] || [[ "$RUN_IAC" == true ]]; then
  echo "- ✅ Infrastructure as Code Scanning (Trivy)" >> "$OUTPUT_DIR/security-summary.md"
fi

cat >> "$OUTPUT_DIR/security-summary.md" <<EOF

## Report Files

EOF

ls -1 "$OUTPUT_DIR" | grep -E '\.(json|txt|html)$' | while read -r file; do
  echo "- \`$file\`" >> "$OUTPUT_DIR/security-summary.md"
done

cat >> "$OUTPUT_DIR/security-summary.md" <<EOF

## Remediation Steps

1. Review all reports in the \`$OUTPUT_DIR/\` directory
2. Prioritize fixing HIGH and CRITICAL severity issues
3. Update vulnerable dependencies: \`pip install --upgrade <package>\`
4. Fix code security issues identified by Bandit
5. Remove any hardcoded secrets and use environment variables or secret managers
6. Update base Docker images to latest secure versions
7. Apply security patches to Kubernetes configurations

## Tools Used

- **Safety**: Python dependency vulnerability checker
- **Bandit**: Python SAST tool
- **Gitleaks**: Secret detection tool
- **Trivy**: Container and IaC security scanner
- **detect-secrets**: Alternative secret scanner

For more information on security best practices, see \`docs/SECURITY_ENCRYPTION_GUIDE.md\`
EOF

print_success "Summary report generated: $OUTPUT_DIR/security-summary.md"

# Display summary
echo ""
cat "$OUTPUT_DIR/security-summary.md"

echo ""
print_header "Security Scan Complete"
echo "Review reports in: $OUTPUT_DIR/"
echo ""
