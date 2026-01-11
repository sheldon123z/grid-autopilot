#!/usr/bin/env python3
"""
使用火山引擎 Ark API 将2D图像转换为3D模型

基于已生成的电网设备图像创建3D物件，用于数字孪生展示
支持批量异步处理
"""

import os
import sys
import json
import time
import base64
import requests
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# API 配置 - 从环境变量读取
ARK_API_KEY = os.environ.get("ARK_API_KEY")
ARK_API_BASE = "https://ark.cn-beijing.volces.com/api/v3"
MODEL_NAME = "doubao-seed3d-1-0-250928"

if not ARK_API_KEY:
    print("❌ 错误: 未设置 ARK_API_KEY 环境变量")
    print("请在 .env 文件中设置: ARK_API_KEY=your-api-key")
    sys.exit(1)

# 目录配置
PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "data" / "generated_images"
OUTPUT_DIR = PROJECT_ROOT / "data" / "3d_models"
TASKS_FILE = OUTPUT_DIR / "pending_tasks.json"

# 设备配置 - 根据设备复杂度选择合适的面数
# high: 大型复杂设备 (变压器、发电机、杆塔) - 约50k面
# medium: 中等复杂设备 (断路器、母线、互感器) - 约30k面
# low: 简单设备 (绝缘子、避雷器) - 约10k面
EQUIPMENT_CONFIG = {
    "transformer_220kv": {
        "name": "220kV油浸式变压器",
        "mesh_quality": "high",
        "file_format": "glb",
    },
    "breaker_sf6_220kv": {
        "name": "220kV SF6断路器",
        "mesh_quality": "high",
        "file_format": "glb",
    },
    "generator_600mw": {
        "name": "600MW汽轮发电机",
        "mesh_quality": "high",
        "file_format": "glb",
    },
    "busbar_220kv": {
        "name": "220kV管型母线",
        "mesh_quality": "medium",
        "file_format": "glb",
    },
    "insulator_post_220kv": {
        "name": "220kV支柱绝缘子",
        "mesh_quality": "medium",
        "file_format": "glb",
    },
    "ct_220kv": {
        "name": "220kV电流互感器",
        "mesh_quality": "medium",
        "file_format": "glb",
    },
    "arrester_220kv": {
        "name": "220kV避雷器",
        "mesh_quality": "medium",
        "file_format": "glb",
    },
    "tower_500kv": {
        "name": "500kV输电杆塔",
        "mesh_quality": "high",
        "file_format": "glb",
    },
}


def image_to_base64_url(image_path: Path) -> str:
    """将图像文件转换为 base64 data URL"""
    with open(image_path, "rb") as f:
        image_data = f.read()
    base64_data = base64.b64encode(image_data).decode("utf-8")
    return f"data:image/png;base64,{base64_data}"


