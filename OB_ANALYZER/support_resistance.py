"""Construção de zonas de suporte e resistência."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .candles import Candle, average_true_range
from .config import AnalyzerConfig
from .structure import MarketStructure, SwingKind


class ZoneKind(StrEnum):
    SUPPORT = "suporte"
    RESISTANCE = "resistência"


@dataclass(frozen=True, slots=True)
class PriceZone:
    kind: ZoneKind
    low: float
    high: float
    touches: int
    source_indices: tuple[int, ...]

    @property
    def midpoint(self) -> float:
        return (self.low + self.high) / 2

    def contains(self, price: float, padding: float = 0.0) -> bool:
        return self.low - padding <= price <= self.high + padding


def _cluster_prices(
    points: list[tuple[int, float]],
    kind: ZoneKind,
    tolerance: float,
    minimum_points: int,
    padding_fraction: float,
) -> list[PriceZone]:
    clusters: list[list[tuple[int, float]]] = []
    for index, price in sorted(points, key=lambda item: item[1]):
        matching = next(
            (cluster for cluster in clusters if abs(price - sum(p for _, p in cluster) / len(cluster)) <= tolerance),
            None,
        )
        if matching is None:
            clusters.append([(index, price)])
        else:
            matching.append((index, price))
    zones: list[PriceZone] = []
    for cluster in clusters:
        if len(cluster) >= minimum_points:
            prices = [price for _, price in cluster]
            zones.append(
                PriceZone(
                    kind,
                    min(prices) - tolerance * padding_fraction,
                    max(prices) + tolerance * padding_fraction,
                    len(cluster),
                    tuple(index for index, _ in cluster),
                )
            )
    return zones


def identify_zones(candles: list[Candle], structure: MarketStructure, config: AnalyzerConfig) -> list[PriceZone]:
    """Agrupa pivôs próximos em faixas, nunca em uma linha exata."""
    atr = average_true_range(candles, config.atr_period)
    reference = candles[-1].close
    tolerance = max(
        reference * config.zone_tolerance_percent,
        atr * config.zone_tolerance_atr,
    )
    highs = [(swing.index, swing.price) for swing in structure.swings if swing.kind is SwingKind.HIGH]
    lows = [(swing.index, swing.price) for swing in structure.swings if swing.kind is SwingKind.LOW]
    return _cluster_prices(lows, ZoneKind.SUPPORT, tolerance, 1, config.zone_padding_fraction) + _cluster_prices(
        highs, ZoneKind.RESISTANCE, tolerance, 1, config.zone_padding_fraction
    )


def nearest_zone(zones: list[PriceZone], price: float, kind: ZoneKind) -> PriceZone | None:
    """Seleciona a zona do tipo pedido mais próxima do preço."""
    candidates = [zone for zone in zones if zone.kind is kind]
    return min(candidates, key=lambda zone: abs(zone.midpoint - price), default=None)


def zone_tolerance(candles: list[Candle], config: AnalyzerConfig) -> float:
    """Retorna a folga operacional usada para testar contato com zonas."""
    return max(
        candles[-1].close * config.zone_tolerance_percent,
        average_true_range(candles, config.atr_period) * config.zone_tolerance_atr,
    )