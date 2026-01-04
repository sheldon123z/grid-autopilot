# 拓扑建模服务 (gmcp-topology)

[返回服务列表](./README.md) | [上一服务：文本理解服务](./nlp.md)

---

## 3.5.1 功能概述

拓扑建模服务是GMCP的核心服务，负责基于图神经网络构建和维护电网拓扑图结构，实现拓扑识别、链路预测和异动检测等功能。

### 设计决策要点

| 决策项 | 选择 | 说明 |
|-------|------|------|
| GNN边特征融合 | 待PoC验证 | 电气特征融入消息传递需要技术验证 |
| 知识图谱本体 | CIM+扩展 | 基于IEC CIM，增加自定义扩展 |
| 向量索引 | 分层索引 | Milvus粗粒度+细粒度分层 |

> **技术风险**：GNN边特征融合方案是关键技术点，建议在一期启动前完成PoC验证。可能需要定制边卷积层或采用异构图网络架构。

## 3.5.2 图数据模型

```yaml
# config/schemas/topology_schema.yaml
graph_schema:
  version: 1.0.0

  node_types:
    substation:
      description: 变电站节点
      properties:
        - name: id
          type: string
          required: true
        - name: name
          type: string
          required: true
        - name: voltage_levels
          type: array
          items: string
        - name: region
          type: string
        - name: coordinates
          type: object
          properties:
            latitude: float
            longitude: float
        - name: status
          type: string
          enum: [normal, fault, maintenance]

    busbar:
      description: 母线节点
      properties:
        - name: id
          type: string
          required: true
        - name: name
          type: string
        - name: voltage_level
          type: string
          required: true
        - name: busbar_type
          type: string
          enum: [single, double, ring]
        - name: parent_substation
          type: string
          required: true

    switch:
      description: 开关节点
      properties:
        - name: id
          type: string
          required: true
        - name: name
          type: string
        - name: switch_type
          type: string
          enum: [circuit_breaker, disconnector, grounding_switch]
        - name: status
          type: string
          enum: [open, closed, unknown]
        - name: controllable
          type: boolean

    transformer:
      description: 变压器节点
      properties:
        - name: id
          type: string
          required: true
        - name: name
          type: string
        - name: rated_capacity
          type: float
        - name: voltage_ratio
          type: string
        - name: winding_type
          type: string
          enum: [two_winding, three_winding]

    line_segment:
      description: 线路段节点
      properties:
        - name: id
          type: string
          required: true
        - name: name
          type: string
        - name: line_type
          type: string
          enum: [overhead, cable, mixed]
        - name: length_km
          type: float
        - name: conductor_type
          type: string

  edge_types:
    electrical_connection:
      description: 电气连接边
      properties:
        - name: id
          type: string
        - name: connection_type
          type: string
          enum: [direct, through_switch]
        - name: impedance
          type: object
          properties:
            r: float
            x: float
            b: float

    contains:
      description: 包含关系边（变电站包含设备）
      properties:
        - name: relation_type
          type: string

    controls:
      description: 控制关系边（开关控制连通性）
```

## 3.5.3 图神经网络模型

