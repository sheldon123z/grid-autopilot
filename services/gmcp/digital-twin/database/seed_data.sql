-- ============================================================================
-- Digital Twin Service - Seed Data
-- ============================================================================
-- Purpose: Sample data for development and testing
-- ============================================================================

-- ============================================================================
-- 1. ASSET MODELS (Sample 3D models)
-- ============================================================================

-- Transformer models
INSERT INTO asset_models (model_code, name, equipment_type, manufacturer, geometry_url, default_color, polygon_count, vertex_count, status)
VALUES
  ('XFMR_220KV_TYPE_A', '220kV 主变压器 - A型', 'transformer', '西门子', '/assets/models/transformer_220kv_a.glb', '#4169E1', 15000, 8000, 'active'),
  ('XFMR_110KV_TYPE_B', '110kV 主变压器 - B型', 'transformer', 'ABB', '/assets/models/transformer_110kv_b.glb', '#4169E1', 12000, 6500, 'active'),
  ('XFMR_35KV_TYPE_C', '35kV 配电变压器', 'transformer', '南瑞', '/assets/models/transformer_35kv_c.glb', '#4169E1', 8000, 4500, 'active');

-- Breaker models
INSERT INTO asset_models (model_code, name, equipment_type, manufacturer, geometry_url, default_color, polygon_count, vertex_count, status)
VALUES
  ('BRK_220KV_SF6', '220kV SF6断路器', 'breaker', 'ABB', '/assets/models/breaker_220kv_sf6.glb', '#FF4500', 10000, 5500, 'active'),
  ('BRK_110KV_VACUUM', '110kV 真空断路器', 'breaker', '平高', '/assets/models/breaker_110kv_vacuum.glb', '#FF4500', 8000, 4000, 'active'),
  ('BRK_35KV_VACUUM', '35kV 真空断路器', 'breaker', '许继', '/assets/models/breaker_35kv_vacuum.glb', '#FF4500', 6000, 3500, 'active');

-- Busbar models
INSERT INTO asset_models (model_code, name, equipment_type, manufacturer, geometry_url, default_color, polygon_count, vertex_count, status)
VALUES
  ('BUS_220KV_SINGLE', '220kV 单母线', 'busbar', '通用', '/assets/models/busbar_220kv_single.glb', '#FFD700', 2000, 1200, 'active'),
  ('BUS_110KV_DOUBLE', '110kV 双母线', 'busbar', '通用', '/assets/models/busbar_110kv_double.glb', '#FFD700', 3000, 1800, 'active'),
  ('BUS_35KV_SINGLE', '35kV 单母线', 'busbar', '通用', '/assets/models/busbar_35kv_single.glb', '#FFD700', 1500, 900, 'active');

-- Disconnector models
INSERT INTO asset_models (model_code, name, equipment_type, manufacturer, geometry_url, default_color, polygon_count, vertex_count, status)
VALUES
  ('DIS_220KV_HORZ', '220kV 水平隔离开关', 'disconnector', 'ABB', '/assets/models/disconnector_220kv_horz.glb', '#808080', 5000, 2800, 'active'),
  ('DIS_110KV_VERT', '110kV 垂直隔离开关', 'disconnector', '平高', '/assets/models/disconnector_110kv_vert.glb', '#808080', 4000, 2200, 'active');

-- Support structures
INSERT INTO asset_models (model_code, name, equipment_type, manufacturer, geometry_url, default_color, polygon_count, vertex_count, status)
VALUES
  ('BLDG_CONTROL_ROOM', '控制室建筑', 'building', '通用', '/assets/models/building_control_room.glb', '#A9A9A9', 20000, 12000, 'active'),
  ('FENCE_SUBSTATION', '变电站围栏', 'fence', '通用', '/assets/models/fence_standard.glb', '#696969', 5000, 3000, 'active');


-- ============================================================================
-- 2. SCENE CONFIGURATIONS (Sample scenes)
-- ============================================================================

