# 同步发电机 3D模型生成提示词

## 设备概述

同步发电机是电力系统中将机械能转换为电能的核心设备，广泛应用于火电厂、水电站、核电站和燃气电厂。根据驱动方式分为汽轮发电机、水轮发电机和燃气轮机发电机等类型。

---

## 图像生成提示词模板

### 汽轮发电机（火电/核电）

**英文提示词**:
```
A large turbogenerator (steam turbine generator) for thermal power plant.
Horizontal cylindrical design with massive steel frame.

GENERATOR BODY:
- Long horizontal cylindrical stator housing
- Ribbed cast steel outer casing, gray color
- Ventilation openings along sides
- Length: approximately 12-15 meters
- Diameter: 4-5 meters

STATOR FRAME:
- Welded steel plate construction
- Radial ribs for stiffness
- Cooling air inlet/outlet ducts
- Foundation mounting feet

END COVERS:
- Large circular end shields
- Bearing housings at both ends
- Hydrogen seal assemblies (for H2 cooled)
- Collector ring covers at exciter end

EXCITATION SYSTEM:
- Brushless exciter housing at one end
- Pilot exciter mounted on same shaft
- Smaller cylindrical housing

TERMINAL BOX:
- Large steel enclosure for output connections
- Isolated phase bus duct connections
- Located at stator mid-section

AUXILIARY SYSTEMS:
- Hydrogen cooling system piping
- Seal oil system
- Lube oil piping to bearings
- Stator water cooling manifolds

FOUNDATION:
- Massive concrete block foundation
- Embedded sole plates
- Vibration isolation if applicable

Power plant indoor environment.
Perspective view showing full length.
Industrial photography, dramatic lighting.
```

---

### 详细参数化版本

#### 600MW 汽轮发电机

**英文提示词**:
```
A 600MW two-pole turbo-generator, hydrogen-cooled design,
large-scale power plant installation.

STATOR HOUSING:
- Cylindrical welded steel frame
- Overall length: 13 meters (excluding exciter)
- Overall diameter: 4.2 meters
- Gray epoxy paint finish (RAL 7035)
- Vertical and horizontal reinforcement ribs
- Thickness of casing: 50-80mm steel plate

STATOR CORE:
- Silicon steel laminations (not visible, internal)
- Stator core length: approximately 6 meters
- Core clamping structure at ends
- Ventilation ducts between lamination packets

COOLING SYSTEM:
- Hydrogen cooled (H2 at 4-5 bar pressure)
- Multiple hydrogen cooler units along body
- Rectangular cooler housings on top
- Cooling water connections visible
- Hydrogen gas purity monitoring ports

STATOR FRAME FEATURES:
- Rectangular ventilation louvers/gratings
- Lifting lugs at top (2-4 locations)
- Jacking screw provisions at base
- Embedded RTD/thermocouple ports
- Access doors for inspection

STATOR WINDING TERMINALS:
- Six high-current terminals (2 per phase)
- Isolated phase bus connections
- Terminal housing: large steel enclosure
- Position: typically at top of stator
- Bushing-type current transformers

END SHIELDS:
- Large circular steel end covers
- Diameter: 4+ meters
- Hydrogen seal surface (machined)
- Bearing bracket integrated
- Shaft seal housing

BEARINGS:
- Journal bearings at both ends
- Oil drain and supply visible
- Temperature sensors
- Vibration pickup mountings

ROTOR (VISIBLE PORTIONS):
- Shaft extensions at both ends
- Coupling flanges for turbine and exciter
- Collector rings at exciter end
- Fan blades at ends (if visible)

EXCITATION SYSTEM:
- Brushless exciter housing
- Length: approximately 2 meters
- Smaller diameter cylindrical body
- Pilot exciter at far end
- Total excitation train: 3-4 meters

FOUNDATION:
- Reinforced concrete pedestal
- Embedded steel sole plates
- Anchor bolts visible
- Floor level: grout between sole and concrete

AUXILIARY EQUIPMENT VISIBLE:
- Lube oil piping (stainless steel, insulated)
- Seal oil system piping
- Hydrogen supply manifold
- Stator water cooling header
- Conduit runs for instrumentation
- Grounding straps

DIMENSIONAL REFERENCE:
- Total length with exciter: 18 meters
- Maximum height: 5 meters from floor
- Foundation length: 20 meters
- Foundation width: 6 meters

ENVIRONMENT:
- Power plant turbine hall
- Overhead crane visible
- Adjacent turbine suggested
- Concrete floor with equipment rails

Camera: three-quarter side view, showing full length
Lighting: industrial high-bay lighting
Style: industrial infrastructure photography
Dramatic scale with human figure optional for reference
```

