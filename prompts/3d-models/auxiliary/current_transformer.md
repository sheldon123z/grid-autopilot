# 电流互感器 3D模型生成提示词

## 设备概述

电流互感器(CT - Current Transformer)用于将大电流按比例变换成标准小电流(1A或5A)，供测量仪表和保护装置使用。按照结构分为柱上式（户外）、套管式和穿心式等类型。

---

## 图像生成提示词模板

### 户外油浸式电流互感器

**英文提示词**:
```
A high-voltage outdoor current transformer (CT), oil-immersed type.
Tall porcelain pillar design for substation installation.

MAIN BODY:
- Tall cylindrical porcelain housing
- Brown/terracotta glazed ceramic
- Multiple rain shed petticoats
- Height: 2-4 meters depending on voltage

TOP HEAD:
- Cast aluminum or steel top enclosure
- Oil expansion chamber
- Primary terminal on top
- Connection hardware

BASE SECTION:
- Secondary terminal box at bottom
- Steel or cast iron support frame
- Oil drain and fill valves
- Nameplate with CT ratio

INTERNAL (not visible):
- Toroidal iron core
- Primary bar conductor
- Secondary winding coils
- Insulating oil fill

Outdoor substation environment.
Single unit, three-quarter view.
Industrial photography style.
```

---

### 详细参数化版本

#### 220kV 油浸式电流互感器

**英文提示词**:
```
A 220kV outdoor oil-insulated current transformer (CT).
Dead-tank or live-tank pillar type design.

OVERALL DIMENSIONS:
- Total height: 3800mm
- Maximum porcelain diameter: 450mm
- Base width: 600mm × 600mm

PORCELAIN INSULATOR BODY:
Construction:
- High-alumina porcelain cylinder
- Brown/terracotta rutile glaze
- Glossy ceramic surface finish

Shed profile:
- 16-18 alternating rain sheds
- Large shed diameter: 450mm
- Small shed diameter: 350mm
- Undercut profile for water runoff
- Uniform shed spacing

Surface quality:
- Smooth glossy glaze
- Uniform brown coloration
- No chips or crazing

HEAD ASSEMBLY:
Top enclosure:
- Cast aluminum alloy housing
- Domed or flat top design
- Color: gray or aluminum natural
- Weather seal gaskets

Oil system (if hairpin type):
- Oil level indicator sight glass
- Fill/drain plug
- Pressure relief valve
- Breather fitting

Primary terminal:
- Large pad-type terminal on top
- Aluminum or copper-clad aluminum
- Bolt holes for conductor clamp
- Corona ring mounting (optional)

INTERNAL CONSTRUCTION (CUTAWAY VIEW OPTIONAL):
Hairpin primary type:
- U-shaped primary conductor
- Passes through center of core stack
- Returns outside porcelain
- Insulated with oil-impregnated paper

Bar primary type:
- Single straight bar through core
- Multiple turns for higher ratios

Core and secondary:
- Ring-type silicon steel cores
- Multiple core sets for different ratios
- Secondary windings on each core
- Multiple secondary outputs possible

SECONDARY TERMINAL BOX:
- Steel or aluminum enclosure
- Weatherproof gasketed door
- Location: side or bottom of base
- Size: approximately 400×300×200mm

Contents:
- Secondary terminal block
- Multiple tap positions for ratio
- Protective fuses (optional)
- Grounding terminals
- Wiring for multi-ratio selection

BASE SUPPORT STRUCTURE:
- Heavy-duty steel frame
- Hot-dip galvanized finish
- Four mounting feet
- Leveling provisions
- Lifting lugs for installation

NAMEPLATE:
- Stainless steel plate on base
- CT ratio markings (e.g., 1200/5A)
- Accuracy class
- Burden rating
- Manufacturer information

AUXILIARY FEATURES:
- Oil level indicator
- Ground terminal on base
- Cable entry knockouts
- Seismic bracing provisions

ENVIRONMENT:
- Outdoor substation setting
- Concrete equipment pad
- Adjacent equipment suggested
- Clear sky background

Camera: three-quarter view from ground level
Lighting: natural daylight, soft shadows
Style: industrial equipment photography
Full unit visible with detail on terminals
```

---

### GIS用套管式电流互感器

**英文提示词**:
```
A GIS (gas-insulated) current transformer integrated with SF6 bushing.
Compact design for enclosed switchgear installation.

CONFIGURATION:
- Mounted on SF6 bushing or GIS module
- Ring-type core around conductor
- No separate oil tank

HOUSING:
- Aluminum alloy enclosure
- Cylindrical or rectangular form
- Mounted on GIS equipment flange
- Weather seal at interface

CORE WINDOW:
- Toroidal core(s) around primary path
- Primary is GIS bus conductor
- Cores enclosed in metal housing

SECONDARY TERMINALS:
- Multi-pin connector or terminal box
- Located on housing exterior
- Weather protection cover

Compact modular design.
Industrial precision appearance.
Part of larger GIS assembly.
```

---

## 组件细节提示词

### 电流互感器顶部结构特写

```
Close-up detail of CT top head assembly.
Primary terminal and oil system components.

TOP CAP:
- Cast aluminum housing
- Domed profile
- Weatherproof construction
- Gray aluminum finish

PRIMARY TERMINAL:
- Large flat pad terminal
- Tinned copper or aluminum surface
- Four bolt holes in square pattern
- Terminal diameter: 150mm

CORONA RING (if equipped):
- Aluminum alloy toroidal ring
- Mounted below terminal
- Smooth radius for field grading
- Silver/natural aluminum color

OIL SYSTEM:
- Oil level sight glass (circular window)
- Liquid level visible through glass
- Oil temperature gauge (optional)
- Fill plug with cap

CONNECTION TO PORCELAIN:
- Cement joint visible
- Gasket seal at flange
- Metal-to-ceramic transition

Technical macro photography.
Overhead angle showing terminal surface.
Clean industrial detail style.
```

### 二次端子箱内部

```
Interior view of CT secondary terminal box.
Cover removed showing internal connections.

TERMINAL BLOCK:
- Phenolic or ceramic terminal strip
- Multiple numbered terminals
- Brass or copper contacts
- Screw-type connections

RATIO SELECTION:
- Multiple tap terminals
- Links or jumpers for ratio
- Labeled tap positions
- Protective barriers

WIRING:
- Insulated secondary leads
- Color-coded conductors
- Neat cable routing
- Grounding connections

PROTECTIVE DEVICES:
- Secondary fuses (if equipped)
- Test blocks for isolation
- Shorting links (safety)

Technical interior photography.
Front view into open box.
Wiring and terminals clearly visible.
```

---

## 电压等级规格表

| 电压等级 | 绝缘子高度 | 绝缘子直径 | 伞裙片数 | CT比典型值 |
|---------|----------|----------|---------|----------|
| 35kV | 1000mm | 280mm | 6-8 | 200/5, 400/5 |
| 110kV | 2200mm | 350mm | 10-12 | 600/5, 1200/5 |
| 220kV | 3800mm | 450mm | 16-18 | 1200/5, 2000/5 |
| 500kV | 6500mm | 550mm | 28-32 | 2000/5, 3000/5 |

---

## 安装类型对照

| 类型 | 特点 | 应用场合 |
|------|------|---------|
| 柱上式 | 独立支柱，油浸绝缘 | 户外变电站 |
| 套管式 | 安装在设备套管上 | 变压器、GIS |
| 穿心式 | 母线穿过铁芯 | 母线装置 |
| 铁芯分离式 | 可拆卸铁芯 | 电缆接头 |
| 电子式 | 光学或电子传感 | 数字化变电站 |
