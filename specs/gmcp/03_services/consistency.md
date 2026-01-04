# 图实校验服务 (gmcp-consistency)

[返回服务列表](./README.md) | [上一服务：拓扑建模服务](./topology.md)

---

## 3.6.1 功能概述

图实校验服务负责校验电网拓扑模型与实际物理状态的一致性，整合多源数据进行比对分析，定位并诊断不一致问题。

### 设计决策要点

| 决策项 | 选择 | 说明 |
|-------|------|------|
| 校验频率 | 分层策略 | 小时级轻量检查 + 天级全量校验 |
| 性能目标 | 200ms/10万节点 | 增量检查+分区并行+预计算索引 |
| 冲突仲裁 | 人工介入 | GNN与规则冲突时标记待审核 |
| 孤岛处理 | 标记待补全 | 缺失关联的节点不影响下游服务 |

## 3.6.2 校验规则引擎

```yaml
# config/consistency_rules.yaml
consistency_rules:
  version: 1.0.0

  rule_sets:
    topology_rules:
      - rule_id: TOPO_001
        name: 开关状态一致性
        description: 检查开关位置与SCADA遥信一致
        severity: critical
        condition: |
          switch.status != scada.switch_status
        action: generate_alarm

      - rule_id: TOPO_002
        name: 母线连通性检查
        description: 检查母线连通状态与量测一致
        severity: major
        condition: |
          busbar.calculated_connectivity != busbar.measured_connectivity
        action: generate_alarm

      - rule_id: TOPO_003
        name: 线路端点匹配
        description: 检查线路两端设备与图纸一致
        severity: minor
        condition: |
          line.endpoint_a != drawing.line_endpoint_a OR
          line.endpoint_b != drawing.line_endpoint_b
        action: generate_warning

    measurement_rules:
      - rule_id: MEAS_001
        name: 电压平衡检查
        description: 同一母线电压量测应一致
        severity: major
        tolerance: 0.02
        condition: |
          abs(voltage_1 - voltage_2) / voltage_1 > tolerance
        action: generate_alarm

      - rule_id: MEAS_002
        name: 功率平衡检查
        description: 节点功率应平衡
        severity: major
        tolerance: 0.05
        condition: |
          abs(sum(power_in) - sum(power_out)) / max(sum(power_in), 1) > tolerance
        action: generate_alarm

    ledger_rules:
      - rule_id: LEDG_001
        name: 设备台账一致性
        description: 检查台账设备与拓扑模型一致
        severity: minor
        condition: |
          ledger.device NOT IN topology.devices
        action: generate_warning

      - rule_id: LEDG_002
        name: 参数一致性检查
        description: 检查设备参数与台账一致
        severity: minor
        condition: |
          device.rated_capacity != ledger.rated_capacity
        action: generate_info
```

## 3.6.3 神经符号融合诊断

