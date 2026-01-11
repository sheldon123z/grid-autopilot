#!/usr/bin/env python
"""
批量并行生成电网数字孪生3D模型

使用完整的 Model Forge 流水线：需求 → Prompt → 图像 → 3D模型（doubao-seed3d）
支持并行处理多个模型生成任务
"""

import sys
import os
import shutil
import asyncio
import concurrent.futures
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass
import time
import json
import threading

# 添加 model-forge 到路径（独立仓库位于上层目录）
project_root = Path(__file__).parent.parent
model_forge_path = project_root.parent / 'model-forge'
sys.path.insert(0, str(model_forge_path))

from model_forge import ModelForgePipeline, PipelineConfig
from model_forge.core.prompt_generator import IndustryDomain, RenderStyle
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(project_root / '.env')

# 检查环境变量
gemini_key = os.environ.get('GEMINI_API_KEY')
ark_key = os.environ.get('ARK_API_KEY')

if not gemini_key or not ark_key:
    print('错误: 缺少 API Keys')
    print(f'GEMINI_API_KEY: {"已配置" if gemini_key else "未配置"}')
    print(f'ARK_API_KEY: {"已配置" if ark_key else "未配置"}')
    sys.exit(1)


@dataclass
class ModelSpec:
    """模型规格"""
    folder_name: str
    display_name: str
    description: str
    equipment_type: str
    voltage_level: str


# 模型生成列表
MODELS_TO_GENERATE: List[ModelSpec] = [
    ModelSpec(
        folder_name="ct_220kv",
        display_name="电流互感器_220kV",
        description="一台220kV电流互感器，具有瓷套管绝缘结构，顶部有高压接线端子，底部有油箱和铁芯，白色瓷套管带有均压环",
        equipment_type="电流互感器",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="vt_110kv",
        display_name="电压互感器_110kV",
        description="一台110kV电压互感器，采用油浸式设计，具有两个白色瓷套管，分别为一次侧和二次侧，下部有方形油箱",
        equipment_type="电压互感器",
        voltage_level="110kV"
    ),
    ModelSpec(
        folder_name="disconnector_220kv",
        display_name="隔离开关_220kV",
        description="一台220kV户外隔离开关，双柱式结构，带有三个白色支柱绝缘子，刀闸呈水平状态，灰色金属构架",
        equipment_type="隔离开关",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="gis_220kv",
        display_name="GIS组合电器_220kV",
        description="一套220kV气体绝缘开关设备（GIS），银灰色金属外壳，模块化布置，顶部有套管出线端子，前面板带检修门",
        equipment_type="GIS组合电器",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="capacitor_bank_220kv",
        display_name="串联电容器组_220kV",
        description="一组220kV串联电容器，多个圆柱形电容器单元并列排列在金属架上，每个单元为银白色，带有均压环",
        equipment_type="串联电容器",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="shunt_reactor_220kv",
        display_name="并联电抗器_220kV",
        description="一台220kV并联电抗器，类似变压器结构，具有散热片，顶部有三个套管出线，油箱为灰绿色",
        equipment_type="并联电抗器",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="cable_termination_110kv",
        display_name="电缆终端_110kV",
        description="一个110kV电力电缆终端，采用复合材料套管，呈锥形结构，底部为电缆入口，顶部为架空线连接端",
        equipment_type="电缆终端",
        voltage_level="110kV"
    ),
    ModelSpec(
        folder_name="control_cabinet",
        display_name="控制柜",
        description="一个智能变电站控制柜，灰白色金属柜体，前门带玻璃视窗，内部可见继电保护装置和指示灯",
        equipment_type="控制柜",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="substation_structure",
        display_name="变电站构架",
        description="一段变电站金属构架，镀锌钢结构，呈门形框架，用于支撑母线和设备，带有横梁和斜撑",
        equipment_type="构架",
        voltage_level="220kV"
    ),
    ModelSpec(
        folder_name="grounding_grid",
        display_name="接地网",
        description="变电站接地网示意模型，铜质接地母线呈网格状布置，节点处有接地极连接，表面带铜绿色",
        equipment_type="接地装置",
        voltage_level="通用"
    )
]

