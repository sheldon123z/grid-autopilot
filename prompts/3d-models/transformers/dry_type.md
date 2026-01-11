# 干式变压器 3D模型生成提示词

## 设备概述

干式变压器使用空气作为绝缘和冷却介质，常用于10kV-35kV配电系统，特别适用于防火要求高的场所（如地铁、商业建筑、数据中心）。其特点是结构紧凑、无油防火、可视化绕组。

---

## 图像生成提示词模板

### 基础版本 - 环氧浇注干式变压器

**英文提示词**:
```
A dry-type cast resin power transformer for indoor installation.
Three-phase design with visible epoxy-encapsulated windings.

CORE AND WINDINGS:
- Central silicon steel laminated core (dark gray/black)
- Three vertical limbs with stacked laminations
- High-voltage windings: three cylindrical coils with yellow/amber
  colored epoxy resin encapsulation, visible through clear coating
- Low-voltage windings: inner coils wrapped in aluminum foil,
  natural metallic silver color
- Winding terminals visible at top, copper/aluminum bus bars

ENCLOSURE FRAME:
- Open-frame steel structure, no sealed tank
- Painted steel channel frame in gray or blue color
- Corner posts and cross braces
- Ventilation openings on all sides
- Top-mounted lifting lugs

BASE PLATFORM:
- Steel base frame with wheels/casters for mobility
- Leveling feet adjusters
- Grounding terminal blocks

ACCESSORIES:
- Terminal boxes on top (covered)
- Temperature sensors embedded in windings
- Cooling fans mounted below (forced air cooling type)
- Rating nameplate on frame

Dimensions: approximately 2.5m wide × 1.8m deep × 2.2m tall
Color: yellow/amber epoxy windings, gray steel frame
Render: clean industrial photography, three-quarter view
Background: white studio, soft shadows
```

**中文参考**:
```
室内安装用干式浇注变压器。三相设计，可见环氧封装绕组。
铁芯与绕组：中央硅钢叠片铁芯（深灰/黑色），三个带叠片的垂直铁芯柱。
高压绕组：三个圆柱形线圈，黄色/琥珀色环氧树脂封装。
低压绕组：内层线圈铝箔包裹，银色金属色。
框架：开放式钢结构，无密封箱体，灰色或蓝色钢槽框架。
底座：带滚轮的钢底架，可移动设计。
附件：顶部端子箱、温度传感器、底部冷却风扇。
```

---

### 详细参数化版本

#### 10kV/2000kVA 配电干式变压器

**英文提示词**:
```
A 10kV/2000kVA three-phase dry-type distribution transformer,
indoor installation design with visible coil structure.

MAGNETIC CORE:
- Three-limb silicon steel laminated core
- Core height: approximately 1.2m
- Core cross-section: stepped circular design
- Dark gray/charcoal color, matte finish
- Visible lamination layers at core ends
- Core clamping structure with steel tie rods

HIGH-VOLTAGE WINDINGS (10kV SIDE):
- Three cylindrical coil assemblies
- Epoxy vacuum cast resin encapsulation
- Color: translucent amber/yellow showing internal copper windings
- Visible copper conductor turns through resin
- Height: approximately 800mm per coil
- Outer diameter: 500mm
- Fiberglass reinforcement visible in resin
- HV terminal leads at top, insulated with shrink tubing

LOW-VOLTAGE WINDINGS (0.4kV SIDE):
- Inner coil position, wrapped around core limbs
- Aluminum foil windings, natural silver metallic color
- Multiple parallel strips visible
- Vertical cooling ducts between layers
- LV bus bar terminals: thick aluminum bars protruding
- Insulation spacers between HV and LV

VENTILATION SYSTEM:
- Open coil design for natural air circulation
- Horizontal ventilation ducts through windings
- Optional: axial fans mounted at base (AF cooling)
- Temperature monitoring probes (PT100)

STRUCTURAL FRAME:
- Steel channel framework, hot-dip galvanized or painted
- Color: RAL 5015 sky blue OR RAL 7035 light gray
- Four corner posts with cross bracing
- Open mesh panels for ventilation
- Top frame with lifting points
- Bottom rails for forklift access

TERMINAL ARRANGEMENT:
- HV terminals on top, three-phase marked A/B/C
- LV terminals on top, thick aluminum bus bars
- Neutral terminal and grounding point
- Protective covers over terminals (hinged)

ACCESSORIES:
- Digital temperature controller display panel
- Winding temperature indicators (WTI)
- Cooling fan contactor panel
- Rating nameplate (stainless steel)
- Warning labels and phase markings

DIMENSIONAL REFERENCE:
- Overall width: 2200mm
- Overall depth: 1500mm
- Overall height: 2100mm
- Weight: approximately 4500kg

Camera: three-quarter front view, slight low angle
Lighting: studio lighting, emphasizing amber glow of resin
Background: clean white/gray gradient
Style: photorealistic industrial equipment render
```

