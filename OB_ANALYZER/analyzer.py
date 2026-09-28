"""Orquestração do motor de análise técnica."""

from __future__ import annotations

from dataclasses import dataclass

from .bos import BreakAnalysis, BreakDirection, detect_bos
from .candles import Candle, validate_candles
from .candle_patterns import CandleAnalysis, analyze_candle
from .choch import ChochAnalysis, ChochDirection, detect_choch
from .config import AnalyzerConfig
from .confluence import (
    ConfluenceReport,
    Evidence,
    EvidenceDirection,
    decide_signal,
)
from .false_breakout import (
    FalseBreakDirection,
    FalseBreakoutAnalysis,
    detect_false_breakout,
)
from .liquidity import LiquidityAnalysis, LiquiditySide, analyze_liquidity
from .logger import get_logger
from .pullback import PullbackAnalysis, detect_pullback
from .structure import MarketStructure, Trend, classify_structure
from .support_resistance import (
    PriceZone,
    ZoneKind,
    identify_zones,
    nearest_zone,
    zone_tolerance,
)


@dataclass(frozen=True, slots=True)
class MarketAnalysis:
    """Resultado completo, incluindo evidências e sinal hipotético."""

    structure: MarketStructure
    zones: tuple[PriceZone, ...]
    liquidity: LiquidityAnalysis
    candle: CandleAnalysis
    bos: BreakAnalysis
    choch: ChochAnalysis
    pullback: PullbackAnalysis
    false_breakout: FalseBreakoutAnalysis
    confluence: ConfluenceReport

    def format_report(self) -> str:
        """Renderiza um relatório legível para terminal e logs."""
        decision = self.confluence.decision
        trend = self.structure.trend.value.upper()
        lines = [
            "--------------------------------",
            "ANÁLISE DO MERCADO",
            "--------------------------------",
            "",
            f"Tendência: {trend}",
            "",
            "CONDIÇÕES ANALISADAS:",
        ]
        for evidence in self.confluence.evidences:
            if evidence.direction is EvidenceDirection.NEUTRAL:
                marker = "✗"
            elif evidence.direction is EvidenceDirection.CONFLICTING:
                marker = "⚠"
            else:
                marker = "✓"
            lines.append(f"{evidence.label}: {marker} — {evidence.detail}")
        lines.extend(
            [
                "",
                "CONFLUÊNCIA:",
                f"{decision.favorable_factors} fatores favoráveis",
                f"{decision.neutral_factors} fatores neutros",
                f"{decision.contrary_factors} fatores contrários",
                f"{decision.conflicting_factors} fatores conflitantes",
                f"CALL: {decision.bullish_score:g} | PUT: {decision.bearish_score:g}",
                "",
                f"SINAL HIPOTÉTICO: {decision.signal.value}",
                f"CONFIANÇA TÉCNICA: {decision.technical_confidence}",
            ]
        )
        if decision.reasons:
            lines.append("MOTIVOS:")
            lines.extend(f"- {reason}" for reason in decision.reasons)
        if decision.blocked_reasons:
            lines.append("BLOQUEIOS:")
            lines.extend(f"- {reason}" for reason in decision.blocked_reasons)
        lines.append("--------------------------------")
        return "\n".join(lines)


