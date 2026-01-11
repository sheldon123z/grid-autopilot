# 3D模型生成提示词模板汇总

本文件汇总所有设备的核心提示词模板，便于批量生成和自动化处理。

---

## 快速参考：设备类型映射

| 前端类型 | 对应提示词文件 | 推荐生成模型 |
|---------|--------------|-------------|
| `transformer` | transformers/oil_immersed.md | Midjourney/SD |
| `breaker` | breakers/sf6_breaker.md | Midjourney/SD |
| `busbar` | busbars/tubular_busbar.md | SD (工业风) |
| `generator` | generators/synchronous_generator.md | Midjourney |
| `substation` | substations/outdoor_substation.md | Midjourney |
| `line` | lines/transmission_tower.md | SD XL |
| `load` | (通用工业负载模型) | SD |

---

## 通用提示词结构模板

```python
PROMPT_TEMPLATE = """
A {{voltage_level}} {{equipment_type}} for {{application}}.
{{detailed_description}}

MAIN BODY:
{{body_description}}

COMPONENTS:
{{component_list}}

ACCESSORIES:
{{accessory_list}}

DIMENSIONS:
- Height: {{height}}m
- Width: {{width}}m
- Depth: {{depth}}m

MATERIALS:
{{material_description}}

ENVIRONMENT:
{{environment_description}}

Camera: {{camera_angle}}
Lighting: {{lighting_style}}
Style: {{render_style}}
"""

NEGATIVE_PROMPT = """
cartoon, anime, stylized, fantasy, sci-fi, unrealistic,
damaged, rusty, dirty, broken, deformed, low quality,
blurry, watermark, text, human figures, vehicles
"""
```

---

## 设备类型快速提示词

### 1. 变压器 (Transformer)

**简化版本 - 适用于快速生成**:
```
220kV oil-immersed power transformer, large gray steel tank,
corrugated radiator fins, three brown porcelain HV bushings,
conservator tank on top, outdoor substation, photorealistic,
industrial photography, three-quarter view
```

**参数化模板**:
```python
transformer_prompt = f"""
{voltage}kV/{capacity}MVA oil-immersed power transformer.
Gray steel tank {length}m × {width}m × {height}m.
{hv_bushings} brown porcelain HV bushings height {bushing_height}m.
{cooling_type} cooling with {radiator_count} radiator banks.
Conservator tank diameter {cons_dia}m.
Industrial photorealistic style, outdoor setting.
"""
```

### 2. 断路器 (Breaker)

**简化版本**:
```
220kV SF6 circuit breaker, three-pole outdoor design,
horizontal gray aluminum interrupter tanks on brown porcelain
post insulators, spring mechanism cabinet, galvanized steel
support structure, substation environment, photorealistic
```

**参数化模板**:
```python
breaker_prompt = f"""
{voltage}kV SF6 circuit breaker, {current}A rated current.
Three-pole outdoor design, phase spacing {spacing}m.
Interrupter tank length {tank_length}m, diameter {tank_dia}m.
Post insulators height {insulator_height}m, brown porcelain.
Support structure height {total_height}m.
Photorealistic industrial photography.
"""
```

### 3. 母线 (Busbar)

**简化版本**:
```
220kV tubular aluminum busbar system, three parallel tubes
on brown porcelain post insulators, outdoor substation,
silver aluminum conductors, galvanized steel support structure,
wide shot showing full span, industrial infrastructure
```

**参数化模板**:
```python
busbar_prompt = f"""
{voltage}kV tubular aluminum busbar.
Tube diameter {tube_dia}mm, wall thickness {wall_thick}mm.
Three phases, spacing {phase_spacing}m.
Post insulators height {insulator_height}m.
Span length {span}m, support height {support_height}m.
Industrial infrastructure photography.
"""
```

### 4. 发电机 (Generator)

**简化版本**:
```
600MW steam turbine generator, large horizontal cylindrical
gray steel stator housing with ribbed surface, hydrogen coolers
on top, massive industrial machine, power plant turbine hall,
dramatic lighting, photorealistic
```

### 5. 输电杆塔 (Transmission Tower)

**简化版本**:
```
500kV transmission tower, wine-glass lattice steel design,
four-leg structure, galvanized steel, V-string insulators,
four-conductor bundle, rural landscape, clear blue sky,
wide angle shot, infrastructure photography
```

### 6. 支柱绝缘子 (Post Insulator)

**简化版本**:
```
220kV porcelain post insulator, tall brown ceramic cylinder,
multiple rain sheds, aluminum top cap, steel base flange,
product photography, white background, studio lighting
```

