"""Detecção de pivôs e estrutura de mercado."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .candles import Candle
from .config import AnalyzerConfig


class Trend(StrEnum):
    BULLISH = "alta"
    BEARISH = "baixa"
    RANGE = "lateral"
    UNKNOWN = "indefinida"


class SwingKind(StrEnum):
    HIGH = "high"
    LOW = "low"


class SwingLabel(StrEnum):
    HH = "HH"
    HL = "HL"
    LH = "LH"
    LL = "LL"


@dataclass(frozen=True, slots=True)
class SwingPoint:
    index: int
    price: float
    kind: SwingKind
    label: SwingLabel | None = None


@dataclass(frozen=True, slots=True)
class MarketStructure:
    swings: tuple[SwingPoint, ...]
    trend: Trend
    latest_labels: tuple[SwingLabel, ...]
    changed: bool

    @property
    def bullish_structure(self) -> bool:
        last_high = next(
            (swing for swing in reversed(self.swings) if swing.kind is SwingKind.HIGH and swing.label),
            None,
        )
        last_low = next(
            (swing for swing in reversed(self.swings) if swing.kind is SwingKind.LOW and swing.label),
            None,
        )
        return bool(last_high and last_low and last_high.label is SwingLabel.HH and last_low.label is SwingLabel.HL)

    @property
    def bearish_structure(self) -> bool:
        last_high = next(
            (swing for swing in reversed(self.swings) if swing.kind is SwingKind.HIGH and swing.label),
            None,
        )
        last_low = next(
            (swing for swing in reversed(self.swings) if swing.kind is SwingKind.LOW and swing.label),
            None,
        )
        return bool(last_high and last_low and last_high.label is SwingLabel.LH and last_low.label is SwingLabel.LL)


def find_swing_points(candles: list[Candle], config: AnalyzerConfig) -> list[SwingPoint]:
    """Encontra máximas e mínimas locais confirmadas por candles à esquerda/direita."""
    left, right = config.pivot_left, config.pivot_right
    if len(candles) < left + right + 1:
        return []
    swings: list[SwingPoint] = []
    for index in range(left, len(candles) - right):
        current = candles[index]
        left_window = candles[index - left : index]
        right_window = candles[index + 1 : index + right + 1]
        if all(current.high >= candle.high for candle in (*left_window, *right_window)):
            if any(current.high > candle.high for candle in (*left_window, *right_window)):
                swings.append(SwingPoint(index, current.high, SwingKind.HIGH))
        if all(current.low <= candle.low for candle in (*left_window, *right_window)):
            if any(current.low < candle.low for candle in (*left_window, *right_window)):
                swings.append(SwingPoint(index, current.low, SwingKind.LOW))
    return sorted(swings, key=lambda swing: swing.index)


def classify_structure(candles: list[Candle], config: AnalyzerConfig) -> MarketStructure:
    """Classifica pivôs como HH/HL/LH/LL e estima o regime atual."""
    raw_swings = find_swing_points(candles, config)
    last_high: float | None = None
    last_low: float | None = None
    labeled: list[SwingPoint] = []
    for swing in raw_swings:
        label: SwingLabel | None
        if swing.kind is SwingKind.HIGH:
            label = None if last_high is None else (
                SwingLabel.HH if swing.price > last_high else SwingLabel.LH
            )
            last_high = swing.price
        else:
            label = None if last_low is None else (
                SwingLabel.HL if swing.price > last_low else SwingLabel.LL
            )
            last_low = swing.price
        labeled.append(SwingPoint(swing.index, swing.price, swing.kind, label))

    labels = tuple(
        swing.label for swing in labeled[-min(config.lookback, len(labeled)) :] if swing.label
    )
    bullish = sum(label in {SwingLabel.HH, SwingLabel.HL} for label in labels)
    bearish = sum(label in {SwingLabel.LH, SwingLabel.LL} for label in labels)
    if bullish >= 2 and bullish >= bearish + 1:
        trend = Trend.BULLISH
    elif bearish >= 2 and bearish >= bullish + 1:
        trend = Trend.BEARISH
    elif labels:
        trend = Trend.RANGE
    else:
        trend = Trend.UNKNOWN

    changed = False
    if len(labels) >= 4:
        previous = labels[:-2]
        recent = labels[-2:]
        previous_bearish = previous.count(SwingLabel.LH) + previous.count(SwingLabel.LL)
        previous_bullish = previous.count(SwingLabel.HH) + previous.count(SwingLabel.HL)
        changed = (
            (previous_bearish > previous_bullish and SwingLabel.HH in recent)
            or (previous_bullish > previous_bearish and SwingLabel.LL in recent)
        )
    return MarketStructure(tuple(labeled), trend, labels, changed)


def recent_swing(structure: MarketStructure, kind: SwingKind) -> SwingPoint | None:
    """Retorna o pivô confirmado mais recente de um tipo."""
    for swing in reversed(structure.swings):
        if swing.kind is kind:
            return swing
    return None