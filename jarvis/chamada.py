"""Detector local da chamada "Hey Jarvis" (modelos do openWakeWord, em ONNX).

Recebe áudio de 16 kHz em pedaços de 80 ms. Nada é gravado em disco.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import onnxruntime as ort

import preferencias

PASTA = preferencias.pasta_modelos() / "wakeword"
PEDACO = 1280  # 80 ms


class DetectorChamada:
    def __init__(self, limiar: float = 0.35, pasta: Path = PASTA) -> None:
        opcoes = ort.SessionOptions()
        opcoes.intra_op_num_threads = opcoes.inter_op_num_threads = 1
        opcoes.log_severity_level = 3

        def abrir(nome: str) -> ort.InferenceSession:
            return ort.InferenceSession(str(pasta / nome), opcoes, providers=["CPUExecutionProvider"])

        self._mel = abrir("melspectrogram.onnx")
        self._emb = abrir("embedding_model.onnx")
        self._cls = abrir("hey_jarvis_v0.1.onnx")
        self._n = [s.get_inputs()[0].name for s in (self._mel, self._emb, self._cls)]
        self.limiar = limiar
        self._acaso = np.random.default_rng(0)
        self.reiniciar()

    def reiniciar(self) -> None:
        self._som = np.zeros(PEDACO + 480, np.float32)
        self._quadros = np.ones((76, 32), np.float32)
        self._marcas = np.zeros((16, 96), np.float32)
        self._contagem = 0
        for _ in range(16):  # preenche o histórico com silêncio
            self.nota(np.zeros(PEDACO, np.int16))
        self._contagem = 0

    def nota(self, pcm: np.ndarray) -> float:
        """Recebe 1280 amostras int16; devolve de 0 a 1 o quanto parece a chamada."""
        # Headsets com redução de ruído entregam silêncio absoluto, que confunde o
        # modelo. Um ruído inaudível subiu os acertos de 7 para 10 em 12 no teste.
        pcm = np.round(pcm + self._acaso.normal(0, 20, len(pcm))).astype(np.float32)
        self._som = np.concatenate([self._som[-480:], pcm])
        mel = self._mel.run(None, {self._n[0]: self._som[None]})[0]
        mel = mel.reshape(-1, 32) / 10 + 2
        self._quadros = np.concatenate([self._quadros, mel])[-76:]
        marca = self._emb.run(None, {self._n[1]: self._quadros[None, :, :, None].astype(np.float32)})[0]
        self._marcas = np.concatenate([self._marcas, marca.reshape(1, 96)])[-16:]
        return float(self._cls.run(None, {self._n[2]: self._marcas[None]})[0].reshape(-1)[0])

    def processar(self, pcm: np.ndarray) -> bool:
        self._contagem += 1
        return self.nota(pcm) >= self.limiar and self._contagem > 3
