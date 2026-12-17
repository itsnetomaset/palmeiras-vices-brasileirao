"""Vídeo 2: o Abel tem razão? Quanto custa jogar com pouco descanso.

Exposição (calculada com TODAS as competições, via calendario.py):
  - Descanso: dias desde o jogo anterior
  - KmDesdeAnterior: distância entre a cidade do jogo anterior e a deste jogo
  - Jogos14d: jogos disputados nos 14 dias anteriores

Resultado (medido só no Brasileirão, onde há odds de fechamento):
  - Lente A, "além do mercado": pontos reais - pontos esperados pelas odds
  - Lente B, "efeito total": regressão de pontos com força do adversário
    (pontos por jogo dele na temporada) e mando de campo, sem usar odds.
    Necessária porque as odds já embutem parte do cansaço e do rodízio.

Uso:  python src/analise_calendario.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from analise_vices import tabela_final, visao_por_time
from calendario import montar
from coleta import carregar

SAIDA = Path(__file__).resolve().parents[1] / "outputs"
NOME_FD = {"Palmeiras": "Palmeiras", "Flamengo": "Flamengo RJ"}
FAIXAS = [(-1, 3, "até 3 dias"), (3, 4, "4 dias"), (4, 99, "5+ dias")]
CORES = {"Palmeiras": "#2a9d5c", "Flamengo": "#c44e52"}
rng = np.random.default_rng(42)


def faixa(d):
    for lo, hi, nome in FAIXAS:
        if lo < d <= hi:
            return nome
    return None


def base() -> pd.DataFrame:
    cal = montar()
    liga = visao_por_time(carregar())
    tab = tabela_final(liga)
    ppg = (tab.assign(PPG=tab["Pts"] / tab["Jogos"])
              .set_index(["Temporada", "Time"])["PPG"])

    linhas = []
    for time_, nome_fd in NOME_FD.items():
        c = cal[(cal["Time"] == time_) & (cal["Competicao"] == "Brasileirão")]
        l = liga[liga["Time"] == nome_fd][["Data", "Temporada", "Adversario", "Local",
                                           "Pts", "xPts"]]
        # casa por data exata; se não achar, tenta ±1 dia (fuso/horário)
        for r in c.itertuples():
            m = l[l["Data"] == r.Data]
            if m.empty:
                m = l[(l["Data"] - r.Data).abs() <= pd.Timedelta(days=1)]
            if len(m) != 1:
                continue
            m = m.iloc[0]
            linhas.append({
                "Time": time_, "Temporada": r.Temporada, "Data": r.Data,
                "Adversario": m["Adversario"], "Mando": m["Local"],
                "Pts": m["Pts"], "xPts": m["xPts"],
                "ForcaAdv": ppg.get((m["Temporada"], m["Adversario"])),
                "Descanso": r.Descanso, "KmDesdeAnterior": r.KmDesdeAnterior,
                "Jogos14d": r.Jogos14d,
            })
    df = pd.DataFrame(linhas).dropna(subset=["Descanso"])
    df["Faixa"] = df["Descanso"].apply(faixa)
    df["Residuo"] = df["Pts"] - df["xPts"]
    df["Viagem"] = pd.cut(df["KmDesdeAnterior"], [-1, 300, 1500, 1e5],
                          labels=["até 300 km", "300 a 1.500 km", "mais de 1.500 km"])
    return df


def ic_bootstrap(x, n=5000):
    x = np.asarray(x, dtype=float)
    medias = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return x.mean(), np.percentile(medias, 2.5), np.percentile(medias, 97.5)


def resumo_por(df, coluna, ordem):
    linhas = []
    for time_ in ["Palmeiras", "Flamengo", "Ambos"]:
        sub = df if time_ == "Ambos" else df[df["Time"] == time_]
        for g in ordem:
            s = sub[sub[coluna] == g]
            if len(s) < 5:
                continue
            m, lo, hi = ic_bootstrap(s["Residuo"])
            linhas.append({"Time": time_, coluna: g, "Jogos": len(s),
                           "Pts_por_jogo": round(s["Pts"].mean(), 2),
                           "xPts_por_jogo": round(s["xPts"].mean(), 2),
                           "Pts_menos_xPts": round(m, 2),
                           "IC95_inf": round(lo, 2), "IC95_sup": round(hi, 2)})
    return pd.DataFrame(linhas)


def regressao(df):
    d = df.dropna(subset=["ForcaAdv"]).copy()
    d["Curto"] = (d["Descanso"] <= 3).astype(int)
    d["Km1000"] = d["KmDesdeAnterior"] / 1000
    d["Casa"] = (d["Mando"] == "Casa").astype(int)
    formula = "Pts ~ Curto + Km1000 + Jogos14d + Casa + ForcaAdv + C(Time)"
    total = smf.ols(formula, d).fit(cov_type="HC1")
    alem = smf.ols("Residuo ~ Curto + Km1000 + Jogos14d + C(Time)", d).fit(cov_type="HC1")
    return total, alem, d


def grafico_faixas(res):
    ordem = [f[2] for f in FAIXAS]
    fig, eixo = plt.subplots(figsize=(8, 4.8))
    larg = 0.38
    for k, time_ in enumerate(["Palmeiras", "Flamengo"]):
        r = res[res["Time"] == time_].set_index("Faixa").reindex(ordem)
        x = np.arange(len(ordem)) + (k - 0.5) * larg
        eixo.bar(x, r["Pts_menos_xPts"], larg, color=CORES[time_], label=time_)
        eixo.errorbar(x, r["Pts_menos_xPts"],
                      yerr=[r["Pts_menos_xPts"] - r["IC95_inf"], r["IC95_sup"] - r["Pts_menos_xPts"]],
                      fmt="none", ecolor="black", capsize=3, lw=1)
    eixo.axhline(0, color="black", lw=.8)
    n = res.pivot(index="Faixa", columns="Time", values="Jogos").reindex(ordem)
    eixo.set_xticks(range(len(ordem)),
                    [f"{o}\n(PAL {int(n.loc[o, 'Palmeiras'])} | FLA {int(n.loc[o, 'Flamengo'])} jogos)"
                     for o in ordem])
    eixo.set_xlabel("Dias desde o jogo anterior (qualquer competição)")
    eixo.set_ylabel("Pontos por jogo acima do esperado pelas odds")
    eixo.set_title("Brasileirão 2021–2026: rendimento x descanso (barras = IC 95%)")
    eixo.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(SAIDA / "descanso_vs_rendimento.png", dpi=200)
    plt.close(fig)


def grafico_carga(cal):
    c = cal.copy()
    c["Curto"] = c["Descanso"] <= 3
    g = c.groupby(["Time", "Temporada"]).agg(Jogos=("Data", "size"),
                                             Km=("KmDesdeAnterior", "sum"),
                                             Curtos=("Curto", "sum")).reset_index()
    g.to_csv(SAIDA / "carga_por_temporada.csv", index=False)
    fig, eixos = plt.subplots(1, 2, figsize=(11, 4.2))
    for time_, sub in g.groupby("Time"):
        eixos[0].plot(sub["Temporada"], sub["Km"] / 1000, marker="o", color=CORES[time_], label=time_)
        eixos[1].plot(sub["Temporada"], sub["Curtos"], marker="o", color=CORES[time_], label=time_)
    eixos[0].set_title("Mil km entre cidades-sede de jogos, por temporada")
    eixos[1].set_title("Jogos com até 3 dias desde o anterior, por temporada")
    for e in eixos:
        e.grid(alpha=.3)
        e.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(SAIDA / "carga_por_temporada.png", dpi=200)
    plt.close(fig)
    return g


def main():
    SAIDA.mkdir(exist_ok=True)
    cal = montar()
    df = base()
    df.to_csv(SAIDA / "brasileirao_com_descanso.csv", index=False)

    por_faixa = resumo_por(df, "Faixa", [f[2] for f in FAIXAS])
    por_viagem = resumo_por(df, "Viagem", ["até 300 km", "300 a 1.500 km", "mais de 1.500 km"])
    por_faixa.to_csv(SAIDA / "descanso_resumo.csv", index=False)
    por_viagem.to_csv(SAIDA / "viagem_resumo.csv", index=False)
    carga = grafico_carga(cal)
    grafico_faixas(por_faixa)
    total, alem, d = regressao(df)

    curto = df[df["Descanso"] <= 3]["Pts"]
    longo = df[df["Descanso"] > 3]["Pts"]
    ep = np.sqrt(curto.var() / len(curto) + longo.var() / len(longo))
    mde = 2.8 * ep  # efeito mínimo detectável (alfa 5%, poder 80%)
    print(f"Efeito mínimo detectável: {mde:.2f} pts/jogo ({mde*38:.0f} pts em 38 rodadas)")
    print("Jogos de Brasileirão casados com o calendário:", len(df),
          df.groupby("Time").size().to_dict())
    print("\nCarga por temporada\n", carga.to_string(index=False))
    print("\nPor faixa de descanso\n", por_faixa.to_string(index=False))
    print("\nPor viagem desde o jogo anterior\n", por_viagem.to_string(index=False))
    print("\nEfeito total (Pts), controles: força adv., mando, time\n",
          total.summary().tables[1])
    print("\nEfeito além do mercado (Pts - xPts)\n", alem.summary().tables[1])
    with open(SAIDA / "regressoes.txt", "w", encoding="utf-8") as f:
        f.write(str(total.summary()) + "\n\n" + str(alem.summary()))


if __name__ == "__main__":
    main()