def create_3d_task(image_url: str, mesh_quality: str, file_format: str) -> dict:
    """创建图生3D任务"""
    url = f"{ARK_API_BASE}/contents/generations/tasks"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ARK_API_KEY}"
    }

    payload = {
        "model": MODEL_NAME,
        "content": [
            {
                "type": "text",
                "text": f"--meshquality {mesh_quality} --fileformat {file_format}"
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": image_url
                }
            }
        ]
    }

    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def get_task_status(task_id: str) -> dict:
    """获取任务状态"""
    url = f"{ARK_API_BASE}/contents/generations/tasks/{task_id}"
    headers = {
        "Authorization": f"Bearer {ARK_API_KEY}"
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


def download_model(url: str, output_path: Path) -> bool:
    """下载3D模型文件（支持zip格式自动解压）"""
    import zipfile
    import tempfile

    try:
        response = requests.get(url, stream=True, timeout=120)
        response.raise_for_status()

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 检查是否是 zip 文件
        if url.endswith('.zip') or '.zip?' in url:
            # 下载到临时文件并解压
            with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp_file:
                for chunk in response.iter_content(chunk_size=8192):
                    tmp_file.write(chunk)
                tmp_path = tmp_file.name

            # 解压 zip 文件
            with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                # 列出 zip 内容
                file_list = zip_ref.namelist()
                print(f"     ZIP 内容: {file_list}")

                # 解压到输出目录
                zip_ref.extractall(output_path.parent)

                # 如果有 glb 或 obj 文件，重命名为期望的文件名
                for file_name in file_list:
                    if file_name.endswith('.glb') or file_name.endswith('.obj'):
                        extracted_path = output_path.parent / file_name
                        if extracted_path.exists() and extracted_path != output_path:
                            # 如果文件名不同，重命名
                            if output_path.exists():
                                output_path.unlink()
                            extracted_path.rename(output_path)
                            break

            # 清理临时文件
            os.unlink(tmp_path)
        else:
            # 直接保存文件
            with open(output_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

        return True
    except Exception as e:
        print(f"下载失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def find_latest_image(equipment_id: str) -> Path | None:
    """查找设备的最新生成图像"""
    image_dir = INPUT_DIR / equipment_id
    if not image_dir.exists():
        return None

    png_files = list(image_dir.glob("*.png"))
    if not png_files:
        return None

    return max(png_files, key=lambda p: p.stat().st_mtime)


def submit_task(equipment_id: str, config: dict) -> dict:
    """提交单个设备的3D生成任务"""
    print(f"  📤 提交任务: {config['name']}")

    image_path = find_latest_image(equipment_id)
    if not image_path:
        return {"status": "error", "message": "未找到图像文件", "equipment_id": equipment_id}

    try:
        image_url = image_to_base64_url(image_path)
        result = create_3d_task(
            image_url=image_url,
            mesh_quality=config["mesh_quality"],
            file_format=config["file_format"]
        )

        task_id = result.get("id")
        if task_id:
            print(f"     ✅ 任务已创建: {task_id}")
            return {
                "status": "submitted",
                "task_id": task_id,
                "equipment_id": equipment_id,
                "config": config
            }
        else:
            return {"status": "error", "message": str(result), "equipment_id": equipment_id}

    except Exception as e:
        print(f"     ❌ 提交失败: {e}")
        return {"status": "error", "message": str(e), "equipment_id": equipment_id}


def submit_all_tasks():
    """批量提交所有任务"""
    print("\n📤 批量提交3D生成任务...")

    tasks = []
    for equipment_id, config in EQUIPMENT_CONFIG.items():
        result = submit_task(equipment_id, config)
        tasks.append(result)
        time.sleep(1)  # 避免频率限制

    # 保存任务列表
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "submitted_at": datetime.now().isoformat(),
            "tasks": tasks
        }, f, ensure_ascii=False, indent=2)

    submitted = [t for t in tasks if t.get("status") == "submitted"]
    print(f"\n✅ 已提交 {len(submitted)}/{len(tasks)} 个任务")
    print(f"📝 任务列表已保存: {TASKS_FILE}")

    return tasks


def check_and_download():
    """检查任务状态并下载完成的模型"""
    if not TASKS_FILE.exists():
        print("❌ 未找到待处理任务文件，请先运行 submit 命令")
        return

    with open(TASKS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    tasks = data.get("tasks", [])
    pending_tasks = [t for t in tasks if t.get("status") == "submitted"]

    if not pending_tasks:
        print("没有待处理的任务")
        return

    print(f"\n🔍 检查 {len(pending_tasks)} 个任务状态...")

    results = {"success": [], "failed": [], "running": []}

    for task in pending_tasks:
        task_id = task.get("task_id")
        equipment_id = task.get("equipment_id")
        config = task.get("config", {})

        if not task_id:
            continue

        try:
            status_result = get_task_status(task_id)
            status = status_result.get("status", "unknown")

            print(f"  {config.get('name', equipment_id)}: {status}")

            if status == "succeeded":
                # 获取输出URL并下载
                output_url = None

                # 检查 content.file_url 字段 (火山引擎的实际响应格式)
                content_data = status_result.get("content", {})
                if isinstance(content_data, dict):
                    output_url = content_data.get("file_url")

                # 也尝试其他可能的字段
                if not output_url:
                    output_data = status_result.get("output", {})
                    if isinstance(output_data, dict):
                        output_url = output_data.get("url") or output_data.get("model_url")
                    elif isinstance(output_data, str):
                        output_url = output_data

                # 检查 result 字段
                if not output_url and "result" in status_result:
                    result_data = status_result["result"]
                    if isinstance(result_data, dict):
                        output_url = result_data.get("url") or result_data.get("model_url")

                if output_url:
                    output_path = OUTPUT_DIR / equipment_id / f"{equipment_id}.{config.get('file_format', 'glb')}"
                    print(f"     下载: {output_url[:60]}...")

                    if download_model(output_url, output_path):
                        file_size = output_path.stat().st_size / 1024
                        print(f"     ✅ 已保存: {output_path} ({file_size:.1f} KB)")
                        task["status"] = "completed"
                        task["output_path"] = str(output_path)
                        results["success"].append(task)
                    else:
                        task["status"] = "download_failed"
                        results["failed"].append(task)
                else:
                    print(f"     ⚠️ 未找到输出URL: {status_result}")
                    task["status"] = "no_output"
                    task["full_result"] = status_result
                    results["failed"].append(task)

            elif status in ["failed", "cancelled"]:
                task["status"] = status
                task["error"] = status_result.get("error", "未知错误")
                results["failed"].append(task)

            else:  # running, queued, etc.
                results["running"].append(task)

        except Exception as e:
            print(f"     ❌ 检查失败: {e}")
            results["failed"].append(task)

    # 更新任务文件
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "submitted_at": data.get("submitted_at"),
            "checked_at": datetime.now().isoformat(),
            "tasks": tasks
        }, f, ensure_ascii=False, indent=2)

    # 输出摘要
    print(f"\n📊 状态摘要:")
    print(f"  ✅ 完成并下载: {len(results['success'])}")
    print(f"  ⏳ 仍在运行: {len(results['running'])}")
    print(f"  ❌ 失败: {len(results['failed'])}")

    if results["running"]:
        print("\n⏳ 以下任务仍在运行，请稍后再次检查:")
        for t in results["running"]:
            print(f"    - {t.get('config', {}).get('name', t['equipment_id'])}")

    return results


