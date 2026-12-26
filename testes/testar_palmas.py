"""Testes com sons sintéticos; não usa o microfone."""
import apoio  # noqa: F401
import numpy as np
from palmas import BLOCO, TAXA, DetectorPalmas

rng = np.random.default_rng(7)


def cena(seg=3.0, ruido=0.003):
    return rng.normal(0, ruido, int(seg * TAXA))


def palma(x, t, vol=0.6, queda=0.012, grave=False):
    n = int(0.15 * TAXA)
    tt = np.arange(n) / TAXA
    som = np.sin(2 * np.pi * 120 * tt) if grave else rng.normal(0, 0.4, n)
    i = int(t * TAXA)
    x[i:i + n] += vol * som * np.exp(-tt / queda)
    return x


def fala(x, ini, fim):
    a, b = int(ini * TAXA), int(fim * TAXA)
    tt = np.arange(b - a) / TAXA
    voz = sum(np.sin(2 * np.pi * 140 * k * tt) / k for k in range(1, 20))
    x[a:b] += 0.2 * voz * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * tt))
    return x


def acordou(x):
    d = DetectorPalmas()
    x = np.clip(x, -1, 1)
    return sum(d.processar(x[i:i + BLOCO]) for i in range(0, len(x) - BLOCO + 1, BLOCO))


def seq(*ts, **k):
    x = cena(ruido=k.pop("ruido", 0.003))
    for t in ts:
        palma(x, t, **k)
    return x


casos = [
    ("duas palmas", seq(1, 1.4), 1),
    ("duas palmas rápidas", seq(1, 1.22), 1),
    ("duas palmas com ruído de ventilador", seq(1, 1.4, ruido=0.012), 1),
    ("duas palmas com eco na sala", seq(1, 1.4, queda=0.03), 1),
    ("silêncio", cena(), 0),
    ("uma palma", seq(1), 0),
    ("palmas muito afastadas", seq(0.6, 2.0), 0),
    ("aplausos", seq(*np.arange(0.5, 2.5, 0.3)), 0),
    ("fala", fala(cena(), 0.5, 2.3), 0),
    ("batidas graves na mesa", seq(1, 1.4, vol=0.6, grave=True, queda=0.03), 0),
]
falhas = 0
for nome, som, esperado in casos:
    ok = acordou(som) == esperado
    falhas += not ok
    print("OK   " if ok else "FALHA", nome)
print(f"{len(casos) - falhas}/{len(casos)} passaram")
raise SystemExit(bool(falhas))
