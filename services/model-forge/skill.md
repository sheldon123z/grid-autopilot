# Model Forge Skill

使用此技能从文字描述生成3D模型。完整流程：需求描述 → AI Prompt → 图像生成 → 3D模型

## 使用方式

### 方式1: 命令行调用

```bash
# 进入服务目录
cd services/model-forge

# 运行完整流水线
python -c "
from core import ModelForgePipeline, PipelineConfig
from pathlib import Path

config = PipelineConfig(
    gemini_api_key='YOUR_GEMINI_KEY',
    ark_api_key='YOUR_ARK_KEY',
    output_base_dir=Path('./output'),
    mesh_quality='medium',  # high/medium/low
    file_format='glb'
)

pipeline = ModelForgePipeline(config)
result = pipeline.run(
    description='一台220kV的油浸式电力变压器，具有三个高压套管和散热翅片',
    equipment_type='变压器',
    voltage_level='220kV'
)
print(result)
"
```

### 方式2: 启动Web服务

```bash
# 启动服务
cd services/model-forge
python main.py

# 访问 http://localhost:8088
```

### 方式3: API调用

```bash
# 启动服务后调用API
curl -X POST http://localhost:8088/api/v1/generate \
  -H "Content-Type: application/json" \
  -d '{
    "description": "一台220kV的油浸式电力变压器",
    "equipment_type": "变压器",
    "voltage_level": "220kV",
    "mesh_quality": "high"
  }'
```

## 参数说明

| 参数 | 说明 | 可选值 |
|------|------|--------|
| description | 设备的详细描述 | 字符串 |
| equipment_type | 设备类型 | 变压器/断路器/发电机/母线/绝缘子/避雷器/输电杆塔 |
| voltage_level | 电压等级 | 10kV/35kV/110kV/220kV/500kV/1000kV |
| mesh_quality | 模型精度 | high(~50k面)/medium(~30k面)/low(~10k面) |

## 输出文件

生成完成后，在输出目录会产生以下文件：

```
output/{job_id}/
├── prompt.json      # 生成的提示词
├── image.png        # 生成的设备图像
├── model/           # 3D模型目录
│   ├── rgb/         # RGB纹理版本
│   │   ├── mesh_textured.glb
│   │   └── texture.png
│   └── pbr/         # PBR物理渲染版本
│       ├── mesh_textured_pbr.glb
│       ├── pbr_albedo.png
│       └── pbr_mr.png
└── result.json      # 完整结果信息
```

## 配置环境变量

```bash
export GEMINI_API_KEY="your-gemini-api-key"
export ARK_API_KEY="your-ark-api-key"
export OUTPUT_DIR="./output"
export MESH_QUALITY="medium"
```
