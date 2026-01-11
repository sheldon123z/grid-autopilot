# 油浸式电力变压器 3D模型生成提示词

## 设备概述

油浸式变压器是电力系统中最常见的大型变压器类型，主要用于110kV及以上电压等级的电力变换。其特征是使用变压器油作为绝缘和冷却介质。

---

## 图像生成提示词模板

### 基础版本 (通用)

**英文提示词**:
```
A high-voltage oil-immersed power transformer, industrial 3D render style.
Main body: large rectangular steel tank with corrugated cooling fins on all sides.
Top components: three porcelain bushings (high voltage side) in red/brown color,
three smaller bushings (low voltage side), conservator tank (cylindrical oil expansion tank)
mounted on top bracket.
Side features: radiator banks with multiple parallel steel fins,
oil pump and cooling fan assembly, control cabinet box.
Base: sturdy steel frame foundation with grounding terminals.
Color scheme: light gray tank body, cream/tan colored bushings, silver metallic fins.
Technical industrial style, photorealistic rendering, studio lighting,
clean white/gray background, three-quarter front view.
Dimensions reference: approximately {{height}}m tall, {{width}}m wide, {{depth}}m deep.
```

**中文参考**:
```
大型油浸式电力变压器，工业3D渲染风格。
主体：大型矩形钢制油箱，四周布满波纹散热片。
顶部组件：三个红棕色高压侧瓷套管，三个较小的低压侧套管，
顶部支架上安装储油柜（圆柱形膨胀油箱）。
侧面特征：多组平行钢制散热翅片的散热器组，油泵和冷却风扇组件，控制柜箱。
底部：坚固的钢架基础，带接地端子。
配色：浅灰色箱体，奶油色/棕褐色套管，银色金属翅片。
技术工业风格，照片级渲染，工作室灯光，干净的白/灰色背景，四分之三正视图。
```

**负面提示词**:
```
cartoon, anime, stylized, fantasy elements, rusty, damaged, dirty,
low quality, blurry, deformed proportions, humans, vehicles,
outdoor environment, trees, sky, unrealistic colors
```

---

### 详细参数化版本

#### 220kV/180MVA 主变压器

**英文提示词**:
```
A 220kV/180MVA three-phase oil-immersed power transformer,
highly detailed industrial 3D model.

MAIN TANK:
- Large rectangular welded steel tank, approximately 6.5m long × 3.2m wide × 4.8m tall
- Surface covered with corrugated cooling fins (wave pattern),
  fin depth approximately 50mm, spacing 25mm
- Tank color: RAL 7035 light gray powder coating
- Reinforcement ribs visible at corners and edges
- Nameplate and rating plate on front panel

TOP STRUCTURE:
- Three 220kV high-voltage bushings (HV side), height 2.8m each
  - Porcelain insulator body in brown/terracotta color
  - Multiple rain sheds (petticoats) with 15-18 layers
  - Top terminal with aluminum connector
  - Oil-to-air bushing design
- Three 35kV low-voltage bushings (LV side), height 1.2m each
  - Smaller diameter, 8-10 rain shed layers
- Conservator (expansion tank): horizontal cylinder, 1.8m long × 0.6m diameter
  - Mounted on steel bracket above main tank
  - Oil level indicator glass visible
  - Breathing apparatus (silica gel breather) connected

COOLING SYSTEM:
- ONAF/ONAN cooling type
- Four radiator bank groups on long sides
- Each bank: 12 parallel steel fin panels, height matching tank
- Cooling fans (2 per bank): 600mm diameter, protective grille
- Oil circulation pumps: 2 units with motor drives
- Piping: steel pipes with flanged connections

CONTROL & ACCESSORIES:
- On-load tap changer (OLTC): cylindrical housing on one side
- Control cabinet: steel enclosure with door
- Buchholz relay: mounted on pipe between tank and conservator
- Pressure relief valve on tank top
- Grounding terminals at base corners

BASE FRAME:
- Heavy-duty steel beam foundation
- Lifting lugs at corners
- Oil drain valve at bottom
- Transport rollers/skids

Camera angle: three-quarter front view, 30 degrees from front
Lighting: soft studio lighting, highlight metallic surfaces
Background: clean gradient gray, slight reflection on floor
Style: photorealistic industrial equipment photography
```

**生成参数建议**:
| 参数 | 推荐值 | 说明 |
|------|-------|------|
| 图像尺寸 | 1024×1024 或 1536×1536 | 高分辨率便于3D重建 |
| CFG Scale | 7-9 | 较高值保持细节准确 |
| Steps | 30-50 | 充足步数保证质量 |
| Seed | 固定值 | 生成多视角时保持一致性 |

---

#### 500kV/750MVA 超高压变压器

