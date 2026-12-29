"""Baixa os modelos de voz e da chamada "Hey Jarvis". Não precisa de conta.

Com --todas-as-vozes, baixa também as do Piper (63 MB cada); sem isso, elas são
baixadas nas configurações, quando escolhidas.
"""

import shutil
import sys

import ouvido
import preferencias
import vozes

PASTA = preferencias.pasta_modelos()
CHAMADA = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"
RESUMOS = {
    "melspectrogram.onnx": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
    "embedding_model.onnx": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f",
    "hey_jarvis_v0.1.onnx": "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb",
}

print("Pasta dos modelos:", PASTA)
ouvido.baixar()
vozes.baixar_kokoro()
for nome, resumo in RESUMOS.items():
    if not (preferencias.pasta_modelo("wakeword") / nome).exists():
        vozes.baixar_arquivo(CHAMADA + nome, preferencias.pasta_modelo("wakeword") / nome, resumo)
if "--todas-as-vozes" in sys.argv:
    for codigo in vozes.VOZES:
        if not vozes.instalada(codigo):
            print("Voz", vozes.VOZES[codigo][0])
            vozes.baixar(codigo)
antigo = PASTA / "huggingface" / "hub" / "models--Systran--faster-whisper-small"  # o ouvido usado até a versão anterior
if ouvido.instalado() and antigo.exists():
    print("Removendo o motor de voz antigo")
    shutil.rmtree(antigo, ignore_errors=True)
print("Pronto.")
