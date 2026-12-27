"""Cotações em reais, sem conta nem chave. O valor vem sempre com a fonte e a hora do dado."""

from __future__ import annotations

import re
from datetime import datetime

import httpx

from textos import simples

# palavra dita: (código, singular, plural, artigo)
MOEDAS = {
    "dolar": ("USD", "dólar", "dólares", "O"), "euro": ("EUR", "euro", "euros", "O"), "libra": ("GBP", "libra", "libras", "A"),
    "iene": ("JPY", "iene", "ienes", "O"), "peso argentino": ("ARS", "peso argentino", "pesos argentinos", "O"),
    "franco suico": ("CHF", "franco suíço", "francos suíços", "O"), "dolar canadense": ("CAD", "dólar canadense", "dólares canadenses", "O"),
    "bitcoin": ("BTC", "bitcoin", "bitcoins", "O"), "ethereum": ("ETH", "ethereum", "ethereums", "O"),
}
_FALADAS = {"dolares": "dolar", "euros": "euro", "libras": "libra", "ienes": "iene", "pesos argentinos": "peso argentino",
            "bitcoins": "bitcoin", "francos suicos": "franco suico", "dolares canadenses": "dolar canadense"}
_NOMES = "|".join(sorted([*MOEDAS, *_FALADAS], key=len, reverse=True))


def em_reais(valor: float) -> str:
    casas = 2 if valor >= 1 else 4
    return "R$ " + f"{valor:,.{casas}f}".replace(",", "x").replace(".", ",").replace("x", ".")


def _numero(texto: str) -> float:
    texto = texto.replace(" ", "")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        texto = texto.replace(".", "")
    return float(texto)


def pedido(texto: str) -> tuple[str, float] | None:
    """(moeda, quantidade) se a frase pergunta uma cotação; None se não for isso."""
    t = simples(texto.replace(",", "virgula")).replace("virgula", ",")
    achada = re.search(rf"\b({_NOMES})\b", t)
    if not achada or re.search(r"\b(por que|porque|historia|quem|quando|vai|previsao|ontem|semana|mes|ano|antes|sera|foi|estava)\b", t):
        return None
    if not re.search(r"\b(quanto|cotacao|valor|preco|vale|valendo|custa|converte|converter|converta|em reais)\b", t):
        return None
    if re.search(r"\b(real|reais) (em|para|pra) ", t):  # o caminho inverso fica com a pesquisa
        return None
    moeda = _FALADAS.get(achada.group(1), achada.group(1))
    numero = re.search(r"(\d[\d.,]*)( mil| milhao| milhoes)?\s+(?:de )?$", t[:achada.start()])
    quantidade = 1.0
    if numero:
        try:
            quantidade = _numero(numero.group(1).rstrip(".,")) * {" mil": 1e3, " milhao": 1e6, " milhoes": 1e6}.get(numero.group(2), 1)
        except ValueError:
            return None
    return moeda, quantidade


def _quando(momento: datetime, agora: datetime) -> str:
    if momento.date() == agora.date():
        return f"hoje às {momento:%H:%M}"
    return f"{momento:%d/%m} às {momento:%H:%M}"


def consultar(moeda: str, agora: datetime | None = None) -> tuple[float, str, str]:
    """(valor em reais, momento do dado, fonte)."""
    codigo, agora = MOEDAS[moeda][0], agora or datetime.now()
    try:
        r = httpx.get(f"https://economia.awesomeapi.com.br/json/last/{codigo}-BRL", timeout=8)
        r.raise_for_status()
        dado = r.json()[f"{codigo}BRL"]
        valor = float(dado["bid"])
        if valor > 0:
            return valor, _quando(datetime.fromtimestamp(int(dado["timestamp"])), agora), "AwesomeAPI"
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as erro:
        print("Cotação:", type(erro).__name__)
    if codigo != "USD":
        raise LookupError(moeda)
    r = httpx.get("https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados/ultimos/1", params={"formato": "json"}, timeout=8)
    r.raise_for_status()
    dado = r.json()[-1]
    return float(dado["valor"]), f"fechamento de {dado['data'][:5]}", "Banco Central"


def frase(moeda: str, quantidade: float = 1.0) -> str:
    valor, quando, fonte = consultar(moeda)
    _, singular, plural, artigo = MOEDAS[moeda]
    velho = "" if quando.startswith("hoje") else ", a última disponível"
    base = f"(cotação de {quando}{velho}). Fonte: {fonte}."
    if quantidade == 1:
        return f"{artigo} {singular} está em {em_reais(valor)} {base}"
    q = f"{quantidade:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".").removesuffix(",00")
    return f"{q} {plural} são {em_reais(valor * quantidade)}, com {artigo.lower()} {singular} a {em_reais(valor)} {base}"


