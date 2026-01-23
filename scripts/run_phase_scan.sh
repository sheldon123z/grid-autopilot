#!/usr/bin/env bash
# =============================================================================
# Phase-based Code Quality Scanner
# 分阶段代码质量扫描脚本
#
# Usage:
#   ./scripts/run_phase_scan.sh <phase>           # 扫描指定阶段
#   ./scripts/run_phase_scan.sh <phase> --resume  # 从中断点继续
#   ./scripts/run_phase_scan.sh <phase> --quick   # 快速扫描模式
#   ./scripts/run_phase_scan.sh --status          # 查看扫描进度
#   ./scripts/run_phase_scan.sh --all             # 扫描所有阶段
# =============================================================================

set -euo pipefail

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 目录配置
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_FILE="$PROJECT_ROOT/configs/quality/phases.yaml"
PROGRESS_FILE="$PROJECT_ROOT/.debt/progress.json"
OUTPUT_BASE="$PROJECT_ROOT/.debt/phases"

# 阶段服务映射函数 (兼容旧版 bash)
get_phase_services() {
    local phase=$1
    case $phase in
        1) echo "services/isdp/chat services/isdp/autopilot shared/agent" ;;
        2) echo "shared/llm shared/security shared/auth shared/models" ;;
        3) echo "services/gmcp/digital-twin services/gmcp/topology services/gmcp/knowledge services/gmcp/consistency" ;;
        4) echo "services/isdp/scheduling services/isdp/retrieval services/isdp/risk-check services/isdp/ticket-gen services/isdp/llm-engine" ;;
        5) echo "services/fcds/diagnosis services/fcds/alarm-fusion services/fcds/situation services/fcds/decision" ;;
        *) echo "" ;;
    esac
}

get_phase_name() {
    local phase=$1
    case $phase in
        1) echo "Core Path Services" ;;
        2) echo "Infrastructure Layer" ;;
        3) echo "GMCP Perception Layer" ;;
        4) echo "ISDP Decision Layer" ;;
        5) echo "FCDS Fault System" ;;
        *) echo "Unknown" ;;
    esac
}

get_phase_threshold() {
    local phase=$1
    case $phase in
        1) echo "60" ;;
        2) echo "65" ;;
        3) echo "70" ;;
        4) echo "75" ;;
        5) echo "80" ;;
        *) echo "60" ;;
    esac
}

# 函数: 打印帮助信息
print_help() {
    echo "Usage: $0 <phase|--all|--status> [options]"
    echo ""
    echo "Arguments:"
    echo "  <phase>     Phase number (1-5)"
    echo "  --all       Scan all phases sequentially"
    echo "  --status    Show current scan progress"
    echo ""
    echo "Options:"
    echo "  --resume    Resume from last interrupted scan"
    echo "  --quick     Quick scan mode (TODO + smells only)"
    echo "  --help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 1                  # Scan Phase 1"
    echo "  $0 1 --resume         # Resume Phase 1 scan"
    echo "  $0 --all              # Scan all phases"
    echo "  $0 --status           # Show progress"
}

# 函数: 日志输出
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 函数: 初始化进度文件
init_progress() {
    local phase=$1
    local phase_name
    phase_name=$(get_phase_name "$phase")
    mkdir -p "$(dirname "$PROGRESS_FILE")"

    cat > "$PROGRESS_FILE" << EOF
{
    "current_phase": $phase,
    "phase_name": "$phase_name",
    "status": "in_progress",
    "started_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
    "completed_services": [],
    "pending_services": [],
    "failed_services": [],
    "results": {}
}
EOF
    log_info "Initialized progress file for Phase $phase"
}

# 函数: 更新进度
update_progress() {
    local service=$1
    local status=$2
    local health_score=${3:-0}

    if [[ ! -f "$PROGRESS_FILE" ]]; then
        return
    fi

    # 使用 Python 更新 JSON (更可靠)
    python3 << EOF
import json
from datetime import datetime

with open("$PROGRESS_FILE", "r") as f:
    progress = json.load(f)

service = "$service"
status = "$status"
health_score = $health_score

if status == "completed":
    if service not in progress["completed_services"]:
        progress["completed_services"].append(service)
    if service in progress["pending_services"]:
        progress["pending_services"].remove(service)
    progress["results"][service] = {
        "health_score": health_score,
        "scanned_at": datetime.utcnow().isoformat() + "Z"
    }
elif status == "failed":
    if service not in progress["failed_services"]:
        progress["failed_services"].append(service)
    if service in progress["pending_services"]:
        progress["pending_services"].remove(service)
elif status == "pending":
    if service not in progress["pending_services"]:
        progress["pending_services"].append(service)

progress["last_updated"] = datetime.utcnow().isoformat() + "Z"

with open("$PROGRESS_FILE", "w") as f:
    json.dump(progress, f, indent=2)
EOF
}

