"""GIS 坐标转换工具

实现 WGS84 与 CGCS2000 之间的坐标转换。

注: CGCS2000 与 WGS84 的椭球参数非常接近 (差异在厘米级)，
对于电力系统应用场景，两者在经纬度层面可视为等价。
主要差异在于投影坐标 (高斯-克吕格) 和参考框架的微小偏移。

本模块提供:
1. WGS84 <-> CGCS2000 经纬度的直接映射 (对工程应用精度足够)
2. 经纬度 <-> 高斯-克吕格投影 (3度带/6度带) 的正反算
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# Ellipsoid Parameters
# ---------------------------------------------------------------------------

# CGCS2000 / GRS80 椭球参数 (与 WGS84 的差异在 0.1mm 级别)
_A = 6378137.0               # 长半轴 (m)
_F = 1.0 / 298.257222101     # 扁率
_B = _A * (1 - _F)           # 短半轴
_E2 = 2 * _F - _F ** 2       # 第一偏心率平方
_EP2 = _E2 / (1 - _E2)       # 第二偏心率平方


@dataclass
class GeoPoint:
    """地理坐标点"""
    longitude: float  # 经度 (度)
    latitude: float   # 纬度 (度)
    altitude: float = 0.0


@dataclass
class ProjectedPoint:
    """投影坐标点 (高斯-克吕格)"""
    x: float          # 横坐标 (m), 含 500000 偏移
    y: float          # 纵坐标 (m)
    zone: int = 0     # 带号


class GISConverter:
    """GIS 坐标转换器

    Usage::

        converter = GISConverter()

        # WGS84 -> CGCS2000 (工程应用中等价)
        cgcs = converter.wgs84_to_cgcs2000(116.3975, 39.9087)

        # 经纬度 -> 高斯-克吕格投影 (3度带)
        proj = converter.to_gauss_krueger(116.3975, 39.9087, zone_width=3)

        # 高斯-克吕格投影 -> 经纬度
        geo = converter.from_gauss_krueger(proj.x, proj.y, proj.zone, zone_width=3)
    """

    @staticmethod
    def wgs84_to_cgcs2000(
        longitude: float,
        latitude: float,
        altitude: float = 0.0,
    ) -> GeoPoint:
        """WGS84 -> CGCS2000

        对于电力系统工程应用，WGS84 和 CGCS2000 经纬度
        差异小于 1cm，可直接映射。
        """
        return GeoPoint(
            longitude=longitude,
            latitude=latitude,
            altitude=altitude,
        )

    @staticmethod
    def cgcs2000_to_wgs84(
        longitude: float,
        latitude: float,
        altitude: float = 0.0,
    ) -> GeoPoint:
        """CGCS2000 -> WGS84"""
        return GeoPoint(
            longitude=longitude,
            latitude=latitude,
            altitude=altitude,
        )

    @staticmethod
    def to_gauss_krueger(
        longitude: float,
        latitude: float,
        zone_width: int = 3,
    ) -> ProjectedPoint:
        """经纬度 -> 高斯-克吕格投影正算

        Args:
            longitude: 经度 (度)
            latitude: 纬度 (度)
            zone_width: 带宽 (3 或 6 度)

        Returns:
            投影坐标 (含 500000m 东偏移)
        """
        # 计算带号和中央子午线
        if zone_width == 6:
            zone = int(longitude / 6) + 1
            central_meridian = zone * 6 - 3
        else:  # 3 度带
            zone = int((longitude - 1.5) / 3) + 1
            central_meridian = zone * 3

        # 转弧度
        lat_rad = math.radians(latitude)
        dl = math.radians(longitude - central_meridian)

        sin_lat = math.sin(lat_rad)
        cos_lat = math.cos(lat_rad)
        tan_lat = math.tan(lat_rad)

        # 辅助量 (Snyder notation: T = tan^2, C = e'^2*cos^2)
        T = tan_lat ** 2
        C = _EP2 * cos_lat ** 2
        N = _A / math.sqrt(1 - _E2 * sin_lat ** 2)

        # 子午线弧长
        m0 = _A * (
            (1 - _E2 / 4 - 3 * _E2 ** 2 / 64 - 5 * _E2 ** 3 / 256) * lat_rad
            - (3 * _E2 / 8 + 3 * _E2 ** 2 / 32 + 45 * _E2 ** 3 / 1024)
            * math.sin(2 * lat_rad)
            + (15 * _E2 ** 2 / 256 + 45 * _E2 ** 3 / 1024)
            * math.sin(4 * lat_rad)
            - (35 * _E2 ** 3 / 3072) * math.sin(6 * lat_rad)
        )

        # 投影坐标 (Snyder, USGS PP 1395, equations 8-9 to 8-15)
        A = dl * cos_lat
        A2 = A ** 2

        x = m0 + N * tan_lat * (
            A2 / 2
            + (5 - T + 9 * C + 4 * C ** 2) * A2 ** 2 / 24
            + (61 - 58 * T + T ** 2 + 600 * C - 330 * _EP2) * A2 ** 3 / 720
        )
        y = N * (
            A
            + (1 - T + C) * A ** 3 / 6
            + (5 - 18 * T + T ** 2 + 72 * C - 58 * _EP2) * A ** 5 / 120
        )

        # 加东偏移 500000m
        y += 500000.0

        return ProjectedPoint(x=x, y=y, zone=zone)

    @staticmethod
    def from_gauss_krueger(
        x: float,
        y: float,
        zone: int,
        zone_width: int = 3,
    ) -> GeoPoint:
        """高斯-克吕格投影 -> 经纬度 (反算)

        Args:
            x: 纵坐标 (m)
            y: 横坐标 (m, 含 500000m 偏移)
            zone: 带号
            zone_width: 带宽 (3 或 6 度)

        Returns:
            经纬度坐标
        """
        # 中央子午线
        if zone_width == 6:
            central_meridian = zone * 6 - 3
        else:
            central_meridian = zone * 3

        # 去东偏移
        y0 = y - 500000.0

        # 底点纬度 (迭代法)
        mf = x
        lat_f = mf / (_A * (1 - _E2 / 4 - 3 * _E2 ** 2 / 64))

        for _ in range(10):
            m0 = _A * (
                (1 - _E2 / 4 - 3 * _E2 ** 2 / 64 - 5 * _E2 ** 3 / 256) * lat_f
                - (3 * _E2 / 8 + 3 * _E2 ** 2 / 32 + 45 * _E2 ** 3 / 1024)
                * math.sin(2 * lat_f)
                + (15 * _E2 ** 2 / 256 + 45 * _E2 ** 3 / 1024)
                * math.sin(4 * lat_f)
                - (35 * _E2 ** 3 / 3072) * math.sin(6 * lat_f)
            )
            # M = a*(1-e2) / (1-e2*sin^2(lat))^1.5 (子午线曲率半径)
            sin2 = math.sin(lat_f) ** 2
            m_radius = _A * (1 - _E2) / (1 - _E2 * sin2) ** 1.5
            lat_f += (mf - m0) / m_radius

        sin_f = math.sin(lat_f)
        cos_f = math.cos(lat_f)
        tan_f = math.tan(lat_f)
        tf2 = tan_f ** 2

        # 底点处的曲率半径
        nf = _A / math.sqrt(1 - _E2 * sin_f ** 2)                  # 卯酉圈曲率半径
        mf = _A * (1 - _E2) / (1 - _E2 * sin_f ** 2) ** 1.5       # 子午线曲率半径
        n2f = _EP2 * cos_f ** 2

        # Snyder notation at footpoint
        Cf = _EP2 * cos_f ** 2
        Tf = tf2
        D = y0 / nf

        # 纬度反算 (Snyder eq. 8-17)
        latitude = lat_f - (nf * tan_f / mf) * (
            D ** 2 / 2
            - (5 + 3 * Tf + 10 * Cf - 4 * Cf ** 2 - 9 * _EP2) * D ** 4 / 24
            + (61 + 90 * Tf + 298 * Cf + 45 * Tf ** 2
               - 252 * _EP2 - 3 * Cf ** 2) * D ** 6 / 720
        )

        # 经度反算 (Snyder eq. 8-18)
        longitude = (1 / cos_f) * (
            D
            - (1 + 2 * Tf + Cf) * D ** 3 / 6
            + (5 - 2 * Cf + 28 * Tf - 3 * Cf ** 2
               + 8 * _EP2 + 24 * Tf ** 2) * D ** 5 / 120
        )

        return GeoPoint(
            longitude=central_meridian + math.degrees(longitude),
            latitude=math.degrees(latitude),
        )

    @staticmethod
    def distance_m(p1: GeoPoint, p2: GeoPoint) -> float:
        """计算两点间球面距离 (Haversine 公式, 米)"""
        lat1 = math.radians(p1.latitude)
        lat2 = math.radians(p2.latitude)
        dlat = lat2 - lat1
        dlon = math.radians(p2.longitude - p1.longitude)

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return _A * c
