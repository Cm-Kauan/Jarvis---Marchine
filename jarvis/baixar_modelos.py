"""Baixa os modelos de voz e da chamada "Hey Jarvis". Não precisa de conta.

Com --todas-as-vozes, baixa também as do Piper (63 MB cada); sem isso, elas são
baixadas nas configurações, quando escolhidas.
"""

import os
import sys

import preferencias

PASTA = preferencias.pasta_modelos()
os.environ["HF_HOME"] = str(PASTA / "huggingface")

from huggingface_hub import snapshot_download  # noqa: E402

import vozes  # noqa: E402

CHAMADA = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"
RESUMOS = {
    "melspectrogram.onnx": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
    "embedding_model.onnx": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f",
    "hey_jarvis_v0.1.onnx": "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb",
}

print("Pasta dos modelos:", PASTA)
snapshot_download("Systran/faster-whisper-small", token=False)
vozes.baixar_kokoro()
for nome, resumo in RESUMOS.items():
    if not (PASTA / "wakeword" / nome).exists():
        vozes.baixar_arquivo(CHAMADA + nome, PASTA / "wakeword" / nome, resumo)
if "--todas-as-vozes" in sys.argv:
    for codigo in vozes.VOZES:
        if not vozes.instalada(codigo):
            print("Voz", vozes.VOZES[codigo][0])
            vozes.baixar(codigo)
print("Pronto.")
