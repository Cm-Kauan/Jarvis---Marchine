"""Avisa quando o computador precisa de atenção: disco enchendo, memória no fim, processador preso ou bateria acabando."""

from __future__ import annotations

import threading
import time

import psutil

import desempenho
import preferencias

PASSO = 60.0
DE_NOVO = 6 * 3600.0  # o mesmo aviso não volta antes disso
DISCO_A_CADA = 30     # minutos entre as medidas de disco
GB = 1024**3


def _maior(campo: str) -> str:
    """Programa que mais usa memória, somando os processos de mesmo nome."""
    soma: dict[str, float] = {}
    for p in psutil.process_iter(["name", campo]):
        valor = p.info.get(campo)
        if p.info["name"] and valor:
            soma[p.info["name"]] = soma.get(p.info["name"], 0) + valor.rss
    return max(soma, key=soma.get).removesuffix(".exe") if soma else ""


class Vigia(threading.Thread):
    """Chama `ao_avisar(texto)`. Com um jogo ou vídeo em tela cheia, espera ele acabar."""

    def __init__(self, ao_avisar) -> None:
        super().__init__(name="avisos-pc", daemon=True)
        self.ao_avisar = ao_avisar
        self._avisado: dict[str, float] = {}
        self._seguidas = {"memoria": 0, "cpu": 0}
        self._voltas = 0

    def run(self) -> None:
        psutil.cpu_percent()
        while True:
            time.sleep(PASSO)
            try:
                if preferencias.ler()["avisos_pc"]:
                    self.olhar(time.monotonic())
            except Exception as erro:
                print("Avisos do computador:", type(erro).__name__)

    def olhar(self, agora: float) -> None:
        achados = self._medir()
        if not achados or desempenho.tela_cheia():
            return
        for chave, texto in achados:
            if agora - self._avisado.get(chave, -DE_NOVO) >= DE_NOVO:
                self._avisado[chave] = agora
                self.ao_avisar(texto() if callable(texto) else texto)
                return  # um por vez

    def _medir(self) -> list[tuple]:
        achados = []
        bateria = psutil.sensors_battery()
        if bateria and not bateria.power_plugged and bateria.percent <= 15:
            achados.append(("bateria", f"A bateria está em {bateria.percent:.0f}%. É bom ligar o carregador."))
        memoria, cpu = psutil.virtual_memory().percent, psutil.cpu_percent()
        self._seguidas["memoria"] = self._seguidas["memoria"] + 1 if memoria >= 93 else 0
        self._seguidas["cpu"] = self._seguidas["cpu"] + 1 if cpu >= 95 else 0
        if self._seguidas["memoria"] >= 3:
            achados.append(("memoria", lambda: f"A memória do computador está quase cheia, em {memoria:.0f}%. Quem mais usa é o {_maior('memory_info')}."))
        if self._seguidas["cpu"] >= 10:
            achados.append(("cpu", "O processador está no máximo há 10 minutos. Se você não está fazendo nada pesado, vale olhar o Gerenciador de Tarefas."))
        if self._voltas % DISCO_A_CADA == 0:
            for d in psutil.disk_partitions():
                if "fixed" in d.opts:
                    uso = psutil.disk_usage(d.mountpoint)
                    if uso.free < min(5 * GB, uso.total * 0.1):
                        livre = f"{uso.free / GB:.1f}".replace(".", ",")
                        achados.append((d.mountpoint, f"O disco {d.mountpoint[0]} está quase cheio: restam {livre} gigabytes."))
        self._voltas += 1
        return achados
