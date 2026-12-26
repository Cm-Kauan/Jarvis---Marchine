"""Baixa os modelos de voz e da chamada "Hey Jarvis". Não precisa de conta.

Com --todas-as-vozes, baixa também as do Piper (63 MB cada); sem isso, elas são
baixadas nas configurações, quando escolhidas.
"""

import os
import sys

import preferencias

PASTA = preferencias.pasta_modelos()
os.environ["HF_HOME"] = str(PASTA / "huggingface")

import httpx  # noqa: E402
from huggingface_hub import snapshot_download  # noqa: E402

import vozes  # noqa: E402

CHAMADA = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"

print("Pasta dos modelos:", PASTA)
snapshot_download("Systran/faster-whisper-small", token=False)
snapshot_download("hexgrad/Kokoro-82M", token=False, allow_patterns=[
    "config.json", "kokoro-v1_0.pth", "voices/pf_dora.pt", "voices/pm_alex.pt", "voices/pm_santa.pt"])
(PASTA / "wakeword").mkdir(parents=True, exist_ok=True)
for nome in ("melspectrogram.onnx", "embedding_model.onnx", "hey_jarvis_v0.1.onnx"):
    destino = PASTA / "wakeword" / nome
    if not destino.exists():
        resposta = httpx.get(CHAMADA + nome, follow_redirects=True, timeout=120)
        resposta.raise_for_status()
        destino.write_bytes(resposta.content)
if "--todas-as-vozes" in sys.argv:
    for codigo in vozes.VOZES:
        if not vozes.instalada(codigo):
            print("Voz", vozes.VOZES[codigo][0])
            vozes.baixar(codigo)
print("Pronto.")
