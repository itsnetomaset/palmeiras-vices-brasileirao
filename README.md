# NETOdos: Palmeiras em dados

Projeto do canal **NETOdos**: análises de futebol com dados abertos, código aberto e método explicado.

- [Análise 2: o Abel tem razão sobre o calendário?](#análise-2-o-abel-tem-razão-sobre-o-calendário)
- [Análise 1: por que o Palmeiras foi vice em 2024, 2025 e 2026?](#análise-1-por-que-o-palmeiras-foi-vice-em-2024-2025-e-2026)

## Análise 2: o Abel tem razão sobre o calendário?

Em abril de 2026, depois de uma sequência Salvador, Colômbia e Itaquera, Abel Ferreira pediu publicamente "pelo menos 3 dias de descanso" entre os jogos. Aqui a reclamação vira hipótese testável: **o Palmeiras rende menos quando joga com pouco descanso ou depois de viagens longas?**

### Método

- **Calendário completo** (todas as competições, 2021–2026) de Palmeiras e Flamengo, montado a partir das páginas de temporada da Wikipédia: 880 jogos. O Flamengo entra como comparação, por ter calendário parecido.
- Para cada jogo: dias desde o jogo anterior, km entre a cidade do jogo anterior e a deste (coordenadas GeoNames), e jogos nos 14 dias anteriores.
- **Rendimento medido no Brasileirão** (456 jogos), em duas lentes:
  - *Além do mercado*: pontos reais menos pontos esperados pelas odds de fechamento.
  - *Efeito total*: regressão de pontos controlando força do adversário (pontos por jogo dele na temporada) e mando de campo, sem odds. Necessária porque as odds já embutem parte do cansaço e do rodízio.

### Resultados

1. **Quase não existe jogo com menos de 3 dias de intervalo no Brasil.** Fora o Paulista de 2021 (pandemia), o intervalo mínimo é de 3 dias, e ele é o mais comum: 186 dos 435 jogos do Palmeiras e 206 dos 443 do Flamengo tiveram exatamente 3 dias desde a partida anterior. A pergunta real é se "3 dias" custa pontos em relação a "4 ou mais".
2. **Nos resultados, não custa.** No Brasileirão, com até 3 dias de descanso o Palmeiras fez 1,98 ponto por jogo (esperado pelas odds: 1,79); com 4 ou mais, 1,90 (esperado: 1,78). Na regressão com controles, o efeito de jogar com até 3 dias é praticamente zero: −0,004 ponto por jogo, IC 95% de −0,23 a +0,22.
3. **Viagem e acúmulo de jogos também não aparecem.** Km desde o jogo anterior (−0,007 ponto por 1.000 km) e jogos nos 14 dias anteriores (−0,04 por jogo) não têm efeito distinguível de zero.
4. **O que dá para afirmar, e o que não dá.** Com 456 jogos, um custo de cerca de 0,33 ponto por jogo (13 pontos em um Brasileirão inteiro) seria detectado. Efeitos menores que isso não podem ser descartados. E resultado não é tudo: o custo do calendário pode aparecer em lesões, em minutos dos titulares ou no rodízio, que esta base não mede. Uma leitura compatível com os dados é que o Palmeiras administra a carga a ponto de o placar não sentir, e o preço é pago em outro lugar.

![Descanso x rendimento](outputs/descanso_vs_rendimento.png)
![Carga por temporada](outputs/carga_por_temporada.png)

### Como rodar

```bash
python src/calendario.py          # baixa as páginas da Wikipédia e monta data/calendario.csv
python src/analise_calendario.py  # resultados em outputs/
```

### Limitações

- Distâncias são em linha reta entre cidades de jogos consecutivos; não incluem voltas à sede entre jogos (são um piso, não a quilometragem real).
- A Wikipédia é editada por voluntários. As datas dos 456 jogos de Brasileirão bateram com a base football-data; os jogos das outras competições não foram conferidos um a um.
- Não há dados públicos de minutos jogados, lesões ou carga física (GPS). O clube tem esses dados; esta análise mostra o que dá para ver de fora.

---

## Análise 1: por que o Palmeiras foi vice em 2024, 2025 e 2026?

Em 2026 o Palmeiras ganhou Paulista, Libertadores e Copa do Brasil, venceu 12 mata-matas seguidos e, mesmo assim, terminou o Brasileirão em 2º pela terceira temporada consecutiva. Este repositório investiga **onde os pontos que separaram o Palmeiras do campeão foram perdidos**.

### Perguntas testadas

| # | Hipótese | Como é medida |
|---|----------|---------------|
| 1 | O título escapou contra times "pequenos" | Pontos vs. metade de cima e metade de baixo da tabela final, Palmeiras x campeão |
| 2 | O problema foi fora de casa | Pontos como mandante e como visitante |
| 3 | O time caiu no 2º turno (calendário de copas) | Pontos no 1º e no 2º turno |
| 4 | O Palmeiras rendeu abaixo do esperado | Pontos reais x pontos esperados pelas odds de fechamento (2016–2026) |

### Dados

- Fonte: [football-data.co.uk](https://www.football-data.co.uk/brazil.php), arquivo público com todos os jogos da Série A desde 2012, com odds de fechamento.
- Pontos esperados (xPts) = 3 × P(vitória) + 1 × P(empate), com as probabilidades tiradas das odds médias de fechamento, removida a margem das casas.

### Como rodar

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/analise_vices.py
```

Os resultados (CSVs e gráficos) vão para `outputs/`.

### Resultados (dados até 03/12/2026)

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

### Limitações

- Os dados cobrem só o Brasileirão. A hipótese do desgaste por jogos de Libertadores e Copa do Brasil é avaliada de forma indireta (1º x 2º turno); testar diretamente exige o calendário completo de todas as competições, que fica para uma próxima versão.
- "1º turno" e "2º turno" são os 19 primeiros e os 19 últimos jogos de cada time em ordem de data (jogos adiados podem mudar a ordem em relação à rodada oficial).
- Três temporadas são uma amostra pequena. Os resultados descrevem o que aconteceu; não provam causa.
- Odds refletem a expectativa do mercado, não a "verdade". São usadas aqui só como referência externa.

## Estrutura do repositório

```
src/coleta.py              jogos e odds do Brasileirão (football-data.co.uk)
src/calendario.py          calendário completo, descanso, viagens e carga
src/analise_vices.py       análise 1
src/analise_calendario.py  análise 2
outputs/              resultados gerados
```

---
Projeto independente, sem vínculo com a S.E. Palmeiras. Não usa marcas oficiais do clube.

Usei IA (Claude) como assistente de código; as perguntas, a análise e as conclusões são minhas.
