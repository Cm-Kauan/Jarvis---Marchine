"""Gera uma frase em cada voz instalada e transcreve de volta. Não toca nada."""
import difflib
import os
import sys
import time

from apoio import confere, fim, prefs, preferencias

os.environ.setdefault("HF_HOME", str(preferencias.pasta_modelos() / "huggingface"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import torch  # noqa: F401,E402
import numpy as np  # noqa: E402
import vozes  # noqa: E402
from assistente import load_config, VoiceSession, em_wav  # noqa: E402
from textos import simples  # noqa: E402

FRASE = "Amanhã em São Paulo a mínima é de dezessete graus, com chance de chuva. Você quer que eu anote isso?"
sessao = VoiceSession(load_config())
s, ouvido = vozes.Sintetizador(sessao, sessao.get_tts_backend()), sessao.get_stt_backend()
for codigo in sys.argv[1:] or vozes.VOZES:
    if not vozes.instalada(codigo):
        print("----- não instalada:", codigo)
        continue
    inicio = time.time()
    som = s.sintetizar(FRASE, prefs | {"voz": codigo})
    demora = time.time() - inicio
    a16 = np.interp(np.arange(0, len(som) - 1, 1.5), np.arange(len(som)), som)
    ouvido_ = ouvido.transcribe(em_wav((np.clip(a16, -1, 1) * 32767).astype(np.int16)), format="wav", language="pt").text
    certo = simples(FRASE).replace("dezessete", "17")
    nota = difflib.SequenceMatcher(None, certo.split(), simples(ouvido_).replace("dezessete", "17").split()).ratio()
    print(f"{codigo:15} {len(som) / 24000:.1f}s em {demora:.1f}s, volume {np.sqrt(np.mean(som**2)):.3f}, acerto {nota:.0%}: {ouvido_}")
    confere(f"{codigo} é compreensível", nota >= 0.7)
rapida = s.sintetizar(FRASE, prefs | {"voz": "pm_alex", "velocidade": 1.4})
normal = s.sintetizar(FRASE, prefs | {"voz": "pm_alex"})
confere("velocidade muda a duração", len(rapida) < len(normal) * 0.85)
fim()
