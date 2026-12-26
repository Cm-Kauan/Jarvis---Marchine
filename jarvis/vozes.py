"""Vozes do assistente, todas locais: Kokoro, misturas do Kokoro e Piper.

O Piper roda direto no onnxruntime, com os fonemas do espeak que o Kokoro já usa.
"""

from __future__ import annotations

import hashlib
import io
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


def _pasta():
    return preferencias.pasta_modelos() / "piper"


def instalada(codigo: str) -> bool:
    if not codigo.startswith("piper_"):
        return True
    nome = codigo.removeprefix("piper_")
    return all((_pasta() / f"{nome}{fim}").exists() for fim in (".onnx", ".json"))


def baixar(codigo: str, progresso=lambda parte: None) -> None:
    """Baixa uma voz do Piper (63 MB) e confere se o arquivo chegou inteiro."""
    import httpx

    nome = codigo.removeprefix("piper_")
    _pasta().mkdir(parents=True, exist_ok=True)
    endereco = _ORIGEM.format(nome)
    for url, fim, resumo in ((endereco + ".json", ".json", _RESUMOS[nome][1]), (endereco, ".onnx", _RESUMOS[nome][0])):
        temporario, conta, feito = _pasta() / f"{nome}{fim}.parte", hashlib.sha256(), 0
        try:
            with httpx.stream("GET", url, follow_redirects=True, timeout=60) as r, open(temporario, "wb") as saida:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                for pedaco in r.iter_bytes(1 << 18):
                    saida.write(pedaco)
                    conta.update(pedaco)
                    feito += len(pedaco)
                    if total and fim == ".onnx":
                        progresso(feito / total)
            if conta.hexdigest() != resumo:
                raise RuntimeError(f"O arquivo da voz {nome} não confere")
            temporario.replace(_pasta() / f"{nome}{fim}")
        finally:
            temporario.unlink(missing_ok=True)


class Piper:
    def __init__(self, nome: str) -> None:
        import misaki.espeak  # noqa: F401  (aponta o phonemizer para o espeak que vem junto)
        import onnxruntime as ort
        from phonemizer.backend import EspeakBackend

        self.config = json.loads((_pasta() / f"{nome}.json").read_text(encoding="utf-8"))
        opcoes = ort.SessionOptions()
        opcoes.log_severity_level = 3
        self._rede = ort.InferenceSession(str(_pasta() / f"{nome}.onnx"), opcoes, providers=["CPUExecutionProvider"])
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

    def __init__(self, sessao, kokoro) -> None:
        self.sessao, self.kokoro = sessao, kokoro
        self._piper: tuple[str, Piper] | None = None
        self._trava = threading.Lock()

    def _receita(self, pref: dict) -> dict:
        receita = pref["mistura"] if pref["voz"] == "mistura" else VOZES.get(pref["voz"], VOZES["pf_dora"])[2]
        receita = {v: p for v, p in (receita or {}).items() if v in BASES and p > 0}
        return receita or {"pf_dora": 1}

    def _voz_kokoro(self, receita: dict) -> str:
        if len(receita) == 1:
            return next(iter(receita))
        partes = sorted(receita.items())
        nome = "p_" + "_".join(f"{v}{p}" for v, p in partes)
        canal = self.kokoro._ensure_pipeline("p")
        if nome not in canal.voices:
            for antiga in [n for n in canal.voices if n.startswith("p_")]:
                del canal.voices[antiga]
            total = sum(receita.values())
            canal.voices[nome] = sum(canal.load_single_voice(v) * (p / total) for v, p in partes)
        return nome

    def _gerar(self, frase: str, pref: dict, velocidade: float) -> tuple[np.ndarray, int]:
        import soundfile as sf

        codigo = pref["voz"]
        if codigo in VOZES and codigo.startswith("piper_") and instalada(codigo):
            if self._piper is None or self._piper[0] != codigo:
                self._piper = (codigo, Piper(codigo.removeprefix("piper_")))
            piper = self._piper[1]
            return piper.falar(frase, velocidade), piper.taxa
        audio = self.sessao._synthesize(self.kokoro, frase, {
            "output_format": "wav", "voice_id": self._voz_kokoro(self._receita(pref)), "speed": velocidade}).audio
        if not audio:
            return np.zeros(0, np.float32), TAXA
        return sf.read(io.BytesIO(audio), dtype="float32")

    def sintetizar(self, frase: str, pref: dict) -> np.ndarray:
        """Som em 24 kHz. O tom muda esticando o som; a velocidade compensa."""
        with self._trava:
            som, taxa = self._gerar(frase, pref, pref["velocidade"] / pref["tom"])
        passo = pref["tom"] * taxa / TAXA
        if len(som) and passo != 1.0:
            som = np.interp(np.arange(0, len(som) - 1, passo), np.arange(len(som)), som)
        return som.astype(np.float32)