---

### 组件细节提示词

#### 环氧浇注线圈特写

```
Close-up detail of dry transformer epoxy cast coil.
Cylindrical high-voltage winding encapsulated in epoxy resin.
Translucent amber/yellow resin body showing internal structure.
Visible copper conductor turns beneath resin surface.
Smooth glossy exterior finish with slight texture.
Fiberglass reinforcement threads visible in resin.
Top terminal: copper bus bar with bolt holes, tinned surface.
Cooling duct openings visible as horizontal slots.
Height 800mm, outer diameter 500mm.
Industrial macro photography, focus on material texture.
Soft studio lighting to capture translucency.
White background with subtle reflection.
```

#### 硅钢铁芯特写

```
Detail view of transformer silicon steel laminated core.
Three-limb core structure for three-phase transformer.
Stacked silicon steel laminations, individual sheets visible.
Dark gray/charcoal color with slight metallic sheen.
Core clamping frame: steel tie rods at top and bottom.
Insulation coating between laminations (thin dark lines).
Step-lap joint pattern at core corners.
Smooth machined core surface.
Yoke connections at top and bottom.
Industrial technical photography style.
Neutral background, directional lighting.
```

---

## 尺寸参数参考表

| 参数 | 630kVA | 1250kVA | 2000kVA | 2500kVA |
|------|--------|---------|---------|---------|
| 总宽度 | 1500mm | 1800mm | 2200mm | 2400mm |
| 总深度 | 1000mm | 1200mm | 1500mm | 1600mm |
| 总高度 | 1600mm | 1800mm | 2100mm | 2300mm |
| 线圈直径 | 350mm | 420mm | 500mm | 550mm |
| 铁芯高度 | 800mm | 950mm | 1100mm | 1200mm |
| 重量 | 2100kg | 3200kg | 4500kg | 5500kg |

---

## 冷却类型变体

### AN型 (自然风冷)
```
Additional prompt: No cooling fans visible, relies on natural convection.
Larger ventilation openings in enclosure frame.
Wider spacing between coils for air flow.
```

### AF型 (强制风冷)
```
Additional prompt: Axial cooling fans mounted at base platform.
3-4 fans per side, 300-400mm diameter each.
Protective wire mesh guards over fans.
Fan motor housings visible.
Control panel for fan operation.
```

---

## 材质贴图参考

### 环氧树脂材质
- 基础色: HSV(45, 60%, 85%) - 琥珀黄
- 透明度: 0.7-0.8 (半透明)
- 粗糙度: 0.15 (光滑)
- 折射率: 1.5

### 硅钢铁芯材质
- 基础色: HSV(0, 0%, 25%) - 深灰
- 金属度: 0.6
- 粗糙度: 0.4
- 各向异性: 0.3 (因叠片纹理)

### 铝箔绕组材质
- 基础色: HSV(0, 0%, 85%) - 亮银
- 金属度: 1.0
- 粗糙度: 0.3
