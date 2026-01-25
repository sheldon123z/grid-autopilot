#!/usr/bin/env python3
"""
Grid AutoPilot 服务启动器

用于一键启动所有或指定的后端服务。

使用方式:
    python scripts/run_services.py --all              # 启动所有服务
    python scripts/run_services.py --subsystem gmcp   # 启动 GMCP 子系统
    python scripts/run_services.py --services chat,scheduling  # 启动指定服务
    python scripts/run_services.py --status           # 查看服务状态
    python scripts/run_services.py --stop             # 停止所有服务
"""

import argparse
import asyncio
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import httpx
import yaml

# 颜色代码
COLORS = {
    "reset": "\033[0m",
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
}

# 子系统颜色映射
SUBSYSTEM_COLORS = {
    "gmcp": "cyan",
    "isdp": "blue",
    "fcds": "magenta",
    "other": "yellow",
}


def colored(text: str, color: str) -> str:
    """返回带颜色的文本"""
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


@dataclass
class ServiceConfig:
    """服务配置"""

    name: str
    subsystem: str
    path: str
    port: int
    health_path: str = "/health"
    env: dict = field(default_factory=dict)


@dataclass
class ServiceProcess:
    """服务进程信息"""

    config: ServiceConfig
    process: Optional[subprocess.Popen] = None
    status: str = "stopped"
    start_time: Optional[float] = None