**英文提示词**:
```
A 500kV/750MVA ultra-high-voltage three-phase oil-immersed
autotransformer, massive industrial power equipment.

SCALE AND PROPORTIONS:
- Extremely large main tank: 10m long × 4.5m wide × 6m tall
- Total height with bushings: approximately 12-14 meters
- Massive steel construction, industrial scale

MAIN TANK DETAILS:
- Welded steel plates, visible weld seams at joints
- Deep corrugated cooling surfaces on all four sides
- Color: standard utility gray (RAL 7035)
- Multiple reinforcement beams and brackets
- Large inspection manholes on top and sides
- Pressure/vacuum gauges mounted on tank

HIGH-VOLTAGE BUSHINGS (500kV):
- Three massive porcelain/silicone composite bushings
- Height: 5.5-6m per bushing
- 25-30 rain shed petticoats per bushing
- Color: brown/terracotta ceramic with aluminum fittings
- Corona rings at top and intermediate positions
- Shielding electrodes visible

MEDIUM-VOLTAGE BUSHINGS (220kV):
- Three medium-sized bushings on opposite side
- Height: 2.8-3m per bushing
- 15-18 petticoat layers
- Brown ceramic color

LOW-VOLTAGE BUSHINGS:
- Smaller 35kV or 10kV terminals
- Compact design, 1.2m height

TERTIARY WINDING TERMINALS:
- Additional smaller bushings if autotransformer design

CONSERVATOR SYSTEM:
- Large expansion tank: 2.5m long × 0.8m diameter
- Elevated mounting on steel bracket structure
- Twin-tank design for tap changer oil
- Dehydrating breather (silica gel type)
- Oil level indicators

COOLING SYSTEM (OFAF/ODAF):
- Forced oil circulation with external coolers
- Bank of eight radiator groups minimum
- Large axial cooling fans (800mm diameter)
- Multiple oil pumps with redundancy
- Extensive piping network with valves

AUXILIARY SYSTEMS:
- On-load tap changer with drive motor
- Dual buchholz relays
- Winding temperature indicators
- Oil temperature gauges
- Gas accumulation relay
- Pressure relief devices

BASE AND FOUNDATION:
- Heavy-duty steel frame, H-beam construction
- Concrete foundation pad visible
- Multiple grounding connections
- Fire suppression system attachments

ENVIRONMENT:
- Clean industrial setting
- No background clutter
- Subtle ground reflection

Camera: wide shot from 35-degree angle, capturing full height
Lighting: overcast daylight simulation, soft shadows
Render style: photorealistic, slight depth of field
```

---

### 多视角生成指南

为获得最佳3D重建效果，建议生成以下视角的图像：

| 视角编号 | 描述 | 相机位置 |
|---------|------|---------|
| View 1 | 正面视图 | front view, straight on |
| View 2 | 左侧面 | left side view, 90 degrees |
| View 3 | 右侧面 | right side view, 90 degrees |
| View 4 | 背面视图 | back view, 180 degrees |
| View 5 | 俯视图 | top-down view, bird's eye |
| View 6 | 四分之三左前 | three-quarter front-left, 45 degrees |
| View 7 | 四分之三右前 | three-quarter front-right, 45 degrees |
| View 8 | 仰视局部(套管) | low angle, focus on bushings |

**视角一致性提示词后缀**:
```
Maintain exact same transformer design, consistent proportions and details,
only camera angle changes. Same lighting setup, same background.
```

---

## 组件细节提示词

### 高压套管特写

```
Close-up detail of a 220kV high-voltage transformer bushing.
Brown/terracotta porcelain insulator body with multiple rain sheds.
18 petticoat layers with uniform spacing, smooth glazed surface.
Top terminal: aluminum alloy connector with bolt holes.
Bottom flange: steel mounting plate with oil seal gasket.
Height approximately 2.8 meters, diameter 350mm at widest.
Corona shielding ring at top position.
Technical industrial photography style, macro detail focus.
White/gray studio background, soft lighting to show texture.
```

### 散热器组特写

```
Detailed view of transformer radiator bank cooling fins.
Multiple parallel steel fin panels (12-16 panels per bank).
Each fin: corrugated steel sheet, height 3m, width 800mm.
Top and bottom headers (oil distribution pipes).
Steel mounting brackets and braces.
Cooling fan: 600mm axial fan with protective mesh grille.
Motor housing visible above fan.
Oil inlet/outlet valves with handwheels.
Gray steel color, some weathering acceptable.
Industrial detail photography, side-angle view.
```

### 储油柜特写

```
Transformer conservator (expansion tank) detail.
Horizontal cylindrical steel tank, 1.8m long × 0.6m diameter.
Oil level indicator: circular glass sight window with scale markings.
Breather pipe connection on top.
Silica gel breather: small cylindrical canister, transparent body
showing blue silica gel pellets.
Mounting bracket: welded steel frame.
Oil filling cap visible.
Connecting pipe to main tank (100mm diameter).
Gray painted steel, industrial finish.
Close-up technical photography style.
```

---

## 尺寸参数参考表

| 参数 | 110kV/50MVA | 220kV/180MVA | 500kV/750MVA |
|------|-------------|--------------|--------------|
| 油箱长度 | 4.5m | 6.5m | 10m |
| 油箱宽度 | 2.5m | 3.2m | 4.5m |
| 油箱高度 | 3.5m | 4.8m | 6m |
| 高压套管高度 | 1.8m | 2.8m | 5.5m |
| 低压套管高度 | 0.8m | 1.2m | 2.8m |
| 储油柜直径 | 0.4m | 0.6m | 0.8m |
| 散热器组数 | 2 | 4 | 8 |
| 总高度 | 6m | 9m | 14m |
| 估计重量 | 50吨 | 120吨 | 400吨 |

---

## 3D重建后处理建议

1. **拓扑清理**: 移除内部不可见面，优化顶点分布
2. **UV展开**: 为PBR材质准备干净的UV映射
3. **材质分离**:
   - 钢制油箱 (roughness: 0.4, metallic: 0.8)
   - 瓷套管 (roughness: 0.2, metallic: 0.0)
   - 散热翅片 (roughness: 0.5, metallic: 0.9)
4. **LOD生成**: 使用抽取修改器生成3级LOD
5. **导出格式**: GLB/GLTF (含Draco压缩)