-- Default network scene
INSERT INTO scene_configurations (
  name, description, scene_type, is_default, is_public,
  camera_position_x, camera_position_y, camera_position_z,
  camera_target_x, camera_target_y, camera_target_z,
  background_color, show_grid, shadows, lod_enabled
)
VALUES (
  '默认电网场景',
  '系统默认的3D可视化场景,显示整个电网拓扑',
  'network',
  true,
  true,
  100, 100, 150,
  0, 0, 0,
  '#87CEEB',
  true,
  true,
  true
);

-- Substation detail scene
INSERT INTO scene_configurations (
  name, description, scene_type, substation_ids, is_default, is_public,
  camera_position_x, camera_position_y, camera_position_z,
  camera_target_x, camera_target_y, camera_target_z,
  background_color, show_grid, shadows, lod_enabled, camera_fov
)
VALUES (
  '220kV变电站详细视图',
  '220kV主变电站的详细3D视图',
  'substation',
  ARRAY['SS_220KV_MAIN'],
  false,
  true,
  50, 50, 80,
  0, 0, 0,
  '#87CEEB',
  true,
  true,
  true,
  45
);

-- Get the scene IDs for viewpoints
DO $$
DECLARE
  default_scene_id UUID;
  substation_scene_id UUID;
BEGIN
  -- Get default scene ID
  SELECT id INTO default_scene_id
  FROM scene_configurations
  WHERE name = '默认电网场景';

  -- Get substation scene ID
  SELECT id INTO substation_scene_id
  FROM scene_configurations
  WHERE name = '220kV变电站详细视图';

  -- Create viewpoints for default scene
  INSERT INTO scene_viewpoints (
    scene_id, name, description,
    camera_position_x, camera_position_y, camera_position_z,
    camera_target_x, camera_target_y, camera_target_z,
    display_order
  )
  VALUES
    (default_scene_id, '鸟瞰视图', '从上方俯视整个电网', 0, 0, 200, 0, 0, 0, 1),
    (default_scene_id, '侧视图', '从侧面观察电网结构', 200, 50, 50, 0, 0, 0, 2),
    (default_scene_id, '主变电站', '聚焦主变电站', 50, 50, 80, 0, 0, 0, 3);

  -- Create viewpoints for substation scene
  INSERT INTO scene_viewpoints (
    scene_id, name, description,
    camera_position_x, camera_position_y, camera_position_z,
    camera_target_x, camera_target_y, camera_target_z,
    display_order
  )
  VALUES
    (substation_scene_id, '220kV侧', '220kV设备区域', 30, 20, 40, 0, 0, 5, 1),
    (substation_scene_id, '110kV侧', '110kV设备区域', -30, 20, 40, 0, 0, -5, 2),
    (substation_scene_id, '主变区域', '主变压器详细视图', 0, 10, 20, 0, 0, 0, 3);
END $$;


-- ============================================================================
-- 3. EQUIPMENT 3D INSTANCES (Sample equipment in scene)
-- ============================================================================

-- Get default scene ID and asset model IDs
DO $$
DECLARE
  scene_id UUID;
  xfmr_220_id UUID;
  brk_220_id UUID;
  bus_220_id UUID;
