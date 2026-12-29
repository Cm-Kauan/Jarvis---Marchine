"""Vozes do assistente, todas locais: Kokoro, misturas do Kokoro e Piper.

As duas famílias rodam direto no onnxruntime, com os fonemas do espeak.
"""

from __future__ import annotations

import hashlib
import json
import threading
import unicodedata

import numpy as np

import preferencias

TAXA = 24000
BASES = {"pf_dora": "Dora", "pm_alex": "Alex", "pm_santa": "Santa"}
# código: (nome, descrição, receita). A receita diz quanto usar de cada voz do Kokoro.
VOZES = {
    "pf_dora": ("Dora", "feminina", {"pf_dora": 1}),
    "pm_alex": ("Alex", "masculina", {"pm_alex": 1}),
    "pm_santa": ("Santa", "masculina grave", {"pm_santa": 1}),
    "mix_iris": ("Íris", "feminina encorpada", {"pf_dora": 75, "pm_alex": 25}),
    "mix_davi": ("Davi", "masculina leve", {"pf_dora": 30, "pm_alex": 70}),
    "mix_leo": ("Léo", "masculina firme", {"pm_alex": 60, "pm_santa": 40}),
    "mordomo": ("Mordomo", "grave digital", {"pm_santa": 55, "pm_alex": 45}),
    "mistura": ("Sua mistura", "você escolhe", None),
    "piper_faber": ("Faber", "masculina clara", None),
    "piper_cadu": ("Cadu", "masculina jovem", None),
    "piper_jeff": ("Jeff", "masculina calma", None),
    "piper_edresson": ("Edresson", "masculina pausada", None),
}
_ORIGEM = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/{0}/medium/pt_BR-{0}-medium.onnx"
_RESUMOS = {  # sha256 do modelo e da configuração
    "faber": ("75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc", "6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261"),
    "cadu": ("d5a662e3f606d5a49dd29ba9ce90c304ae45dd9543f8b0c773bcb0de282499de", "28c27ae86debf5e304176c5be533bbb3a483e456f42272eeb7dbfede48dae741"),
    "jeff": ("82ddcdb01a0342f078bd89ce2815eda27185818d15e15f06fb9a72ac3bce94e1", "8dc6e33760a02bc217ae83f8a8ede973c08b0e46c240f48f7f9fb9f0dbe45e0b"),
    "edresson": ("823497d58c9af5972a5008a5aed25c25d73e6ad31413342a73993803967c0c6a", "44b9910549f9530e924049b8ef659d73f9d2f9ab50fd3a0b220c4a8736030652"),
}


_KOKORO = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231/"
# Precisão completa: o de 8 bits levou o triplo do tempo, e o de 16 gerou som inválido em uma das misturas.
_ARQUIVOS_KOKORO = {
    "model.onnx": ("onnx/", "8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb"),
    "tokenizer.json": ("", "77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34"),
    "pf_dora.bin": ("voices/", "3da7b5b2d91847ebf5646f57631af6ececae3c29a89cd300f06edf9aa6cfe9ee"),
    "pm_alex.bin": ("voices/", "0175c753f59c54e7fd5a995bedef0c5ff2fb67e0043dd3dcb2ae74ec2acbeb2a"),
    "pm_santa.bin": ("voices/", "8b012db3185778afe2e45a62cbad69db73021774fe68dda634bcc748a982eede"),
}


def _pasta(qual: str = "piper"):
    return preferencias.pasta_modelos() / qual


def instalada(codigo: str) -> bool:
    if not codigo.startswith("piper_"):
        return True
    nome = codigo.removeprefix("piper_")
    return all((_pasta() / f"{nome}{fim}").exists() for fim in (".onnx", ".json"))


def baixar_arquivo(url: str, destino, resumo: str, progresso=lambda parte: None) -> None:
    """Baixa e só põe no lugar se o arquivo chegou inteiro e é o esperado."""
    import httpx

    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario, conta, feito = destino.with_name(destino.name + ".parte"), hashlib.sha256(), 0
    try:
        with httpx.stream("GET", url, follow_redirects=True, timeout=60) as r, open(temporario, "wb") as saida:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            for pedaco in r.iter_bytes(1 << 18):
                saida.write(pedaco)
                conta.update(pedaco)
                feito += len(pedaco)
                if total:
                    progresso(feito / total)
        if conta.hexdigest() != resumo:
            raise RuntimeError(f"O arquivo {destino.name} não confere")
        temporario.replace(destino)
    finally:
        temporario.unlink(missing_ok=True)


