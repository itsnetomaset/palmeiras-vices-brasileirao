"""Vídeo 1: por que o Palmeiras foi vice do Brasileirão em 2024, 2025 e 2026?

Compara o Palmeiras com o campeão de cada temporada e testa onde a diferença
de pontos apareceu:
  1. contra times da metade de cima x metade de baixo da tabela final
  2. em casa x fora
  3. no 1º turno x 2º turno
  4. pontos reais x pontos esperados pelas odds de fechamento (o "mercado")

Uso:  python src/analise_vices.py
Saídas em outputs/ (CSVs e gráficos PNG).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from coleta import carregar

TIME = "Palmeiras"
TEMPORADAS_FOCO = [2024, 2025, 2026]
PRIMEIRA_TEMPORADA = 2016
SAIDA = Path(__file__).resolve().parents[1] / "outputs"
COR_TIME, COR_CAMPEAO, COR_NEUTRA = "#2a9d5c", "#7a7a7a", "#c44e52"


# ---------------------------------------------------------------- preparação
def probabilidades_mercado(jogos: pd.DataFrame) -> pd.DataFrame:
    """Converte odds médias de fechamento em probabilidades (removendo a margem)."""
    colunas = None
    for trio in (["AvgCH", "AvgCD", "AvgCA"], ["PSCH", "PSCD", "PSCA"]):
        if set(trio).issubset(jogos.columns):
            colunas = trio
            break
    if colunas is None:
        jogos[["pM", "pE", "pV"]] = float("nan")
        return jogos
    inversos = 1 / jogos[colunas].astype(float)
    soma = inversos.sum(axis=1)
    jogos["pM"], jogos["pE"], jogos["pV"] = (inversos[c] / soma for c in colunas)
    return jogos


def visao_por_time(jogos: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por time por jogo, com pontos reais e pontos esperados."""
    jogos = probabilidades_mercado(jogos.copy())
    casa = pd.DataFrame({
        "Temporada": jogos["Temporada"], "Data": jogos["Data"],
        "Time": jogos["Mandante"], "Adversario": jogos["Visitante"], "Local": "Casa",
        "GP": jogos["GolsMandante"], "GC": jogos["GolsVisitante"],
        "xPts": 3 * jogos["pM"] + jogos["pE"],
    })
    fora = pd.DataFrame({
        "Temporada": jogos["Temporada"], "Data": jogos["Data"],
        "Time": jogos["Visitante"], "Adversario": jogos["Mandante"], "Local": "Fora",
        "GP": jogos["GolsVisitante"], "GC": jogos["GolsMandante"],
        "xPts": 3 * jogos["pV"] + jogos["pE"],
    })
    df = pd.concat([casa, fora], ignore_index=True)
    df["Pts"] = (df["GP"] > df["GC"]) * 3 + (df["GP"] == df["GC"]) * 1
    df = df.sort_values(["Temporada", "Time", "Data"])
    df["Rodada"] = df.groupby(["Temporada", "Time"]).cumcount() + 1
    df["Turno"] = (df["Rodada"] > 19).map({False: "1º turno", True: "2º turno"})
    return df.reset_index(drop=True)


def tabela_final(por_time: pd.DataFrame) -> pd.DataFrame:
    """Classificação final (pontos, vitórias, saldo, gols pró) por temporada."""
    t = por_time.assign(V=por_time["Pts"].eq(3), SG=por_time["GP"] - por_time["GC"])
    t = t.groupby(["Temporada", "Time"]).agg(
        Pts=("Pts", "sum"), V=("V", "sum"), SG=("SG", "sum"), GP=("GP", "sum"),
        Jogos=("Pts", "size")).reset_index()
    t = t.sort_values(["Temporada", "Pts", "V", "SG", "GP"],
                      ascending=[True, False, False, False, False])
    t["Posicao"] = t.groupby("Temporada").cumcount() + 1
    return t


# ---------------------------------------------------------------- análises
def decompor_diferenca(por_time: pd.DataFrame, tabela: pd.DataFrame) -> pd.DataFrame:
    """Para cada temporada foco: pontos do Palmeiras x campeão em cada recorte."""
    pos = tabela.set_index(["Temporada", "Time"])["Posicao"]
    df = por_time.copy()
    df["PosAdv"] = [pos.get((s, a)) for s, a in zip(df["Temporada"], df["Adversario"])]
    df["Adversario_grupo"] = (df["PosAdv"] <= 10).map(
        {True: "vs metade de cima", False: "vs metade de baixo"})

    linhas = []
    for temporada in TEMPORADAS_FOCO:
        tab = tabela[tabela["Temporada"] == temporada]
        if tab.empty:
            print(f"[aviso] temporada {temporada} não está nos dados.")
            continue
        campeao = tab.iloc[0]["Time"]
        if campeao == TIME:
            print(f"[aviso] {TIME} foi campeão em {temporada} segundo os dados.")
            continue
        for recorte in ("Adversario_grupo", "Local", "Turno"):
            for grupo, sub in df[df["Temporada"] == temporada].groupby(recorte):
                p = sub.loc[sub["Time"] == TIME, "Pts"].sum()
                c = sub.loc[sub["Time"] == campeao, "Pts"].sum()
                linhas.append({"Temporada": temporada, "Campeao": campeao,
                               "Recorte": grupo, f"Pts_{TIME}": p,
                               "Pts_campeao": c, "Diferenca": c - p})
    return pd.DataFrame(linhas)


