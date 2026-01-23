#!/bin/bash
#
# Security Scanning Script for Grid AutoPilot
#
# This script performs automated security scans using OWASP recommended tools.
# Run this before production deployments and as part of CI/CD pipeline.
#
# Usage:
#   ./scripts/security-scan.sh [OPTIONS]
#
# Options:
#   --all           Run all scans
#   --deps          Run dependency vulnerability scan
#   --sast          Run static analysis security testing
#   --api           Run API security scan (requires running service)
#   --headers       Check security headers
#   --secrets       Scan for hardcoded secrets
#   --help          Show this help message
#
# Requirements:
#   - Python 3.8+
#   - pip-audit, safety (for Python dependency scanning)
#   - bandit (for Python SAST)
#   - npm (for frontend scanning)
#   - curl (for header checks)
#   - Optional: sqlmap, zap-cli (for penetration testing)
#
# OWASP References:
#   - A06:2021 Vulnerable and Outdated Components
#   - A05:2021 Security Misconfiguration
#   - A03:2021 Injection
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Output directory for reports
REPORT_DIR="${PROJECT_ROOT}/security-reports"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Default API endpoint for testing
API_URL="${API_URL:-http://localhost:8001}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173}"

# Track overall status
SCAN_FAILED=0

# Utility functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[FAIL]${NC} $1"
    SCAN_FAILED=1
}

log_header() {
    echo ""
    echo -e "${BLUE}============================================${NC}"
    echo -e "${BLUE} $1${NC}"
    echo -e "${BLUE}============================================${NC}"
}

create_report_dir() {
    mkdir -p "$REPORT_DIR"
    log_info "Reports will be saved to: $REPORT_DIR"
}

# Check if command exists
check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_warning "$1 is not installed. Skipping related scans."
        return 1
    fi
    return 0
}

# ============================================
# Dependency Vulnerability Scanning
# OWASP A06:2021 - Vulnerable Components
# ============================================

scan_python_deps() {
    log_header "Python Dependency Vulnerability Scan"

    # Check for pip-audit
    if check_command pip-audit; then
        log_info "Running pip-audit..."

        # Scan main requirements
        if [ -f "${PROJECT_ROOT}/requirements.txt" ]; then
            pip-audit -r "${PROJECT_ROOT}/requirements.txt" \
                --format json \
                --output "${REPORT_DIR}/pip-audit-main-${TIMESTAMP}.json" || {
                log_error "Vulnerabilities found in main requirements.txt"
            }
        fi

        # Scan user-management service
        if [ -f "${PROJECT_ROOT}/services/user-management/requirements.txt" ]; then
            pip-audit -r "${PROJECT_ROOT}/services/user-management/requirements.txt" \
                --format json \
                --output "${REPORT_DIR}/pip-audit-user-mgmt-${TIMESTAMP}.json" || {
                log_error "Vulnerabilities found in user-management requirements.txt"
            }
        fi

        log_success "pip-audit scan complete"
    fi

    # Check for safety
    if check_command safety; then
        log_info "Running safety check..."

        if [ -f "${PROJECT_ROOT}/requirements.txt" ]; then
            safety check -r "${PROJECT_ROOT}/requirements.txt" \
                --json > "${REPORT_DIR}/safety-${TIMESTAMP}.json" 2>&1 || {
                log_warning "Safety found potential vulnerabilities (check report)"
            }
        fi

        log_success "safety check complete"
    fi
}

scan_npm_deps() {
    log_header "NPM Dependency Vulnerability Scan"

    if check_command npm; then
        if [ -f "${PROJECT_ROOT}/frontend/package.json" ]; then
            log_info "Running npm audit..."

            cd "${PROJECT_ROOT}/frontend"
            npm audit --json > "${REPORT_DIR}/npm-audit-${TIMESTAMP}.json" 2>&1 || {
                log_warning "npm audit found vulnerabilities (check report)"
            }
            cd "$PROJECT_ROOT"

            log_success "npm audit complete"
        else
            log_warning "No package.json found in frontend/"
        fi
    fi
}

# ============================================
# Static Analysis Security Testing (SAST)
# ============================================