```python
# src/gmcp_consistency/reasoning/neural_symbolic.py

from typing import List, Dict, Tuple, Optional
import torch
import torch.nn as nn
from dataclasses import dataclass
from enum import Enum

class InconsistencyType(Enum):
    TOPOLOGY_MISMATCH = "topology_mismatch"
    MEASUREMENT_ANOMALY = "measurement_anomaly"
    LEDGER_DISCREPANCY = "ledger_discrepancy"
    TEMPORAL_INCONSISTENCY = "temporal_inconsistency"

@dataclass
class Inconsistency:
    inconsistency_id: str
    inconsistency_type: InconsistencyType
    severity: str
    location: str
    description: str
    evidence: List[Dict]
    suggested_resolution: str
    confidence: float

class NeuralSymbolicReasoner:
    """神经符号融合推理器"""

    def __init__(self, config: dict):
        self.config = config
        self.neural_encoder = self._build_neural_encoder()
        self.symbolic_rules = self._load_symbolic_rules()
        self.fusion_network = self._build_fusion_network()

    def diagnose(
        self,
        topology_data: Dict,
        measurement_data: Dict,
        ledger_data: Dict
    ) -> List[Inconsistency]:
        """
        执行神经符号融合诊断

        Args:
            topology_data: 拓扑数据
            measurement_data: 量测数据
            ledger_data: 台账数据

        Returns:
            不一致性诊断结果列表
        """
        inconsistencies = []

        # 1. 神经网络特征编码
        neural_features = self._encode_features(
            topology_data,
            measurement_data,
            ledger_data
        )

        # 2. 符号规则推理
        rule_violations = self._apply_symbolic_rules(
            topology_data,
            measurement_data,
            ledger_data
        )

        # 3. 神经符号融合
        fused_results = self._fuse_results(neural_features, rule_violations)

        # 4. 生成诊断报告
        for result in fused_results:
            inconsistency = self._create_inconsistency(result)
            if inconsistency.confidence > self.config['confidence_threshold']:
                inconsistencies.append(inconsistency)

        # 5. 因果推理
        inconsistencies = self._causal_reasoning(inconsistencies)

        return inconsistencies

    def _encode_features(
        self,
        topology_data: Dict,
        measurement_data: Dict,
        ledger_data: Dict
    ) -> torch.Tensor:
        """神经网络特征编码"""
        # 拓扑特征
        topo_features = self._extract_topology_features(topology_data)

        # 量测特征
        meas_features = self._extract_measurement_features(measurement_data)

        # 台账特征
        ledger_features = self._extract_ledger_features(ledger_data)

        # 多模态融合编码
        combined = torch.cat([topo_features, meas_features, ledger_features], dim=-1)
        encoded = self.neural_encoder(combined)

        return encoded

    def _apply_symbolic_rules(
        self,
        topology_data: Dict,
        measurement_data: Dict,
        ledger_data: Dict
    ) -> List[Dict]:
        """应用符号规则"""
        violations = []

        for rule in self.symbolic_rules:
            # 评估规则条件
            context = {
                'topology': topology_data,
                'measurement': measurement_data,
                'ledger': ledger_data
            }

            is_violated, evidence = self._evaluate_rule(rule, context)

            if is_violated:
                violations.append({
                    'rule_id': rule['rule_id'],
                    'rule_name': rule['name'],
                    'severity': rule['severity'],
                    'evidence': evidence
                })

        return violations

    def _fuse_results(
        self,
        neural_features: torch.Tensor,
        rule_violations: List[Dict]
    ) -> List[Dict]:
        """融合神经网络和规则推理结果"""
        results = []

        # 将规则违反编码为向量
        rule_encoding = self._encode_violations(rule_violations)

        # 融合网络
        fused = self.fusion_network(neural_features, rule_encoding)

        # 解码融合结果
        decoded = self._decode_fusion_results(fused, rule_violations)

        return decoded

    def _causal_reasoning(
        self,
        inconsistencies: List[Inconsistency]
    ) -> List[Inconsistency]:
        """因果推理：识别根本原因"""
        # 构建因果图
        causal_graph = self._build_causal_graph(inconsistencies)

        # 识别根本原因
        root_causes = self._find_root_causes(causal_graph)

        # 更新诊断结果
        for inc in inconsistencies:
            if inc.inconsistency_id in root_causes:
                inc.description = f"[根本原因] {inc.description}"

        return inconsistencies

    def _build_causal_graph(
        self,
        inconsistencies: List[Inconsistency]
    ) -> Dict:
        """构建因果关系图"""
        graph = {'nodes': [], 'edges': []}

        for inc in inconsistencies:
            graph['nodes'].append({
                'id': inc.inconsistency_id,
                'type': inc.inconsistency_type.value,
                'location': inc.location
            })

        # 基于时序和拓扑关系推断因果边
        for i, inc1 in enumerate(inconsistencies):
            for j, inc2 in enumerate(inconsistencies):
                if i != j:
                    causality = self._estimate_causality(inc1, inc2)
                    if causality > 0.5:
                        graph['edges'].append({
                            'source': inc1.inconsistency_id,
                            'target': inc2.inconsistency_id,
                            'weight': causality
                        })

        return graph


class ConsistencyCheckService:
    """一致性校验服务"""

    def __init__(self, config: dict):
        self.config = config
        self.reasoner = NeuralSymbolicReasoner(config['reasoning'])
        self.rule_engine = RuleEngine(config['rules'])

    async def check_consistency(
        self,
        scope: Dict,
        check_types: List[str]
    ) -> Dict:
        """
        执行一致性校验

        Args:
            scope: 校验范围（区域、电压等级等）
            check_types: 校验类型列表

        Returns:
            校验结果
        """
        # 加载多源数据
        topology_data = await self._load_topology_data(scope)
        measurement_data = await self._load_measurement_data(scope)
        ledger_data = await self._load_ledger_data(scope)

        # 执行校验
        all_issues = []

        if 'topology' in check_types:
            topo_issues = self._check_topology_consistency(
                topology_data,
                measurement_data
            )
            all_issues.extend(topo_issues)

        if 'measurement' in check_types:
            meas_issues = self._check_measurement_consistency(
                measurement_data,
                topology_data
            )
            all_issues.extend(meas_issues)

        if 'ledger' in check_types:
            ledger_issues = self._check_ledger_consistency(
                ledger_data,
                topology_data
            )
            all_issues.extend(ledger_issues)

        # 神经符号融合诊断
        diagnosed_issues = self.reasoner.diagnose(
            topology_data,
            measurement_data,
            ledger_data
        )

        # 合并结果
        all_issues = self._merge_and_deduplicate(all_issues, diagnosed_issues)

        # 生成报告
        report = self._generate_report(all_issues, scope, check_types)

        return report
```

---

[下一服务：知识图谱服务](./knowledge.md)
