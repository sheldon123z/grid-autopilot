#!/usr/bin/env python
"""
为数字孪生项目生成额外的3D模型

补充关键电力设备和辅助设施的3D模型
"""

import sys
import os
from pathlib import Path
from dataclasses import dataclass
from typing import List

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
    # 一次设备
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
    
    # 二次设备及监控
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
    
    # 辅助设施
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


def generate_model(spec: ModelSpec, index: int, total: int):
    """生成单个3D模型"""
    print(f"\n[{index}/{total}] 开始生成: {spec.display_name}")
    print(f"  描述: {spec.description}")
    
    config = PipelineConfig(
        gemini_api_key=gemini_key,
        ark_api_key=ark_key,
        output_base_dir=str(project_root / 'data' / '3d_models'),
        mesh_quality='medium',
        file_format='glb'
    )
    
    pipeline = ModelForgePipeline(config)
    
    try:
        result = pipeline.run(
            description=spec.description,
            equipment_type=spec.equipment_type,
            voltage_level=spec.voltage_level,
            domain=IndustryDomain.POWER_GRID,
            style=RenderStyle.PHOTOREALISTIC
        )
        
        # 重命名文件夹
        if result.stage.value == "completed":
            import shutil
            job_dir = Path(config.output_base_dir) / result.job_id
            target_dir = Path(config.output_base_dir) / spec.folder_name
            
            if job_dir.exists() and job_dir != target_dir:
                if target_dir.exists():
                    shutil.rmtree(target_dir)
                shutil.move(str(job_dir), str(target_dir))
        
        # 检查是否有3D模型
        target_dir = Path(config.output_base_dir) / spec.folder_name
        has_model = (target_dir / 'model').exists()
        
        if has_model:
            print(f"  ✅ 完成: {spec.folder_name}")
        else:
            print(f"  ⚠️  仅图像: {spec.folder_name}")
            
        return {"success": True, "has_model": has_model}
        
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        return {"success": False, "error": str(e)}


def main():
    """主函数"""
    print("=" * 70)
    print("为数字孪生项目生成额外的3D模型")
    print(f"共 {len(NEW_MODELS)} 个新设备")
    print("=" * 70)
    
    results = []
    for i, spec in enumerate(NEW_MODELS, 1):
        result = generate_model(spec, i, len(NEW_MODELS))
        results.append({
            "name": spec.display_name,
            "folder": spec.folder_name,
            **result
        })
    
    # 打印总结
    print("\n" + "=" * 70)
    print("生成完成汇总")
    print("=" * 70)
    
    success_count = sum(1 for r in results if r.get("success"))
    model_count = sum(1 for r in results if r.get("has_model"))
    
    print(f"  成功: {success_count}/{len(NEW_MODELS)}")
    print(f"  完整3D模型: {model_count}/{len(NEW_MODELS)}")
    
    print("\n详细结果:")
    for r in results:
        status = "✅" if r.get("has_model") else "⚠️" if r.get("success") else "❌"
        print(f"  {status} {r['name']} ({r['folder']})")


if __name__ == "__main__":
    main()
