"""D5000 系统特有数据模型

D5000 使用 IEC 61970 CIM 作为基础模型，但有部分扩展字段。
本模块定义 D5000 特定的扩展模型和 ASDU 类型枚举。
"""

from __future__ import annotations

from enum import IntEnum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# IEC 60870-5-104 ASDU Type ID
# ---------------------------------------------------------------------------

class ASDUTypeId(IntEnum):
    """IEC 60870-5-104 ASDU 类型标识 (Application Service Data Unit)

    参考: IEC 60870-5-101/104 标准
    """
    # 监视方向 (Monitor direction) — 站 → 控制中心
    M_SP_NA_1 = 1    # 单点遥信 (不带时标)
    M_SP_TA_1 = 2    # 单点遥信 (带短时标 CP24Time2a)
    M_DP_NA_1 = 3    # 双点遥信 (不带时标)
    M_DP_TA_1 = 4    # 双点遥信 (带短时标)
    M_ST_NA_1 = 5    # 步位信息 (不带时标)
    M_BO_NA_1 = 7    # 32 位串 (不带时标)
    M_ME_NA_1 = 9    # 归一化遥测 (不带时标)
    M_ME_NB_1 = 11   # 标度化遥测 (不带时标)
    M_ME_NC_1 = 13   # 短浮点遥测 (不带时标)
    M_IT_NA_1 = 15   # 累计量 (不带时标)
    M_SP_TB_1 = 30   # 单点遥信 (带长时标 CP56Time2a)
    M_DP_TB_1 = 31   # 双点遥信 (带长时标)
    M_ST_TB_1 = 32   # 步位信息 (带长时标)
    M_ME_TD_1 = 34   # 归一化遥测 (带长时标)
    M_ME_TE_1 = 35   # 标度化遥测 (带长时标)
    M_ME_TF_1 = 36   # 短浮点遥测 (带长时标)
    M_IT_TB_1 = 37   # 累计量 (带长时标)
    M_EP_TD_1 = 38   # 继电保护事件 (带长时标)

    # 控制方向 (Control direction) — 控制中心 → 站
    C_SC_NA_1 = 45   # 单点遥控
    C_DC_NA_1 = 46   # 双点遥控
    C_RC_NA_1 = 47   # 升降调节
    C_SE_NA_1 = 48   # 归一化遥调
    C_SE_NB_1 = 49   # 标度化遥调
    C_SE_NC_1 = 50   # 短浮点遥调
    C_SC_TA_1 = 58   # 单点遥控 (带长时标)
    C_DC_TA_1 = 59   # 双点遥控 (带长时标)

    # 系统命令
    C_IC_NA_1 = 100  # 总召唤
    C_CI_NA_1 = 101  # 累计量召唤
    C_RD_NA_1 = 102  # 读命令
    C_CS_NA_1 = 103  # 时钟同步
    C_RP_NA_1 = 105  # 复位进程
    C_TS_TA_1 = 107  # 带时标测试

    # 文件传输
    F_FR_NA_1 = 120  # 文件就绪
    F_SR_NA_1 = 121  # 节就绪
    F_SC_NA_1 = 122  # 召唤目录/选择文件
    F_LS_NA_1 = 123  # 最后一节/最后一段
    F_AF_NA_1 = 124  # 确认文件/确认节
    F_SG_NA_1 = 125  # 段
    F_DR_TA_1 = 126  # 目录


class CauseOfTransmission(IntEnum):
    """传输原因 (IEC 60870-5-101)"""
    PERIODIC = 1       # 周期/循环
    BACKGROUND = 2     # 背景扫描
    SPONTANEOUS = 3    # 突发 (变化上送)
    INITIALIZED = 4    # 初始化
    REQUEST = 5        # 请求/被请求
    ACTIVATION = 6     # 激活
    ACTIVATION_CON = 7 # 激活确认
    DEACTIVATION = 8   # 停止激活
    DEACTIVATION_CON = 9  # 停止激活确认
    ACTIVATION_TERM = 10  # 激活终止
    INTERROGATED = 20  # 响应总召唤


# ---------------------------------------------------------------------------
# D5000 扩展模型
# ---------------------------------------------------------------------------

class D5000MeasurementPoint(BaseModel):
    """D5000 量测点扩展信息

    包含 D5000 系统特有的量测点属性。
    """
    point_id: int
    name: str = ""
    ioa: int = 0           # Information Object Address (信息体地址)
    asdu_type: ASDUTypeId = ASDUTypeId.M_ME_NC_1
    station_id: int = 0    # 厂站编号
    device_id: str = ""    # 设备编号
    factor: float = 1.0    # 变比/系数
    offset: float = 0.0    # 零漂
    dead_band: float = 0.0 # 死区
    unit: str = ""
    description: str = ""


class D5000SOEEvent(BaseModel):
    """D5000 SOE 事件记录 (Sequence of Events)"""
    event_id: str = ""
    timestamp_ms: int = 0     # 毫秒级时标
    station_id: int = 0
    station_name: str = ""
    device_name: str = ""
    ioa: int = 0
    asdu_type: ASDUTypeId = ASDUTypeId.M_SP_TB_1
    cause: CauseOfTransmission = CauseOfTransmission.SPONTANEOUS
    value: int = 0
    quality_valid: bool = True
    description: str = ""


class D5000StationConfig(BaseModel):
    """D5000 厂站配置"""
    station_id: int
    station_name: str
    common_address: int        # ASDU 公共地址 (CA)
    ip_primary: str = ""       # 主站 IP
    ip_backup: str = ""        # 备站 IP
    port: int = 2404           # IEC 104 默认端口
    k: int = 12                # 未确认 I 帧上限
    w: int = 8                 # 确认等待 I 帧数
    t1: int = 15               # 发送后确认超时 (秒)
    t2: int = 10               # 收到后确认超时 (秒)
    t3: int = 20               # 空闲超时 (秒)
    enabled: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
