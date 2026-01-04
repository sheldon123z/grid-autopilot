# 文本理解服务 (gmcp-nlp)

[返回服务列表](./README.md) | [上一服务：视觉识别服务](./vision.md)

---

## 3.4.1 功能概述

文本理解服务负责解析电网台账、运维记录、规程文档等文本数据，提取设备实体、属性信息和关系知识。

## 3.4.2 实体识别模型配置

```yaml
# config/models/ner.yaml
ner_model:
  name: PowerGridNER
  base_model: bert-base-chinese
  version: 1.0.0

  entity_types:
    - SUBSTATION     # 变电站
    - TRANSFORMER    # 变压器
    - LINE           # 线路
    - SWITCH         # 开关
    - BUSBAR         # 母线
    - VOLTAGE_LEVEL  # 电压等级
    - CAPACITY       # 容量
    - DATE           # 日期
    - PERSON         # 人员
    - LOCATION       # 地点

  training:
    max_length: 512
    batch_size: 32
    learning_rate: 2e-5
    epochs: 20
    warmup_ratio: 0.1
    weight_decay: 0.01

  inference:
    batch_size: 64
    device: cuda
```

## 3.4.3 关系抽取模型

```python
# src/gmcp_nlp/models/relation_extraction.py

from typing import List, Dict, Tuple
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

class RelationExtractionModel(nn.Module):
    """电力领域关系抽取模型"""

    # 预定义关系类型
    RELATION_TYPES = [
        'belongs_to',        # 归属关系（设备归属于变电站）
        'connects_to',       # 连接关系（设备间的电气连接）
        'supplies',          # 供电关系
        'protects',          # 保护关系
        'monitors',          # 监测关系
        'located_at',        # 位置关系
        'voltage_level_is',  # 电压等级
        'capacity_is',       # 容量属性
        'manufactured_by',   # 制造商
        'installed_on',      # 安装日期
        'no_relation'        # 无关系
    ]

    def __init__(self, config: dict):
        super().__init__()

        self.bert = BertModel.from_pretrained(config['base_model'])
        hidden_size = self.bert.config.hidden_size

        # 实体对表示
        self.entity_pair_encoder = nn.Sequential(
            nn.Linear(hidden_size * 3, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_size, hidden_size // 2)
        )

        # 关系分类器
        self.relation_classifier = nn.Linear(
            hidden_size // 2,
            len(self.RELATION_TYPES)
        )

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
        entity1_mask: torch.Tensor,
        entity2_mask: torch.Tensor
    ) -> torch.Tensor:
        """
        Args:
            input_ids: Token IDs [batch, seq_len]
            attention_mask: Attention mask [batch, seq_len]
            entity1_mask: Entity 1 position mask [batch, seq_len]
            entity2_mask: Entity 2 position mask [batch, seq_len]

        Returns:
            Relation logits [batch, num_relations]
        """
        # BERT编码
        outputs = self.bert(input_ids, attention_mask=attention_mask)
        sequence_output = outputs.last_hidden_state  # [batch, seq_len, hidden]

        # 提取实体表示 (mask池化)
        entity1_repr = self._masked_mean(sequence_output, entity1_mask)
        entity2_repr = self._masked_mean(sequence_output, entity2_mask)

        # CLS表示
        cls_repr = sequence_output[:, 0, :]

        # 拼接实体对表示
        pair_repr = torch.cat([cls_repr, entity1_repr, entity2_repr], dim=-1)

        # 编码实体对
        pair_encoded = self.entity_pair_encoder(pair_repr)

        # 分类
        logits = self.relation_classifier(pair_encoded)

        return logits

    def _masked_mean(
        self,
        sequence: torch.Tensor,
        mask: torch.Tensor
    ) -> torch.Tensor:
        """计算mask区域的平均表示"""
        mask = mask.unsqueeze(-1).float()
        masked = sequence * mask
        sum_repr = masked.sum(dim=1)
        count = mask.sum(dim=1).clamp(min=1)
        return sum_repr / count


class InformationExtractor:
    """信息抽取器"""

    def __init__(self, config: dict):
        self.config = config
        self.tokenizer = BertTokenizer.from_pretrained(config['base_model'])
        self.ner_model = self._load_ner_model()
        self.re_model = self._load_re_model()

    def extract(self, text: str) -> Dict:
        """
        从文本中抽取实体和关系

        Args:
            text: 输入文本

        Returns:
            抽取结果字典
        """
        # 1. 命名实体识别
        entities = self._extract_entities(text)

        # 2. 关系抽取
        relations = self._extract_relations(text, entities)

        # 3. 属性抽取
        attributes = self._extract_attributes(text, entities)

        return {
            'text': text,
            'entities': entities,
            'relations': relations,
            'attributes': attributes
        }

    def _extract_entities(self, text: str) -> List[Dict]:
        """实体识别"""
        # 使用NER模型
        tokens = self.tokenizer(
            text,
            return_tensors='pt',
            truncation=True,
            max_length=512
        )

        with torch.no_grad():
            outputs = self.ner_model(**tokens)

        # 解码实体
        entities = self._decode_entities(
            text,
            tokens.input_ids[0],
            outputs.logits[0]
        )

        return entities

    def _extract_relations(
        self,
        text: str,
        entities: List[Dict]
    ) -> List[Dict]:
        """关系抽取"""
        relations = []

        # 遍历所有实体对
        for i, e1 in enumerate(entities):
            for j, e2 in enumerate(entities):
                if i >= j:
                    continue

                # 构建输入
                input_data = self._prepare_relation_input(text, e1, e2)

                with torch.no_grad():
                    logits = self.re_model(**input_data)
                    probs = torch.softmax(logits, dim=-1)
                    pred = probs.argmax(dim=-1).item()
                    conf = probs[0, pred].item()

                relation_type = RelationExtractionModel.RELATION_TYPES[pred]

                if relation_type != 'no_relation' and conf > 0.5:
                    relations.append({
                        'head': e1['text'],
                        'tail': e2['text'],
                        'relation': relation_type,
                        'confidence': conf
                    })

        return relations
```

---

[下一服务：拓扑建模服务](./topology.md)
