"""Detector de duas palmas. O áudio é analisado na memória e nunca é gravado."""

from __future__ import annotations

import numpy as np

TAXA = 16000
BLOCO = 160  # 10 ms


class DetectorPalmas:
    """Procura dois estalos curtos e altos, com silêncio antes e depois.

    Uma palma sobe de repente e some em poucos centésimos de segundo;
    fala e música continuam altas por mais tempo e são descartadas.
    """

    def __init__(
        self,
        pico_minimo: float = 0.05,   # 0 a 1; menor = mais sensível
        vezes_ruido: float = 8.0,    # quanto a palma supera o ruído do ambiente
        duracao_max: float = 0.18,   # palma mais longa que isso é descartada
        intervalo_min: float = 0.15,
        intervalo_max: float = 0.80,
        silencio_final: float = 0.35,  # evita acordar com aplausos
        brilho_minimo: float = 0.20,   # descarta batidas graves na mesa
    ) -> None:
        self.pico_minimo = pico_minimo
        self.vezes_ruido = vezes_ruido
        self.duracao_max = duracao_max
        self.intervalo_min = intervalo_min
        self.intervalo_max = intervalo_max
        self.silencio_final = silencio_final
        self.brilho_minimo = brilho_minimo
        self.ruido = 0.005
        self.reiniciar()

    def reiniciar(self) -> None:
        self._t = 0.0
        self._inicio: float | None = None
        self._pico = 0.0
        self._brilho = 0.0
        self._palmas: list[float] = []

    def processar(self, bloco: np.ndarray) -> bool:
        """Recebe 10 ms de áudio (float, -1 a 1). True quando ouve duas palmas."""
        self._t += len(bloco) / TAXA
        pico = float(np.max(np.abs(bloco)))
        limiar = max(self.pico_minimo, self.ruido * self.vezes_ruido)

        if self._inicio is None:
            if pico >= limiar:
                self._inicio = self._t
                self._pico = pico
                self._brilho = self._medir_brilho(bloco)
                return False
            self.ruido = 0.98 * self.ruido + 0.02 * pico
        else:
            if pico > self._pico:
                self._pico = pico
                self._brilho = max(self._brilho, self._medir_brilho(bloco))
            duracao = self._t - self._inicio
            if pico < max(self._pico * 0.25, self.ruido * 2):
                inicio, self._inicio = self._inicio, None
                if duracao <= self.duracao_max and self._brilho >= self.brilho_minimo:
                    self._registrar(inicio)
                else:
                    self._palmas.clear()
            elif duracao > self.duracao_max:
                self._palmas.clear()  # som contínuo: fala, música...
                if duracao > 1.0:  # o ambiente ficou barulhento; adapta
                    self.ruido = max(self.ruido, pico / self.vezes_ruido)
                    self._inicio = None
            return False

        if self._palmas and self._t - self._palmas[-1] > self.intervalo_max:
            self._palmas.clear()
        if len(self._palmas) == 2 and self._t - self._palmas[-1] >= self.silencio_final:
            self._palmas.clear()
            return True
        return False

    def _registrar(self, instante: float) -> None:
        if self._palmas and instante - self._palmas[-1] < self.intervalo_min:
            return  # eco da mesma palma
        self._palmas.append(instante)

    @staticmethod
    def _medir_brilho(bloco: np.ndarray) -> float:
        """Fração da energia acima de 1 kHz."""
        espectro = np.abs(np.fft.rfft(bloco * np.hanning(len(bloco)))) ** 2
        freq = np.fft.rfftfreq(len(bloco), 1 / TAXA)
        return float(espectro[freq >= 1000].sum() / (espectro.sum() + 1e-12))


def ajustar(blocos: list[np.ndarray]) -> tuple[dict | None, dict]:
    """A partir de 10 em 10 ms de áudio com palmas, calcula os limites do detector."""
    picos = np.array([float(np.abs(b).max()) for b in blocos])
    ruido, topo = float(np.median(picos)), float(picos.max())
    eventos, i = [], 0
    while i < len(picos):
        if picos[i] >= max(topo * 0.3, ruido * 4, 0.004):
            fim, alto = i, picos[i]
            while fim < len(picos) and picos[fim] >= max(alto * 0.25, ruido * 2):
                alto = max(alto, picos[fim])
                fim += 1
            brilho = max(DetectorPalmas._medir_brilho(b) for b in blocos[i:min(fim, i + 3)])
            eventos.append((alto, (fim - i) * BLOCO / TAXA, brilho))
            i = fim + 3
        else:
            i += 1
    curtos = [e for e in eventos if e[1] <= 0.35]
    resumo = {"ruido": round(ruido, 4), "maximo": round(topo, 4),
              "eventos": [tuple(round(float(v), 3) for v in e) for e in eventos[:16]]}
    if len(curtos) < 4 or topo < 0.01:
        return None, resumo
    altos, duracoes, brilhos = (np.array(v) for v in zip(*curtos))
    return {"pico_minimo": round(float(np.clip(np.median(altos) * 0.35, 0.008, 0.3)), 4),
            "duracao_max": round(float(np.clip(np.percentile(duracoes, 90) * 1.5, 0.12, 0.35)), 3),
            "brilho_minimo": round(float(np.clip(np.percentile(brilhos, 10) * 0.6, 0.05, 0.4)), 3)}, resumo
