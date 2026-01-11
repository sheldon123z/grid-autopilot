#!/usr/bin/env python3
"""
使用 Google Gemini API 生成电网设备 3D 模型图像

基于 prompts/3d-models/ 目录下的提示词模板生成高质量设备图像
"""

import os
import base64
import json
from pathlib import Path
from datetime import datetime
from google import genai
from google.genai import types

# API 配置
API_KEY = "AIzaSyBTIQLM1WClyvwCTRwvgjrGNa81HHdDBtQ"
MODEL_NAME = "gemini-2.0-flash-exp-image-generation"  # 图像生成模型 (备选: gemini-3-pro-image-preview)

# 输出目录
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "generated_images"

# 设备提示词配置
EQUIPMENT_PROMPTS = {
    "transformer_220kv": {
        "name": "220kV油浸式变压器",
        "prompt": """A 220kV/180MVA three-phase oil-immersed power transformer,
highly detailed industrial 3D model, photorealistic rendering.

MAIN TANK:
- Large rectangular welded steel tank, approximately 6.5m long × 3.2m wide × 4.8m tall
- Surface covered with corrugated cooling fins (wave pattern)
- Tank color: RAL 7035 light gray powder coating

TOP STRUCTURE:
- Three 220kV high-voltage bushings (HV side), height 2.8m each
- Porcelain insulator body in brown/terracotta color with 15-18 rain sheds
- Three 35kV low-voltage bushings (LV side), height 1.2m each
- Conservator (expansion tank): horizontal cylinder, 1.8m long × 0.6m diameter

COOLING SYSTEM:
- Four radiator bank groups on long sides
- Cooling fans with protective grille
- Oil circulation pumps

Camera angle: three-quarter front view, 30 degrees from front
Lighting: soft studio lighting, highlight metallic surfaces
Background: clean gradient gray
Style: photorealistic industrial equipment photography""",
        "negative_prompt": "cartoon, anime, stylized, fantasy, rusty, damaged, dirty, low quality, blurry, deformed, humans, vehicles"
    },

    "breaker_sf6_220kv": {
        "name": "220kV SF6断路器",
        "prompt": """A 220kV/3150A SF6 gas-insulated circuit breaker,
outdoor installation, three-pole independent design, photorealistic 3D render.

MAIN INTERRUPTER CHAMBER (EACH POLE):
- Horizontal cylindrical aluminum alloy tank body
- Tank length: 2800mm, diameter: 450mm
- Color: RAL 7035 light gray
- SF6 gas pressure gauge visible

PORCELAIN POST INSULATORS:
- Two vertical support insulators per pole, height 2200mm each
- Brown/terracotta porcelain with 12-15 rain sheds
- Smooth glazed ceramic finish

SUPPORT FRAMEWORK:
- Hot-dip galvanized steel structure
- Total height to interrupter: 5500mm
- Silver/zinc metallic appearance

OPERATING MECHANISM:
- Spring-operated mechanism in steel cabinet
- Position indicator (open/close)

Three poles arranged in linear formation, 4000mm phase spacing.
Outdoor industrial environment, clear sky background.
Camera: wide three-quarter view showing all three poles
Lighting: bright daylight, soft shadows
Style: photorealistic industrial photography""",
        "negative_prompt": "cartoon, anime, stylized, fantasy, rusty, damaged, low quality, blurry"
    },

    "generator_600mw": {
        "name": "600MW汽轮发电机",
        "prompt": """A 600MW two-pole turbo-generator, hydrogen-cooled design,
large-scale power plant installation, photorealistic 3D rendering.

STATOR HOUSING:
- Cylindrical welded steel frame
- Overall length: 13 meters
- Overall diameter: 4.2 meters
- Gray epoxy paint finish (RAL 7035)
- Vertical and horizontal reinforcement ribs

COOLING SYSTEM:
- Hydrogen cooled (H2 at 4-5 bar pressure)
- Multiple hydrogen cooler units on top
- Cooling water connections visible

END SHIELDS:
- Large circular steel end covers, 4+ meters diameter
- Bearing bracket integrated

EXCITATION SYSTEM:
- Brushless exciter housing at one end
- Length approximately 2 meters

ENVIRONMENT:
- Power plant turbine hall
- Concrete floor with equipment

Camera: three-quarter side view, showing full length
Lighting: industrial high-bay lighting
Style: industrial infrastructure photography, dramatic scale""",
        "negative_prompt": "cartoon, stylized, fantasy, damaged, low quality, blurry"
    },

    "busbar_220kv": {
        "name": "220kV管型母线",
        "prompt": """A 220kV tubular aluminum busbar system, outdoor substation installation,
photorealistic industrial 3D render.

BUSBAR CONDUCTORS:
- Three parallel aluminum tubes (three-phase)
- Tube diameter: 100mm
- Silver aluminum finish, slightly weathered
- Phase spacing: 4 meters

SUPPORT INSULATORS:
- Brown porcelain post insulators
- Height: 2.2m each
- Multiple rain sheds
- Aluminum caps at top

SUPPORT STRUCTURE:
- Hot-dip galvanized steel framework
- H-beam construction
- Concrete foundation visible

Span length showing multiple support points.
Outdoor substation environment, clear sky.
Camera: wide shot showing full span
Style: infrastructure photography, industrial aesthetic""",
        "negative_prompt": "cartoon, anime, rusty, damaged, low quality, blurry, humans"
    },

    "insulator_post_220kv": {
        "name": "220kV支柱绝缘子",
        "prompt": """A 220kV high-voltage porcelain post insulator,
product photography style, detailed 3D render.

INSULATOR BODY:
- Tall brown/terracotta glazed porcelain cylinder
- Height: 2.2 meters
- Maximum diameter: 350mm
- 15-18 rain shed petticoats
- Smooth glossy ceramic surface

TOP FITTING:
- Aluminum alloy cap with bolt holes
- Corona ring attached

BASE FITTING:
- Steel flange for mounting
- Galvanized finish
- Bolt holes for foundation attachment

Studio photography setting.
White/gray background, clean composition.
Soft diffused lighting to show ceramic texture.
Camera: three-quarter front view
Style: product photography, technical illustration""",
        "negative_prompt": "cartoon, damaged, dirty, cracked, low quality, blurry"
    },

    "ct_220kv": {
        "name": "220kV电流互感器",
        "prompt": """A 220kV outdoor current transformer (CT),
substation equipment, photorealistic 3D render.

MAIN BODY:
- Tall brown porcelain pillar design
- Height: approximately 4 meters
- Multiple rain sheds (20+ layers)
- Terracotta/brown glazed ceramic

TOP TERMINAL:
- Aluminum primary terminal
- Connection hardware visible
- Corona ring

BASE SECTION:
- Secondary terminal box
- Steel enclosure, gray painted
- Cable connections
- Grounding terminal

MOUNTING:
- Steel support frame
- Foundation plate

Outdoor substation setting.
Blue sky background.
Camera: three-quarter view, emphasizing height
Lighting: daylight, soft shadows
Style: industrial equipment photography""",
        "negative_prompt": "cartoon, stylized, damaged, cracked, low quality"
    },

    "arrester_220kv": {
        "name": "220kV避雷器",
        "prompt": """A 220kV metal oxide surge arrester (MOA),
outdoor substation installation, photorealistic 3D render.

ARRESTER BODY:
- Tall brown porcelain column
- Height: approximately 2.5 meters
- Multiple rain sheds
- Terracotta glazed ceramic

TOP ASSEMBLY:
- Aluminum corona ring at top
- Primary terminal connection

BASE ASSEMBLY:
- Grounding terminal
- Surge counter (optional)
- Steel mounting bracket

CONSTRUCTION:
- Stacked porcelain units
- Internal MOV blocks (not visible)
- Pressure relief ports

Outdoor substation environment.
Camera: front view, slight angle
Lighting: bright daylight
Style: industrial photography""",
        "negative_prompt": "cartoon, damaged, rusty, low quality, blurry"
    },

    "tower_500kv": {
        "name": "500kV输电杆塔",
        "prompt": """A 500kV high-voltage transmission tower,
wine-glass lattice steel design, photorealistic 3D render.

TOWER STRUCTURE:
- Four-leg lattice steel tower
- Wine-glass or cup-type design
- Hot-dip galvanized steel angles
- Height: approximately 50 meters
- Cross-bracing throughout

CROSSARMS:
- Three levels for three phases
- V-string insulator attachments
- Conductor attachment points

INSULATORS:
- V-string suspension insulators
- Brown/terracotta porcelain discs
- 25+ discs per string

CONDUCTORS:
- Four-conductor bundle per phase
- Aluminum ACSR conductors
- Spacer dampers visible

FOUNDATION:
- Concrete footings at each leg
- Anchor bolts

Rural landscape setting.
Clear blue sky background.
Camera: wide angle, low perspective looking up
Style: infrastructure photography, dramatic scale""",
        "negative_prompt": "cartoon, damaged, rusty beyond normal, blurry, low quality"
    }
}


