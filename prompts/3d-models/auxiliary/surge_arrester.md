# 避雷器 3D模型生成提示词

## 设备概述

避雷器（Surge Arrester）是电力系统的过电压保护装置，用于限制雷电和操作过电压，保护电气设备的绝缘安全。现代避雷器主要采用金属氧化物（MOA）技术。

---

## 图像生成提示词模板

### 基础版本 - 金属氧化物避雷器

**英文提示词**:
```
A high-voltage metal oxide surge arrester (MOSA) for substation protection.
Tall cylindrical design with porcelain or composite housing.

HOUSING:
- Tall vertical column structure
- Porcelain (brown) or composite (gray) housing
- Multiple rain shed petticoats
- Height proportional to voltage level

TOP TERMINAL:
- Metal cap with conductor clamp
- Corona shielding ring
- Connection to protected equipment

BASE:
- Mounting flange
- Ground connection terminal
- Disconnector unit (optional)

Internal (not visible):
- Stacked metal oxide (ZnO) varistor discs
- Sealed from moisture

Outdoor substation environment.
Vertical orientation, full height visible.
Industrial photography style.
```

---

### 详细参数化版本

#### 220kV 金属氧化物避雷器

**英文提示词**:
```
A 220kV metal oxide surge arrester (MOA), outdoor station class.
Polymer-housed or porcelain-housed vertical column design.

OVERALL DIMENSIONS:
- Total height: 2800mm
- Housing diameter: 200-250mm
- Base flange: 400mm × 400mm

PORCELAIN HOUSING VERSION:
Insulator body:
- High-strength porcelain cylinder
- Brown/terracotta rutile glaze
- Glossy ceramic surface
- 14-16 rain shed petticoats

Shed profile:
- Alternating large/small sheds
- Large shed diameter: 350mm
- Small shed diameter: 260mm
- Undercut for water runoff

Top end:
- Cast aluminum cap
- Hemispherical or flat profile
- Primary line terminal

OR COMPOSITE HOUSING VERSION:
Housing material:
- Silicone rubber over fiberglass core
- Gray or light brown color
- Flexible shed design
- Hydrophobic surface

Sheds:
- Integral molded silicone sheds
- More flexible appearance
- Similar alternating pattern

INTERNAL CONSTRUCTION (CUTAWAY OPTIONAL):
Metal oxide elements:
- Stacked ZnO varistor discs
- Disc diameter: 50-80mm
- Total stack of 30-50 discs
- Spring compression assembly
- Gas-tight sealing

Active part:
- Series-connected varistors
- No spark gaps (gapless design)
- High energy absorption capability

TOP TERMINAL ASSEMBLY:
Line terminal:
- Aluminum alloy pad terminal
- Bolt connection pattern
- Tinned contact surface
- Optional corona ring

Corona ring:
- Smooth aluminum toroid
- Diameter: 400-500mm
- Grading function
- Mounted below terminal

BOTTOM ASSEMBLY:
Base flange:
- Steel or aluminum mounting plate
- Four anchor bolt holes
- Gasket seal to housing

Grounding terminal:
- Copper or aluminum pad
- Direct ground connection
- Visible ground strap attachment

Disconnector (if equipped):
- Fault indicator device
- Separates arrester if failed
- Visible gap when operated

Counter (optional):
- Surge counter device
- Records discharge events
- Digital or mechanical display

NAMEPLATE:
- Stainless steel plate
- Rated voltage marking
- MCOV (Maximum Continuous Operating Voltage)
- Discharge current class
- Manufacturer information

MOUNTING:
- Post insulator support stand OR
- Direct mounting on equipment
- Substation steel structure attachment

ENVIRONMENT:
- Outdoor substation installation
- Near transformer or line entry
- Concrete equipment pad
- Grounding grid connection visible

Camera: three-quarter view, full height
Lighting: bright daylight
Style: industrial infrastructure photography
Show corona ring and terminal detail
```

