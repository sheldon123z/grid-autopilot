// ============================================
// Model Forge Types
// ============================================

export type EquipmentType =
  | "变压器"
  | "断路器"
  | "发电机"
  | "母线"
  | "绝缘子"
  | "避雷器"
  | "输电杆塔"
  | "电流互感器"
  | "电压互感器"
  | "隔离开关"
  | "串联电容器"
  | "并联电抗器";

export type VoltageLevel =
  | "10kV"
  | "35kV"
  | "110kV"
  | "220kV"
  | "500kV"
  | "1000kV";

export type MeshQuality = "high" | "medium" | "low";

export interface ModelGenerationRequest {
  description: string;
  equipment_type: string;
  voltage_level?: string;
  mesh_quality?: MeshQuality;
}

export interface ModelGenerationResult {
  job_id: string;
  description: string;
  equipment_type: string;
  voltage_level?: string;
  prompt?: {
    technical_description: string;
    visual_style: string;
    composition: string;
    full_prompt: string;
  };
  image_path?: string;
  model_dir?: string;
  model_files?: {
    rgb?: {
      glb: string;
      texture: string;
    };
    pbr?: {
      glb: string;
      albedo: string;
      metallic_roughness: string;
    };
  };
  status: "pending" | "generating_prompt" | "generating_image" | "generating_model" | "completed" | "failed";
  error?: string;
  created_at: string;
  completed_at?: string;
}

export interface ModelGenerationStatus {
  job_id: string;
  status: ModelGenerationResult["status"];
  progress?: number;
  current_stage?: string;
  error?: string;
}