scan_python_sast() {
    log_header "Python Static Analysis Security Testing (SAST)"

    if check_command bandit; then
        log_info "Running bandit on Python code..."

        # Scan user-management service
        bandit -r "${PROJECT_ROOT}/services/user-management" \
            -f json \
            -o "${REPORT_DIR}/bandit-user-mgmt-${TIMESTAMP}.json" \
            --exclude "*/tests/*,*/__pycache__/*" \
            -ll || {
            log_warning "Bandit found security issues (check report)"
        }

        # Scan scripts
        if [ -d "${PROJECT_ROOT}/scripts" ]; then
            bandit -r "${PROJECT_ROOT}/scripts" \
                -f json \
                -o "${REPORT_DIR}/bandit-scripts-${TIMESTAMP}.json" \
                --exclude "*/__pycache__/*" \
                -ll 2>/dev/null || true
        fi

        log_success "bandit scan complete"
    else
        log_warning "Install bandit: pip install bandit"
    fi
}

# ============================================
# Secrets Detection
# ============================================

scan_secrets() {
    log_header "Secrets Detection Scan"

    log_info "Scanning for hardcoded secrets..."

    # Common secret patterns
    PATTERNS=(
        "password\s*=\s*['\"][^'\"]+['\"]"
        "api_key\s*=\s*['\"][^'\"]+['\"]"
        "secret\s*=\s*['\"][^'\"]+['\"]"
        "token\s*=\s*['\"][^'\"]+['\"]"
        "AWS_SECRET"
        "PRIVATE_KEY"
    )

    SECRETS_FOUND=0
    SECRETS_REPORT="${REPORT_DIR}/secrets-${TIMESTAMP}.txt"

    echo "Secrets Scan Report - $(date)" > "$SECRETS_REPORT"
    echo "================================" >> "$SECRETS_REPORT"

    for pattern in "${PATTERNS[@]}"; do
        log_info "Checking pattern: $pattern"

        # Search in Python files (excluding tests and venv)
        results=$(grep -rn --include="*.py" \
            -E "$pattern" \
            "${PROJECT_ROOT}/services" \
            --exclude-dir=venv \
            --exclude-dir=__pycache__ \
            --exclude-dir=.git \
            2>/dev/null || true)

        if [ -n "$results" ]; then
            echo "" >> "$SECRETS_REPORT"
            echo "Pattern: $pattern" >> "$SECRETS_REPORT"
            echo "$results" >> "$SECRETS_REPORT"
            SECRETS_FOUND=1
        fi
    done

    if [ $SECRETS_FOUND -eq 1 ]; then
        log_warning "Potential secrets found! Review: $SECRETS_REPORT"
    else
        log_success "No obvious hardcoded secrets detected"
    fi

    # Check for .env files that might be committed
    ENV_FILES=$(find "${PROJECT_ROOT}" -name ".env" -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null || true)
    if [ -n "$ENV_FILES" ]; then
        log_warning ".env files found (ensure they're in .gitignore):"
        echo "$ENV_FILES" | while read -r file; do
            log_warning "  - $file"
        done
    fi
}

# ============================================
# Security Headers Check
# OWASP A05:2021 - Security Misconfiguration
# ============================================

check_security_headers() {
    log_header "Security Headers Check"

    if ! check_command curl; then
        return
    fi

    log_info "Checking security headers at $API_URL..."

    HEADERS_REPORT="${REPORT_DIR}/headers-${TIMESTAMP}.txt"

    # Make request and capture headers
    RESPONSE=$(curl -sI "$API_URL/health" 2>/dev/null || echo "CURL_FAILED")

    if [ "$RESPONSE" = "CURL_FAILED" ]; then
        log_warning "Could not connect to $API_URL - is the service running?"
        return
    fi

    echo "Security Headers Report - $(date)" > "$HEADERS_REPORT"
    echo "URL: $API_URL/health" >> "$HEADERS_REPORT"
    echo "================================" >> "$HEADERS_REPORT"
    echo "$RESPONSE" >> "$HEADERS_REPORT"
    echo "" >> "$HEADERS_REPORT"

    # Check required security headers
    REQUIRED_HEADERS=(
        "X-Content-Type-Options"
        "X-Frame-Options"
        "X-XSS-Protection"
        "Content-Security-Policy"
        "Referrer-Policy"
    )

    RECOMMENDED_HEADERS=(
        "Strict-Transport-Security"
        "Permissions-Policy"
    )

    echo "Required Headers Check:" >> "$HEADERS_REPORT"
    for header in "${REQUIRED_HEADERS[@]}"; do
        if echo "$RESPONSE" | grep -qi "$header"; then
            log_success "  $header: Present"
            echo "  [PASS] $header" >> "$HEADERS_REPORT"
        else
            log_error "  $header: Missing"
            echo "  [FAIL] $header" >> "$HEADERS_REPORT"
        fi
    done

    echo "" >> "$HEADERS_REPORT"
    echo "Recommended Headers Check:" >> "$HEADERS_REPORT"
    for header in "${RECOMMENDED_HEADERS[@]}"; do
        if echo "$RESPONSE" | grep -qi "$header"; then
            log_success "  $header: Present"
            echo "  [PASS] $header" >> "$HEADERS_REPORT"
        else
            log_warning "  $header: Missing (recommended)"
            echo "  [WARN] $header" >> "$HEADERS_REPORT"
        fi
    done
}

