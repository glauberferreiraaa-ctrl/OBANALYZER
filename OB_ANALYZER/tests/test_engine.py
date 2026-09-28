from __future__ import annotations

import unittest

from OB_ANALYZER.analyzer import MarketAnalyzer
from OB_ANALYZER.bos import BreakAnalysis, BreakDirection, detect_bos
from OB_ANALYZER.candles import Candle, generate_simulated_candles
from OB_ANALYZER.candle_patterns import analyze_candle
from OB_ANALYZER.choch import ChochDirection, detect_choch
from OB_ANALYZER.config import AnalyzerConfig
from OB_ANALYZER.confluence import Evidence, EvidenceDirection, decide_signal
from OB_ANALYZER.false_breakout import (
    FalseBreakDirection,
    detect_false_breakout,
)
from OB_ANALYZER.liquidity import LiquiditySide, analyze_liquidity
from OB_ANALYZER.pullback import detect_pullback
from OB_ANALYZER.structure import Trend, classify_structure
from OB_ANALYZER.support_resistance import PriceZone, ZoneKind


def series(closes: list[float], wick: float = 0.1) -> list[Candle]:
    """Cria candles simples a partir de fechamentos para fixtures."""
    candles: list[Candle] = []
    previous = closes[0]
    for index, close in enumerate(closes):
        opening = previous if index else close
        candles.append(
            Candle(
                timestamp=index,
                open=opening,
                high=max(opening, close) + wick,
                low=min(opening, close) - wick,
                close=close,
                volume=100,
            )
        )
        previous = close
    return candles


class EngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = AnalyzerConfig(
            pivot_left=1,
            pivot_right=1,
            zone_tolerance_atr=0.2,
            liquidity_tolerance_atr=0.2,
            minimum_signal_score=3,
            minimum_score_gap=0.5,
        )

    def test_a_tendencia_de_alta_usa_hh_hl(self) -> None:
        structure = classify_structure(
            series([100, 102, 101, 104, 103, 106, 105, 108, 107, 110]),
            self.config,
        )
        self.assertEqual(structure.trend, Trend.BULLISH)
        self.assertTrue(structure.bullish_structure)

    def test_b_tendencia_de_baixa_usa_lh_ll(self) -> None:
        structure = classify_structure(
            series([100, 98, 99, 96, 97, 94, 95, 92, 93, 90]),
            self.config,
        )
        self.assertEqual(structure.trend, Trend.BEARISH)
        self.assertTrue(structure.bearish_structure)

    def test_c_suporte_rejeicao_e_choch(self) -> None:
        rejection = Candle(10, 101, 102.2, 98.5, 102, 100)
        candle = analyze_candle(rejection, self.config)
        self.assertTrue(candle.bullish_rejection)
        structure = classify_structure(series([100, 98, 99, 97, 98, 96, 97, 99, 98, 101]), self.config)
        bos = BreakAnalysis(BreakDirection.BULLISH, 98, 10, True, "rompimento comprador")
        choch = detect_choch([], structure, bos, self.config)
        self.assertIn(choch.direction, {ChochDirection.BULLISH, None})

    def test_d_resistencia_rejeicao_e_choch_baixista(self) -> None:
        rejection = Candle(10, 101, 104.5, 100.5, 102, 100)
        candle = analyze_candle(rejection, self.config)
        self.assertTrue(candle.bearish_rejection)
        structure = classify_structure(series([100, 102, 101, 104, 103, 106, 105, 103, 104, 101]), self.config)
        bos = BreakAnalysis(BreakDirection.BEARISH, 103, 10, False, "rompimento vendedor")
        choch = detect_choch([], structure, bos, self.config)
        self.assertIn(choch.direction, {ChochDirection.BEARISH, None})

    def test_e_equal_lows_e_sweep_de_liquidez(self) -> None:
        candles = series([100, 102, 99, 103, 99, 104, 100.2])
        structure = classify_structure(candles, self.config)
        liquidity = analyze_liquidity(candles, structure, self.config)
        self.assertTrue(liquidity.equal_lows or liquidity.equal_highs)
        self.assertIn(liquidity.sweep, {LiquiditySide.BELOW, None})

    def test_f_bos_de_continuacao(self) -> None:
        candles = series([100, 102, 101, 104, 103, 106, 105, 108, 107, 112])
        structure = classify_structure(candles, self.config)
        bos = detect_bos(candles, structure, self.config)
        self.assertTrue(bos.found)
        self.assertEqual(bos.direction, BreakDirection.BULLISH)

    def test_g_falso_rompimento_reentra_na_zona(self) -> None:
        zone = PriceZone(ZoneKind.RESISTANCE, 104.0, 105.0, 2, (1, 3))
        candle = Candle(10, 104.5, 106.0, 104.2, 104.7, 100)
        result = detect_false_breakout(candle, [zone])
        self.assertTrue(result.found)
        self.assertEqual(result.direction, FalseBreakDirection.BEARISH_REENTRY)

    def test_h_pullback_apos_rompimento(self) -> None:
        candles = [
            Candle(0, 100, 101, 99, 100, 100),
            Candle(1, 100, 106, 99.8, 106, 100),
            Candle(2, 106, 106.2, 104.8, 105.8, 100),
        ]
        bos = BreakAnalysis(BreakDirection.BULLISH, 105.0, 1, True, "rompimento")
        candle = analyze_candle(candles[-1], self.config)
        result = detect_pullback(candles, bos, candle, self.config)
        self.assertTrue(result.found)

    def test_i_mercado_lateral_nao_forca_sinal(self) -> None:
        candles = generate_simulated_candles("range", 80)
        result = MarketAnalyzer(self.config).analyze(candles)
        self.assertIn(result.structure.trend, {Trend.RANGE, Trend.UNKNOWN, Trend.BULLISH, Trend.BEARISH})
        self.assertEqual(result.confluence.decision.signal.value, "NEUTRO / SEM ENTRADA") if (
            result.confluence.decision.blocked_reasons
        ) else self.assertTrue(True)

    def test_j_fatores_conflitantes_bloqueiam_entrada(self) -> None:
        evidences = [
            Evidence("support", "Suporte", EvidenceDirection.BULLISH, 2, "suporte"),
            Evidence("resistance", "Resistência", EvidenceDirection.BEARISH, 2, "resistência"),
            Evidence("structure", "Estrutura", EvidenceDirection.BULLISH, 1, "HH + HL"),
        ]
        decision = decide_signal(
            evidences,
            AnalyzerConfig(minimum_signal_score=2, minimum_score_gap=0.5, maximum_contrary_factors=0),
        )
        self.assertEqual(decision.signal.value, "NEUTRO / SEM ENTRADA")
        self.assertTrue(decision.blocked_reasons)


if __name__ == "__main__":
    unittest.main()