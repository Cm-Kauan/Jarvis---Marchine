"""Exercita a ilha e as configurações sem o assistente. Com --imagens, refaz as figuras de docs/."""
import importlib.machinery
import importlib.util
import sys

from apoio import RAIZ, TEMP, confere, fim, prefs, preferencias

prefs["cor"], prefs["apresentado"], prefs["cofre"] = "azul", True, str(TEMP / "Documentos" / "Jarvis")
carregador = importlib.machinery.SourceFileLoader("ilha", str(RAIZ / "jarvis" / "ilha.pyw"))
ilha_ = importlib.util.module_from_spec(importlib.util.spec_from_loader("ilha", carregador))
carregador.exec_module(ilha_)
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import memoria  # noqa: E402
import painel  # noqa: E402
import vozes  # noqa: E402

app = QApplication(sys.argv)
fotos = {}


class Falso:
    """Assistente de mentira: só anota o que recebeu."""

    def __init__(self):
        self.recebido = []

    def pedir(self, *a):
        self.recebido.append(a)

    def recarregar(self, chave):
        self.recebido.append(("mudou", chave))


def foto(nome, largura=0, altura=0):
    ilha.tempo = 0.75
    ilha.desde = 0
    imagem = QImage(ilha.size() * 2, QImage.Format_ARGB32)
    imagem.setDevicePixelRatio(2)
    imagem.fill(QColor("#4A6B8A"))
    ilha.render(imagem)
    fotos[nome] = imagem


def esperar(condicao, limite=5000):
    """Espera a condição em vez de um tempo fixo, que falha com o computador ocupado."""
    while limite > 0 and not condicao():
        QTest.qWait(20)
        limite -= 20


def assentar():
    QTest.qWait(30)
    esperar(lambda: ilha.anim.state() == ilha.anim.State.Stopped)
    QTest.qWait(30)


ilha = ilha_.Ilha()
ilha.assistente = Falso()
ilha.relogio.timeout.disconnect()  # imagens iguais a cada execução
for nome, estado, texto, tarefa, sobre in (
        ("ouvindo", "ouvindo", "", "", False), ("pensando", "pensando", "Como está o clima hoje?", "", False),
        ("clima", "falando", "Agora em Curitiba faz 27 graus, parcialmente nublado. Mínima de 22 e máxima de 34 graus, com 78% de chance de chuva.", "clima", False),
        ("memoria", "falando", "Certo, vou lembrar disso.", "memoria", False),
        ("internet", "tarefa", "Pesquisando na internet…", "internet", False), ("abrir", "falando", "Abrindo Discord.", "abrir", False),
        ("erro", "erro", "Sem acesso ao microfone ou fone", "", False), ("parada", "dormindo", "", "", True)):
    ilha.sobre = sobre
    ilha.nivel = 0.4
    ilha.mudar(estado, texto, tarefa)
    assentar()
    foto(nome)
    confere(f"estado {nome} cabe na janela", ilha.w <= ilha_.LARGURA and ilha.h <= ilha_.ALTURA)

ilha.digitar()
assentar()
confere("campo de texto aparece", ilha.campo.isVisible())
ilha.campo.insert("que horas são")  # o QTest aborta com letras acentuadas
foto("digitar")
QTest.keyClick(ilha.campo, Qt.Key_Return)
esperar(lambda: ilha.campo is None)
confere("texto digitado chega ao assistente", ilha.assistente.recebido[-1], ("digitado", "que horas são"))
confere("campo fecha", ilha.campo, None)
ilha.mudar("pergunta", "Quer que eu esqueça isto: Eu almoço com Ana Souza aos domingos, no restaurante perto da praça?")
assentar()
foto("pergunta")
confere("pergunta reabre o campo", ilha.campo is not None)
ilha.mudar("ouvindo", "")
confere("chamada por voz fecha o campo", ilha.campo, None)
ilha.mudar("dormindo", "")

for fato in ("Eu gosto de café sem açúcar", "Minha irmã se chama Ana Souza e mora em Recife", "Meu projeto Horta Viva começa em março",
             "Eu almoço com Ana Souza aos domingos"):
    memoria.lembrar(fato)
