"""Monta o calendário completo (todas as competições) de Palmeiras e Flamengo.

Fonte: páginas de temporada da Wikipédia em inglês (ex.: "2026 SE Palmeiras season"),
lidas como wikitext. Coordenadas das cidades vêm da base GeoNames (pacote geonamescache).

Saída: data/calendario.csv, um jogo por linha, com:
  descanso (dias desde o jogo anterior), km desde o jogo anterior,
  km nos 7 dias anteriores, jogos nos 14 dias anteriores.
"""
from __future__ import annotations

import math
import re
import unicodedata
import time
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
CACHE = RAIZ / "data" / "wiki"
SAIDA = RAIZ / "data" / "calendario.csv"
UA = {"User-Agent": "netodos-analysis/0.1 (open football research script)"}

TEMPORADAS = range(2021, 2027)
PAGINAS = {"Palmeiras": "{ano}_SE_Palmeiras_season",
           "Flamengo": "{ano}_CR_Flamengo_season"}

MESES = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], start=1)}


# ---------------------------------------------------------------- download
def _get(url: str, params: dict | None = None, tentativas: int = 6) -> requests.Response:
    """GET com espera crescente (a Wikipédia limita requisições em sequência)."""
    for i in range(tentativas):
        r = requests.get(url, params=params, headers=UA, timeout=60)
        if r.status_code == 200 and "too many requests" not in r.text[:200].lower():
            return r
        time.sleep(20 * (i + 1))
    r.raise_for_status()
    raise RuntimeError(f"Wikipédia recusou a requisição: {url}")


def wikitext(titulo: str) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / f"{titulo}.txt"
    if not arq.exists():
        r = _get("https://en.wikipedia.org/w/index.php",
                 {"title": titulo, "action": "raw"})
        arq.write_text(r.text, encoding="utf-8")
        time.sleep(3)
    return arq.read_text(encoding="utf-8")


# ---------------------------------------------------------------- parsing
def _campo(bloco: str, nome: str) -> str:
    m = re.search(r"\|\s*" + nome + r"\s*=\s*(.*)", bloco)
    return m.group(1).strip() if m else ""


def _link(texto: str) -> str:
    """'[[Estádio X|X]]' -> 'Estádio X' (alvo do primeiro link)."""
    m = re.search(r"\[\[([^\]|#]+)", texto)
    return m.group(1).strip() if m else ""


def _data(texto: str):
    m = re.search(r"(\d{1,2})\s+([A-Z][a-z]+)\s+(\d{4})", texto)
    if m and m.group(2) in MESES:
        return pd.Timestamp(int(m.group(3)), MESES[m.group(2)], int(m.group(1)))
    m = re.search(r"\{\{\s*[Ss]tart date[^|]*\|(\d{4})\|(\d{1,2})\|(\d{1,2})", texto)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def _competicao(titulo: str) -> str | None:
    t = titulo.lower()
    if "friendl" in t or "pre-season" in t:
        return None
    for chave, nome in (("libertadores", "Libertadores"), ("copa do brasil", "Copa do Brasil"),
                        ("série a", "Brasileirão"), ("serie a", "Brasileirão"),
                        ("brasileiro", "Brasileirão"), ("paulista", "Estadual"),
                        ("carioca", "Estadual"), ("recopa", "Recopa"),
                        ("supercopa", "Supercopa"), ("club world cup", "Mundial"),
                        ("intercontinental", "Mundial")):
        if chave in t:
            return nome
    return None


def jogos_da_pagina(texto: str, time_: str, ano: int) -> list[dict]:
    inicio = texto.find("Competitions")
    texto = texto[inicio:] if inicio > 0 else texto
    titulos = [(m.start(), len(m.group(1)), m.group(2))
               for m in re.finditer(r"\n(=+)\s*([^=\n]+?)\s*=+", texto)]
    caixas = [m.start() for m in re.finditer(r"\{\{\s*[Ff]ootball ?box", texto)]
    jogos = []
    for pos in caixas:
        # competição = último título de nível 3 antes da caixa
        nivel3 = [t for p, n, t in titulos if p < pos and n == 3]
        comp = _competicao(nivel3[-1]) if nivel3 else None
        if comp is None:
            continue
        fim = texto.find("\n}}", pos)
        bloco = texto[pos:fim]
        placar = re.match(r"\s*(\d+)\s*[–-]\s*(\d+)", re.sub(r"\[\[[^\]]*\|([^\]]*)\]\]", r"\1",
                                                                 _campo(bloco, "score")))
        data = _data(_campo(bloco, "date"))
        if not placar or data is None:
            continue  # jogo adiado/não disputado
        t1, t2 = _campo(bloco, "team1"), _campo(bloco, "team2")
        mandante = time_ in t1
        g1, g2 = int(placar.group(1)), int(placar.group(2))
        jogos.append({
            "Time": time_, "Temporada": ano, "Data": data, "Competicao": comp,
            "Adversario": re.sub(r"\{\{[^}]*\}\}|\[\[[^\]|]*\||[\[\]]", "", t2 if mandante else t1).strip(),
            "Mando": "Casa" if mandante else "Fora",
            "GP": g1 if mandante else g2, "GC": g2 if mandante else g1,
            "Estadio": _link(_campo(bloco, "stadium")),
            "Cidade": _link(_campo(bloco, "location")),
        })
    return jogos


