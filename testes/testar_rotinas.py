"""Rotinas, interromper falando, avisos do computador e ver a tela. Tudo simulado: nada abre, toca ou sai daqui."""
import threading
import time
from types import SimpleNamespace as N

import numpy as np
from apoio import confere, fim, prefs

import assistente
import avisos_pc
import claude
import ferramentas as f
import rotinas
import tela

prefs.update(claude=False, conversas=False, memoria=False, computador=True)
feitos = []


def finge(nome, resposta=""):
    def funcao(*a):
        feitos.append((nome, *a))
        return "fala", resposta
    funcao.__name__ = nome
    setattr(f, nome, funcao)


finge("abrir", "Abrindo."), finge("volume", ""), finge("fechar", "Não achei esse programa aberto."), finge("previsao_do_tempo", "Faz 25 graus.")
a = assistente.Assistente(lambda *x: None, lambda v: None)
a.pref = dict(prefs)
a._gerar = lambda *x, **k: {"content": "MODELO"}

# ---------- rotinas ----------
confere("cria", a.perguntar("cria a rotina modo jogo: abre o Discord, a Steam e coloca o volume em 40").startswith("Pronto, a rotina jogo vai: "))
confere("três passos", len(rotinas.todas()["jogo"]), 3)
confere("usa", a.perguntar("modo jogo"), "Modo jogo ligado.")
confere("na ordem", [x[0] for x in feitos], ["abrir", "abrir", "volume"])
confere("o verbo vale para o seguinte", "steam" in feitos[1][1].lower())
confere("pergunta o que fazer se não existe", "O que a rotina trabalho deve fazer?" in a.perguntar("ativa o modo trabalho"))
confere("e guarda a resposta", "clima" in a.perguntar("fecha o Discord e me diz como está o clima hoje"))
texto = a.perguntar("modo trabalho")
confere("diz o que respondeu e o que falhou", all(p in texto for p in ("25 graus", "Não consegui: fecha o Discord")))
for passo in ("desliga o computador", "manda oi pra Ana", "esquece que gosto de café", "apaga a rotina jogo"):
    confere(f"fora de rotina: {passo}", f._passo(passo), None)
confere("lista", all(n in a.perguntar("quais são as minhas rotinas?") for n in ("jogo", "trabalho")))
confere("apagar pede confirmação", (a.perguntar("apaga a rotina jogo"), "jogo" in rotinas.todas()), ("Apago a rotina jogo?", True))
confere("apaga", (a.perguntar("sim"), "jogo" in rotinas.todas()), ("Pronto, apaguei a rotina jogo.", False))
for frase in ("modo de preparo do bolo", "qual o melhor modo de estudar", "modo avião"):
    p = f.entender_pedidos(frase)
    confere(f"não é rotina: {frase}", bool(p) and "rotina" in p[0][0].__name__, False)

# ---------- interromper falando ----------
class Mic:
    def __init__(self, **k): pass
    def __enter__(self): return self
    def __exit__(self, *x): pass
    def read(self, n):
        time.sleep(0.01)
        return np.zeros((n, 1), np.int16), False


ouviu = threading.Event()
tocadas = []
assistente.sd = N(InputStream=Mic, PortAudioError=RuntimeError, play=lambda *x, **k: None, stop=lambda: None)
a.nome = N(reiniciar=lambda: None, processar=lambda pcm: ouviu.is_set(), limiar=0)
a.sintetizar = lambda frase: np.ones(24000 * 2, np.float32)
a.avisar = lambda estado, texto="", *x: tocadas.append(texto) if estado == "falando" else None
threading.Timer(0.5, ouviu.set).start()
antes = time.monotonic()
a.falar("Primeira frase comprida. Segunda frase comprida. Terceira frase comprida.")
confere("“Hey Jarvis” corta a fala", (a.cortar.is_set(), time.monotonic() - antes < 1.8, len(tocadas)), (True, True, 1))
confere("não sobra escuta aberta", [t.name for t in threading.enumerate() if t.name == "corte"], [])
passos = iter([np.zeros(10, np.int16), None])
a.ouvir = lambda: next(passos)
a.ouvido = N(pronto=True, transcrever=lambda x: "conta uma história")