def init_client():
    """初始化 Gemini 客户端"""
    client = genai.Client(api_key=API_KEY)
    return client


def generate_image(client, equipment_id: str, config: dict) -> Path | None:
    """
    生成单个设备的图像

    Args:
        client: Gemini 客户端
        equipment_id: 设备标识
        config: 设备配置 (包含 prompt, negative_prompt, name)

    Returns:
        生成图像的路径，失败返回 None
    """
    print(f"\n🔧 正在生成: {config['name']} ({equipment_id})")

    try:
        # 构建完整提示词
        full_prompt = config["prompt"]
        if config.get("negative_prompt"):
            full_prompt += f"\n\nNegative: {config['negative_prompt']}"

        # 调用 Gemini API 生成图像
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=full_prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )

        # 处理响应
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    # 获取图像数据 (已经是 bytes)
                    image_data = part.inline_data.data
                    if isinstance(image_data, str):
                        # 如果是 base64 字符串则解码
                        image_data = base64.b64decode(image_data)

                    # 创建输出目录
                    output_dir = OUTPUT_DIR / equipment_id
                    output_dir.mkdir(parents=True, exist_ok=True)

                    # 生成文件名
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"{equipment_id}_{timestamp}.png"
                    output_path = output_dir / filename

                    # 保存图像
                    with open(output_path, "wb") as f:
                        f.write(image_data)

                    print(f"✅ 图像已保存: {output_path}")
                    return output_path

        print(f"❌ 未能生成图像: 响应中没有图像数据")
        if response.text:
            print(f"   响应文本: {response.text[:200]}...")
        return None

    except Exception as e:
        print(f"❌ 生成失败: {e}")
        return None


