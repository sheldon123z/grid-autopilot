# 数字孪生服务 (gmcp-digital-twin)

[返回服务列表](./README.md) | [上一服务：知识图谱服务](./knowledge.md)

---

## 3.8.1 功能概述

数字孪生服务负责构建电网的三维可视化模型，实现与物理电网的状态同步和仿真推演。

## 3.8.2 服务接口规范

```protobuf
// proto/gmcp/digital_twin/v1/service.proto

syntax = "proto3";
package gmcp.digital_twin.v1;

service DigitalTwinService {
  // 获取3D场景数据
  rpc GetScene(GetSceneRequest) returns (SceneData);

  // 实时状态订阅
  rpc SubscribeState(SubscribeStateRequest) returns (stream StateUpdate);

  // 仿真推演
  rpc RunSimulation(SimulationRequest) returns (SimulationResult);

  // 渲染截图
  rpc CaptureScreenshot(ScreenshotRequest) returns (ScreenshotResponse);
}

message GetSceneRequest {
  string region = 1;
  string voltage_level = 2;
  SceneDetailLevel detail_level = 3;
}

enum SceneDetailLevel {
  OVERVIEW = 0;    // 概览级别
  SUBSTATION = 1;  // 变电站级别
  EQUIPMENT = 2;   // 设备级别
}

message SceneData {
  repeated SceneObject objects = 1;
  repeated SceneLight lights = 2;
  CameraConfig camera = 3;
  EnvironmentConfig environment = 4;
}

message SceneObject {
  string id = 1;
  string object_type = 2;
  string name = 3;
  Transform transform = 4;
  Geometry geometry = 5;
  Material material = 6;
  map<string, string> properties = 7;
}

message Transform {
  Vector3 position = 1;
  Quaternion rotation = 2;
  Vector3 scale = 3;
}

message Vector3 {
  float x = 1;
  float y = 2;
  float z = 3;
}

message Quaternion {
  float x = 1;
  float y = 2;
  float z = 3;
  float w = 4;
}

message StateUpdate {
  string object_id = 1;
  string state_type = 2;  // status, measurement, alarm
  oneof value {
    string string_value = 3;
    double number_value = 4;
    bool bool_value = 5;
  }
  int64 timestamp_ms = 6;
}

message SimulationRequest {
  string scenario_type = 1;  // fault, operation, load_change
  map<string, string> parameters = 2;
  int32 duration_seconds = 3;
  int32 step_interval_ms = 4;
}

message SimulationResult {
  string simulation_id = 1;
  repeated SimulationFrame frames = 2;
  SimulationSummary summary = 3;
}

message SimulationFrame {
  int32 frame_index = 1;
  int64 timestamp_ms = 2;
  repeated StateUpdate states = 3;
}
```

---

[返回服务列表](./README.md) | [下一章：数据模型规范](../04_data_models.md)
