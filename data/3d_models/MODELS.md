# 3D模型清单

生成时间: 2026-01-11 23:40

## 已完成模型 (14个新版 + 8个旧版 = 22个)

### ✅ 新版模型 (含完整元数据)

1. cable_termination_110kv - 电缆终端 110kV
2. capacitor_bank_220kv - 串联电容器组 220kV
3. control_cabinet - 控制柜
4. ct_220kv - 电流互感器 220kV
5. disconnector_220kv - 隔离开关 220kV
6. distribution_transformer_10kv - 配电变压器 10kV
7. gis_220kv - GIS组合电器 220kV
8. grounding_grid - 接地网
9. shunt_reactor_220kv - 并联电抗器 220kV
10. substation_structure - 变电站构架
11. vt_110kv - 电压互感器 110kV
12. current_transformer_220kv - 电流互感器 220kV (旧描述)
13. voltage_transformer_110kv - 电压互感器 110kV (旧描述)
14. disconnector_220kv_070a - 隔离开关 220kV (旧版本)

### 🔷 旧版模型 (仅GLB文件)

1. arrester_220kv - 避雷器 220kV
2. breaker_sf6_220kv - SF6断路器 220kV
3. busbar_220kv - 母线 220kV
4. generator_600mw - 发电机 600MW
5. insulator_post_220kv - 支柱绝缘子 220kV
6. tower_500kv - 输电塔 500kV
7. transformer_220kv - 变压器 220kV
8. 其他历史模型（如有）

## 📝 计划中设备 (13个)

### 一次设备 (4个)
- lightning_rod_35kv - 避雷针 35kV
- surge_arrester_110kv - 氧化锌避雷器 110kV
- load_switch_35kv - 负荷开关 35kV
- high_voltage_fuse_35kv - 高压熔断器 35kV

### 二次设备 (3个)
- relay_protection_cabinet - 继电保护柜
- dc_power_panel - 直流屏
- scada_terminal - SCADA监控终端

### 辅助设施 (6个)
- cable_bridge - 电缆桥架
- cable_trench_cover - 电缆沟盖板
- surveillance_camera - 监控摄像头
- distribution_room_building - 配电室建筑
- fire_extinguisher_cabinet - 消防柜
- environment_monitoring - 环境监测设备

## 文件格式

每个新版模型包含:
```
{folder_name}/
├── metadata.json      # 模型元数据
├── image.png         # 预览图 (1024x1024)
├── prompt.json       # AI提示词
├── result.json       # 完整结果
└── model/
    ├── rgb/          # RGB版本
    │   ├── mesh_textured.glb
    │   └── texture.png
    └── pbr/          # PBR版本
        ├── mesh_textured_pbr.glb
        ├── pbr_albedo.png
        └── pbr_mr.png
```

每个旧版模型包含:
```
{folder_name}/
├── rgb/
│   └── mesh_textured.glb
└── pbr/
    └── mesh_textured_pbr.glb
```

## 使用方式

### 列出所有模型
```bash
cd data/3d_models
ls -d */ | grep -v "^\."
```

### 查找完整模型
```bash
find . -name "model" -type d
```

### 加载模型 (前端)
```typescript
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader';
const loader = new GLTFLoader();
loader.load('/api/model-forge/models/ct_220kv/model/rgb/mesh_textured.glb', 
  (gltf) => scene.add(gltf.scene)
);
```

## 技术信息

- **格式**: GLB (glTF Binary)
- **坐标系**: 右手坐标系 (Y-up)
- **单位**: 米
- **纹理**: 2048x2048 PNG
- **生成工具**: Model Forge (Gemini + doubao-seed3d)

---

最后更新: 2026-01-11 23:40