class MarketAnalyzer:
    """Motor puro de análise; não possui código de corretora ou execução."""

    def __init__(self, config: AnalyzerConfig | None = None) -> None:
        self.config = config or AnalyzerConfig()
        self.logger = get_logger()

    def analyze(self, candles: list[Candle]) -> MarketAnalysis:
        """Executa todos os detectores sobre uma série OHLCV."""
        validate_candles(candles)
        self.logger.info("Iniciando análise de %d candles", len(candles))
        structure = classify_structure(candles, self.config)
        zones = identify_zones(candles, structure, self.config)
        liquidity = analyze_liquidity(candles, structure, self.config)
        candle = analyze_candle(candles[-1], self.config)
        bos = detect_bos(candles, structure, self.config)
        choch = detect_choch(candles, structure, bos, self.config)
        pullback = detect_pullback(candles, bos, candle, self.config)
        false_breakout = detect_false_breakout(candles[-1], zones)
        evidences = self._build_evidence(
            candles,
            structure,
            zones,
            liquidity,
            candle,
            bos,
            choch,
            pullback,
            false_breakout,
        )
        report = ConfluenceReport(tuple(evidences), decide_signal(evidences, self.config))
        self.logger.info(
            "Análise concluída: %s | CALL %.2f | PUT %.2f",
            report.decision.signal.value,
            report.decision.bullish_score,
            report.decision.bearish_score,
        )
        return MarketAnalysis(
            structure,
            tuple(zones),
            liquidity,
            candle,
            bos,
            choch,
            pullback,
            false_breakout,
            report,
        )

    def _build_evidence(
        self,
        candles: list[Candle],
        structure: MarketStructure,
        zones: list[PriceZone],
        liquidity: LiquidityAnalysis,
        candle: CandleAnalysis,
        bos: BreakAnalysis,
        choch: ChochAnalysis,
        pullback: PullbackAnalysis,
        false_breakout: FalseBreakoutAnalysis,
    ) -> list[Evidence]:
        """Converte resultados dos detectores em fatores pontuáveis."""
        scores = self.config.scoring
        latest = candles[-1]
        tolerance = zone_tolerance(candles, self.config)
        support = nearest_zone(zones, latest.close, ZoneKind.SUPPORT)
        resistance = nearest_zone(zones, latest.close, ZoneKind.RESISTANCE)
        near_support = bool(support and (support.contains(latest.close, tolerance) or support.contains(latest.low, tolerance)))
        near_resistance = bool(
            resistance
            and (resistance.contains(latest.close, tolerance) or resistance.contains(latest.high, tolerance))
        )

        def direction(bullish: bool, bearish: bool) -> EvidenceDirection:
            if bullish and bearish:
                return EvidenceDirection.CONFLICTING
            if bullish:
                return EvidenceDirection.BULLISH
            if bearish:
                return EvidenceDirection.BEARISH
            return EvidenceDirection.NEUTRAL

        return [
            Evidence(
                "support",
                "Suporte",
                EvidenceDirection.BULLISH if near_support else EvidenceDirection.NEUTRAL,
                scores.support,
                "preço testou uma zona de suporte" if near_support else "nenhum teste de suporte relevante no candle final",
            ),
            Evidence(
                "resistance",
                "Resistência",
                EvidenceDirection.BEARISH if near_resistance else EvidenceDirection.NEUTRAL,
                scores.resistance,
                "preço testou uma zona de resistência" if near_resistance else "nenhum teste de resistência relevante no candle final",
            ),
            Evidence(
                "liquidity_below",
                "Liquidez abaixo / Equal Low",
                EvidenceDirection.BULLISH if liquidity.equal_lows else EvidenceDirection.NEUTRAL,
                scores.liquidity_below,
                "há mínimas semelhantes abaixo do preço" if liquidity.equal_lows else "não foram encontradas mínimas semelhantes",
            ),
            Evidence(
                "liquidity_above",
                "Liquidez acima / Equal High",
                EvidenceDirection.BEARISH if liquidity.equal_highs else EvidenceDirection.NEUTRAL,
                scores.liquidity_above,
                "há máximas semelhantes acima do preço" if liquidity.equal_highs else "não foram encontradas máximas semelhantes",
            ),
            Evidence(
                "sweep",
                "Sweep de liquidez",
                direction(
                    liquidity.sweep is LiquiditySide.BELOW,
                    liquidity.sweep is LiquiditySide.ABOVE,
                ),
                scores.liquidity_sweep,
                (
                    f"possível sweep da liquidez {liquidity.sweep.value}"
                    if liquidity.sweep
                    else "nenhum sweep confirmado pelas regras configuradas"
                ),
            ),
            Evidence(
                "rejection",
                "Rejeição",
                direction(
                    candle.bullish_rejection and near_support,
                    candle.bearish_rejection and near_resistance,
                ),
                scores.rejection,
                (
                    "pavio inferior proporcional sugere rejeição compradora em suporte"
                    if candle.bullish_rejection and near_support
                    else "pavio superior proporcional sugere rejeição vendedora em resistência"
                    if candle.bearish_rejection and near_resistance
                    else "rejeição sem zona relevante ou proporção suficiente"
                ),
            ),
            Evidence(
                "choch",
                "CHoCH",
                direction(
                    choch.direction is ChochDirection.BULLISH,
                    choch.direction is ChochDirection.BEARISH,
                ),
                scores.choch,
                choch.description,
            ),
            Evidence(
                "bos",
                "BOS",
                direction(
                    bos.direction is BreakDirection.BULLISH and bos.continuation,
                    bos.direction is BreakDirection.BEARISH and bos.continuation,
                ),
                scores.bos,
                bos.description if bos.found else "nenhum BOS de continuação confirmado",
            ),
            Evidence(
                "pullback",
                "Pullback",
                direction(
                    pullback.found and pullback.direction is BreakDirection.BULLISH,
                    pullback.found and pullback.direction is BreakDirection.BEARISH,
                ),
                scores.pullback,
                pullback.description,
            ),
            Evidence(
                "false_breakout",
                "Falso rompimento",
                direction(
                    false_breakout.direction is FalseBreakDirection.BULLISH_REENTRY,
                    false_breakout.direction is FalseBreakDirection.BEARISH_REENTRY,
                ),
                scores.false_breakout,
                false_breakout.description,
            ),
            Evidence(
                "strong_candle",
                "Força do candle",
                direction(candle.strong_bullish, candle.strong_bearish),
                scores.strong_candle,
                (
                    "candle comprador com corpo relativo forte e fechamento próximo da máxima"
                    if candle.strong_bullish
                    else "candle vendedor com corpo relativo forte e fechamento próximo da mínima"
                    if candle.strong_bearish
                    else "corpo relativo ou fechamento não atingiu o limiar configurado"
                ),
            ),
            Evidence(
                "structure",
                "Estrutura HH/HL ou LH/LL",
                direction(structure.bullish_structure, structure.bearish_structure),
                scores.structure,
                (
                    "sequência recente contém HH + HL"
                    if structure.bullish_structure
                    else "sequência recente contém LH + LL"
                    if structure.bearish_structure
                    else "sequência não confirma HH + HL nem LH + LL"
                ),
            ),
            Evidence(
                "context",
                "Contexto",
                direction(structure.trend is Trend.BULLISH, structure.trend is Trend.BEARISH),
                scores.context,
                f"contexto estrutural classificado como {structure.trend.value}",
            ),
        ]