# 视觉识别服务 (gmcp-vision)

[返回服务列表](./README.md) | [上一服务：时序分析服务](./time-series.md)

---

## 3.3.1 功能概述

视觉识别服务负责解析电网一次接线图、设备图纸、巡检图像等视觉数据，提取设备符号、文字标注、设备缺陷等信息。

### 安全设计决策

| 决策项 | 选择 | 说明 |
|-------|------|------|
| 数据源完整性 | 数字签名 | 图纸文件需数字签名验签后才能导入 |
| 识别结果确认 | 人工审核流 | 识别结果需通过审核流程确认后生效 |
| 审核流程 | 可配置 | 支持单人确认、双人核查、分级审批等模式 |

> **安全说明**：防范伪造图纸导入错误拓扑的攻击，所有图纸导入需经过数字签名验证和人工审核双重保障。

## 3.3.2 模块架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    gmcp-vision 模块架构                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                        【图像预处理】                               │ │
│  │  图像增强 │ 去噪 │ 二值化 │ 透视矫正 │ 尺寸归一化                  │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【目标检测】                                 │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 设备符号    │  │ 文字区域    │  │ 连接线段    │               │ │
│  │  │ Detection   │  │ Detection   │  │ Detection   │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【识别分类】                                 │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 符号分类    │  │ OCR识别     │  │ 缺陷分类    │               │ │
│  │  │ ViT Cls     │  │ PaddleOCR   │  │ Classifier  │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【结构解析】                                 │ │
│  │  拓扑连接关系提取 │ 设备属性关联 │ 接线图结构化                    │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## 3.3.3 设备符号检测模型

```yaml
# config/models/symbol_detection.yaml
model:
  name: SymbolDetector
  base_model: yolov8x
  version: 1.0.0

  classes:
    - transformer      # 变压器
    - circuit_breaker  # 断路器
    - disconnector     # 隔离开关
    - grounding_switch # 接地刀闸
    - current_transformer  # 电流互感器
    - voltage_transformer  # 电压互感器
    - busbar           # 母线
    - line_segment     # 线路段
    - capacitor        # 电容器
    - reactor          # 电抗器
    - arrester         # 避雷器

  training:
    input_size: [1280, 1280]
    batch_size: 16
    epochs: 300
    optimizer: AdamW
    learning_rate: 0.001
    augmentation:
      mosaic: 0.5
      mixup: 0.1
      hsv_h: 0.015
      hsv_s: 0.4
      hsv_v: 0.4
      degrees: 10
      translate: 0.1
      scale: 0.5
      perspective: 0.001
      flipud: 0.0
      fliplr: 0.5

  inference:
    conf_threshold: 0.5
    iou_threshold: 0.45
    max_detections: 1000
    device: cuda
```

## 3.3.4 OCR识别配置

```yaml
# config/models/ocr.yaml
ocr:
  engine: paddleocr
  version: v4

  detection:
    model: ch_PP-OCRv4_det
    det_db_thresh: 0.3
    det_db_box_thresh: 0.6
    det_db_unclip_ratio: 1.5
    use_dilation: false
    det_limit_side_len: 2560

  recognition:
    model: ch_PP-OCRv4_rec
    rec_batch_num: 30
    max_text_length: 50

  classification:
    enabled: true
    model: ch_ppocr_mobile_v2.0_cls
    cls_thresh: 0.9

  post_processing:
    merge_boxes: true
    merge_threshold: 20
    filter_short_text: true
    min_text_length: 2
```

## 3.3.5 图纸解析流程

