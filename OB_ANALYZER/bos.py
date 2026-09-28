"""Detecção de Break of Structure (BOS)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .candles import Candle, average_true_range
from .config import AnalyzerConfig
from .structure import MarketStructure, SwingKind, Trend, recent_swing


class BreakDirection(StrEnum):
    BULLISH = "comprador"
    BEARISH = "vendedor"


@dataclass(frozen=True, slots=True)
class BreakAnalysis:
    """Rompimento confirmado pelo fechamento do candle final."""

    direction: BreakDirection | None
    level: float | None
    index: int | None
    continuation: bool
    description: str

    @property
    def found(self) -> bool:
        return self.direction is not None


def detect_bos(candles: list[Candle], structure: MarketStructure, config: AnalyzerConfig) -> BreakAnalysis:
    """Considera BOS quando um fechamento recente rompe estrutura confirmada."""
    atr = average_true_range(candles, config.atr_period)
    buffer = atr * config.break_buffer_atr
    first_index = max(1, len(candles) - config.lookback)
    latest: BreakAnalysis | None = None
    for index in range(first_index, len(candles)):
        highs = [swing for swing in structure.swings if swing.kind is SwingKind.HIGH and swing.index < index]
        lows = [swing for swing in structure.swings if swing.kind is SwingKind.LOW and swing.index < index]
        high = highs[-1] if highs else None
        low = lows[-1] if lows else None
        current = candles[index]
        if high and current.close > high.price + buffer:
            continuation = structure.trend is Trend.BULLISH
            latest = BreakAnalysis(
                BreakDirection.BULLISH,
                high.price,
                index,
                continuation,
                "fechamento acima da máxima estrutural" + (" em continuação" if continuation else ""),
            )
        elif low and current.close < low.price - buffer:
            continuation = structure.trend is Trend.BEARISH
            latest = BreakAnalysis(
                BreakDirection.BEARISH,
                low.price,
                index,
                continuation,
                "fechamento abaixo da mínima estrutural" + (" em continuação" if continuation else ""),
            )
        else:
            continue
    if latest is not None:
        return latest
    return BreakAnalysis(None, None, None, False, "nenhum fechamento rompeu a estrutura confirmada")