### 7. 电流互感器 (Current Transformer)

**简化版本**:
```
220kV outdoor current transformer, tall brown porcelain pillar,
multiple rain sheds, aluminum top terminal, secondary terminal
box at base, outdoor substation, industrial photography
```

### 8. 避雷器 (Surge Arrester)

**简化版本**:
```
220kV metal oxide surge arrester, tall brown porcelain column,
aluminum corona ring at top, grounding terminal at base,
outdoor substation installation, industrial photography
```

---

## 多视角生成配置

为3D重建生成标准视角图像集：

```python
VIEWS = [
    {"name": "front", "prompt_suffix": "front view, straight on, symmetrical"},
    {"name": "left", "prompt_suffix": "left side view, 90 degrees"},
    {"name": "right", "prompt_suffix": "right side view, 90 degrees"},
    {"name": "back", "prompt_suffix": "back view, 180 degrees"},
    {"name": "top", "prompt_suffix": "top-down view, bird's eye"},
    {"name": "quarter_left", "prompt_suffix": "three-quarter front-left, 45 degrees"},
    {"name": "quarter_right", "prompt_suffix": "three-quarter front-right, 45 degrees"},
    {"name": "low_angle", "prompt_suffix": "low angle looking up, dramatic"},
]

def generate_multiview_prompts(base_prompt, equipment_name):
    prompts = []
    for view in VIEWS:
        full_prompt = f"{base_prompt}\n{view['prompt_suffix']}"
        prompts.append({
            "view": view["name"],
            "prompt": full_prompt,
            "filename": f"{equipment_name}_{view['name']}.png"
        })
    return prompts
```

---

## 生成参数建议

### Stable Diffusion / SDXL

```yaml
positive_prompt: "[设备提示词]"
negative_prompt: "[通用负面提示词]"
model: "RealVisXL_V4.0"  # 或其他写实模型
steps: 35-50
cfg_scale: 7-9
sampler: "DPM++ 2M Karras"
width: 1024
height: 1024
seed: [固定值用于多视角一致性]
```

### Midjourney

```
/imagine [设备提示词] --ar 1:1 --style raw --v 6.1 --q 2

# 参数说明:
# --ar 1:1 : 正方形比例(便于3D重建)
# --style raw : 减少艺术化风格
# --v 6.1 : 使用最新版本
# --q 2 : 高质量生成
```

### DALL-E 3

```python
response = client.images.generate(
    model="dall-e-3",
    prompt="[设备提示词]",
    size="1024x1024",
    quality="hd",
    style="natural"
)
```

---

## 3D重建工作流

### 推荐流程

```mermaid
graph TD
    A[生成8视角图像] --> B[图像预处理]
    B --> C[TripoSR/InstantMesh重建]
    C --> D[Blender导入优化]
    D --> E[UV展开和材质]
    E --> F[LOD生成]
    F --> G[GLB/GLTF导出]
    G --> H[Three.js集成]
```

### 模型输出规格

```yaml
format: "GLB"  # 推荐格式
compression: "Draco"
texture_resolution: 2048
polygon_budget:
  LOD0: 50000  # 近景
  LOD1: 15000  # 中景
  LOD2: 3000   # 远景
materials:
  - metallic: true  # 金属表面
  - roughness: 0.4
  - normal_map: true
```

---

## 设备ID与提示词映射表

便于代码中使用的映射配置：

```typescript
const EQUIPMENT_PROMPTS: Record<string, {template: string, params: object}> = {
  "transformer_220kv": {
    template: "transformers/oil_immersed.md",
    params: {
      voltage: "220kV",
      capacity: "180MVA",
      height: "9m"
    }
  },
  "transformer_500kv": {
    template: "transformers/oil_immersed.md",
    params: {
      voltage: "500kV",
      capacity: "750MVA",
      height: "14m"
    }
  },
  "breaker_sf6_220kv": {
    template: "breakers/sf6_breaker.md",
    params: {
      voltage: "220kV",
      current: "3150A"
    }
  },
  // ... 更多设备
};
```

---

## 质量检查清单

生成的3D模型应满足：

- [ ] 几何形态准确，符合实际设备比例
- [ ] 关键组件可辨识（套管、绝缘子、端子等）
- [ ] 表面材质正确（金属、陶瓷、硅橡胶）
- [ ] 无明显拓扑缺陷（孔洞、非流形边）
- [ ] 多LOD级别已生成
- [ ] 文件大小适合Web加载（< 5MB per LOD0）
- [ ] Three.js渲染测试通过
