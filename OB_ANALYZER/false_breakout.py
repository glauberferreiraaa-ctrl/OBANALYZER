"""Detecção de falso rompimento de zonas."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .candles import Candle
from .support_resistance import PriceZone, ZoneKind


class FalseBreakDirection(StrEnum):
    BULLISH_REENTRY = "reentrada compradora"
    BEARISH_REENTRY = "reentrada vendedora"


@dataclass(frozen=True, slots=True)
class FalseBreakoutAnalysis:
    found: bool
    direction: FalseBreakDirection | None
    zone: PriceZone | None
    description: str


def detect_false_breakout(candle: Candle, zones: list[PriceZone]) -> FalseBreakoutAnalysis:
    """Detecta pavio além da zona com fechamento de volta para dentro dela."""
    for zone in zones:
        if zone.kind is ZoneKind.RESISTANCE and candle.high > zone.high and candle.close < zone.high:
            return FalseBreakoutAnalysis(
                True,
                FalseBreakDirection.BEARISH_REENTRY,
                zone,
                "máxima rompeu resistência, mas o fechamento retornou para dentro da zona",
            )
        if zone.kind is ZoneKind.SUPPORT and candle.low < zone.low and candle.close > zone.low:
            return FalseBreakoutAnalysis(
                True,
                FalseBreakDirection.BULLISH_REENTRY,
                zone,
                "mínima rompeu suporte, mas o fechamento retornou para dentro da zona",
            )
    return FalseBreakoutAnalysis(False, None, None, "nenhuma reentrada após rompimento foi encontrada")