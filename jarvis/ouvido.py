"""Transcreve a fala com o Parakeet TDT 0.6b v3, da NVIDIA, direto no onnxruntime, que já é usado para falar.

O modelo descobre o idioma sozinho e, com muito ruído, às vezes escreve em cirílico ou grego. Aqui só valem letras latinas.
"""

from __future__ import annotations

import threading
import unicodedata
from pathlib import Path

import numpy as np

import preferencias

PASTA = "parakeet"
ORIGEM = "https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx/resolve/14bad591109f9512ad41f964d38c55b3c5d4a67e/"
ARQUIVOS = {
    "encoder-model.int8.onnx": "9aae7296cc0207f48dab8f983a8a359ec21cf7bdc224d0e70af1a817681cc441",
    "decoder_joint-model.int8.onnx": "4a4a463225c6fb65618ce2d26b4a38e825a372a170b7dcbc1cd23a3e6d6dc5b0",
    "nemo128.onnx": "52a876971ab68a567d3654ae5790234601146ca2808381204e00fdc5b99a3c07",
    "vocab.txt": "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d",
}
POR_PASSO = 10  # símbolos seguidos sem avançar no áudio; acima disso é repetição


def pasta() -> Path:
    return preferencias.pasta_modelo(PASTA)


def instalado() -> bool:
    return all((pasta() / nome).exists() for nome in ARQUIVOS)


def baixar() -> None:
    import vozes

    for nome, resumo in ARQUIVOS.items():
        if not (pasta() / nome).exists():
            vozes.baixar_arquivo(ORIGEM + nome, pasta() / nome, resumo)


def _estrangeiro(simbolo: str) -> bool:
    if simbolo.startswith("<") and simbolo.endswith(">") and simbolo != "<blk>":
        return True  # marcas de controle do modelo
    return any(c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") for c in simbolo)


class _Parakeet:
    def __init__(self, threads: int) -> None:
        import onnxruntime as ort

        def abrir(nome: str, n: int):
            opcoes = ort.SessionOptions()
            opcoes.log_severity_level = 3
            opcoes.intra_op_num_threads = n
            opcoes.enable_cpu_mem_arena = opcoes.enable_mem_pattern = False  # 120 MB a menos, na mesma velocidade
            opcoes.add_session_config_entry("session.intra_op.allow_spinning", "0")
            return ort.InferenceSession(str(pasta() / nome), opcoes, providers=["CPUExecutionProvider"])

        self.preparo, self.leitor, self.escritor = abrir("nemo128.onnx", 1), abrir("encoder-model.int8.onnx", threads), abrir("decoder_joint-model.int8.onnx", 1)
        linhas = (pasta() / "vocab.txt").read_text(encoding="utf-8").splitlines()
        self.simbolos = [linha.rsplit(" ", 1)[0].replace("\u2581", " ") for linha in linhas]
        self.vazio = self.simbolos.index("<blk>")
        self.proibidos = np.array([i for i, s in enumerate(self.simbolos) if _estrangeiro(s)])

    def transcrever(self, som: np.ndarray) -> str:
        tracos, tamanho = self.preparo.run(["features", "features_lens"], {"waveforms": som[None], "waveforms_lens": np.array([len(som)], np.int64)})
        lido, tamanho = self.leitor.run(["outputs", "encoded_lengths"], {"audio_signal": tracos, "length": tamanho})
        estado = np.zeros((2, 1, 640), np.float32), np.zeros((2, 1, 640), np.float32)
        ditos, t, seguidos = [], 0, 0
        while t < min(int(tamanho[0]), lido.shape[2]):
            saida, *novo = self.escritor.run(["outputs", "output_states_1", "output_states_2"], {
                "encoder_outputs": lido[:, :, t:t + 1], "targets": np.array([[ditos[-1] if ditos else self.vazio]], np.int32),
                "target_length": np.array([1], np.int32), "input_states_1": estado[0], "input_states_2": estado[1]})
            notas, avanco = saida.reshape(-1)[:len(self.simbolos)], int(saida.reshape(-1)[len(self.simbolos):].argmax())
            notas[self.proibidos] = -np.inf
            escolhido = int(notas.argmax())
            if escolhido != self.vazio:
                ditos.append(escolhido)
                estado = novo
                seguidos += 1
            if avanco or escolhido == self.vazio or seguidos >= POR_PASSO:
                t += max(1, avanco)
                seguidos = 0
        return " ".join("".join(self.simbolos[i] for i in ditos).split())


class Ouvido:
    """O modelo só entra na memória no primeiro uso, e pode sair dela: voltar leva uns 2 segundos de um SSD, ou até 9 de um HD."""

    def __init__(self, threads: int) -> None:
        self.threads = threads
        self._modelo: _Parakeet | None = None
        self._trava = threading.Lock()

    def carregar(self) -> None:
        with self._trava:
            self._abrir()

    def _abrir(self) -> _Parakeet:
        if self._modelo is None:
            self._modelo = _Parakeet(self.threads)
        return self._modelo

    @property
    def pronto(self) -> bool:
        return self._modelo is not None

    def soltar(self) -> None:
        with self._trava:
            self._modelo = None

    def transcrever(self, pcm: np.ndarray) -> str:
        """Recebe int16 em 16 kHz; nada passa pelo disco."""
        with self._trava:
            return self._abrir().transcrever(pcm.astype(np.float32) / 32768)
