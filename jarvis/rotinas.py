"""Rotinas: um nome que faz várias coisas em sequência, como "modo jogo". Guardam as frases, e não código."""

from __future__ import annotations

import json
import re

import preferencias
from textos import simples

MAXIMO_DE_PASSOS = 10


def _arquivo():
    return preferencias.DADOS / "rotinas.json"


def todas() -> dict[str, list[str]]:
    try:
        lidas = json.loads(_arquivo().read_text(encoding="utf-8"))
        return {str(n): [str(p) for p in passos][:MAXIMO_DE_PASSOS] for n, passos in lidas.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def guardar(nome: str, passos: list[str] | None) -> None:
    """Sem passos, apaga."""
    lista = todas()
    lista.pop(nome, None)
    if passos:
        lista[nome] = passos[:MAXIMO_DE_PASSOS]
    preferencias.DADOS.mkdir(parents=True, exist_ok=True)
    temporario = _arquivo().with_suffix(".tmp")
    temporario.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    temporario.replace(_arquivo())


def nome_limpo(texto: str) -> str:
    return re.sub(r"^(?:(?:a|o|minha|meu|uma|um) )?(?:(?:rotina|modo) )*(?:(?:de|do|da|para|pra) )?", "", simples(texto)).strip()


def separar(texto: str) -> list[str]:
    """"abre o Discord, a Steam e põe o volume em 40" são três passos; o verbo vale para o seguinte se faltar."""
    return [p for p in (x.strip(" .!?") for x in re.split(r"\s*[,;]\s*(?:e\s+)?(?:depois\s+)?|\s+e\s+(?:depois\s+)?|\s+depois\s+", texto, flags=re.I)) if p]
