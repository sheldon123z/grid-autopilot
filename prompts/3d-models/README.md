# 电网设备3D模型生成提示词库

本目录包含用于生成电网设备高精度3D模型的提示词模板。这些提示词设计用于：
1. **图像生成模型** (如 Midjourney, DALL-E, Stable Diffusion) - 生成设备参考图像
2. **3D生成模型** (如 TripoSR, Shap-E, DreamFusion) - 将图像转换为3D模型

## 目录结构

```
prompts/3d-models/
├── README.md                    # 本文档
├── transformers/                # 变压器类设备
│   ├── oil_immersed.md         # 油浸式变压器
│   ├── dry_type.md             # 干式变压器
│   └── autotransformer.md      # 自耦变压器
├── breakers/                    # 断路器类设备
│   ├── sf6_breaker.md          # SF6断路器
│   ├── vacuum_breaker.md       # 真空断路器
│   └── oil_breaker.md          # 油断路器
├── busbars/                     # 母线类设备
│   ├── tubular_busbar.md       # 管型母线
│   └── rigid_busbar.md         # 硬母线
├── generators/                  # 发电机类设备
│   └── synchronous_generator.md # 同步发电机
├── lines/                       # 输电线路类
│   ├── transmission_tower.md   # 输电杆塔
│   └── conductor.md            # 导线
├── substations/                 # 变电站整体
│   └── outdoor_substation.md   # 户外变电站
├── insulators/                  # 绝缘子类
│   ├── post_insulator.md       # 支柱绝缘子
│   └── suspension_insulator.md # 悬式绝缘子
└── auxiliary/                   # 辅助设备
    ├── current_transformer.md  # 电流互感器
    ├── voltage_transformer.md  # 电压互感器
    └── surge_arrester.md       # 避雷器
```

## 使用指南

### 1. 图像生成阶段

每个设备的提示词文件包含以下结构：
- **基础描述**: 设备的核心外观特征
- **技术参数**: 尺寸、电压等级等可配置参数
- **材质细节**: 金属、陶瓷、橡胶等材质描述
- **视角建议**: 推荐的渲染角度
- **风格指南**: 工业写实风格的关键词

### 2. 参数化模板

提示词使用 `{{parameter}}` 格式的占位符，可根据实际设备规格替换：

```
{{voltage_level}} - 电压等级 (如: 220kV, 500kV)
{{capacity}} - 容量/功率 (如: 180MVA, 500MW)
{{dimensions}} - 尺寸参数 (如: 高度8米, 直径3米)
{{color_scheme}} - 颜色方案 (如: 灰色主体+红色警示)
```

### 3. 3D模型转换

生成的图像将用于以下3D重建工作流：
1. 多视角图像 → TripoSR/InstantMesh → 基础网格
2. 基础网格 → Blender优化 → 清理拓扑
3. 优化模型 → GLB/GLTF导出 → 前端渲染

## 电压等级颜色规范

| 电压等级 | 主色调 | Hex值 | 用途 |
|---------|--------|-------|------|
| 500kV | 红色 | #DC2626 | 超高压主要设备 |
| 220kV | 橙色 | #EA580C | 高压主要设备 |
| 110kV | 黄色 | #CA8A04 | 高压配电设备 |
| 35kV | 绿色 | #16A34A | 中压配电设备 |
| 10kV | 蓝色 | #2563EB | 配电设备 |

## 模型质量要求

### 面数规范
- **高精度**: 50,000-100,000 面 (近景展示)
- **中等精度**: 10,000-30,000 面 (标准视图)
- **低精度**: 1,000-5,000 面 (远景/批量渲染)

### LOD层级
每个设备生成3个LOD(Level of Detail)版本：
- LOD0: 完整细节 (距离 < 20m)
- LOD1: 简化细节 (距离 20-100m)
- LOD2: 轮廓形态 (距离 > 100m)

## 渲染风格指南

### 工业写实风格关键词
```
industrial photography, power grid equipment, electrical substation,
high voltage, photorealistic, technical illustration, engineering detail,
metallic surface, ceramic insulators, clean background, studio lighting,
front view OR three-quarter view OR isometric view
```

### 负面提示词 (Negative Prompts)
```
cartoon, anime, stylized, artistic interpretation, unrealistic,
fantasy, sci-fi, damaged, dirty, rusty, broken, deformed,
low quality, blurry, watermark, text, human figures
```

## 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|---------|
| 1.0 | 2025-01 | 初始版本，包含核心设备类型 |