def generate_multiview(client, equipment_id: str, config: dict) -> list[Path]:
    """
    生成设备的多视角图像（用于3D重建）

    Args:
        client: Gemini 客户端
        equipment_id: 设备标识
        config: 设备配置

    Returns:
        生成的图像路径列表
    """
    views = [
        {"name": "front", "suffix": "front view, straight on, symmetrical"},
        {"name": "left", "suffix": "left side view, 90 degrees"},
        {"name": "right", "suffix": "right side view, 90 degrees"},
        {"name": "quarter", "suffix": "three-quarter front view, 45 degrees"},
    ]

    generated_paths = []

    for view in views:
        view_config = config.copy()
        view_config["prompt"] = f"{config['prompt']}\n\nCamera angle: {view['suffix']}"
        view_config["name"] = f"{config['name']} - {view['name']}视角"

        path = generate_image(client, f"{equipment_id}/{view['name']}", view_config)
        if path:
            generated_paths.append(path)

    return generated_paths


def main():
    """主函数"""
    print("=" * 60)
    print("🔌 电网设备 3D 模型图像生成器")
    print("=" * 60)
    print(f"使用模型: {MODEL_NAME}")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"待生成设备数: {len(EQUIPMENT_PROMPTS)}")
    print("=" * 60)

    # 初始化客户端
    client = init_client()

    # 生成图像
    results = {
        "success": [],
        "failed": []
    }

    for equipment_id, config in EQUIPMENT_PROMPTS.items():
        path = generate_image(client, equipment_id, config)
        if path:
            results["success"].append({
                "equipment_id": equipment_id,
                "name": config["name"],
                "path": str(path)
            })
        else:
            results["failed"].append({
                "equipment_id": equipment_id,
                "name": config["name"]
            })

    # 输出结果摘要
    print("\n" + "=" * 60)
    print("📊 生成结果摘要")
    print("=" * 60)
    print(f"✅ 成功: {len(results['success'])} 个")
    print(f"❌ 失败: {len(results['failed'])} 个")

    if results["success"]:
        print("\n成功生成的图像:")
        for item in results["success"]:
            print(f"  - {item['name']}: {item['path']}")

    if results["failed"]:
        print("\n生成失败的设备:")
        for item in results["failed"]:
            print(f"  - {item['name']}")

    # 保存结果日志
    log_path = OUTPUT_DIR / "generation_log.json"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "model": MODEL_NAME,
            "results": results
        }, f, ensure_ascii=False, indent=2)

    print(f"\n📝 日志已保存: {log_path}")


if __name__ == "__main__":
    main()
