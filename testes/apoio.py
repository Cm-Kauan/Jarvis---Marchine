"""Prepara os testes: acha o código e isola preferências e memória em pasta temporária."""
import atexit
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "jarvis"))
sys.path.append(str(RAIZ / "libs"))
sys.stdout.reconfigure(encoding="utf-8")

import preferencias  # noqa: E402

TEMP = Path(tempfile.mkdtemp(prefix="jarvis-teste-"))
atexit.register(shutil.rmtree, TEMP, True)
prefs = preferencias.PADRAO | {"cofre": str(TEMP / "cofre")}
preferencias.DADOS, preferencias.ARQUIVO = TEMP, TEMP / "preferencias.json"
preferencias.ler = lambda: dict(prefs)
preferencias.guardar = lambda **novas: prefs.update(novas)
_falhas = []


def confere(nome: str, obtido, esperado=True) -> None:
    ok = obtido == esperado
    print("OK   " if ok else "FALHA", nome, "" if ok else f"-> {obtido!r}, esperado {esperado!r}", flush=True)
    if not ok:
        _falhas.append(nome)


def fim() -> None:
    print("falhas:", len(_falhas))
    raise SystemExit(bool(_falhas))