def wait_and_download(timeout: int = 1800, interval: int = 30):
    """等待所有任务完成并下载"""
    print(f"\n⏳ 等待所有任务完成 (超时: {timeout}秒)...")

    start_time = time.time()
    while time.time() - start_time < timeout:
        results = check_and_download()

        if results and not results.get("running"):
            print("\n✅ 所有任务已完成!")
            break

        remaining = timeout - (time.time() - start_time)
        print(f"\n⏳ {interval}秒后重新检查... (剩余: {remaining:.0f}秒)")
        time.sleep(interval)
    else:
        print("\n⚠️ 超时，部分任务可能仍在运行")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="电网设备3D模型生成器")
    parser.add_argument("command", nargs="?", default="all",
                        choices=["submit", "check", "wait", "all"],
                        help="执行的命令: submit=提交任务, check=检查状态, wait=等待完成, all=全部")
    args = parser.parse_args()

    print("=" * 60)
    print("🎮 电网设备 3D 模型生成器 (火山引擎 Ark)")
    print("=" * 60)
    print(f"模型: {MODEL_NAME}")
    print(f"输入目录: {INPUT_DIR}")
    print(f"输出目录: {OUTPUT_DIR}")
    print("=" * 60)

    # 检查输入目录
    if not INPUT_DIR.exists():
        print(f"❌ 输入目录不存在: {INPUT_DIR}")
        print("请先运行 generate_3d_images.py 生成设备图像")
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.command == "submit":
        submit_all_tasks()
    elif args.command == "check":
        check_and_download()
    elif args.command == "wait":
        wait_and_download()
    elif args.command == "all":
        submit_all_tasks()
        print("\n" + "=" * 60)
        wait_and_download()

    # 最终结果摘要
    print("\n" + "=" * 60)
    print("📊 最终结果")
    print("=" * 60)

    # 列出已下载的模型
    models = list(OUTPUT_DIR.glob("*/*.glb")) + list(OUTPUT_DIR.glob("*/*.obj"))
    if models:
        print(f"已生成 {len(models)} 个3D模型:")
        for model in models:
            size = model.stat().st_size / 1024
            print(f"  - {model.relative_to(OUTPUT_DIR)} ({size:.1f} KB)")
    else:
        print("暂无已完成的模型")


if __name__ == "__main__":
    main()
