# GMCP技术规范 - API接口规范

[返回目录](./00_README.md) | [上一章：数据模型规范](./04_data_models.md)

---

详见 [API_SPECIFICATION.md](../../docs/api/API_SPECIFICATION.md) 中的GMCP API章节。

## 5.1 内部gRPC接口

```protobuf
// proto/gmcp/internal/v1/multimodal_fusion.proto

syntax = "proto3";
package gmcp.internal.v1;

service MultimodalFusionService {
  // 融合多模态特征
  rpc FuseFeatures(FuseFeaturesRequest) returns (FuseFeaturesResponse);

  // 批量编码
  rpc BatchEncode(BatchEncodeRequest) returns (BatchEncodeResponse);
}

message FuseFeaturesRequest {
  bytes time_series_features = 1;  // 时序特征 (序列化的Tensor)
  bytes vision_features = 2;       // 视觉特征
  bytes text_features = 3;         // 文本特征
  string fusion_strategy = 4;      // 融合策略: "attention", "concat", "late"
}

message FuseFeaturesResponse {
  bytes fused_features = 1;        // 融合后特征
  map<string, float> attention_weights = 2;  // 注意力权重
}

message BatchEncodeRequest {
  string modality = 1;             // "time_series", "vision", "text"
  repeated bytes inputs = 2;       // 输入数据
  EncodeOptions options = 3;
}

message EncodeOptions {
  bool return_attention = 1;
  int32 max_length = 2;
  string device = 3;
}

message BatchEncodeResponse {
  repeated bytes embeddings = 1;
  repeated bytes attention_weights = 2;
}
```

---

[下一章：算法模型规范](./06_algorithms.md)
