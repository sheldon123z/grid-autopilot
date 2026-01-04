# 知识图谱服务 (gmcp-knowledge)

[返回服务列表](./README.md) | [上一服务：图实校验服务](./consistency.md)

---

## 3.7.1 功能概述

知识图谱服务负责构建和维护电网设备知识图谱，支持知识推理和复杂查询。

## 3.7.2 知识图谱Schema

```cypher
// Neo4j Schema定义

// 节点标签
CREATE CONSTRAINT ON (s:Substation) ASSERT s.id IS UNIQUE;
CREATE CONSTRAINT ON (t:Transformer) ASSERT t.id IS UNIQUE;
CREATE CONSTRAINT ON (l:Line) ASSERT l.id IS UNIQUE;
CREATE CONSTRAINT ON (b:Busbar) ASSERT b.id IS UNIQUE;
CREATE CONSTRAINT ON (sw:Switch) ASSERT sw.id IS UNIQUE;

// 变电站节点
CREATE (s:Substation {
    id: "SUB_001",
    name: "110kV某变电站",
    voltage_levels: ["110kV", "10kV"],
    region: "区域A",
    latitude: 34.5,
    longitude: 108.9,
    commissioned_date: date("2020-01-01"),
    status: "normal"
});

// 变压器节点
CREATE (t:Transformer {
    id: "TR_001",
    name: "#1主变",
    rated_capacity_mva: 100,
    voltage_ratio: "110/10.5kV",
    cooling_type: "ONAN/ONAF",
    manufacturer: "西电",
    serial_number: "XD2020001"
});

// 关系类型
// 归属关系
MATCH (s:Substation {id: "SUB_001"}), (t:Transformer {id: "TR_001"})
CREATE (t)-[:BELONGS_TO]->(s);

// 电气连接
MATCH (b1:Busbar {id: "BUS_001"}), (b2:Busbar {id: "BUS_002"})
CREATE (b1)-[:CONNECTS_TO {
    through: "SW_001",
    impedance_r: 0.001,
    impedance_x: 0.01
}]->(b2);

// 保护关系
MATCH (p:Protection {id: "PROT_001"}), (l:Line {id: "LINE_001"})
CREATE (p)-[:PROTECTS {
    zone: 1,
    setting_value: 0.8,
    time_delay_ms: 0
}]->(l);
```

## 3.7.3 知识推理规则

```python
# src/gmcp_knowledge/reasoning/rules.py

from typing import List, Dict
from neo4j import GraphDatabase

class KnowledgeReasoner:
    """知识图谱推理器"""

    def __init__(self, config: dict):
        self.driver = GraphDatabase.driver(
            config['neo4j_uri'],
            auth=(config['user'], config['password'])
        )

    def infer_connectivity(self, node_id: str) -> List[Dict]:
        """推理节点的连通性"""
        query = """
        MATCH path = (start {id: $node_id})-[:CONNECTS_TO*1..5]-(end)
        WHERE start <> end
        WITH end, length(path) as distance,
             [n IN nodes(path) | n.id] as path_nodes,
             [r IN relationships(path) | r.through] as switches
        RETURN end.id as connected_node,
               end.name as node_name,
               distance,
               path_nodes,
               switches
        ORDER BY distance
        """

        with self.driver.session() as session:
            result = session.run(query, node_id=node_id)
            return [dict(record) for record in result]

    def find_affected_loads(
        self,
        fault_location: str
    ) -> List[Dict]:
        """推理故障影响的负荷"""
        query = """
        // 找到故障位置
        MATCH (fault {id: $fault_location})

        // 找到故障下游的所有负荷
        MATCH path = (fault)-[:CONNECTS_TO*]->(load:Load)
        WHERE NOT EXISTS {
            MATCH (fault)-[:CONNECTS_TO*]->(sw:Switch)-[:CONNECTS_TO*]->(load)
            WHERE sw.status = 'open' AND sw.id <> fault.id
        }

        RETURN load.id as load_id,
               load.name as load_name,
               load.rated_power_kw as rated_power,
               length(path) as electrical_distance
        ORDER BY electrical_distance
        """

        with self.driver.session() as session:
            result = session.run(query, fault_location=fault_location)
            return [dict(record) for record in result]

    def find_transfer_paths(
        self,
        isolated_area: str,
        max_depth: int = 5
    ) -> List[Dict]:
        """推理可能的转供路径"""
        query = """
        // 找到隔离区域边界的开关
        MATCH (isolated {area: $isolated_area})-[:CONNECTS_TO]-(boundary_sw:Switch)
        WHERE boundary_sw.status = 'open'
          AND boundary_sw.switch_type = 'circuit_breaker'

        // 从边界开关找到可能的电源路径
        MATCH path = (boundary_sw)-[:CONNECTS_TO*1..$max_depth]-(source:Substation)
        WHERE source.status = 'normal'
          AND ALL(sw IN [n IN nodes(path) WHERE n:Switch]
                  WHERE sw.controllable = true)

        WITH boundary_sw, source, path,
             [n IN nodes(path) WHERE n:Switch] as switches_to_close,
             length(path) as path_length

        // 计算路径容量
        OPTIONAL MATCH (path)-[:HAS_CAPACITY]->(cap)

        RETURN boundary_sw.id as boundary_switch,
               source.id as source_substation,
               source.name as source_name,
               [sw IN switches_to_close | sw.id] as switches_to_operate,
               path_length,
               min(cap.value) as path_capacity
        ORDER BY path_length
        LIMIT 5
        """

        with self.driver.session() as session:
            result = session.run(
                query,
                isolated_area=isolated_area,
                max_depth=max_depth
            )
            return [dict(record) for record in result]
```

---

[下一服务：数字孪生服务](./digital-twin.md)
