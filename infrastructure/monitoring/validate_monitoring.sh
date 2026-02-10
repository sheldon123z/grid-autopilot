#!/bin/bash
# Validation script for user-management monitoring configuration
# Usage: ./validate_monitoring.sh

set -e

echo "================================================"
echo "User Management Monitoring Validation"
echo "================================================"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track overall status
VALIDATION_PASSED=true

# Function to print status
print_status() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
    else
        echo -e "${RED}✗${NC} $2"
        VALIDATION_PASSED=false
    fi
}

print_info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

# 1. Validate CI workflow YAML
echo "1. Validating CI workflow configuration..."
python3 -c "
import yaml
import sys

try:
    with open('.github/workflows/ci.yml', 'r') as f:
        workflow = yaml.safe_load(f)

    # Check for user-management-coverage job
    if 'user-management-coverage' not in workflow.get('jobs', {}):
        print('Error: user-management-coverage job not found')
        sys.exit(1)

    job = workflow['jobs']['user-management-coverage']

    # Validate services
    services = job.get('services', {})
    if 'postgres' not in services:
        print('Error: PostgreSQL service not configured')
        sys.exit(1)
    if 'redis' not in services:
        print('Error: Redis service not configured')
        sys.exit(1)

    # Check for coverage step
    steps = job.get('steps', [])
    has_coverage_step = any('coverage' in str(step).lower() for step in steps)
    if not has_coverage_step:
        print('Error: Coverage step not found')
        sys.exit(1)

    print('CI workflow structure is valid')
    sys.exit(0)
except Exception as e:
    print(f'Error: {e}')
    sys.exit(1)
"
print_status $? "CI workflow YAML syntax and structure"
echo ""

# 2. Validate Prometheus alerts
echo "2. Validating Prometheus alert rules..."

# Check if promtool is available
if command -v promtool &> /dev/null; then
    promtool check rules infrastructure/monitoring/user-management-alerts.yaml
    print_status $? "Prometheus alert rules (promtool)"
else
    print_info "promtool not available, using Python validation"
    python3 -c "
import yaml
import sys

try:
    with open('infrastructure/monitoring/user-management-alerts.yaml', 'r') as f:
        alerts = yaml.safe_load(f)

    # Validate structure
    if 'groups' not in alerts:
        print('Error: Missing \"groups\" key')
        sys.exit(1)

    required_alerts = [
        'JWTSecretKeyInsecure',
        'HighAuthenticationFailureRate',
        'AccountLockoutSpike',
        'RateLimitExceeded'
    ]

    all_alert_names = []
    for group in alerts['groups']:
        for rule in group.get('rules', []):
            alert_name = rule.get('alert')
            if alert_name:
                all_alert_names.append(alert_name)

            # Validate required fields
            if 'expr' not in rule:
                print(f'Error: Rule {alert_name} missing \"expr\" field')
                sys.exit(1)
            if 'labels' not in rule:
                print(f'Error: Rule {alert_name} missing \"labels\" field')
                sys.exit(1)
            if 'annotations' not in rule:
                print(f'Error: Rule {alert_name} missing \"annotations\" field')
                sys.exit(1)

    # Check for required security alerts
    missing_alerts = [a for a in required_alerts if a not in all_alert_names]
    if missing_alerts:
        print(f'Error: Missing required alerts: {missing_alerts}')
        sys.exit(1)

    print(f'Found {len(all_alert_names)} alert rules across {len(alerts[\"groups\"])} groups')
    print(f'All required security alerts present: {required_alerts}')
    sys.exit(0)
except Exception as e:
    print(f'Error: {e}')
    sys.exit(1)
"
    print_status $? "Prometheus alert rules structure"
fi
echo ""

# 3. Validate Grafana dashboard
echo "3. Validating Grafana dashboard..."
python3 -c "
import json
import sys

try:
    with open('infrastructure/monitoring/grafana/user-management-dashboard.json', 'r') as f:
        dashboard = json.load(f)

    # Validate structure
    if 'dashboard' not in dashboard:
        print('Error: Missing \"dashboard\" key')
        sys.exit(1)

    dash = dashboard['dashboard']

    # Check required fields
    if 'title' not in dash:
        print('Error: Missing dashboard title')
        sys.exit(1)

    if 'panels' not in dash:
        print('Error: Missing panels')
        sys.exit(1)

    panels = dash['panels']
    panel_count = len(panels)

    if panel_count < 15:
        print(f'Warning: Only {panel_count} panels (expected at least 15)')

    # Check for key panel types
    panel_types = {}
    for panel in panels:
        panel_type = panel.get('type', 'unknown')
        panel_types[panel_type] = panel_types.get(panel_type, 0) + 1

    print(f'Dashboard: {dash[\"title\"]}')
    print(f'Panels: {panel_count}')
    print(f'Panel types: {dict(panel_types)}')

    # Validate panel categories
    required_panel_titles = [
        'API Request Rate',
        'Authentication',
        'Database',
        'Cache',
        'CPU',
        'Memory'
    ]

    panel_titles = [p.get('title', '') for p in panels]
    for required in required_panel_titles:
        found = any(required.lower() in title.lower() for title in panel_titles)
        if not found:
            print(f'Warning: No panel found containing \"{required}\"')

    sys.exit(0)
except json.JSONDecodeError as e:
    print(f'Error: Invalid JSON - {e}')
    sys.exit(1)
except Exception as e:
    print(f'Error: {e}')
    sys.exit(1)
"
print_status $? "Grafana dashboard JSON"
echo ""

# 4. Check user-management service test configuration
echo "4. Validating user-management service configuration..."
if [ -f "services/user_management/pytest.ini" ]; then
    # Check for coverage configuration
    if grep -q "cov-fail-under" services/user_management/pytest.ini || \
       grep -q "\-\-cov=" services/user_management/pytest.ini; then
        print_status 0 "User-management pytest coverage configured"
    else
        print_status 1 "User-management pytest coverage not configured"
    fi
else
    print_status 1 "User-management pytest.ini not found"
fi

if [ -f "services/user_management/.coveragerc" ]; then
    print_status 0 "User-management .coveragerc exists"
else
    print_status 1 "User-management .coveragerc not found"
fi
echo ""

# 5. Summary
echo "================================================"
echo "Validation Summary"
echo "================================================"

if [ "$VALIDATION_PASSED" = true ]; then
    echo -e "${GREEN}✓ All validations passed!${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Deploy Prometheus alert rules:"
    echo "     kubectl create configmap user-management-alerts \\"
    echo "       --from-file=infrastructure/monitoring/user-management-alerts.yaml \\"
    echo "       -n monitoring"
    echo ""
    echo "  2. Import Grafana dashboard:"
    echo "     Upload infrastructure/monitoring/grafana/user-management-dashboard.json"
    echo "     to Grafana UI (Dashboards → Import)"
    echo ""
    echo "  3. Configure Codecov token in GitHub secrets"
    echo ""
    exit 0
else
    echo -e "${RED}✗ Validation failed!${NC}"
    echo "Please fix the errors above and run validation again."
    exit 1
fi
