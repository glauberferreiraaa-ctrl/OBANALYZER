"""Decisão hipotética, sem qualquer execução de ordens."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Signal(StrEnum):
    CALL = "CALL"
    PUT = "PUT"
    NEUTRAL = "NEUTRO / SEM ENTRADA"


@dataclass(frozen=True, slots=True)
class SignalDecision:
    signal: Signal
    bullish_score: float
    bearish_score: float
    winning_score: float
    score_gap: float
    favorable_factors: int
    neutral_factors: int
    contrary_factors: int
    conflicting_factors: int
    reasons: tuple[str, ...]
    blocked_reasons: tuple[str, ...]

    @property
    def technical_confidence(self) -> str:
        """Expõe pontuação configurada, sem convertê-la em probabilidade."""
        return f"{self.winning_score:g} pontos técnicos (gap {self.score_gap:g})"