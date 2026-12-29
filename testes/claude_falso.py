"""Faz o papel do Claude Code nos testes: lê perguntas em JSON e responde pelo roteiro do arquivo dado em JARVIS_ROTEIRO."""
import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stdin.reconfigure(encoding="utf-8")
roteiro = Path(os.environ["JARVIS_ROTEIRO"])
registro = roteiro.with_suffix(".registro")


def anotar(o):
    with registro.open("a", encoding="utf-8") as f:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")


def diz(o):
    print(json.dumps(o, ensure_ascii=False), flush=True)


anotar({"argumentos": sys.argv[1:], "chaves": [k for k in os.environ if k.startswith("ANTHROPIC_")]})
for linha in sys.stdin:
    try:
        anotar({"pergunta": json.loads(linha)["message"]["content"]})
    except ValueError:
        anotar({"pergunta": linha})
    passos = json.loads(roteiro.read_text(encoding="utf-8"))
    passo = passos.pop(0)
    roteiro.write_text(json.dumps(passos, ensure_ascii=False), encoding="utf-8")
    if passo == "cai":
        sys.exit(1)
    if "erro" in passo:
        diz({"type": "result", "is_error": True, "result": passo["erro"]})
        continue
    if passo.get("pesquisa"):
        diz({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": "WebSearch"}}})
    diz({"type": "stream_event", "event": {"type": "message_start"}})
    for i in range(0, len(passo["texto"]), 7):
        diz({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": passo["texto"][i:i + 7]}}})
    diz({"type": "result", "is_error": False, "result": passo["texto"]})