# 函数: 获取待扫描服务
get_pending_services_list() {
    local phase=$1
    local resume=$2
    local all_services
    all_services=$(get_phase_services "$phase")

    if [[ "$resume" == "true" && -f "$PROGRESS_FILE" ]]; then
        # 从进度文件读取待扫描服务
        python3 << EOF
import json
with open("$PROGRESS_FILE", "r") as f:
    progress = json.load(f)
completed = set(progress.get("completed_services", []))
all_services = "$all_services".split()
pending = [s for s in all_services if s not in completed]
print(" ".join(pending))
EOF
    else
        echo "$all_services"
    fi
}

# 函数: 扫描单个服务
scan_service() {
    local service=$1
    local phase=$2
    local quick=$3
    local output_dir="$OUTPUT_BASE/phase$phase"
    local service_name=$(basename "$service")

    mkdir -p "$output_dir/$service_name"

    log_info "Scanning: $service"

    local scan_args="--paths $PROJECT_ROOT/$service --save --output-dir $output_dir/$service_name"

    if [[ "$quick" == "true" ]]; then
        scan_args="$scan_args --quick"
    fi

    # 调用 debt_scan.py，分离 stdout 和 stderr
    local temp_out="$output_dir/$service_name/scan_output.txt"
    local json_out="$output_dir/$service_name/scan_result.json"

    if python3 "$SCRIPT_DIR/debt_scan.py" $scan_args --json > "$temp_out" 2>&1; then
        # 从输出中提取 JSON 部分（从第一个 { 开始）
        sed -n '/^{/,/^}/p' "$temp_out" > "$json_out"

        # 提取健康分数
        local health_score=$(python3 -c "import json; print(json.load(open('$json_out')).get('health_score', 0))" 2>/dev/null || echo "0")
        update_progress "$service" "completed" "$health_score"
        log_success "$service - Health Score: $health_score"
        return 0
    else
        update_progress "$service" "failed" "0"
        log_error "$service - Scan failed"
        return 1
    fi
}

# 函数: 生成阶段报告
generate_phase_report() {
    local phase=$1
    local output_dir="$OUTPUT_BASE/phase$phase"
    local phase_name
    local threshold
    phase_name=$(get_phase_name "$phase")
    threshold=$(get_phase_threshold "$phase")

    log_info "Generating Phase $phase report..."

    python3 << EOF
import json
import os
from datetime import datetime
from pathlib import Path

output_dir = Path("$output_dir")
phase = $phase
phase_name = "$phase_name"
threshold = $threshold

# 收集所有服务结果
results = {}
total_issues = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
health_scores = []

for service_dir in output_dir.iterdir():
    if not service_dir.is_dir():
        continue
    result_file = service_dir / "scan_result.json"
    if result_file.exists():
        try:
            with open(result_file) as f:
                data = json.load(f)
            results[service_dir.name] = data
            # health_score 是顶级字段
            health_scores.append(data.get("health_score", 0))
            # items_by_severity 也是顶级字段
            for sev in total_issues:
                total_issues[sev] += data.get("items_by_severity", {}).get(sev, 0)
        except Exception as e:
            print(f"Error reading {result_file}: {e}")

# 计算平均健康分数
avg_health = sum(health_scores) / len(health_scores) if health_scores else 0

# 生成阶段报告
report = {
    "phase": phase,
    "phase_name": phase_name,
    "generated_at": datetime.utcnow().isoformat() + "Z",
    "summary": {
        "total_services": len(results),
        "average_health_score": round(avg_health, 1),
        "total_issues": total_issues,
        "threshold": threshold,
        "passed": avg_health >= threshold
    },
    "services": results
}

# 保存 JSON 报告
with open(output_dir / "phase_report.json", "w") as f:
    json.dump(report, f, indent=2)

# 生成 Markdown 报告
md = f"""# Phase {phase} Quality Report: {phase_name}

**Generated**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Summary

| Metric | Value |
|--------|-------|
| Total Services | {len(results)} |
| Average Health Score | {avg_health:.1f} |
| Threshold | {threshold} |
| Status | {"PASSED" if avg_health >= threshold else "FAILED"} |

## Issues by Severity

| Severity | Count |
|----------|-------|
| Critical | {total_issues['critical']} |
| High | {total_issues['high']} |
| Medium | {total_issues['medium']} |
| Low | {total_issues['low']} |

## Service Details

| Service | Health Score | Critical | High |
|---------|--------------|----------|------|
"""

for name, data in sorted(results.items()):
    hs = data.get("health_score", 0)
    sev = data.get("items_by_severity", {})
    md += f"| {name} | {hs:.1f} | {sev.get('critical', 0)} | {sev.get('high', 0)} |\n"

with open(output_dir / "phase_report.md", "w") as f:
    f.write(md)

print(f"Phase {phase} Report: Health Score = {avg_health:.1f} ({'PASSED' if avg_health >= threshold else 'FAILED'})")
EOF

    log_success "Phase $phase report generated at $output_dir/"
}