def corta(*x, **k):
    a.cortar.set()
    return "história"


a.responder = corta
assistente.efeitos.tocar = lambda *x, **k: None
a.conversar()
confere("cortado, volta a ouvir em vez de encerrar", next(passos, "acabou"), "acabou")
a.cortar.clear(), ouviu.set()
a.pref["interromper"] = False
a.sintetizar = lambda frase: np.ones(2400, np.float32)
a.falar("Oi.")
confere("desligado, não escuta", a.cortar.is_set(), False)
confere("“para” encerra", assistente.conversa.encerra("para"))
confere("“para a música” não", assistente.conversa.encerra("para a música"), False)

# ---------- avisos do computador ----------
avisos, cheia = [], [False]
ps = N(sensors_battery=lambda: N(power_plugged=False, percent=9), virtual_memory=lambda: N(percent=50), cpu_percent=lambda: 5, process_iter=lambda c: [],
       disk_partitions=lambda: [N(opts="rw,fixed", mountpoint="C:\\"), N(opts="cdrom", mountpoint="E:\\")], disk_usage=lambda d: N(free=2 * avisos_pc.GB, total=200 * avisos_pc.GB))
avisos_pc.psutil = ps
avisos_pc.desempenho = N(tela_cheia=lambda: cheia[0])
v = avisos_pc.Vigia(avisos.append)
cheia[0] = True
v.olhar(0)
confere("espera a tela cheia acabar", avisos, [])
cheia[0], v._voltas = False, 0
v.olhar(1), v.olhar(2)
confere("bateria, uma vez só", avisos, ["A bateria está em 9%. É bom ligar o carregador."])
ps.sensors_battery, v._voltas = lambda: None, 0
v.olhar(3)
confere("disco quase cheio", avisos[-1], "O disco C está quase cheio: restam 2,0 gigabytes.")
ps.virtual_memory = lambda: N(percent=96)
ps.process_iter = lambda c: [N(info={"name": n, "memory_info": N(rss=r)}) for n, r in (("chrome.exe", 5), ("jogo.exe", 7), ("chrome.exe", 5))]
v.olhar(4), v.olhar(5)
confere("memória cheia por pouco tempo não avisa", len(avisos), 2)
v.olhar(6)
confere("memória cheia, com quem usa mais", "96%" in avisos[-1] and "chrome" in avisos[-1])
v.olhar(6 + avisos_pc.DE_NOVO + 1)
confere("volta a avisar horas depois", len(avisos), 4)

# ---------- ver a tela ----------
mandadas = []
claude.pronto = lambda: True
claude.ver_imagem = lambda instrucao, texto, foto: mandadas.append((texto, foto)) or "É um erro de disco."
tela.fotografar = lambda: "FOTO"
tela.titulos_visiveis = lambda: ["Bloco de Notas"]
confere("começa desligado", "desligado" in a.perguntar("o que é esse erro?"))
prefs.update(ver_tela=True)
confere("pergunta antes", (a.perguntar("o que é esse erro?"), mandadas), ("Vou mandar uma foto da sua tela para o Claude. Posso?", []))
confere("com o não, nada sai", (a.perguntar("não"), mandadas), ("Tudo bem, não olhei.", []))
a.perguntar("o que é esse erro?")
confere("com o sim, responde", (a.perguntar("sim"), len(mandadas)), ("É um erro de disco.", 1))
tela.titulos_visiveis = lambda: ["Bloco de Notas", "Nubank - Google Chrome"]
a.perguntar("o que você está vendo na minha tela?")
confere("com um banco aberto, não olha", ("banco" in a.perguntar("pode"), len(mandadas)), (True, 1))
for frase, certo in (("lê a tela pra mim", True), ("o que tem na tela?", True), ("tira um print da tela", False), ("minha tela quebrou, o que eu faço?", False), ("aumenta o brilho da tela", False)):
    p = f.entender_pedidos(frase)
    confere(f"tela: {frase}", bool(p) and p[0][0].__name__ == "ver_tela", certo)
fim()