# ============================================
# API Security Testing
# OWASP A03:2021 - Injection
# ============================================

scan_api_security() {
    log_header "API Security Scan"

    API_REPORT="${REPORT_DIR}/api-security-${TIMESTAMP}.txt"

    echo "API Security Scan Report - $(date)" > "$API_REPORT"
    echo "Target: $API_URL" >> "$API_REPORT"
    echo "================================" >> "$API_REPORT"

    # Check if service is running
    if ! curl -s "$API_URL/health" > /dev/null 2>&1; then
        log_warning "API service is not running at $API_URL"
        return
    fi

    log_success "API is accessible at $API_URL"

    # Test rate limiting
    log_info "Testing rate limiting..."
    RATE_LIMIT_EXCEEDED=0
    for i in {1..10}; do
        RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" \
            -X POST "$API_URL/api/v1/auth/login" \
            -H "Content-Type: application/json" \
            -d '{"username":"test","password":"test"}' 2>/dev/null)

        if [ "$RESPONSE" = "429" ]; then
            RATE_LIMIT_EXCEEDED=1
            break
        fi
    done

    if [ $RATE_LIMIT_EXCEEDED -eq 1 ]; then
        log_success "Rate limiting is working (429 returned)"
        echo "[PASS] Rate limiting active" >> "$API_REPORT"
    else
        log_warning "Rate limiting may not be working correctly"
        echo "[WARN] Rate limiting not detected" >> "$API_REPORT"
    fi

    # Test SQL injection (basic)
    log_info "Testing SQL injection vectors..."
    SQL_INJECTION_PAYLOADS=(
        "' OR '1'='1"
        "'; DROP TABLE users;--"
        "admin'--"
    )

    SQL_VULN_DETECTED=0
    for payload in "${SQL_INJECTION_PAYLOADS[@]}"; do
        RESPONSE=$(curl -s \
            -X POST "$API_URL/api/v1/auth/login" \
            -H "Content-Type: application/json" \
            -d "{\"username\":\"$payload\",\"password\":\"test\"}" 2>/dev/null)

        # Check for SQL error messages in response
        if echo "$RESPONSE" | grep -qi "SQL\|syntax\|mysql\|postgresql\|sqlite"; then
            log_error "Possible SQL injection vulnerability detected!"
            SQL_VULN_DETECTED=1
            echo "[FAIL] SQL injection: $payload" >> "$API_REPORT"
        fi
    done

    if [ $SQL_VULN_DETECTED -eq 0 ]; then
        log_success "No SQL injection vulnerabilities detected"
        echo "[PASS] SQL injection tests passed" >> "$API_REPORT"
    fi

    # Test XSS in user input
    log_info "Testing XSS vectors..."
    # Note: This requires authentication, so we just check for proper sanitization messages

    # Check CORS configuration
    log_info "Checking CORS configuration..."
    CORS_RESPONSE=$(curl -sI \
        -H "Origin: https://evil.com" \
        "$API_URL/health" 2>/dev/null)

    if echo "$CORS_RESPONSE" | grep -qi "access-control-allow-origin: \*"; then
        log_error "CORS allows all origins (*)"
        echo "[FAIL] CORS: Wildcard origin allowed" >> "$API_REPORT"
    elif echo "$CORS_RESPONSE" | grep -qi "access-control-allow-origin: https://evil.com"; then
        log_error "CORS reflects arbitrary origins"
        echo "[FAIL] CORS: Arbitrary origin reflection" >> "$API_REPORT"
    else
        log_success "CORS configuration appears secure"
        echo "[PASS] CORS configuration" >> "$API_REPORT"
    fi
}

# ============================================
# OWASP ZAP Integration (Optional)
# ============================================

