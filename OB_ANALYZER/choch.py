"""Detecção de Change of Character (CHoCH)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .bos import BreakAnalysis, BreakDirection
from .config import AnalyzerConfig
from .structure import MarketStructure, Trend
from .candles import Candle


class ChochDirection(StrEnum):
    BULLISH = "comprador"
    BEARISH = "vendedor"


@dataclass(frozen=True, slots=True)
class ChochAnalysis:
    direction: ChochDirection | None
    description: str

    @property
    def found(self) -> bool:
        return self.direction is not None


def detect_choch(
    candles: list[Candle],
    structure: MarketStructure,
    bos: BreakAnalysis,
    config: AnalyzerConfig,
) -> ChochAnalysis:
    """Marca CHoCH apenas quando o rompimento contraria o regime anterior."""
    del candles, config
    if bos.direction is BreakDirection.BULLISH and structure.trend is Trend.BEARISH:
        return ChochAnalysis(ChochDirection.BULLISH, "rompimento comprador contra estrutura baixista")
    if bos.direction is BreakDirection.BEARISH and structure.trend is Trend.BULLISH:
        return ChochAnalysis(ChochDirection.BEARISH, "rompimento vendedor contra estrutura altista")
    if structure.changed:
        if structure.trend is Trend.BULLISH:
            return ChochAnalysis(ChochDirection.BULLISH, "sequência estrutural sugere mudança para alta")
        if structure.trend is Trend.BEARISH:
            return ChochAnalysis(ChochDirection.BEARISH, "sequência estrutural sugere mudança para baixa")
    return ChochAnalysis(None, "não houve evidência suficiente de mudança de caráter")