# ---------------------------------------------------------------- geografia
PAISES = {"BR", "AR", "CL", "CO", "EC", "PE", "PY", "UY", "BO", "VE", "US", "QA", "AE", "MA"}
NOMES_PAIS = {"brazil": "BR", "argentina": "AR", "chile": "CL", "colombia": "CO",
              "ecuador": "EC", "peru": "PE", "paraguay": "PY", "uruguay": "UY",
              "bolivia": "BO", "venezuela": "VE", "florida": "US", "new jersey": "US",
              "pennsylvania": "US", "qatar": "QA", "morocco": "MA"}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"\s*\(.*?\)", "", t).strip().lower()


_INDICE = None


def _indice():
    """Índice nome -> [(população, país, lat, lon)] das cidades GeoNames (>= 1000 hab.)."""
    global _INDICE
    if _INDICE is None:
        import geonamescache
        _INDICE = {}
        for c in geonamescache.GeonamesCache(min_city_population=1000).get_cities().values():
            if c["countrycode"] not in PAISES:
                continue
            nomes = {c["name"], *c.get("alternatenames", [])}
            for n in nomes:
                if n:
                    _INDICE.setdefault(_norm(n), []).append(
                        (c["population"], c["countrycode"], c["latitude"], c["longitude"]))
    return _INDICE


def coordenada_cidade(titulo: str) -> tuple[float, float]:
    """'Novo Horizonte, São Paulo' -> (lat, lon) da cidade mais populosa com esse nome,
    preferindo o país indicado depois da vírgula quando houver."""
    partes = [p.strip() for p in titulo.split(",")]
    pais = next((NOMES_PAIS[_norm(p)] for p in partes[1:] if _norm(p) in NOMES_PAIS), None)
    idx = _indice()
    for parte in partes:
        cands = idx.get(_norm(parte), [])
        if pais:
            cands = [c for c in cands if c[1] == pais] or cands
        if cands:
            _, _, lat, lon = max(cands)
            return float(lat), float(lon)
    return float("nan"), float("nan")


def km(a, b) -> float:
    (la1, lo1), (la2, lo2) = a, b
    if any(map(math.isnan, (la1, lo1, la2, lo2))):
        return float("nan")
    la1, lo1, la2, lo2 = map(math.radians, (la1, lo1, la2, lo2))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


# ---------------------------------------------------------------- montagem
def montar(forcar: bool = False) -> pd.DataFrame:
    if SAIDA.exists() and not forcar:
        return pd.read_csv(SAIDA, parse_dates=["Data"])
    jogos = []
    for time_, modelo in PAGINAS.items():
        for ano in TEMPORADAS:
            jogos += jogos_da_pagina(wikitext(modelo.format(ano=ano)), time_, ano)
    df = pd.DataFrame(jogos).drop_duplicates(["Time", "Data"])

    df[["lat", "lon"]] = [coordenada_cidade(c) for c in df["Cidade"]]

    df = df.sort_values(["Time", "Data"]).reset_index(drop=True)
    linhas = []
    for _, g in df.groupby("Time"):
        g = g.copy()
        g["Descanso"] = g["Data"].diff().dt.days
        pts = list(zip(g["lat"], g["lon"]))
        g["KmDesdeAnterior"] = [float("nan")] + [km(pts[i - 1], pts[i]) for i in range(1, len(pts))]
        datas = g["Data"].values
        km7, jogos14 = [], []
        for i, d in enumerate(datas):
            janela7 = (datas[:i + 1] > d - pd.Timedelta(days=7).to_timedelta64())
            km7.append(g["KmDesdeAnterior"].iloc[:i + 1][janela7].sum(min_count=1))
            jogos14.append(int(((datas[:i] >= d - pd.Timedelta(days=14).to_timedelta64())).sum()))
        g["Km7d"], g["Jogos14d"] = km7, jogos14
        linhas.append(g)
    df = pd.concat(linhas, ignore_index=True)
    df.to_csv(SAIDA, index=False)
    return df


if __name__ == "__main__":
    cal = montar(forcar=True)
    print(cal.groupby(["Time", "Temporada", "Competicao"]).size().unstack(fill_value=0))
    print("sem coordenadas:", cal["lat"].isna().sum())
