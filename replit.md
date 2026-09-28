# OB_ANALYZER

Motor Python 3.13, modular e explicável, para analisar candles OHLCV e produzir sinais hipotéticos sem executar operações.

## Run & Operate

- `pnpm --filter @workspace/api-server run dev` — run the API server (port 5000)
- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from the OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- Required env: `DATABASE_URL` — Postgres connection string

## Python motor

- `python3 -m OB_ANALYZER.main --scenario uptrend` — análise simulada de alta
- `python3 -m OB_ANALYZER.main --scenario downtrend` — análise simulada de baixa
- `python3 -m OB_ANALYZER.main --scenario range` — análise simulada lateral
- `python3 -m unittest discover -s OB_ANALYZER/tests -p "test_*.py" -v` — testes unitários
- `python3 -m compileall -q OB_ANALYZER` — validação de sintaxe

## Stack

- pnpm workspaces, Node.js 24, TypeScript 5.9
- API: Express 5
- DB: PostgreSQL + Drizzle ORM
- Validation: Zod (`zod/v4`), `drizzle-zod`
- API codegen: Orval (from OpenAPI spec)
- Build: esbuild (CJS bundle)
- Motor: Python 3.13, biblioteca padrão, `dataclasses`, `unittest` e `logging`

## Where things live

- `OB_ANALYZER/` — motor de análise técnica isolado
- `OB_ANALYZER/config.py` — parâmetros e pesos editáveis
- `OB_ANALYZER/analyzer.py` — orquestração e relatório
- `OB_ANALYZER/tests/` — cenários unitários A–J
- `OB_ANALYZER/README.md` — execução, regras e limites conhecidos

## Architecture decisions

- O motor recebe apenas candles OHLCV e não tem integração, credencial ou caminho de envio de ordens.
- Detectores retornam evidências tipadas; a decisão usa score configurável com gates de contexto, gap e conflito.
- Suporte e resistência são zonas com tolerância por percentual e ATR, não linhas exatas.
- Sweeps são descritos como interpretação técnica do preço, sem afirmar atuação institucional ou manipulação.

## Product

O primeiro estágio gera relatórios detalhados com estrutura, zonas, liquidez, pavios, CHoCH, BOS, pullback, falso rompimento, força de candle e sinal hipotético.

## User preferences

Não executar operações nem conectar corretora nesta fase.

## Gotchas

- `CALL` e `PUT` não são probabilidades nem promessa de rentabilidade.
- Ainda não há backtest; qualquer validação histórica deverá evitar look-ahead e definir custos/payout explicitamente.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details