---

### GIS用避雷器

**英文提示词**:
```
A GIS (gas-insulated) surge arrester module.
Enclosed design for SF6 switchgear integration.

HOUSING:
- Cylindrical aluminum alloy enclosure
- Matched to GIS bus duct diameter
- Flanged connections at both ends
- SF6 gas-filled interior

INTERNAL:
- Metal oxide varistor stack
- Gas-insulated construction
- Direct bus connection

MOUNTING:
- Horizontal or vertical orientation
- Flanged to GIS assembly
- Support bracket if needed

INDICATORS:
- Surge counter external
- Pressure gauge for SF6
- Grounding connection

Compact modular design.
Integrated with larger GIS system.
Indoor or outdoor GIS building.
```

---

## 组件细节提示词

### 避雷器均压环特写

```
Close-up detail of surge arrester corona ring assembly.
Grading ring at top terminal area.

CORONA RING:
- Aluminum alloy toroidal ring
- Smooth rounded surface
- Outer diameter: 450mm
- Tube diameter: 50mm
- Natural aluminum or anodized finish

MOUNTING:
- Support brackets from ring
- Connection to terminal cap
- Electrically connected to line

TERMINAL:
- Visible above corona ring
- Flat pad connection surface
- Bolt holes for conductor

HOUSING TOP:
- Top of porcelain or polymer housing
- Shed profile visible below ring
- Cap/seal area visible

Technical detail photography.
Three-quarter overhead view.
Shows ring geometry clearly.
Clean sky background.
```

### 避雷器底部脱离器

```
Detail of surge arrester base with disconnector unit.
Ground-level view of base assembly.

DISCONNECTOR DEVICE:
- Cylindrical housing
- Explosive cartridge type
- Visual fault indicator
- Gap visible when operated

GROUND TERMINAL:
- Large copper pad terminal
- Bolt connection to ground strap
- Tinned or bare copper surface

BASE FLANGE:
- Steel mounting plate
- Anchor bolt positions
- Gasket seal visible

GROUNDING:
- Copper ground strap
- Connection to ground grid
- Clamp-type terminals

COUNTER (if equipped):
- Surge operation counter
- Mechanical or digital display
- Protected housing

Technical ground-level photography.
Focus on base components.
Concrete pad and grounding visible.
```

---

## 电压等级规格表

| 电压等级 | 总高度 | 外壳直径 | 伞裙数 | 额定电压 | 持续运行电压 |
|---------|-------|---------|-------|---------|------------|
| 35kV | 900mm | 160mm | 6-8 | 51kV | 40.8kV |
| 110kV | 1800mm | 200mm | 10-12 | 126kV | 100.8kV |
| 220kV | 2800mm | 220mm | 14-16 | 264kV | 211kV |
| 500kV | 4800mm | 280mm | 24-28 | 444kV | 355kV |

---

## 安装位置说明

| 安装位置 | 保护对象 | 特点 |
|---------|---------|------|
| 变压器进线侧 | 变压器绕组 | 最常见位置 |
| 线路入口 | 线路及母线 | 雷电入侵防护 |
| 电缆头 | 电缆绝缘 | 电缆-架空线过渡点 |
| 发电机出口 | 发电机绕组 | 旋转电机保护 |
| 电容器组 | 电容器 | 投切过电压保护 |

---

## 材质属性参考

### 瓷质外壳
- 基础色: HSV(15, 45%, 55%) - 棕褐色
- 光泽度: 0.85 (高光泽釉面)
- 粗糙度: 0.12

### 复合外壳（硅橡胶）
- 基础色: HSV(0, 0%, 55%) - 中灰色
- 光泽度: 0.25 (亚光)
- 粗糙度: 0.55

### 铝合金金具
- 基础色: HSV(0, 0%, 75%) - 亮银灰
- 金属度: 0.9
- 粗糙度: 0.35
