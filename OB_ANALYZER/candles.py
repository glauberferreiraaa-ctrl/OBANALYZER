"""Modelos e utilitários para candles OHLCV."""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

Timestamp = int | float | str


@dataclass(frozen=True, slots=True)
class Candle:
    """Um candle validado com os dados essenciais de mercado."""

    timestamp: Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def __post_init__(self) -> None:
        values = (self.open, self.high, self.low, self.close, self.volume)
        if not all(math.isfinite(float(value)) for value in values):
            raise ValueError("OHLCV deve conter apenas números finitos")
        if self.high < max(self.open, self.close):
            raise ValueError("high deve ser maior ou igual a open e close")
        if self.low > min(self.open, self.close):
            raise ValueError("low deve ser menor ou igual a open e close")
        if self.low > self.high:
            raise ValueError("low não pode ser maior que high")
        if self.volume < 0:
            raise ValueError("volume não pode ser negativo")

    @property
    def body_size(self) -> float:
        """Tamanho absoluto do corpo."""
        return abs(self.close - self.open)

    @property
    def range_size(self) -> float:
        """Tamanho total do candle."""
        return self.high - self.low

    @property
    def upper_wick(self) -> float:
        """Pavio acima do corpo."""
        return self.high - max(self.open, self.close)

    @property
    def lower_wick(self) -> float:
        """Pavio abaixo do corpo."""
        return min(self.open, self.close) - self.low

    @property
    def is_bullish(self) -> bool:
        return self.close > self.open

    @property
    def is_bearish(self) -> bool:
        return self.close < self.open


def validate_candles(candles: list[Candle]) -> None:
    """Valida uma série antes de enviá-la ao analisador."""
    if not candles:
        raise ValueError("a série de candles não pode ser vazia")
    if len(candles) < 5:
        raise ValueError("são necessários pelo menos 5 candles")


def average_true_range(candles: list[Candle], period: int = 14) -> float:
    """Calcula ATR simples, sem dependências externas."""
    validate_candles(candles)
    if period < 1:
        raise ValueError("period deve ser maior ou igual a 1")
    true_ranges: list[float] = []
    for index, candle in enumerate(candles):
        previous_close = candles[index - 1].close if index else candle.close
        true_ranges.append(
            max(
                candle.high - candle.low,
                abs(candle.high - previous_close),
                abs(candle.low - previous_close),
            )
        )
    sample = true_ranges[-min(period, len(true_ranges)) :]
    return sum(sample) / len(sample)


def load_csv(path: str | Path) -> list[Candle]:
    """Carrega CSV com colunas timestamp, open, high, low, close e volume."""
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    candles: list[Candle] = []
    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(f"CSV deve possuir as colunas: {', '.join(sorted(required))}")
        for row_number, row in enumerate(reader, start=2):
            try:
                candles.append(
                    Candle(
                        timestamp=row["timestamp"],
                        open=float(row["open"]),
                        high=float(row["high"]),
                        low=float(row["low"]),
                        close=float(row["close"]),
                        volume=float(row["volume"]),
                    )
                )
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"linha {row_number} inválida: {error}") from error
    validate_candles(candles)
    return candles


def generate_simulated_candles(
    scenario: str = "uptrend",
    count: int = 80,
    seed: int = 7,
    start_price: float = 100.0,
) -> list[Candle]:
    """Gera uma série determinística para testes, sem rede ou corretora."""
    if count < 5:
        raise ValueError("count deve ser maior ou igual a 5")
    if start_price <= 0:
        raise ValueError("start_price deve ser positivo")
    if scenario not in {"uptrend", "downtrend", "range"}:
        raise ValueError("scenario deve ser uptrend, downtrend ou range")

    rng = random.Random(seed)
    price = start_price
    candles: list[Candle] = []
    for index in range(count):
        if scenario == "uptrend":
            drift = -0.70 if index % 4 == 3 else 0.55
        elif scenario == "downtrend":
            drift = 0.70 if index % 4 == 3 else -0.55
        else:
            drift = 0.34 if (index // 5) % 2 == 0 else -0.34
        noise = rng.uniform(-0.08, 0.08)
        opening = price
        closing = max(0.01, price + drift + noise)
        wick = 0.08 + rng.uniform(0.0, 0.10)
        high = max(opening, closing) + wick
        low = min(opening, closing) - wick
        candles.append(
            Candle(
                timestamp=index,
                open=round(opening, 5),
                high=round(high, 5),
                low=round(low, 5),
                close=round(closing, 5),
                volume=1000.0 + rng.uniform(-100.0, 100.0),
            )
        )
        price = closing
    return candles


def candle_from_mapping(data: dict[str, Any]) -> Candle:
    """Converte um mapping externo para Candle com validação centralizada."""
    return Candle(
        timestamp=data["timestamp"],
        open=float(data["open"]),
        high=float(data["high"]),
        low=float(data["low"]),
        close=float(data["close"]),
        volume=float(data.get("volume", 0.0)),
    )