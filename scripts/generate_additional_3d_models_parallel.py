#!/usr/bin/env python
"""
并行生成额外的3D模型

使用ThreadPoolExecutor并行处理
"""

import sys
import os
import shutil
import concurrent.futures
from pathlib import Path
from dataclasses import dataclass
from typing import List
import time

# 添加 model-forge 到路径（独立仓库）
project_root = Path(__file__).parent.parent
model_forge_path = Path.home() / 'exps' / 'model-forge'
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
    sys.exit(1)


@dataclass
class ModelSpec:
    """模型规格"""
    folder_name: str
    display_name: str
    description: str
    equipment_type: str
    voltage_level: str = ""


# 新增电力设备3D模型列表
NEW_MODELS: List[ModelSpec] = [
    ModelSpec(
        folder_name="lightning_rod_35kv",
        display_name="避雷针_35kV",
        description="一根35kV变电站避雷针，采用不锈钢材质，顶部为尖锥形设计，底部有法兰盘固定座，高度约3米，配有接地引下线",
        equipment_type="避雷针",
        voltage_level="35kV"
    ),
    ModelSpec(
        folder_name="surge_arrester_110kv",
        display_name="氧化锌避雷器_110kV",
        description="一台110kV氧化锌避雷器，具有灰色复合外套，顶部和底部有金属法兰，中间为圆柱形绝缘外壳，高度约1.5米",
        equipment_type="氧化锌避雷器",
        voltage_level="110kV"
    ),
    ModelSpec(
        folder_name="load_switch_35kv",
        display_name="负荷开关_35kV",
        description="一台35kV户外负荷开关，具有三相触头，采用SF6气体绝缘，灰色金属外壳，配有操作机构和分合闸指示器",
        equipment_type="负荷开关",
        voltage_level="35kV"
    ),
    ModelSpec(
        folder_name="high_voltage_fuse_35kv",
        display_name="高压熔断器_35kV",
        description="一组35kV高压限流熔断器，三相排列，每相为陶瓷管状结构，白色外观，两端有铜质接线端子",
        equipment_type="高压熔断器",
        voltage_level="35kV"
    ),
    ModelSpec(
        folder_name="relay_protection_cabinet",
        display_name="继电保护柜",
        description="一台标准继电保护柜，灰色金属机柜，前面板带玻璃门可看到内部继电器和显示屏，高2.2米宽0.8米深0.6米，顶部有散热孔，底部有电缆进线孔",
        equipment_type="继电保护装置"
    ),
    ModelSpec(
        folder_name="dc_power_panel",
        display_name="直流屏",
        description="一组直流电源屏，包含充电模块、蓄电池组和配电单元，灰色立柜式设计，前面板带仪表显示和控制开关，高2.2米宽1.2米",
        equipment_type="直流电源屏"
    ),
    ModelSpec(
        folder_name="scada_terminal",
        display_name="监控终端",
        description="一台变电站远程监控终端设备，黑色机柜，前面板有液晶显示屏和操作按钮，配有通信接口，高1.8米宽0.6米",
        equipment_type="SCADA终端"
    ),
    ModelSpec(
        folder_name="cable_bridge",
        display_name="电缆桥架",
        description="一段电缆桥架系统，镀锌钢制托盘式结构，银灰色，长度3米，宽度0.4米，带有分隔板和盖板，两端有连接件",
        equipment_type="电缆桥架"
    ),
    ModelSpec(
        folder_name="cable_trench_cover",
        display_name="电缆沟盖板",
        description="一块混凝土电缆沟盖板，长1米宽0.6米厚0.08米，灰色表面，带有起吊孔和防滑纹理",
        equipment_type="电缆沟盖板"
    ),
    ModelSpec(
        folder_name="surveillance_camera",
        display_name="监控摄像头",
        description="一台变电站室外监控摄像头，白色防护罩，球形云台设计，带有红外夜视功能，安装支架为L型金属件",
        equipment_type="监控摄像头"
    ),
    ModelSpec(
        folder_name="distribution_room_building",
        display_name="配电室建筑",
        description="一栋单层配电室建筑，砖混结构，灰色墙面，带有防火门窗，屋顶为平顶带通风天窗，尺寸约6米×4米×3.5米",
        equipment_type="配电室"
    ),
    ModelSpec(
        folder_name="fire_extinguisher_cabinet",
        display_name="消防柜",
        description="一个红色消防器材柜，钢制柜体，玻璃门，内部放置灭火器和消防工具，高1.6米宽0.8米深0.4米",
        equipment_type="消防设施"
    ),
]