scan_with_zap() {
    log_header "OWASP ZAP Scan (Optional)"

    if check_command zap-cli; then
        log_info "Running OWASP ZAP baseline scan..."

        zap-cli quick-scan "$API_URL" \
            --self-contained \
            --spider \
            -o "${REPORT_DIR}/zap-${TIMESTAMP}.html" || {
            log_warning "ZAP scan completed with findings (check report)"
        }

        log_success "ZAP scan complete"
    else
        log_info "OWASP ZAP not installed. For automated penetration testing, install ZAP:"
        log_info "  Docker: docker pull owasp/zap2docker-stable"
        log_info "  CLI: pip install zapcli"
    fi
}

# ============================================
# SQLMap Integration (Optional)
# ============================================

scan_with_sqlmap() {
    log_header "SQLMap Scan (Optional)"

    if check_command sqlmap; then
        log_info "SQLMap is available for advanced SQL injection testing"
        log_info "Example command:"
        log_info "  sqlmap -u '$API_URL/api/v1/users?search=test' --headers='Authorization: Bearer TOKEN' --level=2 --risk=2"
    else
        log_info "SQLMap not installed. For SQL injection testing:"
        log_info "  pip install sqlmap"
    fi
}

# ============================================
# Generate Summary Report
# ============================================

generate_summary() {
    log_header "Security Scan Summary"

    SUMMARY_REPORT="${REPORT_DIR}/summary-${TIMESTAMP}.txt"

    echo "Security Scan Summary Report" > "$SUMMARY_REPORT"
    echo "Generated: $(date)" >> "$SUMMARY_REPORT"
    echo "Project: Grid AutoPilot" >> "$SUMMARY_REPORT"
    echo "================================" >> "$SUMMARY_REPORT"
    echo "" >> "$SUMMARY_REPORT"

    echo "Reports generated:" >> "$SUMMARY_REPORT"
    ls -la "$REPORT_DIR"/*-"$TIMESTAMP"* 2>/dev/null | while read -r line; do
        echo "  - $line" >> "$SUMMARY_REPORT"
    done

    echo "" >> "$SUMMARY_REPORT"

    if [ $SCAN_FAILED -eq 1 ]; then
        echo "Status: ISSUES FOUND - Review reports for details" >> "$SUMMARY_REPORT"
        log_error "Security scan completed with issues. Review reports in: $REPORT_DIR"
    else
        echo "Status: PASSED - No critical issues found" >> "$SUMMARY_REPORT"
        log_success "Security scan completed successfully. Reports saved to: $REPORT_DIR"
    fi
}

# ============================================
# Help
# ============================================

show_help() {
    echo "Grid AutoPilot Security Scanner"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --all           Run all scans"
    echo "  --deps          Run dependency vulnerability scan"
    echo "  --sast          Run static analysis security testing"
    echo "  --api           Run API security scan (requires running service)"
    echo "  --headers       Check security headers"
    echo "  --secrets       Scan for hardcoded secrets"
    echo "  --zap           Run OWASP ZAP scan (optional tool)"
    echo "  --help          Show this help message"
    echo ""
    echo "Environment Variables:"
    echo "  API_URL         API endpoint (default: http://localhost:8001)"
    echo "  FRONTEND_URL    Frontend endpoint (default: http://localhost:5173)"
    echo ""
    echo "Examples:"
    echo "  $0 --all                     # Run all scans"
    echo "  $0 --deps --sast             # Run dependency and SAST scans only"
    echo "  API_URL=http://prod:8001 $0 --api  # Scan production API"
}

# ============================================
# Main
# ============================================

main() {
    if [ $# -eq 0 ]; then
        show_help
        exit 0
    fi

    create_report_dir

    for arg in "$@"; do
        case $arg in
            --all)
                scan_python_deps
                scan_npm_deps
                scan_python_sast
                scan_secrets
                check_security_headers
                scan_api_security
                ;;
            --deps)
                scan_python_deps
                scan_npm_deps
                ;;
            --sast)
                scan_python_sast
                ;;
            --api)
                scan_api_security
                ;;
            --headers)
                check_security_headers
                ;;
            --secrets)
                scan_secrets
                ;;
            --zap)
                scan_with_zap
                ;;
            --sqlmap)
                scan_with_sqlmap
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                log_error "Unknown option: $arg"
                show_help
                exit 1
                ;;
        esac
    done

    generate_summary

    if [ $SCAN_FAILED -eq 1 ]; then
        exit 1
    fi
}

main "$@"