```python
# src/gmcp_topology/models/gnn.py

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATConv, GCNConv, GraphSAGE, global_mean_pool
from torch_geometric.data import Data, Batch
from typing import Optional, Dict, List, Tuple

class GridTopologyGNN(nn.Module):
    """电网拓扑图神经网络"""

    def __init__(self, config: dict):
        super().__init__()

        self.config = config
        in_channels = config['node_feature_dim']
        hidden_channels = config['hidden_dim']
        out_channels = config['embedding_dim']
        num_heads = config['num_attention_heads']
        num_layers = config['num_layers']
        dropout = config['dropout']

        # 节点类型嵌入
        self.node_type_embedding = nn.Embedding(
            config['num_node_types'],
            config['node_type_embed_dim']
        )

        # 输入投影
        total_in_dim = in_channels + config['node_type_embed_dim']
        self.input_projection = nn.Linear(total_in_dim, hidden_channels)

        # GAT层
        self.gat_layers = nn.ModuleList()
        self.batch_norms = nn.ModuleList()

        for i in range(num_layers):
            in_dim = hidden_channels if i > 0 else hidden_channels
            # 多头注意力，最后一层单头
            heads = num_heads if i < num_layers - 1 else 1
            concat = True if i < num_layers - 1 else False

            self.gat_layers.append(
                GATConv(
                    in_channels=in_dim,
                    out_channels=hidden_channels,
                    heads=heads,
                    dropout=dropout,
                    concat=concat
                )
            )

            out_dim = hidden_channels * heads if concat else hidden_channels
            self.batch_norms.append(nn.BatchNorm1d(out_dim))

        # 输出投影
        self.output_projection = nn.Linear(hidden_channels, out_channels)

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        node_types: torch.Tensor,
        edge_attr: Optional[torch.Tensor] = None,
        batch: Optional[torch.Tensor] = None
    ) -> Dict[str, torch.Tensor]:
        """
        前向传播

        Args:
            x: 节点特征 [num_nodes, node_feature_dim]
            edge_index: 边索引 [2, num_edges]
            node_types: 节点类型 [num_nodes]
            edge_attr: 边属性（可选）
            batch: 批次索引（用于图分类任务）

        Returns:
            包含节点嵌入和图嵌入的字典
        """
        # 节点类型嵌入
        type_embed = self.node_type_embedding(node_types)

        # 拼接特征
        x = torch.cat([x, type_embed], dim=-1)

        # 输入投影
        x = self.input_projection(x)
        x = F.relu(x)
        x = self.dropout(x)

        # GAT层
        for i, (gat, bn) in enumerate(zip(self.gat_layers, self.batch_norms)):
            x_res = x
            x = gat(x, edge_index)
            x = bn(x)
            x = F.elu(x)
            x = self.dropout(x)

            # 残差连接（维度匹配时）
            if x.shape == x_res.shape:
                x = x + x_res

        # 输出投影
        node_embeddings = self.output_projection(x)

        result = {
            'node_embeddings': node_embeddings
        }

        # 图级别嵌入（如果有batch信息）
        if batch is not None:
            graph_embedding = global_mean_pool(node_embeddings, batch)
            result['graph_embedding'] = graph_embedding

        return result


class TopologyClassifier(nn.Module):
    """拓扑分类模型（节点分类）"""

    def __init__(self, gnn: GridTopologyGNN, num_classes: int):
        super().__init__()

        self.gnn = gnn
        self.classifier = nn.Sequential(
            nn.Linear(gnn.config['embedding_dim'], 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, num_classes)
        )

    def forward(self, data: Data) -> torch.Tensor:
        embeddings = self.gnn(
            data.x,
            data.edge_index,
            data.node_types
        )['node_embeddings']

        logits = self.classifier(embeddings)
        return logits


class LinkPredictor(nn.Module):
    """链路预测模型"""

    def __init__(self, gnn: GridTopologyGNN):
        super().__init__()

        self.gnn = gnn
        embed_dim = gnn.config['embedding_dim']

        # 链路预测MLP
        self.predictor = nn.Sequential(
            nn.Linear(embed_dim * 2, embed_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(embed_dim, embed_dim // 2),
            nn.ReLU(),
            nn.Linear(embed_dim // 2, 1)
        )

    def forward(
        self,
        data: Data,
        edge_pairs: torch.Tensor
    ) -> torch.Tensor:
        """
        预测节点对之间存在边的概率

        Args:
            data: 图数据
            edge_pairs: 待预测的节点对 [2, num_pairs]

        Returns:
            连接概率 [num_pairs]
        """
        embeddings = self.gnn(
            data.x,
            data.edge_index,
            data.node_types
        )['node_embeddings']

        # 获取节点对的嵌入
        src_embed = embeddings[edge_pairs[0]]
        dst_embed = embeddings[edge_pairs[1]]

        # 拼接并预测
        pair_embed = torch.cat([src_embed, dst_embed], dim=-1)
        logits = self.predictor(pair_embed).squeeze(-1)

        return torch.sigmoid(logits)


class TopologyChangeDetector(nn.Module):
    """拓扑变化检测模型"""

    def __init__(self, gnn: GridTopologyGNN, config: dict):
        super().__init__()

        self.gnn = gnn
        embed_dim = gnn.config['embedding_dim']

        # 时序建模 (用于检测动态变化)
        self.temporal_encoder = nn.LSTM(
            input_size=embed_dim,
            hidden_size=embed_dim,
            num_layers=2,
            batch_first=True,
            bidirectional=True
        )

        # 变化检测头
        self.change_detector = nn.Sequential(
            nn.Linear(embed_dim * 2, embed_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(embed_dim, 2)  # [no_change, change]
        )

        # 变化类型分类
        self.change_classifier = nn.Sequential(
            nn.Linear(embed_dim * 2, embed_dim),
            nn.ReLU(),
            nn.Linear(embed_dim, config['num_change_types'])
        )

    def forward(
        self,
        graph_sequence: List[Data]
    ) -> Dict[str, torch.Tensor]:
        """
        检测图序列中的拓扑变化

        Args:
            graph_sequence: 时序图数据列表

        Returns:
            变化检测结果
        """
        # 编码每个时间步的图
        graph_embeddings = []
        for graph in graph_sequence:
            result = self.gnn(
                graph.x,
                graph.edge_index,
                graph.node_types,
                batch=torch.zeros(graph.x.size(0), dtype=torch.long)
            )
            graph_embeddings.append(result['graph_embedding'])

        # 堆叠为序列
        sequence = torch.stack(graph_embeddings, dim=1)  # [1, seq_len, embed_dim]

        # 时序编码
        temporal_out, _ = self.temporal_encoder(sequence)

        # 检测变化点
        change_logits = self.change_detector(temporal_out)

        # 分类变化类型
        change_type_logits = self.change_classifier(temporal_out)

        return {
            'change_logits': change_logits,
            'change_type_logits': change_type_logits,
            'temporal_embeddings': temporal_out
        }
```

