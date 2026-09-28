"""Detecção de retorno a uma zona rompida."""

from __future__ import annotations

from dataclasses import dataclass

from .bos import BreakAnalysis, BreakDirection
from .candles import Candle
from .candle_patterns import CandleAnalysis
from .config import AnalyzerConfig


@dataclass(frozen=True, slots=True)
class PullbackAnalysis:
    found: bool
    direction: BreakDirection | None
    description: str


def detect_pullback(
    candles: list[Candle],
    bos: BreakAnalysis,
    candle_analysis: CandleAnalysis,
    config: AnalyzerConfig,
) -> PullbackAnalysis:
    """Procura retorno após um rompimento, seguido de reação na mesma direção."""
    if not bos.found or bos.index is None or bos.level is None or bos.index == 0:
        return PullbackAnalysis(False, None, "não existe rompimento confirmado para testar")
    if bos.index >= len(candles) - 1:
        return PullbackAnalysis(False, bos.direction, "o rompimento é o candle atual; falta reteste")
    post_break = candles[bos.index + 1 :]
    tolerance = max(bos.level * config.zone_tolerance_percent, 1e-9)
    touched = any(
        candle.low <= bos.level + tolerance if bos.direction is BreakDirection.BULLISH
        else candle.high >= bos.level - tolerance
        for candle in post_break
    )
    reaction = (
        candle_analysis.strong_bullish or candle_analysis.bullish_rejection
        if bos.direction is BreakDirection.BULLISH
        else candle_analysis.strong_bearish or candle_analysis.bearish_rejection
    )
    if touched and reaction:
        return PullbackAnalysis(True, bos.direction, "retorno à região rompida seguido de reação")
    return PullbackAnalysis(False, bos.direction, "não houve retorno e reação confirmados")