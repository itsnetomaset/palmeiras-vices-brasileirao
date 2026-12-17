# Por que o Palmeiras foi vice do Brasileirão em 2024, 2025 e 2026?

Projeto do canal **NETOdos**: análises de futebol com dados abertos, código aberto e método explicado.

Em 2026 o Palmeiras ganhou Paulista, Libertadores e Copa do Brasil, venceu 12 mata-matas seguidos e, mesmo assim, terminou o Brasileirão em 2º pela terceira temporada consecutiva. Este repositório investiga **onde os pontos que separaram o Palmeiras do campeão foram perdidos**.

## Perguntas testadas

| # | Hipótese | Como é medida |
|---|----------|---------------|
| 1 | O título escapou contra times "pequenos" | Pontos vs. metade de cima e metade de baixo da tabela final, Palmeiras x campeão |
| 2 | O problema foi fora de casa | Pontos como mandante e como visitante |
| 3 | O time caiu no 2º turno (calendário de copas) | Pontos no 1º e no 2º turno |
| 4 | O Palmeiras rendeu abaixo do esperado | Pontos reais x pontos esperados pelas odds de fechamento (2016–2026) |

## Dados

- Fonte: [football-data.co.uk](https://www.football-data.co.uk/brazil.php), arquivo público com todos os jogos da Série A desde 2012, com odds de fechamento.
- Pontos esperados (xPts) = 3 × P(vitória) + 1 × P(empate), com as probabilidades tiradas das odds médias de fechamento, removida a margem das casas.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/analise_vices.py
```

Os resultados (CSVs e gráficos) vão para `outputs/`.

## Resultados (dados até 03/12/2026)

| Temporada | Campeão | Pts campeão | Pts Palmeiras | Diferença |
|---|---|---|---|---|
| 2024 | Botafogo | 79 | 73 | 6 |
| 2025 | Flamengo | 79 | 76 | 3 |
| 2026 | Flamengo | 82 | 75 | 7 |

**1. O título não escapou contra os "pequenos".** Contra a metade de baixo da tabela, o Palmeiras fez mais pontos que o campeão em 2024 (+2) e 2025 (+7), e só 2 a menos em 2026. A diferença apareceu **nos confrontos com a metade de cima**: 8, 10 e 5 pontos a menos que o campeão.

**2. Em 2026, o título escapou no 2º turno.** O Palmeiras fez 6 pontos a mais que o Flamengo no 1º turno e 13 a menos no 2º turno (31 x 44), período que coincide com as fases decisivas de Libertadores e Copa do Brasil. Isso é compatível com a hipótese do calendário, mas não a prova (ver limitações).

**3. Não foi falta de rendimento.** Nas três temporadas o Palmeiras fez mais pontos do que as odds de fechamento indicavam (+3,9, +8,4 e +8,4). O campeão também superou a expectativa: Botafogo 2024 +17,2; Flamengo 2025 +3,6; Flamengo 2026 +4,4.

![Corrida de pontos](outputs/corrida_pontos.png)
![Onde o título escapou](outputs/onde_escapou.png)
![Pontos x mercado](outputs/pontos_vs_mercado.png)

## Limitações (importante)

- Os dados cobrem só o Brasileirão. A hipótese do desgaste por jogos de Libertadores e Copa do Brasil é avaliada de forma indireta (1º x 2º turno); testar diretamente exige o calendário completo de todas as competições, que fica para uma próxima versão.
- "1º turno" e "2º turno" são os 19 primeiros e os 19 últimos jogos de cada time em ordem de data (jogos adiados podem mudar a ordem em relação à rodada oficial).
- Três temporadas são uma amostra pequena. Os resultados descrevem o que aconteceu; não provam causa.
- Odds refletem a expectativa do mercado, não a "verdade". São usadas aqui só como referência externa.

## Estrutura

```
src/coleta.py         baixa e limpa os dados
src/analise_vices.py  análises e gráficos
outputs/              resultados gerados
```

---
Projeto independente, sem vínculo com a S.E. Palmeiras. Não usa marcas oficiais do clube.

Usei IA (Claude) como assistente de código; as perguntas, a análise e as conclusões são minhas.
