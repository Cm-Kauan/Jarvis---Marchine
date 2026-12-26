"""Comparação de textos sem acentos, usada pela memória e pelas ferramentas."""

from __future__ import annotations

import re
import unicodedata

COMUNS = {"meu", "meus", "minha", "minhas", "arquivo", "arquivos", "documento", "documentos", "sobre", "que", "com",
          "para", "uma", "dos", "das", "pasta", "pdf", "qual", "diz", "dizem", "procura", "procure", "nos", "tem",
          "falam", "fala", "busca", "como"}


def simples(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.]", " ", "".join(c for c in texto if not unicodedata.combining(c)))).strip()


def palavras(texto: str, ignorar=COMUNS) -> list[str]:
    """Palavras que importam, com o final cortado para casar "finanças" com "financeiro"."""
    return [p[:6] for p in simples(texto).replace(".", " ").split() if len(p) > 2 and p not in ignorar]