class ServiceManager:
    """服务管理器"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config_path = project_root / "scripts" / "services_config.yaml"
        self.services: dict[str, ServiceConfig] = {}
        self.processes: dict[str, ServiceProcess] = {}
        self._shutdown_requested = False
        self._load_config()

    def _load_config(self) -> None:
        """加载服务配置"""
        if not self.config_path.exists():
            print(colored(f"配置文件不存在: {self.config_path}", "red"))
            sys.exit(1)

        with open(self.config_path) as f:
            config = yaml.safe_load(f)

        for svc in config.get("services", []):
            service = ServiceConfig(
                name=svc["name"],
                subsystem=svc["subsystem"],
                path=svc["path"],
                port=svc["port"],
                health_path=svc.get("health_path", "/health"),
                env=svc.get("env", {}),
            )
            self.services[service.name] = service

        print(colored(f"已加载 {len(self.services)} 个服务配置", "green"))

    def get_services_by_subsystem(self, subsystem: str) -> list[ServiceConfig]:
        """获取指定子系统的服务"""
        return [s for s in self.services.values() if s.subsystem == subsystem]

    def get_services_by_names(self, names: list[str]) -> list[ServiceConfig]:
        """根据名称获取服务"""
        result = []
        for name in names:
            # 支持简写匹配
            for svc_name, svc in self.services.items():
                if name in svc_name or svc_name.endswith(f"-{name}"):
                    result.append(svc)
                    break
        return result

    def _check_port_available(self, port: int) -> bool:
        """检查端口是否可用"""
        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return True
            except OSError:
                return False

    def start_service(self, config: ServiceConfig) -> bool:
        """启动单个服务"""
        service_path = self.project_root / config.path

        if not service_path.exists():
            print(colored(f"  [{config.name}] 服务目录不存在: {service_path}", "red"))
            return False

        main_file = service_path / "main.py"
        if not main_file.exists():
            print(colored(f"  [{config.name}] main.py 不存在", "red"))
            return False

        if not self._check_port_available(config.port):
            print(colored(f"  [{config.name}] 端口 {config.port} 已被占用", "yellow"))
            # 假设服务已经在运行
            self.processes[config.name] = ServiceProcess(
                config=config,
                status="running (external)",
            )
            return True

        # 设置环境变量
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.project_root)
        env.update(config.env)

        # 启动 uvicorn - 从项目根目录启动，使用完整模块路径
        relative_path = str(service_path.relative_to(self.project_root))
        module_path = relative_path.replace("/", ".") + ".main"

        cmd = [
            sys.executable,
            "-m",
            "uvicorn",
            f"{module_path}:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(config.port),
            "--log-level",
            "warning",
        ]

        try:
            process = subprocess.Popen(
                cmd,
                cwd=str(self.project_root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.processes[config.name] = ServiceProcess(
                config=config,
                process=process,
                status="starting",
                start_time=time.time(),
            )

            color = SUBSYSTEM_COLORS.get(config.subsystem, "reset")
            print(
                colored(
                    f"  [{config.name}] 启动中... (PID: {process.pid}, 端口: {config.port})", color
                )
            )
            return True

        except Exception as e:
            print(colored(f"  [{config.name}] 启动失败: {e}", "red"))
            return False

    async def wait_for_healthy(self, config: ServiceConfig, timeout: int = 30) -> bool:
        """等待服务健康"""
        url = f"http://127.0.0.1:{config.port}{config.health_path}"
        start_time = time.time()

        async with httpx.AsyncClient() as client:
            while time.time() - start_time < timeout:
                if self._shutdown_requested:
                    return False

                try:
                    response = await client.get(url, timeout=2.0)
                    if response.status_code == 200:
                        if config.name in self.processes:
                            self.processes[config.name].status = "healthy"
                        return True
                except Exception:
                    pass

                await asyncio.sleep(0.5)

        if config.name in self.processes:
            self.processes[config.name].status = "unhealthy"
        return False

    async def start_services(self, services: list[ServiceConfig]) -> None:
        """启动多个服务"""
        print(colored(f"\n启动 {len(services)} 个服务...\n", "green"))

        # 启动所有服务
        started = []
        for svc in services:
            if self.start_service(svc):
                started.append(svc)

        if not started:
            print(colored("没有服务启动成功", "red"))
            return

        # 等待健康检查
        print(colored("\n等待服务就绪...\n", "yellow"))

        tasks = [self.wait_for_healthy(svc) for svc in started]
        results = await asyncio.gather(*tasks)

        # 输出状态
        print(colored("\n服务状态:\n", "green"))
        for svc, healthy in zip(started, results):
            status = "healthy" if healthy else "unhealthy"
            color = "green" if healthy else "red"
            symbol = "✓" if healthy else "✗"
            print(colored(f"  {symbol} [{svc.name}] {status} (端口: {svc.port})", color))

    def stop_all(self) -> None:
        """停止所有服务"""
        print(colored("\n停止所有服务...\n", "yellow"))

        for name, proc in self.processes.items():
            if proc.process and proc.process.poll() is None:
                print(f"  停止 {name} (PID: {proc.process.pid})")
                proc.process.terminate()

        # 等待进程结束
        for name, proc in self.processes.items():
            if proc.process:
                try:
                    proc.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.process.kill()

        self.processes.clear()
        print(colored("\n所有服务已停止", "green"))

    def show_status(self) -> None:
        """显示服务状态"""
        print(colored("\n服务状态:\n", "cyan"))

        for subsystem in ["gmcp", "isdp", "fcds", "other"]:
            services = self.get_services_by_subsystem(subsystem)
            if not services:
                continue

            color = SUBSYSTEM_COLORS.get(subsystem, "reset")
            print(colored(f"  [{subsystem.upper()}]", color))

            for svc in services:
                # 检查端口是否在使用
                is_running = not self._check_port_available(svc.port)
                status = "running" if is_running else "stopped"
                symbol = "●" if is_running else "○"
                status_color = "green" if is_running else "red"

                print(f"    {colored(symbol, status_color)} {svc.name}: {svc.port} ({status})")

            print()

    def handle_signal(self, signum, frame) -> None:
        """处理信号"""
        print(colored("\n\n收到终止信号，正在停止服务...", "yellow"))
        self._shutdown_requested = True
        self.stop_all()
        sys.exit(0)


async def main():
    parser = argparse.ArgumentParser(
        description="Grid AutoPilot 服务启动器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --all                    启动所有服务
  %(prog)s --subsystem gmcp         启动 GMCP 子系统
  %(prog)s --services chat,scheduling  启动指定服务
  %(prog)s --status                 查看服务状态
  %(prog)s --stop                   停止所有服务
        """,
    )

    parser.add_argument("--all", action="store_true", help="启动所有服务")
    parser.add_argument(
        "--subsystem", choices=["gmcp", "isdp", "fcds", "other"], help="启动指定子系统"
    )
    parser.add_argument("--services", type=str, help="启动指定服务（逗号分隔）")
    parser.add_argument("--status", action="store_true", help="显示服务状态")
    parser.add_argument("--stop", action="store_true", help="停止所有服务")

    args = parser.parse_args()

    # 确定项目根目录
    script_path = Path(__file__).resolve()
    project_root = script_path.parent.parent

    manager = ServiceManager(project_root)

    # 注册信号处理
    signal.signal(signal.SIGINT, manager.handle_signal)
    signal.signal(signal.SIGTERM, manager.handle_signal)

    if args.status:
        manager.show_status()
        return

    if args.stop:
        # 使用 pkill 停止所有 uvicorn 进程
        subprocess.run(["pkill", "-f", "uvicorn.*main:app"], capture_output=True)
        print(colored("已发送停止信号", "green"))
        return

    # 确定要启动的服务
    services_to_start: list[ServiceConfig] = []

    if args.all:
        services_to_start = list(manager.services.values())
    elif args.subsystem:
        services_to_start = manager.get_services_by_subsystem(args.subsystem)
    elif args.services:
        names = [n.strip() for n in args.services.split(",")]
        services_to_start = manager.get_services_by_names(names)

    if not services_to_start:
        parser.print_help()
        return

    # 启动服务
    await manager.start_services(services_to_start)

    # 保持运行
    print(colored("\n服务已启动，按 Ctrl+C 停止...\n", "cyan"))

    try:
        while not manager._shutdown_requested:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        manager.stop_all()


if __name__ == "__main__":
    asyncio.run(main())