def baixar(codigo: str, progresso=lambda parte: None) -> None:
    """Baixa uma voz do Piper (63 MB)."""
    nome = codigo.removeprefix("piper_")
    endereco = _ORIGEM.format(nome)
    baixar_arquivo(endereco + ".json", _pasta() / f"{nome}.json", _RESUMOS[nome][1])
    baixar_arquivo(endereco, _pasta() / f"{nome}.onnx", _RESUMOS[nome][0], progresso)


def baixar_kokoro() -> None:
    for nome, (pasta, resumo) in _ARQUIVOS_KOKORO.items():
        if not (_pasta("kokoro") / nome).exists():
            baixar_arquivo(f"{_KOKORO}{pasta}{nome}", _pasta("kokoro") / nome, resumo)


def _abrir_rede(caminho, threads: int):
    import onnxruntime as ort

    opcoes = ort.SessionOptions()
    opcoes.log_severity_level = 3
    opcoes.intra_op_num_threads = threads
    opcoes.enable_cpu_mem_arena = False  # 350 MB a menos de memória, por uns 10% a mais de tempo
    opcoes.add_session_config_entry("session.intra_op.allow_spinning", "0")  # não gasta processador à toa entre frases
    return ort.InferenceSession(str(caminho), opcoes, providers=["CPUExecutionProvider"])


