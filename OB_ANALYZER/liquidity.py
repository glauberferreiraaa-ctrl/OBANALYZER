"""Detecção de equal highs/lows e possíveis sweeps técnicos."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .candles import Candle, average_true_range
from .config import AnalyzerConfig
from .structure import MarketStructure, SwingKind


class LiquiditySide(StrEnum):
    ABOVE = "acima"
    BELOW = "abaixo"


@dataclass(frozen=True, slots=True)
class LiquidityPool:
    side: LiquiditySide
    level: float
    tolerance: float
    points: tuple[int, ...]

    def was_swept(self, candle: Candle) -> bool:
        if self.side is LiquiditySide.ABOVE:
            return candle.high > self.level + self.tolerance and candle.close < self.level
        return candle.low < self.level - self.tolerance and candle.close > self.level


@dataclass(frozen=True, slots=True)
class LiquidityAnalysis:
    equal_highs: tuple[LiquidityPool, ...]
    equal_lows: tuple[LiquidityPool, ...]
    sweep: LiquiditySide | None
    swept_pool: LiquidityPool | None


def _pools(
    points: list[tuple[int, float]],
    side: LiquiditySide,
    tolerance: float,
    minimum_points: int,
) -> list[LiquidityPool]:
    pools: list[list[tuple[int, float]]] = []
    for index, price in sorted(points, key=lambda item: item[1]):
        group = next(
            (group for group in pools if abs(price - sum(p for _, p in group) / len(group)) <= tolerance),
            None,
        )
        if group is None:
            pools.append([(index, price)])
        else:
            group.append((index, price))
    return [
        LiquidityPool(side, sum(price for _, price in group) / len(group), tolerance, tuple(index for index, _ in group))
        for group in pools
        if len(group) >= minimum_points
    ]


def analyze_liquidity(
    candles: list[Candle],
    structure: MarketStructure,
    config: AnalyzerConfig,
) -> LiquidityAnalysis:
    """Agrupa máximas/mínimas semelhantes e verifica sweep no candle final."""
    atr = average_true_range(candles, config.atr_period)
    tolerance = max(
        candles[-1].close * config.liquidity_tolerance_percent,
        atr * config.liquidity_tolerance_atr,
    )
    highs = [(swing.index, swing.price) for swing in structure.swings if swing.kind is SwingKind.HIGH]
    lows = [(swing.index, swing.price) for swing in structure.swings if swing.kind is SwingKind.LOW]
    equal_highs = _pools(highs, LiquiditySide.ABOVE, tolerance, config.minimum_equal_points)
    equal_lows = _pools(lows, LiquiditySide.BELOW, tolerance, config.minimum_equal_points)
    latest = candles[-1]
    swept_pool = next((pool for pool in (*equal_highs, *equal_lows) if pool.was_swept(latest)), None)
    return LiquidityAnalysis(
        tuple(equal_highs),
        tuple(equal_lows),
        swept_pool.side if swept_pool else None,
        swept_pool,
    )