---

### 水轮发电机

**英文提示词**:
```
A vertical-axis hydro generator (water turbine generator),
large hydroelectric power plant installation.

CONFIGURATION:
- Vertical axis arrangement
- Generator above turbine (typical layout)
- Upper bracket and lower bracket structure

STATOR FRAME:
- Large cylindrical welded steel housing
- Diameter: 8-15 meters (depending on capacity)
- Height: 3-4 meters
- Radial ribs on outer surface
- Air/water cooling ducts
- Gray industrial paint

ROTOR (VISIBLE TOP):
- Central shaft with thrust bearing housing
- Large circular rotor rim visible from above
- Pole pieces around circumference
- Spider frame connecting to shaft

UPPER BRACKET:
- Heavy steel structural support
- Connects generator to powerhouse structure
- Bearing housing mounted on bracket
- Thrust bearing visible

LOWER BRACKET:
- Supports lower guide bearing
- Connects to turbine pit structure
- Waterway below

EXCITATION:
- Slip rings and brush gear at top
- Brushless exciter option
- Excitation cables routed down

COOLING:
- Air-cooled or water-cooled design
- Cooler banks around periphery
- Ventilation grilles visible

Powerhouse interior setting.
High overhead space, concrete walls.
Top-down perspective or side elevation.
Industrial architectural photography style.
```

---

## 组件细节提示词

### 发电机定子铁芯（剖视图）

```
Cross-section view of generator stator core construction.
Cutaway revealing internal laminated structure.

CORE LAMINATIONS:
- Stacked silicon steel sheets
- Individual sheet thickness: 0.35-0.5mm
- Visible lamination layers at cut surface
- Dark gray/charcoal color

VENTILATION DUCTS:
- Radial cooling channels between packets
- Spacer bars creating duct passages
- Multiple duct sections along core length

CORE CLAMPING:
- End finger plates
- Through-bolts or studs
- Clamping ring structure

STATOR SLOTS:
- Radial slots for windings
- Slot wedges at air gap surface
- Winding bars visible in slots
- Semi-enclosed or open slot design

FRAME ATTACHMENT:
- Spring bar suspension
- Core-to-frame insulation
- Vibration isolation

Technical illustration style.
Cutaway/section view.
Detailed internal structure visible.
```

### 发电机转子结构

```
Detail view of turbogenerator rotor construction.
Solid forged steel rotor body.

ROTOR BODY:
- Single-piece forging
- Length: 6-8 meters
- Diameter: 1.2-1.5 meters at body
- Machined slots for field winding
- Radial slots around circumference

WINDING SLOTS:
- Milled radial slots in rotor body
- Copper field conductors in slots
- Slot wedges (aluminum or non-magnetic steel)
- Ventilation holes through wedges

END RINGS:
- Retaining rings at rotor ends
- High-strength non-magnetic steel
- Securing rotor end windings
- Shrunk-fit assembly

ROTOR SHAFT:
- Integral shaft extensions
- Bearing journals machined smooth
- Coupling flange at turbine end
- Collector rings at exciter end

FAN ELEMENTS:
- Axial flow fan at ends
- Radial fan blades cast/machined

Balance weights visible at ends.
Industrial precision engineering style.
Neutral background, dramatic lighting.
```

---

## 发电机类型对照

| 类型 | 典型容量 | 转速 | 冷却方式 | 轴向 |
|------|---------|------|---------|------|
| 汽轮发电机 | 300-1000MW | 3000rpm | 氢冷/水氢冷 | 水平 |
| 水轮发电机 | 50-800MW | 75-500rpm | 空冷/水冷 | 垂直 |
| 燃机发电机 | 100-300MW | 3000rpm | 空冷/氢冷 | 水平 |
| 风力发电机 | 2-12MW | 可变 | 空冷 | 水平 |

---

## 容量规格参照

| 参数 | 300MW | 600MW | 1000MW |
|------|-------|-------|--------|
| 定子外径 | 3.5m | 4.2m | 5.0m |
| 定子长度 | 10m | 13m | 16m |
| 转子直径 | 1.0m | 1.2m | 1.5m |
| 转子长度 | 5m | 6.5m | 8m |
| 氢压 | 3bar | 4bar | 5bar |
| 总重量 | 350t | 500t | 700t |
