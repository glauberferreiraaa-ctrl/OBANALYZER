"""Confluência explicável: evidencia fatores encontrados, ausentes e contrários."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .config import AnalyzerConfig
from .signal import Signal, SignalDecision


class EvidenceDirection(StrEnum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    CONFLICTING = "conflicting"


@dataclass(frozen=True, slots=True)
class Evidence:
    key: str
    label: str
    direction: EvidenceDirection
    weight: float
    detail: str


@dataclass(frozen=True, slots=True)
class ConfluenceReport:
    evidences: tuple[Evidence, ...]
    decision: SignalDecision

    @property
    def bullish_score(self) -> float:
        return self.decision.bullish_score

    @property
    def bearish_score(self) -> float:
        return self.decision.bearish_score


def decide_signal(evidences: list[Evidence], config: AnalyzerConfig) -> SignalDecision:
    """Aplica pontuação apenas depois de verificar contexto, gap e conflitos."""
    bullish = sum(e.weight for e in evidences if e.direction is EvidenceDirection.BULLISH)
    bearish = sum(e.weight for e in evidences if e.direction is EvidenceDirection.BEARISH)
    if bullish > bearish:
        winner = Signal.CALL
        winning_score, losing_score = bullish, bearish
    elif bearish > bullish:
        winner = Signal.PUT
        winning_score, losing_score = bearish, bullish
    else:
        winner = Signal.NEUTRAL
        winning_score, losing_score = bullish, bearish

    contrary = sum(
        1
        for evidence in evidences
        if (winner is Signal.CALL and evidence.direction is EvidenceDirection.BEARISH)
        or (winner is Signal.PUT and evidence.direction is EvidenceDirection.BULLISH)
    )
    favorable = sum(
        1
        for evidence in evidences
        if (winner is Signal.CALL and evidence.direction is EvidenceDirection.BULLISH)
        or (winner is Signal.PUT and evidence.direction is EvidenceDirection.BEARISH)
    )
    neutral = sum(e.direction is EvidenceDirection.NEUTRAL for e in evidences)
    conflicting = sum(e.direction is EvidenceDirection.CONFLICTING for e in evidences)
    gap = winning_score - losing_score
    blocked: list[str] = []
    if winner is Signal.NEUTRAL:
        blocked.append("não há direção dominante")
    if winning_score < config.minimum_signal_score:
        blocked.append("pontuação abaixo do mínimo configurado")
    if gap < config.minimum_score_gap:
        blocked.append("diferença entre os lados abaixo do mínimo configurado")
    if favorable < config.minimum_directional_factors:
        blocked.append("quantidade de fatores direcionais abaixo do mínimo")
    if contrary > config.maximum_contrary_factors:
        blocked.append("há fatores contrários demais")
    if conflicting:
        blocked.append("há evidências internamente conflitantes")
    signal = winner if not blocked else Signal.NEUTRAL
    reasons = tuple(
        evidence.detail
        for evidence in evidences
        if evidence.direction is (
            EvidenceDirection.BULLISH if winner is Signal.CALL else EvidenceDirection.BEARISH
        )
        and evidence.detail
    )
    return SignalDecision(
        signal,
        bullish,
        bearish,
        winning_score if signal is not Signal.NEUTRAL else max(bullish, bearish),
        gap,
        favorable,
        neutral,
        contrary,
        conflicting,
        reasons,
        tuple(blocked),
    )