"""Regras mensuráveis para pavios, rejeição e força dos candles."""

from __future__ import annotations

from dataclasses import dataclass

from .candles import Candle
from .config import AnalyzerConfig


@dataclass(frozen=True, slots=True)
class CandleAnalysis:
    body: float
    upper_wick: float
    lower_wick: float
    range_size: float
    body_ratio: float
    close_location: float
    bullish_rejection: bool
    bearish_rejection: bool
    strong_bullish: bool
    strong_bearish: bool


def analyze_candle(candle: Candle, config: AnalyzerConfig) -> CandleAnalysis:
    """Transforma proporções visuais em flags configuráveis."""
    candle_range = max(candle.range_size, 1e-12)
    body = candle.body_size
    body_for_ratio = max(body, candle_range * 0.01, 1e-12)
    close_location = (candle.close - candle.low) / candle_range
    bullish_rejection = (
        candle.lower_wick >= body_for_ratio * config.rejection_wick_body_ratio
        and candle.lower_wick / candle_range >= config.rejection_wick_range_ratio
        and close_location >= 0.5
    )
    bearish_rejection = (
        candle.upper_wick >= body_for_ratio * config.rejection_wick_body_ratio
        and candle.upper_wick / candle_range >= config.rejection_wick_range_ratio
        and close_location <= 0.5
    )
    body_ratio = body / candle_range
    strong_bullish = (
        candle.is_bullish
        and body_ratio >= config.strong_body_range_ratio
        and close_location >= config.strong_close_location
    )
    strong_bearish = (
        candle.is_bearish
        and body_ratio >= config.strong_body_range_ratio
        and close_location <= 1 - config.strong_close_location
    )
    return CandleAnalysis(
        body,
        candle.upper_wick,
        candle.lower_wick,
        candle_range,
        body_ratio,
        close_location,
        bullish_rejection,
        bearish_rejection,
        strong_bullish,
        strong_bearish,
    )