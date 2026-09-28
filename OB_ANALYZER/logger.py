"""Configuração de logging do projeto."""

from __future__ import annotations

import logging
from pathlib import Path


def get_logger(name: str = "ob_analyzer", log_path: str | Path | None = None) -> logging.Logger:
    """Retorna logger com saída no console e em arquivo."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)
    path = Path(log_path) if log_path else Path(__file__).resolve().parent / "logs" / "analyzer.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger