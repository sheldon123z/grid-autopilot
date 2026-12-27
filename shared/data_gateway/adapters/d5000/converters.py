"""D5000 CIM 数据转换器

将 D5000 系统的 CIM RDF/XML 数据与内部标准模型互转。
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from ...exchange.cim import (ACLineSegment, Breaker, CIMDocument, Disconnector,
                             PowerTransformer, Substation, VoltageLevel)
from ...exchange.event import AlarmExchange, EventCategory, EventSeverity
from ...exchange.measurement import (MeasurementBatch, MeasurementPoint,
                                     MeasurementType, QualityFlag)
from .models import ASDUTypeId, D5000MeasurementPoint, D5000SOEEvent

logger = logging.getLogger(__name__)

# ASDU 类型到量测类型的映射
_ASDU_TO_MEASUREMENT_TYPE: dict[ASDUTypeId, MeasurementType] = {
    ASDUTypeId.M_ME_NA_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_ME_NB_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_ME_NC_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_ME_TD_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_ME_TE_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_ME_TF_1: MeasurementType.TELEMETRY,
    ASDUTypeId.M_SP_NA_1: MeasurementType.STATUS,
    ASDUTypeId.M_SP_TA_1: MeasurementType.STATUS,
    ASDUTypeId.M_SP_TB_1: MeasurementType.STATUS,
    ASDUTypeId.M_DP_NA_1: MeasurementType.STATUS,
    ASDUTypeId.M_DP_TA_1: MeasurementType.STATUS,
    ASDUTypeId.M_DP_TB_1: MeasurementType.STATUS,
    ASDUTypeId.M_IT_NA_1: MeasurementType.ACCUMULATOR,
    ASDUTypeId.M_IT_TB_1: MeasurementType.ACCUMULATOR,
}


def d5000_point_to_measurement(
    point: D5000MeasurementPoint,
    value: float,
    quality_valid: bool = True,
    timestamp: datetime | None = None,
) -> MeasurementPoint:
    """将 D5000 量测点转换为标准量测点"""
    measurement_type = _ASDU_TO_MEASUREMENT_TYPE.get(point.asdu_type, MeasurementType.TELEMETRY)
    # 应用变比和零漂
    calibrated_value = value * point.factor + point.offset

    return MeasurementPoint(
        point_id=point.point_id,
        name=point.name,
        measurement_type=measurement_type,
        value=calibrated_value,
        quality=QualityFlag.GOOD if quality_valid else QualityFlag.BAD,
        timestamp=timestamp or datetime.utcnow(),
        unit=point.unit,
        description=point.description,
    )


def d5000_soe_to_alarm(event: D5000SOEEvent) -> AlarmExchange:
    """将 D5000 SOE 事件转换为标准告警格式"""
    # 根据 ASDU 类型判断事件分类
    category = EventCategory.SWITCHING
    if event.asdu_type in (ASDUTypeId.M_EP_TD_1,):
        category = EventCategory.PROTECTION

    return AlarmExchange(
        source_system="d5000",
        source_alarm_id=event.event_id,
        timestamp=datetime.utcfromtimestamp(event.timestamp_ms / 1000.0),
        severity=EventSeverity.ALARM if not event.quality_valid else EventSeverity.WARNING,
        category=category,
        title=f"{event.station_name} {event.device_name} 变位",
        description=event.description or f"SOE: value={event.value}",
        equipment_name=event.device_name,
        substation_name=event.station_name,
        metadata={
            "ioa": event.ioa,
            "asdu_type": event.asdu_type.value,
            "cause": event.cause.value,
            "station_id": event.station_id,
        },
    )


def cim_xml_to_document(xml_str: str) -> CIMDocument:
    """将 CIM RDF/XML 字符串解析为 CIMDocument

    框架实现: 解析常见的 CIM 设备类型。
    实际项目需根据 D5000 导出的具体 RDF/XML 结构扩展。
    """
    import xml.etree.ElementTree as ET

    CIM_NS = "http://iec.ch/TC57/CIM100#"
    RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"

    doc = CIMDocument(source="d5000")
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        logger.error("Failed to parse CIM XML")
        return doc

    def _text(elem: ET.Element, tag: str) -> str:
        child = elem.find(f"{{{CIM_NS}}}{tag}")
        return child.text.strip() if child is not None and child.text else ""

    def _float(elem: ET.Element, tag: str) -> float:
        val = _text(elem, tag)
        try:
            return float(val)
        except (ValueError, TypeError):
            return 0.0

    def _mrid(elem: ET.Element) -> str:
        return elem.attrib.get(f"{{{RDF_NS}}}ID", "")

    for elem in root:
        tag = elem.tag.replace(f"{{{CIM_NS}}}", "")

        if tag == "Substation":
            doc.substations.append(
                Substation(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                    description=_text(elem, "IdentifiedObject.description"),
                    region=_text(elem, "Substation.Region"),
                )
            )
        elif tag == "VoltageLevel":
            doc.voltage_levels.append(
                VoltageLevel(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                    base_voltage_kv=_float(elem, "VoltageLevel.baseVoltage"),
                )
            )
        elif tag == "Breaker":
            doc.breakers.append(
                Breaker(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                    rated_current_a=_float(elem, "Switch.ratedCurrent"),
                )
            )
        elif tag == "Disconnector":
            doc.disconnectors.append(
                Disconnector(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                )
            )
        elif tag == "ACLineSegment":
            doc.ac_line_segments.append(
                ACLineSegment(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                    length_km=_float(elem, "Conductor.length"),
                    r_ohm_per_km=_float(elem, "ACLineSegment.r"),
                    x_ohm_per_km=_float(elem, "ACLineSegment.x"),
                )
            )
        elif tag == "PowerTransformer":
            doc.power_transformers.append(
                PowerTransformer(
                    mRID=_mrid(elem),
                    name=_text(elem, "IdentifiedObject.name"),
                    rated_s_mva=_float(elem, "PowerTransformer.ratedS"),
                )
            )

    logger.info(
        "Parsed CIM document: %d equipment from D5000",
        doc.equipment_count,
    )
    return doc


def document_to_cim_xml(doc: CIMDocument) -> str:
    """将 CIMDocument 导出为 CIM RDF/XML 字符串

    框架实现: 导出基本设备信息。
    """
    import xml.etree.ElementTree as ET

    CIM_NS = "http://iec.ch/TC57/CIM100#"
    RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"

    root = ET.Element(f"{{{RDF_NS}}}RDF")
    root.set("xmlns:cim", CIM_NS)
    root.set("xmlns:rdf", RDF_NS)

    def _add_text(parent: ET.Element, tag: str, text: str) -> None:
        if text:
            child = ET.SubElement(parent, f"{{{CIM_NS}}}{tag}")
            child.text = text

    for sub in doc.substations:
        elem = ET.SubElement(root, f"{{{CIM_NS}}}Substation")
        elem.set(f"{{{RDF_NS}}}ID", sub.mRID)
        _add_text(elem, "IdentifiedObject.name", sub.name)
        _add_text(elem, "IdentifiedObject.description", sub.description)

    for br in doc.breakers:
        elem = ET.SubElement(root, f"{{{CIM_NS}}}Breaker")
        elem.set(f"{{{RDF_NS}}}ID", br.mRID)
        _add_text(elem, "IdentifiedObject.name", br.name)

    for pt in doc.power_transformers:
        elem = ET.SubElement(root, f"{{{CIM_NS}}}PowerTransformer")
        elem.set(f"{{{RDF_NS}}}ID", pt.mRID)
        _add_text(elem, "IdentifiedObject.name", pt.name)

    for line in doc.ac_line_segments:
        elem = ET.SubElement(root, f"{{{CIM_NS}}}ACLineSegment")
        elem.set(f"{{{RDF_NS}}}ID", line.mRID)
        _add_text(elem, "IdentifiedObject.name", line.name)

    return ET.tostring(root, encoding="unicode", xml_declaration=True)