def pontos_vs_mercado(por_time: pd.DataFrame) -> pd.DataFrame:
    """Pontos reais x pontos esperados pelas odds, Palmeiras, desde 2016."""
    sub = por_time[(por_time["Time"] == TIME) &
                   (por_time["Temporada"] >= PRIMEIRA_TEMPORADA)]
    r = sub.groupby("Temporada").agg(Pts=("Pts", "sum"), xPts=("xPts", "sum"),
                                     Jogos=("Pts", "size")).reset_index()
    r["Pts_menos_xPts"] = (r["Pts"] - r["xPts"]).round(1)
    r["xPts"] = r["xPts"].round(1)
    return r


# ---------------------------------------------------------------- gráficos
def grafico_corrida(por_time, tabela):
    temporadas = [t for t in TEMPORADAS_FOCO if t in tabela["Temporada"].values]
    fig, eixos = plt.subplots(1, len(temporadas), figsize=(5 * len(temporadas), 4.5),
                              sharey=True, squeeze=False)
    for eixo, temporada in zip(eixos[0], temporadas):
        campeao = tabela[tabela["Temporada"] == temporada].iloc[0]["Time"]
        for time, cor in ((TIME, COR_TIME), (campeao, COR_CAMPEAO)):
            s = por_time[(por_time["Temporada"] == temporada) & (por_time["Time"] == time)]
            eixo.plot(s["Rodada"], s["Pts"].cumsum(), color=cor, lw=2.2, label=time)
        eixo.set_title(str(temporada))
        eixo.set_xlabel("Jogo nº (ordem cronológica)")
        eixo.grid(alpha=.3)
        eixo.legend(frameon=False)
    eixos[0][0].set_ylabel("Pontos acumulados")
    fig.suptitle(f"{TIME} x campeão: corrida de pontos no Brasileirão")
    fig.tight_layout()
    fig.savefig(SAIDA / "corrida_pontos.png", dpi=200)
    plt.close(fig)


def grafico_decomposicao(decomp):
    if decomp.empty:
        return
    pivo = decomp.pivot(index="Recorte", columns="Temporada", values="Diferenca")
    ordem = ["vs metade de cima", "vs metade de baixo", "Casa", "Fora",
             "1º turno", "2º turno"]
    pivo = pivo.reindex([o for o in ordem if o in pivo.index])
    eixo = pivo.plot.barh(figsize=(8, 5), color=["#9ecae1", "#4292c6", "#08519c"])
    eixo.axvline(0, color="black", lw=.8)
    eixo.set_xlabel("Pontos a mais do campeão (negativo = Palmeiras fez mais)")
    eixo.set_ylabel("")
    eixo.set_title("Onde o título escapou: diferença de pontos por recorte")
    eixo.invert_yaxis()
    plt.tight_layout()
    plt.savefig(SAIDA / "onde_escapou.png", dpi=200)
    plt.close()


def grafico_mercado(mercado):
    if mercado["xPts"].isna().all():
        return
    cores = [COR_TIME if v >= 0 else COR_NEUTRA for v in mercado["Pts_menos_xPts"]]
    fig, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.bar(mercado["Temporada"].astype(str), mercado["Pts_menos_xPts"], color=cores)
    eixo.axhline(0, color="black", lw=.8)
    eixo.set_ylabel("Pontos reais - pontos esperados")
    eixo.set_title(f"{TIME}: acima ou abaixo do que as odds esperavam?")
    eixo.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(SAIDA / "pontos_vs_mercado.png", dpi=200)
    plt.close(fig)


def main():
    SAIDA.mkdir(exist_ok=True)
    por_time = visao_por_time(carregar())
    tabela = tabela_final(por_time)

    resumo = tabela[(tabela["Temporada"] >= PRIMEIRA_TEMPORADA) &
                    (tabela["Posicao"] <= 2)]
    decomp = decompor_diferenca(por_time, tabela)
    mercado = pontos_vs_mercado(por_time)

    resumo.to_csv(SAIDA / "top2_por_temporada.csv", index=False)
    decomp.to_csv(SAIDA / "decomposicao_diferenca.csv", index=False)
    mercado.to_csv(SAIDA / "palmeiras_pontos_vs_mercado.csv", index=False)

    grafico_corrida(por_time, tabela)
    grafico_decomposicao(decomp)
    grafico_mercado(mercado)

    print("\nTop 2 por temporada\n", resumo.to_string(index=False))
    print("\nDiferença para o campeão por recorte\n", decomp.to_string(index=False))
    print("\nPontos reais x esperados pelo mercado\n", mercado.to_string(index=False))


if __name__ == "__main__":
    main()