## 3.5.4 拓扑服务实现

```python
# src/gmcp_topology/service.py

from typing import Optional, Dict, List
from dataclasses import dataclass
import torch
from torch_geometric.data import Data
import networkx as nx
import numpy as np

from .models.gnn import GridTopologyGNN, LinkPredictor, TopologyClassifier
from .repository import TopologyRepository
from .feature_engineering import NodeFeatureExtractor

@dataclass
class TopologyNode:
    id: str
    node_type: str
    name: str
    properties: Dict
    embedding: Optional[np.ndarray] = None

@dataclass
class TopologyEdge:
    id: str
    source: str
    target: str
    edge_type: str
    properties: Dict

class TopologyService:
    """拓扑建模服务"""

    def __init__(self, config: dict):
        self.config = config
        self.repository = TopologyRepository(config['database'])
        self.feature_extractor = NodeFeatureExtractor(config['features'])

        # 加载模型
        self.gnn = self._load_gnn_model()
        self.link_predictor = LinkPredictor(self.gnn)
        self.classifier = TopologyClassifier(
            self.gnn,
            config['num_node_classes']
        )

    async def get_topology(
        self,
        region: Optional[str] = None,
        voltage_level: Optional[str] = None
    ) -> Dict:
        """获取电网拓扑"""
        # 从数据库加载拓扑
        nodes, edges = await self.repository.load_topology(
            region=region,
            voltage_level=voltage_level
        )

        # 构建图数据
        graph_data = self._build_graph_data(nodes, edges)

        # 计算节点嵌入
        with torch.no_grad():
            result = self.gnn(
                graph_data.x,
                graph_data.edge_index,
                graph_data.node_types
            )
            embeddings = result['node_embeddings'].cpu().numpy()

        # 更新节点嵌入
        for i, node in enumerate(nodes):
            node.embedding = embeddings[i]

        return {
            'nodes': [self._node_to_dict(n) for n in nodes],
            'edges': [self._edge_to_dict(e) for e in edges],
            'metadata': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'embedding_dim': embeddings.shape[1]
            }
        }

    async def predict_link(
        self,
        node_a_id: str,
        node_b_id: str
    ) -> Dict:
        """预测两节点间是否存在连接"""
        # 加载当前拓扑
        nodes, edges = await self.repository.load_topology()
        graph_data = self._build_graph_data(nodes, edges)

        # 找到节点索引
        node_id_to_idx = {n.id: i for i, n in enumerate(nodes)}

        if node_a_id not in node_id_to_idx or node_b_id not in node_id_to_idx:
            raise ValueError("Node not found in topology")

        idx_a = node_id_to_idx[node_a_id]
        idx_b = node_id_to_idx[node_b_id]

        # 预测链路
        edge_pairs = torch.tensor([[idx_a], [idx_b]], dtype=torch.long)

        with torch.no_grad():
            probability = self.link_predictor(graph_data, edge_pairs).item()

        return {
            'node_a': node_a_id,
            'node_b': node_b_id,
            'probability': probability,
            'predicted': probability > 0.5
        }

    async def detect_anomalies(self) -> List[Dict]:
        """检测拓扑异常"""
        nodes, edges = await self.repository.load_topology()
        graph_data = self._build_graph_data(nodes, edges)

        anomalies = []

        # 1. 检测孤立节点
        isolated = self._find_isolated_nodes(nodes, edges)
        for node_id in isolated:
            anomalies.append({
                'type': 'isolated_node',
                'node_id': node_id,
                'severity': 'warning',
                'description': f'Node {node_id} has no connections'
            })

        # 2. 检测异常连接度
        degree_anomalies = self._detect_degree_anomalies(nodes, edges)
        anomalies.extend(degree_anomalies)

        # 3. 使用GNN检测结构异常
        structural_anomalies = await self._detect_structural_anomalies(graph_data)
        anomalies.extend(structural_anomalies)

        return anomalies

    def _build_graph_data(
        self,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge]
    ) -> Data:
        """构建PyG图数据"""
        node_id_to_idx = {n.id: i for i, n in enumerate(nodes)}

        # 提取节点特征
        node_features = []
        node_types = []
        for node in nodes:
            features = self.feature_extractor.extract(node)
            node_features.append(features)
            node_types.append(self.config['node_type_map'][node.node_type])

        x = torch.tensor(node_features, dtype=torch.float32)
        node_types = torch.tensor(node_types, dtype=torch.long)

        # 构建边索引
        edge_index = []
        for edge in edges:
            if edge.source in node_id_to_idx and edge.target in node_id_to_idx:
                src_idx = node_id_to_idx[edge.source]
                tgt_idx = node_id_to_idx[edge.target]
                edge_index.append([src_idx, tgt_idx])
                edge_index.append([tgt_idx, src_idx])  # 无向图

        edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()

        return Data(
            x=x,
            edge_index=edge_index,
            node_types=node_types
        )
```

---

[下一服务：图实校验服务](./consistency.md)
