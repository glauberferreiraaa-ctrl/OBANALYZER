# OB_ANALYZER

Motor modular e explicável de análise técnica para candles OHLCV. Esta primeira
versão **não possui integração com IQ Option, credenciais, envio de ordens ou
qualquer execução financeira**. `CALL` e `PUT` são apenas sinais hipotéticos.

## Execução

A partir da raiz do projeto:

```bash
python3 -m OB_ANALYZER.main --scenario uptrend
python3 -m OB_ANALYZER.main --scenario downtrend
python3 -m OB_ANALYZER.main --scenario range
python3 -m OB_ANALYZER.main --input data/candles.csv
```

O CSV precisa ter:

```text
timestamp,open,high,low,close,volume
```

## Testes

```bash
python3 -m unittest discover -s OB_ANALYZER/tests -p "test_*.py" -v
```

## Regras implementadas

- Pivôs locais configuráveis e classificação HH, HL, LH e LL.
- Tendência estimada por predominância de sequências estruturais.
- Suporte e resistência como zonas agrupadas por tolerância percentual e ATR.
- Equal highs/equal lows e possível sweep, descritos como interpretação técnica;
  o motor não afirma atuação institucional ou manipulação.
- Pavios, corpo, proporções, rejeição e força de candle com limiares editáveis.
- BOS de continuação e CHoCH quando o rompimento contraria o regime anterior.
- Pullback após rompimento, quando há retorno e reação na região rompida.
- Falso rompimento quando o pavio ultrapassa a zona e o fechamento retorna.
- Confluência detalhada com fatores favoráveis, neutros, contrários e bloqueios.
- Pontuação configurável, com gates adicionais de score mínimo, gap, quantidade
  de fatores direcionais e limite de fatores contrários.
- Entrada por CSV ou gerador determinístico de candles simulados.

## Parâmetros

`AnalyzerConfig` e `ScoringConfig` em `config.py` concentram os valores editáveis.
Não há valores estratégicos importantes escondidos nos detectores.

## Limites desta versão

Ainda precisam ser definidos e validados com dados históricos: confirmação
multi-timeframe, política de expiração de zonas, regras de prioridade quando
várias zonas se sobrepõem, janela exata de validade de um sweep/BOS/CHoCH,
custos e payout, prevenção de look-ahead, protocolo de backtest e métricas de
avaliação. O sinal não é promessa de rentabilidade.