BEGIN
  -- Get default scene
  SELECT id INTO scene_id
  FROM scene_configurations
  WHERE is_default = true
  LIMIT 1;

  -- Get asset model IDs
  SELECT id INTO xfmr_220_id FROM asset_models WHERE model_code = 'XFMR_220KV_TYPE_A';
  SELECT id INTO brk_220_id FROM asset_models WHERE model_code = 'BRK_220KV_SF6';
  SELECT id INTO bus_220_id FROM asset_models WHERE model_code = 'BUS_220KV_SINGLE';

  -- Create transformer instances
  INSERT INTO equipment_3d_instances (
    equipment_id, equipment_type, asset_model_id, scene_id,
    position_x, position_y, position_z,
    rotation_x, rotation_y, rotation_z,
    geo_location, visible
  )
  VALUES
    ('XFMR_001', 'transformer', xfmr_220_id, scene_id, 0, 0, 0, 0, 0, 0,
     ST_GeogFromText('POINT(116.4074 39.9042)'), true),  -- Beijing coordinates
    ('XFMR_002', 'transformer', xfmr_220_id, scene_id, 50, 0, 0, 0, 90, 0,
     ST_GeogFromText('POINT(116.4100 39.9042)'), true);

  -- Create breaker instances
  INSERT INTO equipment_3d_instances (
    equipment_id, equipment_type, asset_model_id, scene_id,
    position_x, position_y, position_z,
    rotation_x, rotation_y, rotation_z,
    visible
  )
  VALUES
    ('BRK_001', 'breaker', brk_220_id, scene_id, 20, 0, 0, 0, 0, 0, true),
    ('BRK_002', 'breaker', brk_220_id, scene_id, -20, 0, 0, 0, 180, 0, true),
    ('BRK_003', 'breaker', brk_220_id, scene_id, 70, 0, 0, 0, 90, 0, true);

  -- Create busbar instances
  INSERT INTO equipment_3d_instances (
    equipment_id, equipment_type, asset_model_id, scene_id,
    position_x, position_y, position_z,
    rotation_x, rotation_y, rotation_z,
    scale_x, scale_y, scale_z,
    visible
  )
  VALUES
    ('BUS_001', 'busbar', bus_220_id, scene_id, 0, 0, 10, 0, 0, 0, 5, 1, 1, true),
    ('BUS_002', 'busbar', bus_220_id, scene_id, 50, 0, 10, 0, 0, 0, 5, 1, 1, true);

END $$;


-- ============================================================================
-- 4. REALTIME STATE SNAPSHOTS (Sample current states)
-- ============================================================================

INSERT INTO realtime_state_snapshots (
  equipment_id, equipment_type, status, is_energized,
  voltage_kv, current_a, active_power_mw, temperature_c, load_percent,
  active_alarms_count, color_code, data_quality
)
VALUES
  ('XFMR_001', 'transformer', 'normal', true, 220.5, 450, 95.5, 65, 78, 0, '#00FF00', 'good'),
  ('XFMR_002', 'transformer', 'normal', true, 220.2, 380, 82.3, 62, 65, 0, '#00FF00', 'good'),
  ('BRK_001', 'breaker', 'normal', true, 220.4, 450, NULL, 45, NULL, 0, '#00FF00', 'good'),
  ('BRK_002', 'breaker', 'normal', true, 220.3, 380, NULL, 43, NULL, 0, '#00FF00', 'good'),
  ('BRK_003', 'breaker', 'alarm', true, 220.1, 520, NULL, 78, NULL, 2, '#FFA500', 'uncertain'),
  ('BUS_001', 'busbar', 'normal', true, 220.5, NULL, NULL, NULL, NULL, 0, '#00FF00', 'good'),
  ('BUS_002', 'busbar', 'normal', true, 220.2, NULL, NULL, NULL, NULL, 0, '#00FF00', 'good');

-- Update alarm equipment with alarm details
UPDATE realtime_state_snapshots
SET
  highest_alarm_severity = 'minor',
  alarm_ids = ARRAY['ALM_001', 'ALM_002'],
  blink_enabled = true
WHERE equipment_id = 'BRK_003';


-- ============================================================================
-- 5. SIMULATION SCENARIOS (Sample scenarios)
-- ============================================================================

