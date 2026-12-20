#!/usr/bin/env python3
"""Grid AutoPilot - 服务启动脚本"""

import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
os.chdir(PROJECT_ROOT)

# 设置环境变量
os.environ["PYTHONPATH"] = (
    f"{PROJECT_ROOT}:{PROJECT_ROOT}/shared:{os.environ.get('PYTHONPATH', '')}"
)
os.environ["JWT_SECRET_KEY"] = "dev_jwt_secret_key_for_local_development_only_2024_very_long_string"
os.environ["ENVIRONMENT"] = "development"

# 服务列表 - (服务名, 路径, 端口, 启动方式)
# 启动方式: "direct" = uvicorn main:app, "module" = python -m 方式
SERVICES = [
    # 基础服务
    ("user-management", "services/user_management", 8000, "direct"),
    # GMCP 服务
    ("data-ingestion", "services/gmcp/data_ingestion", 8001, "direct"),
    ("time-series", "services/gmcp/time_series", 8002, "direct"),
    ("vision", "services/gmcp/vision", 8003, "direct"),
    ("nlp", "services/gmcp/nlp", 8004, "direct"),
    ("topology", "services/gmcp/topology", 8005, "direct"),
    ("consistency", "services/gmcp/consistency", 8006, "direct"),
    ("knowledge", "services/gmcp/knowledge", 8007, "direct"),
    ("digital-twin", "services/gmcp/digital_twin", 8008, "direct"),
    # ISDP 服务
    ("llm-engine", "services/isdp/llm_engine", 8101, "direct"),
    ("retrieval", "services/isdp/retrieval", 8102, "direct"),
    ("scheduling", "services/isdp/scheduling", 8103, "module"),
    ("risk-check", "services/isdp/risk_check", 8104, "direct"),
    ("ticket-gen", "services/isdp/ticket_gen", 8105, "direct"),
    ("task-graph", "services/isdp/task_graph", 8106, "direct"),
    ("human-ai", "services/isdp/human_ai", 8112, "direct"),
    ("chat", "services/isdp/chat", 8113, "main_dev"),
    # FCDS 服务
    ("alarm-fusion", "services/fcds/alarm_fusion", 8201, "direct"),
    ("situation", "services/fcds/situation", 8202, "module"),
    ("diagnosis", "services/fcds/diagnosis", 8203, "direct"),
    ("decision", "services/fcds/decision", 8204, "direct"),
    ("explanation", "services/fcds/explanation", 8205, "direct"),
    ("execution", "services/fcds/execution", 8206, "direct"),
]


def start_service(name, path, port, mode):
    """启动单个服务"""
    log_file = PROJECT_ROOT / "logs" / f"{name}.log"
    service_dir = PROJECT_ROOT / path

    if mode == "direct":
        cmd = f"cd {service_dir} && nohup python -m uvicorn main:app --host 0.0.0.0 --port {port} > {log_file} 2>&1 &"
    elif mode == "main_dev":
        cmd = f"cd {service_dir} && nohup python -m uvicorn main_dev:app --host 0.0.0.0 --port {port} > {log_file} 2>&1 &"
    elif mode == "module":
        module_path = path.replace("/", ".")
        cmd = f"cd {PROJECT_ROOT} && nohup python -m uvicorn {module_path}.main:app --host 0.0.0.0 --port {port} > {log_file} 2>&1 &"

    subprocess.run(cmd, shell=True, env=os.environ)
    print(f"  ✓ {name} (port {port})")


def main():
    print("=" * 60)
    print("       Grid AutoPilot - 启动所有服务")
    print("=" * 60)

    # 确保日志目录存在
    (PROJECT_ROOT / "logs").mkdir(exist_ok=True)

    print("\n▶ 启动后端服务...")
    for name, path, port, mode in SERVICES:
        try:
            start_service(name, path, port, mode)
        except Exception as e:
            print(f"  ✗ {name} 启动失败: {e}")

    print("\n▶ 启动完成！")
    print("\n访问地址:")
    print("  - Frontend: http://localhost:5173")
    print("  - API Docs: http://localhost:8000/docs")
    print("\n查看日志: tail -f logs/*.log")


if __name__ == "__main__":
    main()
