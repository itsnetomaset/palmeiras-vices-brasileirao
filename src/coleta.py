"""Coleta dos jogos do Brasileirão Série A (resultados e odds de fechamento).

Fonte: football-data.co.uk (arquivo público "new/BRA.csv", temporadas desde 2012).
O arquivo é baixado uma vez e guardado em data/BRA.csv.
"""
from pathlib import Path

import pandas as pd
import requests

URL = "https://www.football-data.co.uk/new/BRA.csv"
RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "data" / "BRA.csv"


def baixar(forcar: bool = False) -> Path:
    """Baixa o CSV (se ainda não existir localmente) e devolve o caminho."""
    if ARQUIVO.exists() and not forcar:
        return ARQUIVO
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    resposta = requests.get(URL, timeout=60)
    resposta.raise_for_status()
    ARQUIVO.write_bytes(resposta.content)
    return ARQUIVO


def carregar(forcar: bool = False) -> pd.DataFrame:
    """Devolve um DataFrame limpo, um jogo por linha, só da Série A."""
    df = pd.read_csv(baixar(forcar), encoding="utf-8-sig")
    df = df[df["League"].str.contains("Serie A", na=False)].copy()
    df["Data"] = pd.to_datetime(df["Date"], dayfirst=True)
    df = df.rename(
        columns={"Season": "Temporada", "Home": "Mandante", "Away": "Visitante",
                 "HG": "GolsMandante", "AG": "GolsVisitante"}
    )
    df = df.dropna(subset=["GolsMandante", "GolsVisitante"])
    df[["GolsMandante", "GolsVisitante"]] = df[["GolsMandante", "GolsVisitante"]].astype(int)
    df["Temporada"] = df["Temporada"].astype(int)
    return df.sort_values(["Temporada", "Data"]).reset_index(drop=True)


if __name__ == "__main__":
    jogos = carregar(forcar=True)
    print(jogos.groupby("Temporada").size().to_string())
