"""Configurações editáveis do motor de análise."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ScoringConfig:
    """Pesos das evidências. Os pesos não representam probabilidade de acerto."""

    support: float = 1.0
    resistance: float = 1.0
    liquidity_below: float = 1.0
    liquidity_above: float = 1.0
    liquidity_sweep: float = 1.5
    rejection: float = 1.5
    choch: float = 2.0
    bos: float = 1.5
    pullback: float = 1.5
    false_breakout: float = 1.0
    strong_candle: float = 1.0
    structure: float = 1.5
    context: float = 1.0


@dataclass(frozen=True, slots=True)
class AnalyzerConfig:
    """Parâmetros de detecção separados das regras de negócio."""

    pivot_left: int = 2
    pivot_right: int = 2
    lookback: int = 80
    atr_period: int = 14
    zone_tolerance_percent: float = 0.003
    zone_tolerance_atr: float = 0.50
    zone_padding_fraction: float = 0.25
    liquidity_tolerance_percent: float = 0.0015
    liquidity_tolerance_atr: float = 0.25
    minimum_equal_points: int = 2
    rejection_wick_body_ratio: float = 2.0
    rejection_wick_range_ratio: float = 0.45
    strong_body_range_ratio: float = 0.60
    strong_close_location: float = 0.75
    break_buffer_atr: float = 0.05
    minimum_signal_score: float = 5.0
    minimum_score_gap: float = 1.5
    maximum_contrary_factors: int = 2
    minimum_directional_factors: int = 3
    scoring: ScoringConfig = field(default_factory=ScoringConfig)

    def __post_init__(self) -> None:
        """Rejeita configurações que tornariam a análise incoerente."""
        integer_fields = (
            "pivot_left",
            "pivot_right",
            "lookback",
            "atr_period",
            "minimum_equal_points",
            "maximum_contrary_factors",
            "minimum_directional_factors",
        )
        for name in integer_fields:
            minimum = 0 if name == "maximum_contrary_factors" else 1
            if getattr(self, name) < minimum:
                raise ValueError(f"{name} deve ser maior ou igual a {minimum}")
        ratio_fields = (
            "zone_tolerance_percent",
            "zone_tolerance_atr",
            "zone_padding_fraction",
            "liquidity_tolerance_percent",
            "liquidity_tolerance_atr",
            "rejection_wick_body_ratio",
            "rejection_wick_range_ratio",
            "strong_body_range_ratio",
            "strong_close_location",
            "break_buffer_atr",
            "minimum_signal_score",
            "minimum_score_gap",
        )
        for name in ratio_fields:
            if getattr(self, name) < 0:
                raise ValueError(f"{name} não pode ser negativo")
        if self.rejection_wick_range_ratio > 1:
            raise ValueError("rejection_wick_range_ratio deve estar entre 0 e 1")
        if self.zone_padding_fraction > 1:
            raise ValueError("zone_padding_fraction deve estar entre 0 e 1")
        if self.strong_body_range_ratio > 1 or self.strong_close_location > 1:
            raise ValueError("limiares de candle devem estar entre 0 e 1")