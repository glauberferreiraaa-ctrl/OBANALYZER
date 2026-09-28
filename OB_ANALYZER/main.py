"""CLI do OB_ANALYZER."""

from __future__ import annotations

import argparse

from .analyzer import MarketAnalyzer
from .candles import generate_simulated_candles, load_csv


def build_parser() -> argparse.ArgumentParser:
    """Cria os argumentos da interface de terminal."""
    parser = argparse.ArgumentParser(description="Motor hipotético de análise técnica OHLCV.")
    parser.add_argument(
        "--input",
        help="CSV com timestamp,open,high,low,close,volume. Sem este argumento usa candles simulados.",
    )
    parser.add_argument(
        "--scenario",
        choices=("uptrend", "downtrend", "range"),
        default="uptrend",
        help="cenário determinístico usado quando --input não é informado",
    )
    parser.add_argument("--count", type=int, default=80, help="quantidade de candles simulados")
    return parser


def main() -> int:
    """Executa uma análise e imprime apenas um sinal hipotético."""
    args = build_parser().parse_args()
    candles = load_csv(args.input) if args.input else generate_simulated_candles(args.scenario, args.count)
    result = MarketAnalyzer().analyze(candles)
    print(result.format_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())