# 函数: 显示扫描状态
show_status() {
    if [[ ! -f "$PROGRESS_FILE" ]]; then
        log_info "No scan in progress"
        return
    fi

    python3 << EOF
import json

with open("$PROGRESS_FILE", "r") as f:
    progress = json.load(f)

print(f"\n{'='*60}")
print(f"Phase {progress['current_phase']}: {progress.get('phase_name', 'Unknown')}")
print(f"{'='*60}")
print(f"Status: {progress['status']}")
print(f"Started: {progress.get('started_at', 'N/A')}")
print(f"Last Updated: {progress.get('last_updated', 'N/A')}")
print(f"\nCompleted: {len(progress.get('completed_services', []))}")
for s in progress.get('completed_services', []):
    hs = progress.get('results', {}).get(s, {}).get('health_score', 'N/A')
    print(f"  - {s} (Health: {hs})")
print(f"\nPending: {len(progress.get('pending_services', []))}")
for s in progress.get('pending_services', []):
    print(f"  - {s}")
print(f"\nFailed: {len(progress.get('failed_services', []))}")
for s in progress.get('failed_services', []):
    print(f"  - {s}")
print()
EOF
}

# 函数: 扫描单个阶段
scan_phase() {
    local phase=$1
    local resume=${2:-false}
    local quick=${3:-false}
    local phase_name
    local threshold
    local services

    phase_name=$(get_phase_name "$phase")
    threshold=$(get_phase_threshold "$phase")
    services=$(get_phase_services "$phase")

    if [[ -z "$services" ]]; then
        log_error "Invalid phase: $phase. Valid phases are 1-5."
        exit 1
    fi

    echo ""
    echo "============================================================"
    echo " Phase $phase: $phase_name"
    echo " Threshold: $threshold"
    echo "============================================================"
    echo ""

    # 初始化或恢复进度
    if [[ "$resume" != "true" ]]; then
        init_progress "$phase"
    fi

    # 获取待扫描服务
    local pending_services
    pending_services=$(get_pending_services_list "$phase" "$resume")

    if [[ -z "$pending_services" ]]; then
        log_info "All services in Phase $phase have been scanned"
        generate_phase_report "$phase"
        return 0
    fi

    # 标记待扫描服务
    for service in $pending_services; do
        update_progress "$service" "pending" "0"
    done

    # 扫描每个服务
    local failed=0
    for service in $pending_services; do
        if ! scan_service "$service" "$phase" "$quick"; then
            ((failed++))
        fi
    done

    # 生成阶段报告
    generate_phase_report "$phase"

    # 更新进度状态
    python3 << EOF
import json
with open("$PROGRESS_FILE", "r") as f:
    progress = json.load(f)
progress["status"] = "completed" if $failed == 0 else "completed_with_errors"
with open("$PROGRESS_FILE", "w") as f:
    json.dump(progress, f, indent=2)
EOF

    if [[ $failed -gt 0 ]]; then
        log_warn "Phase $phase completed with $failed failed services"
        return 1
    else
        log_success "Phase $phase completed successfully"
        return 0
    fi
}

# 主函数
main() {
    if [[ $# -lt 1 ]]; then
        print_help
        exit 1
    fi

    local phase=""
    local resume=false
    local quick=false
    local all=false
    local status=false

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            --help|-h)
                print_help
                exit 0
                ;;
            --resume)
                resume=true
                shift
                ;;
            --quick)
                quick=true
                shift
                ;;
            --all)
                all=true
                shift
                ;;
            --status)
                status=true
                shift
                ;;
            [1-5])
                phase=$1
                shift
                ;;
            *)
                log_error "Unknown argument: $1"
                print_help
                exit 1
                ;;
        esac
    done

    # 执行操作
    if [[ "$status" == "true" ]]; then
        show_status
        exit 0
    fi

    if [[ "$all" == "true" ]]; then
        for p in 1 2 3 4 5; do
            scan_phase "$p" "$resume" "$quick"
        done
        exit 0
    fi

    if [[ -n "$phase" ]]; then
        scan_phase "$phase" "$resume" "$quick"
        exit $?
    fi

    print_help
    exit 1
}

main "$@"
