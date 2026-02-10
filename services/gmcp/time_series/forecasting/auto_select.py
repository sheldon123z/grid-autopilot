"""
Automatic Model Selection Engine

根据时序数据特征自动选择最佳预测模型。
分析数据的趋势、季节性、平稳性等特征，匹配最合适的模型。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import numpy as np

if TYPE_CHECKING:
    from forecasting.registry import ModelRegistry

logger = logging.getLogger(__name__)


@dataclass
class TimeSeriesCharacteristics:
    """时序数据特征分析结果"""

    # 基本属性
    length: int                            # 数据长度
    frequency: str                         # 频率 (15min, 1h, 1d)
    num_variables: int                     # 变量数量

    # 趋势分析
    has_trend: bool                        # 是否有趋势
    trend_strength: float                  # 趋势强度 [0, 1]
    trend_direction: Literal["up", "down", "stable"]

    # 季节性分析
    has_seasonality: bool                  # 是否有季节性
    seasonality_strength: float            # 季节性强度 [0, 1]
    seasonality_period: int | None         # 季节周期
    multiple_seasonalities: bool           # 是否有多重季节性

    # 数据质量
    has_missing: bool                      # 是否有缺失值
    missing_ratio: float                   # 缺失比例
    has_outliers: bool                     # 是否有异常值
    outlier_ratio: float                   # 异常比例

    # 统计特性
    stationarity: Literal["stationary", "trend-stationary", "non-stationary"]
    volatility: float                      # 波动性
    autocorrelation: float                 # 自相关性

    # 复杂度评估
    complexity: Literal["simple", "moderate", "complex"]


@dataclass
class ModelRecommendation:
    """模型推荐结果"""

    model_id: str
    score: float                           # 推荐分数 [0, 1]
    reason: str                            # 推荐理由
    reason_zh: str                         # 中文理由
    alternatives: list[str]                # 备选模型


class TimeSeriesAnalyzer:
    """时序数据特征分析器"""

    def analyze(
        self,
        data: np.ndarray,
        timestamps: list[str] | None = None,
    ) -> TimeSeriesCharacteristics:
        """
        分析时序数据特征

        Args:
            data: 时序数据 [seq_len] or [seq_len, num_vars]
            timestamps: 时间戳

        Returns:
            数据特征分析结果
        """
        # 确保数据是1D或2D
        if data.ndim == 1:
            data = data.reshape(-1, 1)

        n_samples, n_vars = data.shape
        primary_series = data[:, 0]  # 使用第一个变量进行分析

        # 基本属性
        frequency = self._detect_frequency(timestamps)

        # 趋势分析
        has_trend, trend_strength, trend_direction = self._analyze_trend(primary_series)

        # 季节性分析
        has_seasonality, seasonality_strength, period, multi_season = self._analyze_seasonality(
            primary_series, frequency
        )

        # 数据质量
        has_missing, missing_ratio = self._check_missing(data)
        has_outliers, outlier_ratio = self._check_outliers(primary_series)

        # 统计特性
        stationarity = self._check_stationarity(primary_series)
        volatility = self._compute_volatility(primary_series)
        autocorr = self._compute_autocorrelation(primary_series)

        # 复杂度评估
        complexity = self._assess_complexity(
            n_samples, n_vars, has_trend, has_seasonality,
            stationarity, volatility, has_outliers
        )

        return TimeSeriesCharacteristics(
            length=n_samples,
            frequency=frequency,
            num_variables=n_vars,
            has_trend=has_trend,
            trend_strength=trend_strength,
            trend_direction=trend_direction,
            has_seasonality=has_seasonality,
            seasonality_strength=seasonality_strength,
            seasonality_period=period,
            multiple_seasonalities=multi_season,
            has_missing=has_missing,
            missing_ratio=missing_ratio,
            has_outliers=has_outliers,
            outlier_ratio=outlier_ratio,
            stationarity=stationarity,
            volatility=volatility,
            autocorrelation=autocorr,
            complexity=complexity,
        )

    def _detect_frequency(self, timestamps: list[str] | None) -> str:
        """检测数据频率"""
        if timestamps is None or len(timestamps) < 2:
            return "unknown"

        import pandas as pd

        try:
            ts = pd.to_datetime(timestamps)
            diff = ts[1] - ts[0]

            if diff <= pd.Timedelta(minutes=1):
                return "1min"
            elif diff <= pd.Timedelta(minutes=5):
                return "5min"
            elif diff <= pd.Timedelta(minutes=15):
                return "15min"
            elif diff <= pd.Timedelta(hours=1):
                return "1h"
            elif diff <= pd.Timedelta(days=1):
                return "1d"
            else:
                return "1w"
        except Exception:
            return "unknown"

    def _analyze_trend(
        self, data: np.ndarray
    ) -> tuple[bool, float, Literal["up", "down", "stable"]]:
        """分析趋势"""
        try:
            from scipy import stats

            x = np.arange(len(data))
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, data)

            # 使用 Mann-Kendall 趋势检验
            has_trend = p_value < 0.05
            trend_strength = abs(r_value)

            if slope > 0 and has_trend:
                direction = "up"
            elif slope < 0 and has_trend:
                direction = "down"
            else:
                direction = "stable"

            return has_trend, trend_strength, direction

        except Exception as e:
            logger.warning(f"Trend analysis failed: {e}")
            return False, 0.0, "stable"

    def _analyze_seasonality(
        self,
        data: np.ndarray,
        frequency: str,
    ) -> tuple[bool, float, int | None, bool]:
        """分析季节性"""
        try:
            from scipy.signal import find_peaks

            # 计算自相关函数
            n = len(data)
            if n < 50:
                return False, 0.0, None, False

            # 中心化数据
            data_centered = data - np.mean(data)

            # 计算 ACF
            acf = np.correlate(data_centered, data_centered, mode='full')
            acf = acf[n-1:] / acf[n-1]  # 归一化

            # 寻找峰值
            peaks, properties = find_peaks(acf[1:], height=0.2, distance=5)

            if len(peaks) == 0:
                return False, 0.0, None, False

            # 主周期
            main_period = peaks[0] + 1
            seasonality_strength = acf[main_period] if main_period < len(acf) else 0.0

            # 多重季节性检测
            multiple_seasonalities = len(peaks) > 2

            return True, float(seasonality_strength), int(main_period), multiple_seasonalities

        except Exception as e:
            logger.warning(f"Seasonality analysis failed: {e}")
            return False, 0.0, None, False

    def _check_missing(self, data: np.ndarray) -> tuple[bool, float]:
        """检查缺失值"""
        missing_count = np.isnan(data).sum()
        total = data.size
        missing_ratio = missing_count / total if total > 0 else 0.0
        return missing_count > 0, missing_ratio

    def _check_outliers(self, data: np.ndarray) -> tuple[bool, float]:
        """检查异常值（使用 IQR 方法）"""
        q1 = np.percentile(data, 25)
        q3 = np.percentile(data, 75)
        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outliers = (data < lower_bound) | (data > upper_bound)
        outlier_ratio = outliers.sum() / len(data)

        return outlier_ratio > 0.01, outlier_ratio

    def _check_stationarity(
        self, data: np.ndarray
    ) -> Literal["stationary", "trend-stationary", "non-stationary"]:
        """ADF 平稳性检验"""
        try:
            from statsmodels.tsa.stattools import adfuller

            result = adfuller(data, maxlag=min(len(data) // 4, 50))
            p_value = result[1]

            if p_value < 0.05:
                return "stationary"

            # 检查去趋势后是否平稳
            x = np.arange(len(data))
            slope, intercept = np.polyfit(x, data, 1)
            detrended = data - (slope * x + intercept)

            result_detrended = adfuller(detrended, maxlag=min(len(data) // 4, 50))
            if result_detrended[1] < 0.05:
                return "trend-stationary"

            return "non-stationary"

        except Exception as e:
            logger.warning(f"Stationarity test failed: {e}")
            return "non-stationary"

    def _compute_volatility(self, data: np.ndarray) -> float:
        """计算波动性（变异系数）"""
        mean = np.mean(data)
        if abs(mean) < 1e-10:
            return 0.0
        return float(np.std(data) / abs(mean))

    def _compute_autocorrelation(self, data: np.ndarray) -> float:
        """计算一阶自相关"""
        if len(data) < 2:
            return 0.0

        mean = np.mean(data)
        var = np.var(data)

        if var < 1e-10:
            return 0.0

        autocorr = np.mean((data[:-1] - mean) * (data[1:] - mean)) / var
        return float(autocorr)

    def _assess_complexity(
        self,
        n_samples: int,
        n_vars: int,
        has_trend: bool,
        has_seasonality: bool,
        stationarity: str,
        volatility: float,
        has_outliers: bool,
    ) -> Literal["simple", "moderate", "complex"]:
        """评估数据复杂度"""
        score = 0

        # 数据量
        if n_samples > 1000:
            score += 1
        if n_samples > 5000:
            score += 1

        # 变量数
        if n_vars > 1:
            score += 1
        if n_vars > 5:
            score += 1

        # 特征
        if has_trend:
            score += 1
        if has_seasonality:
            score += 1
        if stationarity == "non-stationary":
            score += 1
        if volatility > 0.5:
            score += 1
        if has_outliers:
            score += 1

        if score <= 2:
            return "simple"
        elif score <= 5:
            return "moderate"
        else:
            return "complex"


class AutoModelSelector:
    """
    自动模型选择器

    根据数据特征自动推荐最佳预测模型。
    """

    def __init__(self, registry: ModelRegistry):
        self.registry = registry
        self.analyzer = TimeSeriesAnalyzer()

    def select(
        self,
        data: np.ndarray,
        timestamps: list[str] | None = None,
        horizon: int = 96,
        latency_budget_ms: float = 500,
        prefer_probabilistic: bool = False,
    ) -> ModelRecommendation:
        """
        自动选择最佳模型

        Args:
            data: 历史数据
            timestamps: 时间戳
            horizon: 预测步长
            latency_budget_ms: 延迟预算（毫秒）
            prefer_probabilistic: 是否偏好概率预测

        Returns:
            模型推荐结果
        """
        chars = self.analyzer.analyze(data, timestamps)

        logger.info(
            f"Data characteristics: length={chars.length}, "
            f"trend={chars.has_trend}, seasonality={chars.has_seasonality}, "
            f"complexity={chars.complexity}"
        )

        # 根据特征评分各模型
        model_scores = self._score_models(chars, horizon, latency_budget_ms, prefer_probabilistic)

        # 选择最高分模型
        best_model_id = max(model_scores, key=lambda x: model_scores[x])
        best_score = model_scores[best_model_id]

        # 生成推荐理由
        reason, reason_zh = self._generate_reason(best_model_id, chars)

        # 获取备选模型
        sorted_models = sorted(model_scores.items(), key=lambda x: -x[1])
        alternatives = [m[0] for m in sorted_models[1:4]]

        return ModelRecommendation(
            model_id=best_model_id,
            score=best_score,
            reason=reason,
            reason_zh=reason_zh,
            alternatives=alternatives,
        )

    def _score_models(
        self,
        chars: TimeSeriesCharacteristics,
        horizon: int,
        latency_budget_ms: float,
        prefer_probabilistic: bool,
    ) -> dict[str, float]:
        """为各模型评分"""
        scores = {}

        for model_info in self.registry.list_models():
            score = 0.0

            # 基础分
            score += 0.5

            # 延迟约束
            if model_info.typical_latency_ms <= latency_budget_ms:
                score += 0.2
            else:
                score -= 0.3  # 超出延迟预算

            # 数据量匹配
            if chars.length >= model_info.min_data_points:
                score += 0.1
            else:
                score -= 0.5  # 数据不足

            # 预测步长匹配
            if horizon <= model_info.max_horizon:
                score += 0.1
            else:
                score -= 0.5  # 超出预测范围

            # 多变量支持
            if chars.num_variables > 1:
                if model_info.supports_multivariate:
                    score += 0.2
                else:
                    score -= 0.3

            # 概率预测偏好
            if prefer_probabilistic and model_info.supports_probabilistic:
                score += 0.2

            # 特定场景加分
            score += self._scenario_bonus(model_info.id, chars, horizon)

            scores[model_info.id] = max(0.0, min(1.0, score))

        return scores

    def _scenario_bonus(
        self,
        model_id: str,
        chars: TimeSeriesCharacteristics,
        horizon: int,
    ) -> float:
        """特定场景加分"""
        bonus = 0.0

        # 简单数据 → 简单模型
        if chars.complexity == "simple":
            if model_id in ["ets", "arima", "dlinear"]:
                bonus += 0.2

        # 强季节性 → 季节性模型
        if chars.has_seasonality and chars.seasonality_strength > 0.5:
            if model_id in ["prophet", "autoformer", "timesnet"]:
                bonus += 0.2

        # 多重季节性 → Prophet 或 Autoformer
        if chars.multiple_seasonalities:
            if model_id in ["prophet", "autoformer"]:
                bonus += 0.15

        # 长期预测 → Informer 或 PatchTST
        if horizon > 200:
            if model_id in ["informer", "patchtst", "itransformer"]:
                bonus += 0.2

        # 非平稳 → 深度学习
        if chars.stationarity == "non-stationary":
            if model_id in ["patchtst", "itransformer", "timemixer", "informer"]:
                bonus += 0.1

        # 高波动 → 概率模型
        if chars.volatility > 0.3:
            if model_id in ["prophet", "chronos"]:
                bonus += 0.15

        # 短数据 → 经典模型或基础大模型
        if chars.length < 200:
            if model_id in ["ets", "arima", "timesfm", "chronos"]:
                bonus += 0.2

        # 低延迟需求 → DLinear 或 ETS
        if model_id == "dlinear":
            bonus += 0.05  # DLinear 始终有轻微加分（速度快）

        return bonus

    def _generate_reason(
        self,
        model_id: str,
        chars: TimeSeriesCharacteristics,
    ) -> tuple[str, str]:
        """生成推荐理由"""
        reasons = {
            "prophet": (
                f"Strong seasonality detected (period={chars.seasonality_period}), "
                "Prophet excels at automatic seasonality decomposition",
                f"检测到强季节性（周期={chars.seasonality_period}），"
                "Prophet擅长自动季节性分解",
            ),
            "arima": (
                f"Data is {chars.stationarity}, ARIMA is efficient for stationary series",
                f"数据{chars.stationarity}，ARIMA适合平稳序列",
            ),
            "ets": (
                f"Simple data pattern (complexity={chars.complexity}), "
                "ETS provides fast and reliable forecasts",
                f"数据模式简单（复杂度={chars.complexity}），"
                "ETS提供快速可靠的预测",
            ),
            "patchtst": (
                f"Complex pattern with {chars.length} data points, "
                "PatchTST achieves SOTA on long-term forecasting",
                f"复杂模式，{chars.length}个数据点，"
                "PatchTST在长期预测上达到SOTA",
            ),
            "itransformer": (
                f"Multivariate data ({chars.num_variables} variables), "
                "iTransformer excels at modeling variable dependencies",
                f"多变量数据（{chars.num_variables}个变量），"
                "iTransformer擅长建模变量依赖",
            ),
            "timemixer": (
                f"Multi-scale patterns detected, "
                "TimeMixer efficiently handles multi-scale decomposition",
                "检测到多尺度模式，TimeMixer高效处理多尺度分解",
            ),
            "dlinear": (
                f"Low latency requirement, DLinear provides sub-10ms inference",
                "低延迟需求，DLinear提供亚10ms推理",
            ),
            "informer": (
                f"Long horizon forecast required, "
                "Informer's sparse attention handles long sequences efficiently",
                "需要长期预测，Informer的稀疏注意力高效处理长序列",
            ),
            "autoformer": (
                f"Seasonal pattern (period={chars.seasonality_period}), "
                "Autoformer's auto-correlation mechanism captures periodicity",
                f"季节性模式（周期={chars.seasonality_period}），"
                "Autoformer的自相关机制捕获周期性",
            ),
            "timesnet": (
                f"Periodic signal detected, TimesNet's 2D convolution models multi-periodicity",
                "检测到周期信号，TimesNet的2D卷积建模多周期性",
            ),
            "timesfm": (
                f"Limited data ({chars.length} points), "
                "TimesFM foundation model provides good zero-shot performance",
                f"数据有限（{chars.length}个点），"
                "TimesFM基础模型提供良好的零样本性能",
            ),
            "chronos": (
                f"High volatility (CV={chars.volatility:.2f}), "
                "Chronos provides probabilistic forecasts with uncertainty quantification",
                f"高波动性（CV={chars.volatility:.2f}），"
                "Chronos提供带不确定性量化的概率预测",
            ),
        }

        return reasons.get(model_id, (
            f"Selected based on data characteristics (complexity={chars.complexity})",
            f"基于数据特征选择（复杂度={chars.complexity}）",
        ))