```python
# src/gmcp_vision/pipeline/diagram_parser.py

from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
import numpy as np
import cv2
from PIL import Image

@dataclass
class DetectedSymbol:
    """检测到的设备符号"""
    symbol_id: str
    symbol_type: str
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    center: Tuple[float, float]

@dataclass
class DetectedText:
    """检测到的文字"""
    text: str
    bbox: Tuple[float, float, float, float]
    confidence: float

@dataclass
class TopologyElement:
    """拓扑元素"""
    element_id: str
    element_type: str
    name: Optional[str]
    bbox: Tuple[float, float, float, float]
    connected_to: List[str]
    properties: Dict

class DiagramParser:
    """电网图纸解析器"""

    def __init__(self, config: dict):
        self.config = config
        self.symbol_detector = self._load_symbol_detector()
        self.ocr_engine = self._load_ocr_engine()
        self.line_detector = self._load_line_detector()

    def parse(self, image: np.ndarray) -> Dict:
        """
        解析电网图纸

        Args:
            image: 输入图像 (BGR format)

        Returns:
            解析结果字典，包含设备、文字、连接关系等
        """
        # 1. 图像预处理
        preprocessed = self._preprocess(image)

        # 2. 检测设备符号
        symbols = self._detect_symbols(preprocessed)

        # 3. 检测并识别文字
        texts = self._detect_and_recognize_text(preprocessed)

        # 4. 检测连接线段
        lines = self._detect_lines(preprocessed)

        # 5. 关联文字与设备
        symbols_with_names = self._associate_text_to_symbols(symbols, texts)

        # 6. 构建拓扑关系
        topology = self._build_topology(symbols_with_names, lines)

        # 7. 生成结构化输出
        result = self._generate_output(topology)

        return result

    def _preprocess(self, image: np.ndarray) -> np.ndarray:
        """图像预处理"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 自适应直方图均衡化
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # 去噪
        denoised = cv2.fastNlMeansDenoising(enhanced, h=10)

        # 转回BGR用于检测
        result = cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR)

        return result

    def _detect_symbols(self, image: np.ndarray) -> List[DetectedSymbol]:
        """检测设备符号"""
        results = self.symbol_detector(image)

        symbols = []
        for box in results[0].boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            conf = float(box.conf[0])
            cls = int(box.cls[0])

            symbol = DetectedSymbol(
                symbol_id=f"sym_{len(symbols)}",
                symbol_type=self.config['classes'][cls],
                bbox=(x1, y1, x2, y2),
                confidence=conf,
                center=((x1 + x2) / 2, (y1 + y2) / 2)
            )
            symbols.append(symbol)

        return symbols

    def _detect_and_recognize_text(
        self,
        image: np.ndarray
    ) -> List[DetectedText]:
        """检测并识别文字"""
        result = self.ocr_engine.ocr(image, cls=True)

        texts = []
        if result[0] is not None:
            for line in result[0]:
                bbox_points = line[0]
                text = line[1][0]
                confidence = line[1][1]

                # 转换bbox格式
                x_coords = [p[0] for p in bbox_points]
                y_coords = [p[1] for p in bbox_points]
                bbox = (min(x_coords), min(y_coords),
                       max(x_coords), max(y_coords))

                detected = DetectedText(
                    text=text,
                    bbox=bbox,
                    confidence=confidence
                )
                texts.append(detected)

        return texts

    def _detect_lines(self, image: np.ndarray) -> List[Tuple]:
        """检测连接线段"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 边缘检测
        edges = cv2.Canny(gray, 50, 150)

        # 霍夫变换检测直线
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi/180,
            threshold=50,
            minLineLength=30,
            maxLineGap=10
        )

        if lines is None:
            return []

        return [(line[0][0], line[0][1], line[0][2], line[0][3])
                for line in lines]

    def _associate_text_to_symbols(
        self,
        symbols: List[DetectedSymbol],
        texts: List[DetectedText]
    ) -> List[Dict]:
        """关联文字到设备符号"""
        results = []

        for symbol in symbols:
            sym_center = symbol.center

            # 查找最近的文字
            nearest_text = None
            min_distance = float('inf')

            for text in texts:
                text_center = (
                    (text.bbox[0] + text.bbox[2]) / 2,
                    (text.bbox[1] + text.bbox[3]) / 2
                )

                distance = np.sqrt(
                    (sym_center[0] - text_center[0])**2 +
                    (sym_center[1] - text_center[1])**2
                )

                # 只考虑一定范围内的文字
                max_distance = max(
                    symbol.bbox[2] - symbol.bbox[0],
                    symbol.bbox[3] - symbol.bbox[1]
                ) * 2

                if distance < min_distance and distance < max_distance:
                    min_distance = distance
                    nearest_text = text

            result = {
                'symbol': symbol,
                'name': nearest_text.text if nearest_text else None,
                'name_confidence': nearest_text.confidence if nearest_text else 0
            }
            results.append(result)

        return results

    def _build_topology(
        self,
        symbols: List[Dict],
        lines: List[Tuple]
    ) -> List[TopologyElement]:
        """构建拓扑关系"""
        elements = []

        for sym_info in symbols:
            symbol = sym_info['symbol']

            # 查找连接的线段
            connected = []
            for line in lines:
                # 检查线段端点是否在符号bbox附近
                for endpoint in [(line[0], line[1]), (line[2], line[3])]:
                    if self._point_near_bbox(endpoint, symbol.bbox, margin=10):
                        connected.append(line)
                        break

            # 查找通过线段连接的其他符号
            connected_symbols = []
            for line in connected:
                for other_sym in symbols:
                    if other_sym['symbol'].symbol_id == symbol.symbol_id:
                        continue

                    for endpoint in [(line[0], line[1]), (line[2], line[3])]:
                        if self._point_near_bbox(
                            endpoint,
                            other_sym['symbol'].bbox,
                            margin=10
                        ):
                            connected_symbols.append(
                                other_sym['symbol'].symbol_id
                            )
                            break

            element = TopologyElement(
                element_id=symbol.symbol_id,
                element_type=symbol.symbol_type,
                name=sym_info['name'],
                bbox=symbol.bbox,
                connected_to=list(set(connected_symbols)),
                properties={
                    'confidence': symbol.confidence,
                    'center': symbol.center
                }
            )
            elements.append(element)

        return elements

    def _point_near_bbox(
        self,
        point: Tuple[float, float],
        bbox: Tuple[float, float, float, float],
        margin: float
    ) -> bool:
        """检查点是否在bbox附近"""
        x, y = point
        x1, y1, x2, y2 = bbox

        return (x1 - margin <= x <= x2 + margin and
                y1 - margin <= y <= y2 + margin)

    def _generate_output(
        self,
        topology: List[TopologyElement]
    ) -> Dict:
        """生成结构化输出"""
        nodes = []
        edges = []

        for element in topology:
            node = {
                'id': element.element_id,
                'type': element.element_type,
                'name': element.name,
                'bbox': element.bbox,
                'properties': element.properties
            }
            nodes.append(node)

            for connected_id in element.connected_to:
                edge = {
                    'source': element.element_id,
                    'target': connected_id,
                    'type': 'electrical_connection'
                }
                # 避免重复边
                if not any(
                    e['source'] == connected_id and
                    e['target'] == element.element_id
                    for e in edges
                ):
                    edges.append(edge)

        return {
            'nodes': nodes,
            'edges': edges,
            'metadata': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'element_types': list(set(n['type'] for n in nodes))
            }
        }
```

---

[下一服务：文本理解服务](./nlp.md)
