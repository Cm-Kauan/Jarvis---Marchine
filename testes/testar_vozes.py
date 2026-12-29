"""Gera uma frase em cada voz instalada e transcreve de volta. Não toca nada."""
import difflib
import sys
import time

from apoio import confere, fim, prefs

import numpy as np  # noqa: E402
import vozes  # noqa: E402
from ouvido import Ouvido  # noqa: E402
from textos import simples  # noqa: E402

FRASE = "Amanhã em São Paulo a mínima é de dezessete graus, com chance de chuva. Você quer que eu anote isso?"
s, ouvido = vozes.Sintetizador(3), Ouvido(3)
for codigo in sys.argv[1:] or vozes.VOZES:
    if not vozes.instalada(codigo):
        print("----- não instalada:", codigo)
        continue
    inicio = time.time()
    som = s.sintetizar(FRASE, prefs | {"voz": codigo})
    demora = time.time() - inicio
    a16 = np.interp(np.arange(0, len(som) - 1, 1.5), np.arange(len(som)), som)
    ouvido_ = ouvido.transcrever((np.clip(a16, -1, 1) * 32767).astype(np.int16))
    certo = simples(FRASE).replace("dezessete", "17")
    nota = difflib.SequenceMatcher(None, certo.split(), simples(ouvido_).replace("dezessete", "17").split()).ratio()
    print(f"{codigo:15} {len(som) / 24000:.1f}s em {demora:.1f}s, volume {np.sqrt(np.mean(som**2)):.3f}, acerto {nota:.0%}: {ouvido_}")
    confere(f"{codigo} é compreensível", nota >= 0.7)
rapida = s.sintetizar(FRASE, prefs | {"voz": "pm_alex", "velocidade": 1.4})
normal = s.sintetizar(FRASE, prefs | {"voz": "pm_alex"})
confere("velocidade muda a duração", len(rapida) < len(normal) * 0.85)
fim()