class ParallelModelGenerator:
    """并行模型生成器"""
    
    def __init__(self, max_workers: int = 3):
        self.max_workers = max_workers
        self.config = PipelineConfig(
            gemini_api_key=gemini_key,
            ark_api_key=ark_key,
            output_base_dir=str(project_root / 'data' / '3d_models'),
            mesh_quality='medium',
            file_format='glb'
        )
    
    def _generate_single(self, spec: ModelSpec, index: int, total: int):
        """生成单个模型"""
        print(f"  [{index}/{total}] 🚀 开始生成: {spec.display_name}")
        
        try:
            start_time = time.time()
            
            # 每个线程创建独立的pipeline
            pipeline = ModelForgePipeline(self.config)
            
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
                job_dir = Path(self.config.output_base_dir) / result.job_id
                target_dir = Path(self.config.output_base_dir) / spec.folder_name
                
                if job_dir.exists() and job_dir != target_dir:
                    if target_dir.exists():
                        shutil.rmtree(target_dir)
                    shutil.move(str(job_dir), str(target_dir))
            
            # 检查是否有3D模型
            target_dir = Path(self.config.output_base_dir) / spec.folder_name
            has_model = (target_dir / 'model').exists()
            
            status = "完整" if has_model else "仅图像"
            symbol = "✅" if has_model else "⚠️"
            print(f"  [{index}/{total}] {symbol} {spec.display_name} - {status} ({elapsed:.1f}秒)")
            
            return {
                "name": spec.display_name,
                "folder": spec.folder_name,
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
    
    def generate_all(self, models: List[ModelSpec] = None):
        """并行生成所有模型"""
        if models is None:
            models = NEW_MODELS
        
        total = len(models)
        results = [None] * total
        
        print("\n" + "=" * 70)
        print(f"Model Forge - 并行批量生成额外3D模型 (并行数: {self.max_workers})")
        print(f"流程: 需求描述 → AI Prompt → 图像生成 → 3D模型(doubao-seed3d)")
        print("=" * 70)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_index = {
                executor.submit(self._generate_single, spec, i+1, total): i
                for i, spec in enumerate(models)
            }
            
            # 收集结果
            try:
                for future in concurrent.futures.as_completed(future_to_index):
                    index = future_to_index[future]
                    try:
                        result = future.result()
                        results[index] = result
                    except Exception as e:
                        print(f"  ❌ 任务失败: {e}")
                        results[index] = {
                            "status": "失败",
                            "error": str(e),
                            "has_3d": False
                        }
            
            except KeyboardInterrupt:
                print("\n\n⚠️  收到中断信号，正在等待当前任务完成...")
                executor.shutdown(wait=True, cancel_futures=True)
                raise
        
        # 打印总结
        self._print_summary(results)
        return results
    
    def _print_summary(self, results):
        """打印总结"""
        print("\n" + "=" * 70)
        print("生成完成汇总")
        print("=" * 70)
        
        success_count = sum(1 for r in results if r and r.get("status") != "失败")
        model_count = sum(1 for r in results if r and r.get("has_3d"))
        total_time = sum(r.get("time", 0) for r in results if r)
        
        print(f"  成功: {success_count}/{len(results)}")
        print(f"  完整3D模型: {model_count}/{len(results)}")
        print(f"  总耗时: {total_time/60:.1f}分钟")
        
        print("\n详细结果:")
        for r in results:
            if r:
                status = "✅" if r.get("has_3d") else "⚠️" if r.get("status") != "失败" else "❌"
                print(f"  {status} {r.get('name', 'Unknown')} ({r.get('folder', 'unknown')})")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='并行生成额外的3D模型')
    parser.add_argument('--workers', type=int, default=3, help='并行工作线程数')
    args = parser.parse_args()
    
    generator = ParallelModelGenerator(max_workers=args.workers)
    
    try:
        generator.generate_all()
    except KeyboardInterrupt:
        print("\n\n✋ 生成已中断")
        sys.exit(1)


if __name__ == "__main__":
    main()
