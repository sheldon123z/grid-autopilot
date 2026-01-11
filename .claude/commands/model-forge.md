---
description: 使用 Model Forge 从文字描述生成3D模型
argument-hint: [description] [--domain domain] [--style style] [--quality quality]
---

# Model Forge - 3D 模型生成

使用 Model Forge 技能从文字描述生成3D模型。

## 参数说明

- `$ARGUMENTS` - 对象描述（必需），可选参数：
  - `--domain` - 行业领域 (power_grid/manufacturing/architecture/automotive/aerospace/medical/robotics/furniture/electronics/general)
  - `--style` - 渲染风格 (photorealistic/industrial/product/technical/artistic/minimal)
  - `--quality` - 模型精度 (high/medium/low)

## 执行流程

1. 读取 model-forge 子模块的配置
2. 确保 .env 文件已配置 API Key
3. 使用 CLI 或 Python API 执行生成

## 使用方式

### 快速生成

```bash
cd model-forge
model-forge generate "$ARGUMENTS"
```

### 或使用 Python API

```python
import sys
sys.path.insert(0, 'model-forge')

from model_forge import ModelForgePipeline, PipelineConfig
from dotenv import load_dotenv
import os

load_dotenv()

config = PipelineConfig(
    gemini_api_key=os.environ.get("GEMINI_API_KEY"),
    ark_api_key=os.environ.get("ARK_API_KEY"),
    mesh_quality="high"
)

pipeline = ModelForgePipeline(config)
result = pipeline.run("$ARGUMENTS")

print(f"生成完成!")
print(f"  领域: {result.detected_domain}")
print(f"  图像: {result.image_path}")
print(f"  模型: {result.model_dir}")
```

## 支持的行业领域

| 领域 | 说明 | 示例 |
|------|------|------|
| power_grid | 电力系统 | 变压器、断路器、绝缘子 |
| manufacturing | 制造业 | CNC机床、机械臂 |
| architecture | 建筑 | 建筑模型、室内设计 |
| automotive | 汽车 | 车辆、发动机 |
| aerospace | 航空航天 | 飞机、卫星 |
| medical | 医疗设备 | 手术机器人、诊断设备 |
| robotics | 机器人 | 工业机器人 |
| furniture | 家具 | 办公椅、桌子 |
| electronics | 电子产品 | 消费电子 |
| general | 通用 | 自动检测 |

## 输出

生成完成后，在 `model-forge/output/{job_id}/` 目录下会产生：

- `prompt.json` - 生成的提示词和分析
- `image.png` - 生成的设备图像
- `model/` - 3D模型文件 (GLB格式)
- `result.json` - 完整结果

## 示例

```bash
# 生成电力设备
/model-forge 220kV油浸式变压器，带散热翅片 --domain power_grid --quality high

# 生成机器人
/model-forge 一台6轴工业机器人手臂 --style product

# 生成家具
/model-forge 现代简约风格的人体工学办公椅 --domain furniture --style minimal
```

---

请根据用户提供的描述 `$ARGUMENTS` 执行 Model Forge 生成流程。

如果用户未提供描述，使用 AskUserQuestion 工具询问：
1. 要生成的3D对象描述
2. 行业领域（可选）
3. 渲染风格（可选）
4. 模型精度（可选）

然后执行生成流程并报告结果。