def _mordomo(som: np.ndarray) -> np.ndarray:
    """Voz original de mordomo digital: limpa e próxima, com um leve eco metálico de alto-falante embutido."""
    if len(som) < 2:
        return som
    n = 1 << int(np.ceil(np.log2(len(som) + TAXA // 4)))
    hz = np.fft.rfftfreq(n, 1 / TAXA)
    tom = 1 / (1 + (75 / np.maximum(hz, 1)) ** 4)  # tira o ronco
    tom *= 1 + 0.55 * np.exp(-(np.log2(np.maximum(hz, 1) / 3200) / 0.7) ** 2)  # dicção
    tom *= 1 - 0.25 * np.exp(-(np.log2(np.maximum(hz, 1) / 420) / 0.6) ** 2)  # menos "caixa"
    sala = np.zeros(n)
    sala[0] = 1
    for ms, forca in ((7.1, 0.24), (11.3, -0.16), (17.9, 0.11), (29.0, 0.07)):
        sala[int(ms * TAXA / 1000)] += forca
    cauda = np.arange(TAXA // 6)
    sala[:len(cauda)] += np.random.default_rng(3).normal(0, 0.011, len(cauda)) * np.exp(-cauda / (TAXA * 0.045)) * (cauda > TAXA * 0.01)
    novo = np.fft.irfft(np.fft.rfft(som, n) * tom * np.fft.rfft(sala), n)[:len(som) + TAXA // 8]
    novo *= np.sqrt(np.mean(som**2)) / max(float(np.sqrt(np.mean(novo[:len(som)] ** 2))), 1e-9)
    return novo * min(1.0, 0.97 / max(float(np.abs(novo).max()), 1e-9))


class Kokoro:
    taxa = TAXA
    MAXIMO = 500  # símbolos por vez; a rede aceita 510

    def __init__(self, threads: int) -> None:
        from misaki.espeak import EspeakG2P

        pasta = _pasta("kokoro")
        self._rede = _abrir_rede(pasta / "model.onnx", threads)
        self._mapa = json.loads((pasta / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
        self._fonemas = EspeakG2P(language="pt-br")
        self._estilos = {v: np.fromfile(pasta / f"{v}.bin", np.float32).reshape(-1, 1, 256) for v in BASES}

    def falar(self, frase: str, velocidade: float, receita: dict) -> np.ndarray:
        ids = [self._mapa[c] for c in self._fonemas(frase)[0] if c in self._mapa]
        total = sum(receita.values())
        estilo = sum(self._estilos[v] * (p / total) for v, p in receita.items())
        partes = []
        for i in range(0, len(ids), self.MAXIMO):
            trecho = ids[i:i + self.MAXIMO]
            partes.append(self._rede.run(None, {
                "input_ids": np.array([[0, *trecho, 0]], np.int64), "style": estilo[len(trecho)].astype(np.float32),
                "speed": np.array([velocidade], np.float32)})[0].squeeze())
        som = np.concatenate(partes) if partes else np.zeros(0, np.float32)
        if not np.isfinite(som).all():
            raise FloatingPointError("a voz gerou som inválido")  # a resposta continua na tela
        return som


class Piper:
    def __init__(self, nome: str, threads: int) -> None:
        import misaki.espeak  # noqa: F401  (aponta o phonemizer para o espeak que vem junto)
        from phonemizer.backend import EspeakBackend

        self.config = json.loads((_pasta() / f"{nome}.json").read_text(encoding="utf-8"))
        self._rede = _abrir_rede(_pasta() / f"{nome}.onnx", threads)
        self._fonemas = EspeakBackend(self.config["espeak"]["voice"], preserve_punctuation=True, with_stress=True,
                                      language_switch="remove-flags")
        self.taxa = self.config["audio"]["sample_rate"]

    def codigos(self, fonemas: str) -> list[int]:
        mapa = self.config["phoneme_id_map"]
        ditongos = {"".join(d) for d in self.config.get("vowel_clusters") or ()}
        texto, ids, i = unicodedata.normalize("NFD", fonemas), [*mapa["^"], *mapa["_"]], 0
        while i < len(texto):
            simbolo = texto[i:i + 2] if texto[i:i + 2] in ditongos else texto[i]  # ditongo é um símbolo só
            i += len(simbolo)
            if simbolo in mapa:
                ids += [*mapa[simbolo], *mapa["_"]]
        return ids + mapa["$"]

    def falar(self, frase: str, velocidade: float) -> np.ndarray:
        ids = self.codigos("".join(self._fonemas.phonemize([frase])).strip())
        c = self.config["inference"]
        som = self._rede.run(None, {
            "input": np.array([ids], np.int64), "input_lengths": np.array([len(ids)], np.int64),
            "scales": np.array([c["noise_scale"], c["length_scale"] / velocidade, c["noise_w"]], np.float32)})[0].squeeze()
        if not som.size or (pico := float(np.abs(som).max())) < 1e-4:
            return som
        # Deixa todas na altura do Kokoro: umas saem bem mais baixas que outras.
        return som * min(0.047 / float(np.sqrt(np.mean(som**2))), 0.95 / pico)


class Sintetizador:
    """Transforma frases em som com a voz escolhida nas preferências."""

    def __init__(self, threads: int = 3) -> None:
        self.threads = threads
        self._aberta: tuple[str, object] | None = None  # só a voz em uso fica na memória
        self._trava = threading.Lock()

    def _receita(self, pref: dict) -> dict:
        receita = pref["mistura"] if pref["voz"] == "mistura" else VOZES.get(pref["voz"], VOZES["pf_dora"])[2]
        receita = {v: p for v, p in (receita or {}).items() if v in BASES and p > 0}
        return receita or {"pf_dora": 1}

    def _gerar(self, frase: str, pref: dict, velocidade: float) -> tuple[np.ndarray, int]:
        codigo = pref["voz"]
        do_piper = codigo in VOZES and codigo.startswith("piper_") and instalada(codigo)
        motor = codigo if do_piper else "kokoro"
        if self._aberta is None or self._aberta[0] != motor:
            self._aberta = None
            self._aberta = (motor, Piper(codigo.removeprefix("piper_"), self.threads) if do_piper else Kokoro(self.threads))
        voz = self._aberta[1]
        som = voz.falar(frase, velocidade) if do_piper else voz.falar(frase, velocidade, self._receita(pref))
        return som, voz.taxa

    def soltar(self) -> None:
        with self._trava:
            self._aberta = None

    def sintetizar(self, frase: str, pref: dict) -> np.ndarray:
        """Som em 24 kHz. O tom muda esticando o som; a velocidade compensa."""
        mordomo = pref["voz"] == "mordomo"
        tom, velocidade = pref["tom"] * (0.94 if mordomo else 1), pref["velocidade"] * (0.97 if mordomo else 1)
        with self._trava:
            som, taxa = self._gerar(frase, pref, velocidade / tom)
        passo = tom * taxa / TAXA
        if len(som) and passo != 1.0:
            som = np.interp(np.arange(0, len(som) - 1, passo), np.arange(len(som)), som)
        if mordomo:
            som = _mordomo(som)
        return som.astype(np.float32)