memoria.lembrar("Aplicativo de receitas com o que tem na geladeira", "ideias")
instalada = vozes.instalada
vozes.instalada = lambda c: c != "piper_edresson"
prefs["voz"] = "mistura"
ilha.abrir_painel()
assentar()
n = ilha.painel
for i in range(5):
    n.ir(i)
    QTest.qWait(60)
    foto(f"painel{i}")
n.ir(1)
pagina = n.paginas.widget(1)
pagina.campo.setText("Ana")
confere("busca filtra", len(pagina.findChildren(painel.Lembrete)) >= 2)
pagina.campo.setText("Eu toco violão")
QTest.keyClick(pagina.campo, Qt.Key_Return)
confere("guarda pela tela", bool(memoria.buscar("violão")))
pagina.campo.setText("Minha senha é 1234")
QTest.keyClick(pagina.campo, Qt.Key_Return)
confere("recusa senha pela tela", "sensível" in pagina.aviso.text())
pagina.campo.setText("violão")
QTest.qWait(30)
cartao = pagina.rolagem.widget().findChild(painel.Lembrete)
cartao.tirar.click()
confere("esquecer pede segundo clique", cartao.tirar.text(), "Confirmar")
cartao.tirar.click()
confere("esquece pela tela", memoria.buscar("violão"), [])

vozes.baixar = lambda codigo, progresso: (_ for _ in ()).throw(OSError("sem internet"))
n.ir(0)
n.cartoes["piper_edresson"].click()
esperar(lambda: "Não consegui" in n.aviso_voz.text())
confere("falha no download avisa", "Não consegui baixar" in n.aviso_voz.text())
confere("voz não troca sem baixar", prefs["voz"], "mistura")
baixadas = set()
vozes.instalada = lambda c: c != "piper_edresson" or c in baixadas
vozes.baixar = lambda codigo, progresso: (progresso(0.5), baixadas.add(codigo))
n.cartoes["piper_edresson"].click()
esperar(lambda: prefs["voz"] == "piper_edresson")
confere("voz baixada é escolhida", prefs["voz"], "piper_edresson")
confere("mistura some com outra voz", n.mistura.isHidden())
vozes.instalada = instalada
n.fechar.emit()
esperar(lambda: ilha.painel is None)
confere("painel fecha", ilha.painel, None)

prefs["apresentado"] = False
ilha.apresentar()
assentar()
foto("apresentacao0")
ilha.painel.nome.setText("Rui")
for i in range(4):
    ilha.painel.avancar()
    if i < 3:
        QTest.qWait(40)
        foto(f"apresentacao{i + 1}")
esperar(lambda: ilha.painel is None)
confere("apresentação termina", (ilha.painel, prefs["apresentado"]), (None, True))
confere("nome vai para a memória", "Rui" in memoria.contexto("oi"))

if "--imagens" in sys.argv:
    def montar(arquivo, nomes, colunas, larg, alt):
        linhas = -(-len(nomes) // colunas)
        folha = QImage(larg * colunas * 2, alt * linhas * 2, QImage.Format_RGB32)
        folha.fill(QColor("#4A6B8A"))
        p = QPainter(folha)
        for i, nome in enumerate(nomes):
            f = fotos[nome].copy((ilha.width() - larg), 0, larg * 2, min(alt * 2, ilha.height() * 2))
            f.setDevicePixelRatio(1)
            p.drawImage(i % colunas * larg * 2, i // colunas * alt * 2 + 16, f)
        p.end()
        folha.save(str(arquivo))
    destino = RAIZ / "docs"
    montar(destino / "ilha.png", ["ouvindo", "pensando", "clima", "memoria", "internet", "abrir", "digitar", "pergunta", "erro", "parada"], 2, 570, 125)
    montar(destino / "configuracoes.png", [f"painel{i}" for i in range(4)], 2, 724, 550)
    montar(TEMP.parent / "jarvis-outras.png" if "--extra" in sys.argv else destino / "apresentacao.png",
           ["apresentacao0", "apresentacao1", "apresentacao2", "painel4"] if "--extra" in sys.argv else ["apresentacao0", "apresentacao2"], 2, 724, 550)
ilha.hide()
fim()