INSERT INTO simulation_scenarios (
  name, description, scenario_type,
  affected_equipment, operation_sequence,
  simulation_duration_seconds, status, category, difficulty_level, is_public
)
VALUES
  (
    '220kV断路器跳闸故障',
    '模拟220kV断路器保护动作跳闸场景',
    'fault_simulation',
    ARRAY['BRK_001', 'XFMR_001'],
    '[
      {"time": 0, "action": "inject_fault", "equipment": "BRK_001", "fault_type": "short_circuit"},
      {"time": 0.05, "action": "breaker_trip", "equipment": "BRK_001"},
      {"time": 0.1, "action": "alarm_generate", "equipment": "BRK_001", "severity": "critical"},
      {"time": 5, "action": "end"}
    ]'::jsonb,
    10,
    'active',
    '故障仿真',
    'intermediate',
    true
  ),
  (
    '主变压器负荷转移',
    '模拟主变压器计划性负荷转移操作',
    'switching_operation',
    ARRAY['XFMR_001', 'XFMR_002', 'BRK_001', 'BRK_002'],
    '[
      {"time": 0, "action": "reduce_load", "equipment": "XFMR_001", "target_percent": 50},
      {"time": 30, "action": "increase_load", "equipment": "XFMR_002", "target_percent": 80},
      {"time": 60, "action": "breaker_open", "equipment": "BRK_001"},
      {"time": 90, "action": "reduce_load", "equipment": "XFMR_001", "target_percent": 0},
      {"time": 120, "action": "end"}
    ]'::jsonb,
    120,
    'active',
    '操作仿真',
    'basic',
    true
  );


-- ============================================================================
-- 6. EQUIPMENT ANNOTATIONS (Sample annotations)
-- ============================================================================

INSERT INTO equipment_annotations (
  equipment_id, annotation_type, title, content,
  position_x, position_y, position_z,
  color, status, priority, created_by, visible
)
VALUES
  (
    'XFMR_001',
    'note',
    '定期维护提醒',
    '该变压器将于下周一进行年度维护检修,请提前做好负荷转移准备。',
    0, 5, 5,
    '#FFA500',
    'active',
    'medium',
    'admin',
    true
  ),
  (
    'BRK_003',
    'issue',
    '温度异常',
    '该断路器温度持续偏高,建议检查冷却系统。',
    70, 3, 3,
    '#FF0000',
    'active',
    'high',
    'operator1',
    true
  ),
  (
    'BUS_001',
    'measurement',
    '电压监测点',
    '220kV母线电压监测点,正常范围: 209-231kV',
    0, 2, 12,
    '#00FF00',
    'active',
    'low',
    'engineer1',
    true
  );


-- ============================================================================
-- 7. VERIFICATION QUERIES
-- ============================================================================

-- Count records in each table
DO $$
BEGIN
  RAISE NOTICE 'Seed data loaded successfully!';
  RAISE NOTICE 'Asset models: %', (SELECT COUNT(*) FROM asset_models);
  RAISE NOTICE 'Scene configurations: %', (SELECT COUNT(*) FROM scene_configurations);
  RAISE NOTICE 'Scene viewpoints: %', (SELECT COUNT(*) FROM scene_viewpoints);
  RAISE NOTICE 'Equipment 3D instances: %', (SELECT COUNT(*) FROM equipment_3d_instances);
  RAISE NOTICE 'Realtime state snapshots: %', (SELECT COUNT(*) FROM realtime_state_snapshots);
  RAISE NOTICE 'Simulation scenarios: %', (SELECT COUNT(*) FROM simulation_scenarios);
  RAISE NOTICE 'Equipment annotations: %', (SELECT COUNT(*) FROM equipment_annotations);
END $$;


-- ============================================================================
-- 8. TEST QUERIES
-- ============================================================================

-- Test view (equipment visualization)
-- SELECT * FROM vw_equipment_visualization LIMIT 5;

-- Test scene summary
-- SELECT * FROM vw_scene_summary;

-- Test spatial query (equipment near Beijing)
-- SELECT equipment_id, ST_Distance(geo_location, ST_Point(116.4074, 39.9042, 4326)) AS distance_meters
-- FROM equipment_3d_instances
-- WHERE geo_location IS NOT NULL
-- ORDER BY distance_meters;

-- Test alarm query
-- SELECT equipment_id, status, highest_alarm_severity, active_alarms_count
-- FROM realtime_state_snapshots
-- WHERE status IN ('alarm', 'warning')
-- ORDER BY active_alarms_count DESC;
