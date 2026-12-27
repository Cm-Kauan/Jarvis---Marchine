"""Confere a resposta do modelo contra o material que ele leu, antes de ela ser dita."""

from __future__ import annotations

import re

from textos import palavras, simples

_EXTENSO = {n: str(i) for i, n in enumerate("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze catorze quinze "
                                            "dezesseis dezessete dezoito dezenove vinte".split())} | {"duas": "2", "quatorze": "14", "trinta": "30"}


def _numeros(texto: str) -> set[str]:
    """Números normalizados: 1.234,50 e 1234.5 viram o mesmo valor."""
    achados = set()
    for n in re.findall(r"\d+(?:[.,]\d+)*", texto):
        if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", n):
            n = n.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", n):
            n = n.replace(",", "")
        else:
            n = n.replace(",", ".")
        try:
            achados.add(f"{float(n):g}" if n.count(".") <= 1 else n)
        except ValueError:
            achados.add(n)
    return achados


def sem_apoio(resposta: str, material: str) -> set[str]:
    """Números da resposta que não estão no material."""
    tem = _numeros(material) | {_EXTENSO[p] for p in simples(material).split() if p in _EXTENSO}
    faltam = _numeros(resposta) - tem
    # "5,65" pode ser arredondamento honesto de "5,6497".
    valores = [float(t) for t in tem if t.replace(".", "", 1).isdigit()]
    return {f for f in faltam if not (f.replace(".", "", 1).isdigit() and "." in f
                                      and any(round(v, len(f.split(".")[1])) == float(f) for v in valores))}


def melhor(resposta: str, achados: list[dict]) -> dict | None:
    """O resultado que mais combina com a resposta, para citar a fonte certa."""
    ditas, numeros = set(palavras(resposta)), _numeros(resposta)

    def nota(a: dict) -> int:
        texto = f"{a['titulo']} {a['texto']}"
        return len(ditas & set(palavras(texto))) + 3 * len(numeros & _numeros(texto))

    escolhido = max(achados, key=nota, default=None)
    return escolhido if escolhido and nota(escolhido) else None