# 输出目录
OUTPUT_BASE = project_root / 'data' / '3d_models'


class ParallelModelGenerator:
    """并行模型生成器"""
    
    def __init__(self, max_workers: int = 3):
        """
        初始化并行生成器
        
        Args:
            max_workers: 最大并行工作线程数（建议2-4，避免API限流）
        """
        self.max_workers = max_workers
        self.results: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()
        
        # 创建管道配置
        self.config = PipelineConfig(
            gemini_api_key=gemini_key,
            ark_api_key=ark_key,
            output_base_dir=OUTPUT_BASE,
            mesh_quality='medium',  # 使用中等质量加快速度
            file_format='glb'
        )
    
    def _create_pipeline(self) -> ModelForgePipeline:
        """为每个线程创建独立的pipeline实例"""
        return ModelForgePipeline(self.config)
    
    def _generate_single_model(self, spec: ModelSpec, index: int, total: int) -> Dict[str, Any]:
        """
        生成单个模型
        
        Args:
            spec: 模型规格
            index: 当前索引
            total: 总数
            
        Returns:
            生成结果
        """
        target_dir = OUTPUT_BASE / spec.folder_name
        
        # 检查是否已存在完整的3D模型
        if target_dir.exists() and (target_dir / 'model').exists():
            print(f"  [{index}/{total}] ⏭ {spec.display_name} - 已存在，跳过")
            return {
                "name": spec.display_name,
                "folder": spec.folder_name,
                "status": "已存在",
                "has_3d": True,
                "time": 0
            }
        
        print(f"  [{index}/{total}] 🚀 开始生成: {spec.display_name}")
        
        try:
            start_time = time.time()
            
            # 每个线程创建独立的pipeline
            pipeline = self._create_pipeline()
            
            result = pipeline.run(
                description=spec.description,
                equipment_type=spec.equipment_type,
                voltage_level=spec.voltage_level,
                domain=IndustryDomain.POWER_GRID,
                style=RenderStyle.PHOTOREALISTIC
            )
            
            elapsed = time.time() - start_time
            
            # 重命名文件夹
            if result.stage.value == "completed":
                job_dir = OUTPUT_BASE / result.job_id
                if job_dir.exists() and job_dir != target_dir:
                    if target_dir.exists():
                        shutil.rmtree(target_dir)
                    shutil.move(str(job_dir), str(target_dir))
            
            # 检查是否有3D模型
            has_model = (target_dir / 'model').exists() if target_dir.exists() else False
            
            status = "完整" if has_model else "仅图像"
            symbol = "✅" if has_model else "⚠️"
            print(f"  [{index}/{total}] {symbol} {spec.display_name} - {status} ({elapsed:.1f}秒)")
            
            return {
                "name": spec.display_name,
                "folder": spec.folder_name,
                "job_id": result.job_id,
                "status": status,
                "has_3d": has_model,
                "time": elapsed
            }
            
        except Exception as e:
            print(f"  [{index}/{total}] ❌ {spec.display_name} - 失败: {e}")
            return {
                "name": spec.display_name,
                "folder": spec.folder_name,
                "status": "失败",
                "error": str(e),
                "has_3d": False,
                "time": 0
            }
    
    def generate_all(self, models: List[ModelSpec] = None) -> List[Dict[str, Any]]:
        """
        并行生成所有模型
        
        Args:
            models: 要生成的模型列表，默认使用预定义列表
            
        Returns:
            所有生成结果
        """
        if models is None:
            models = MODELS_TO_GENERATE
        
        total = len(models)
        results = [None] * total
        
        print("=" * 70)
        print(f"Model Forge - 并行批量生成3D模型 (并行数: {self.max_workers})")
        print("流程: 需求描述 → AI Prompt → 图像生成 → 3D模型(doubao-seed3d)")
        print("=" * 70)
        
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_index = {
                executor.submit(self._generate_single_model, spec, i+1, total): i
                for i, spec in enumerate(models)
            }
            
            # 收集结果
            for future in concurrent.futures.as_completed(future_to_index):
                index = future_to_index[future]
                try:
                    results[index] = future.result()
                except Exception as e:
                    results[index] = {
                        "name": models[index].display_name,
                        "folder": models[index].folder_name,
                        "status": "异常",
                        "error": str(e),
                        "has_3d": False,
                        "time": 0
                    }
        
        total_time = time.time() - start_time
        
        # 输出汇总
        self._print_summary(results, total_time)
        
        # 保存日志
        self._save_log(results, total_time)
        
        return results
    
    def _print_summary(self, results: List[Dict[str, Any]], total_time: float):
        """打印生成汇总"""
        print("\n" + "=" * 70)
        print("生成汇总")
        print("=" * 70)
        print(f"{'序号':<4} {'名称':<20} {'文件夹':<25} {'状态':<10} {'耗时':<8}")
        print("-" * 70)
        
        for i, r in enumerate(results, 1):
            status = r['status']
            if status == "完整":
                symbol = "✅"
            elif status == "仅图像":
                symbol = "⚠️"
            elif status == "已存在":
                symbol = "⏭"
            else:
                symbol = "❌"
            
            time_str = f"{r['time']:.1f}s" if r['time'] > 0 else "-"
            print(f"{i:<4} {r['name']:<20} {r['folder']:<25} {symbol} {status:<8} {time_str}")
        
        complete_count = sum(1 for r in results if r['status'] in ["完整", "已存在"])
        image_only = sum(1 for r in results if r['status'] == "仅图像")
        failed_count = sum(1 for r in results if r['status'] in ["失败", "异常"])
        
        print("-" * 70)
        print(f"完整3D: {complete_count} | 仅图像: {image_only} | 失败: {failed_count} | 总计: {len(results)}")
        print(f"总耗时: {total_time:.1f}秒 (并行加速 ~{self.max_workers}x)")
    
    def _save_log(self, results: List[Dict[str, Any]], total_time: float):
        """保存生成日志"""
        log_file = OUTPUT_BASE / 'batch_generation_log.json'
        
        complete_count = sum(1 for r in results if r['status'] in ["完整", "已存在"])
        image_only = sum(1 for r in results if r['status'] == "仅图像")
        failed_count = sum(1 for r in results if r['status'] in ["失败", "异常"])
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "parallel_workers": self.max_workers,
                "total_time_seconds": total_time,
                "results": results,
                "summary": {
                    "complete": complete_count,
                    "image_only": image_only,
                    "failed": failed_count,
                    "total": len(results)
                }
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\n📄 日志已保存: {log_file}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='并行批量生成3D模型')
    parser.add_argument('-w', '--workers', type=int, default=3,
                        help='并行工作线程数 (默认: 3，建议2-4)')
    parser.add_argument('-q', '--quality', choices=['low', 'medium', 'high'],
                        default='medium', help='模型质量 (默认: medium)')
    parser.add_argument('--dry-run', action='store_true',
                        help='仅显示将要生成的模型，不实际执行')
    
    args = parser.parse_args()
    
    if args.dry_run:
        print("将要生成的模型:")
        for i, spec in enumerate(MODELS_TO_GENERATE, 1):
            target_dir = OUTPUT_BASE / spec.folder_name
            exists = target_dir.exists() and (target_dir / 'model').exists()
            status = "✅ 已存在" if exists else "📦 待生成"
            print(f"  {i}. {spec.display_name} ({spec.folder_name}) - {status}")
        return
    
    # 确保输出目录存在
    OUTPUT_BASE.mkdir(parents=True, exist_ok=True)
    
    # 创建并行生成器并执行
    generator = ParallelModelGenerator(max_workers=args.workers)
    generator.generate_all()


if __name__ == "__main__":
    main()
