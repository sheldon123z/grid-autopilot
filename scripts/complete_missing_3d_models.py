#!/usr/bin/env python
"""
补充生成缺失的 3D 模型

对于已有 image.png 但没有 model/ 目录的文件夹，使用现有图像生成 3D 模型
"""

import os
import sys
import json
import time
import concurrent.futures
from pathlib import Path
from dotenv import load_dotenv

# 强制 stdout 无缓冲
sys.stdout.reconfigure(line_buffering=True)

# 添加 model-forge 到路径
model_forge_path = Path.home() / 'exps' / 'model-forge'
sys.path.insert(0, str(model_forge_path))

from model_forge.core.model_generator import ModelGenerator

# 加载环境变量
project_root = Path(__file__).parent.parent
load_dotenv(project_root / '.env')

ark_key = os.environ.get('ARK_API_KEY')
if not ark_key:
    print('错误: 缺少 ARK_API_KEY')
    sys.exit(1)

# 3D 模型输出目录
DATA_DIR = project_root / 'data' / '3d_models'


def find_missing_models():
    """找出所有缺失 3D 模型的文件夹"""
    missing = []
    for folder in DATA_DIR.iterdir():
        if not folder.is_dir():
            continue

        image_path = folder / 'image.png'
        model_dir = folder / 'model'

        # 有图像但没有模型目录
        if image_path.exists() and not model_dir.exists():
            missing.append({
                'folder': folder.name,
                'image_path': str(image_path),
                'model_dir': str(model_dir)
            })

    return missing


def generate_single_model(item: dict, index: int, total: int):
    """为单个文件夹生成 3D 模型"""
    folder = item['folder']
    image_path = Path(item['image_path'])
    model_dir = Path(item['model_dir'])

    print(f"  [{index}/{total}] 🚀 开始生成: {folder}")

    try:
        start_time = time.time()

        # 创建 ModelGenerator 实例
        generator = ModelGenerator(ark_key)

        # 生成 3D 模型
        result = generator.generate(
            image_source=image_path,
            output_dir=model_dir,
            mesh_quality='medium',
            file_format='glb',
            progress_callback=lambda p: print(f"    [{folder}] {p.get('status', 'processing')}...")
        )

        elapsed = time.time() - start_time

        # 检查生成的文件
        files = result.get('files', [])
        file_count = len(files)

        print(f"  [{index}/{total}] ✅ {folder} - 完成 ({file_count} 个文件, {elapsed:.1f}秒)")

        return {
            'folder': folder,
            'status': 'success',
            'files': file_count,
            'time': elapsed
        }

    except Exception as e:
        print(f"  [{index}/{total}] ❌ {folder} - 失败: {e}")
        return {
            'folder': folder,
            'status': 'failed',
            'error': str(e),
            'time': 0
        }


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='补充生成缺失的 3D 模型')
    parser.add_argument('--workers', type=int, default=2, help='并行工作线程数')
    parser.add_argument('--dry-run', action='store_true', help='仅显示将要处理的文件夹')
    args = parser.parse_args()

    # 找出缺失的模型
    missing = find_missing_models()

    if not missing:
        print("✅ 没有缺失的 3D 模型")
        return

    print("\n" + "=" * 70)
    print(f"Model Forge - 补充生成缺失的 3D 模型")
    print(f"发现 {len(missing)} 个缺失 3D 模型的文件夹:")
    print("=" * 70)

    for item in missing:
        print(f"  - {item['folder']}")

    if args.dry_run:
        print("\n[Dry Run] 仅显示，不执行生成")
        return

    print("\n开始生成...")
    print("=" * 70)

    results = []
    total = len(missing)

    # 并行生成
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(generate_single_model, item, i+1, total): item
            for i, item in enumerate(missing)
        }

        try:
            for future in concurrent.futures.as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    item = futures[future]
                    print(f"  ❌ {item['folder']} - 异常: {e}")
                    results.append({
                        'folder': item['folder'],
                        'status': 'failed',
                        'error': str(e)
                    })
        except KeyboardInterrupt:
            print("\n\n⚠️  收到中断信号，正在等待当前任务完成...")
            executor.shutdown(wait=True, cancel_futures=True)
            raise

    # 打印总结
    print("\n" + "=" * 70)
    print("生成完成汇总")
    print("=" * 70)

    success_count = sum(1 for r in results if r.get('status') == 'success')
    failed_count = sum(1 for r in results if r.get('status') == 'failed')
    total_time = sum(r.get('time', 0) for r in results)

    print(f"  成功: {success_count}/{total}")
    print(f"  失败: {failed_count}/{total}")
    print(f"  总耗时: {total_time/60:.1f}分钟")

    if failed_count > 0:
        print("\n失败的任务:")
        for r in results:
            if r.get('status') == 'failed':
                print(f"  ❌ {r['folder']}: {r.get('error', 'Unknown error')}")


if __name__ == "__main__":
    main()
