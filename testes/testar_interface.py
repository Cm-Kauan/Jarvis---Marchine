"""Exercita a ilha e as configurações sem o assistente. Com --imagens, refaz as figuras de docs/ ou da pasta dada depois."""
import importlib.machinery
import importlib.util
import sys
from datetime import datetime
from pathlib import Path

from apoio import RAIZ, TEMP, confere, fim, prefs, preferencias

prefs["sons"], prefs["cor"], prefs["apresentado"], prefs["cofre"] = True, "azul", True, str(TEMP / "Documentos" / "Jarvis")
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
painel.whatsapp.aplicativos_com_avisos = lambda: {"Discord", "Outlook", "Nubank"}
painel.atalhos.inicia_com_windows = lambda: False  # o padrão, e não o deste computador
fotos = {}


class Falso:
    """Assistente de mentira: só anota o que recebeu."""

    def __init__(self):
        self.recebido = []

    def pedir(self, *a):
        self.recebido.append(a)

    def recarregar(self, chave):
        self.recebido.append(("mudou", chave))


def foto(nome, fundo="#4A6B8A"):
    ilha.tempo = 0.75
    ilha.desde = 0
    ilha.palco.demorou = 0.0  # o tempo daqui é o do teste, não o de uma resposta
    ilha.ondas.nivel(0.4)
    for _ in range(60):  # o relógio está desligado: abre as ondas até a pose do estado
        ilha.ondas.passo(0.033)
        ilha.palco.passo(0.033, 0.4, ilha.estado)
    imagem = QImage(ilha.size() * 2, QImage.Format_ARGB32)
    imagem.setDevicePixelRatio(2)
    imagem.fill(QColor(fundo))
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
        ("musica", "pergunta", "O que você quer ouvir? Diga um artista, uma música ou um estilo.", "", False),
        ("erro", "erro", "Sem acesso ao microfone ou fone", "", False), ("parada", "dormindo", "", "", True)):
    ilha.sobre = sobre
    ilha.nivel = 0.4
    if dito := {"clima": "Como está o clima em Curitiba?", "memoria": "Lembra que eu gosto de café sem açúcar", "internet": "Quem é o presidente da França?",
                "abrir": "Abre o Discord", "musica": "Bota um sonzinho aí"}.get(nome):
        ilha.mudar("ouvindo", "")
        ilha.mudar("pensando", dito)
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
for i in range(9):
    n.ir(i)
    QTest.qWait(60)
    foto(f"painel{i}")
n.ir(3)
rolagem = n.paginas.widget(3).findChild(painel.QScrollArea).verticalScrollBar()
rolagem.setValue(rolagem.maximum())
foto("painel_sons")
regua = next(r for r in n.findChildren(painel.QSlider) if r.accessibleName() == "Volume dos sons")
tocados = []
painel.efeitos.tocar = tocados.append
regua.setValue(40)
esperar(lambda: tocados)
confere("volume dos sons: guarda e toca uma amostra", (prefs["volume_sons"], tocados), (40, ["concluido"]))
n.ir(7)
for chave in [c for c in n.findChildren(painel.Chave) if c.isVisible() and c.accessibleName()]:
    antes, lugar = chave.isChecked(), chave._lugar
    QTest.mouseClick(chave, Qt.LeftButton)
    esperar(lambda: chave._lugar == float(not antes))
    confere(f"a chave desliza ao clicar: {chave.accessibleName()}", (chave.isChecked(), lugar, chave._lugar), (not antes, float(antes), float(not antes)))
    chave.click()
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

# ---------- aparência ----------
ilha.abrir_painel(3)
assentar()
n = ilha.painel
botoes = {b.accessibleName(): b for b in n.findChildren(painel.QPushButton) if b.accessibleName()}
for nome, chave, valor in (("Tema: Claro", "tema", "claro"), ("Cor verde", "cor", "verde"), ("Lugar na tela: Direita", "lado", "direita"),
                           ("Altura na tela: Embaixo", "borda", "base")):
    botoes[nome].click()
    confere(f"{nome} é guardado", prefs[chave], valor)
confere("cor chega à ilha", ilha.cor, "#30D158")
confere("ondas seguem a cor", (ilha.ondas._cores["principal"], n.previa.ondas._cores["principal"]), ("#30d158", "#30d158"))
n._guardar_cores_das_ondas(painel.temas.ondas(n.p) | {"principal": "#ff00ff"})
confere("cor própria das ondas vale", (ilha.cor, ilha.ondas._cores["principal"]), ("#30D158", "#ff00ff"))
botoes["Cor laranja"].click()
confere("trocar a cor volta a unir as duas", ilha.ondas._cores["principal"], "#ff9f0a")
n.ir(3)
antes = n.previa.grab().toImage()
n._salvar("tamanho", 80)
confere("a prévia muda sem apertar Pronto", n.previa.grab().toImage() != antes)
cidade = next(c for c in n.findChildren(painel.QLineEdit) if c.placeholderText() == "Sua cidade")
n.ir(7)
cidade.clear()
QTest.keyClicks(cidade, "Recife")
esperar(lambda: prefs["cidade"] == "Recife")
confere("cidade é guardada sem apertar Pronto", prefs["cidade"], "Recife")
confere("painel continua dentro da janela", ilha.rect().contains(n.geometry()))
prefs["tamanho"] = 130
n.mudou.emit("tamanho")
n.fechar.emit()
esperar(lambda: ilha.painel is None)
ilha.mudar("pensando", "Me conta tudo")
ilha.mudar("falando", "Uma resposta bem comprida para conferir o maior tamanho. " * 8)
assentar()
r, e = ilha._area(ilha.w, ilha.h), ilha.escala
confere("ilha grande cabe na janela", r.left() >= 0 and r.top() >= 0 and r.right() * e <= ilha.width() and r.bottom() * e <= ilha.height())
confere("a pergunta continua na tela", ilha.palco.pergunta, "Me conta tudo")
foto("longa")
prefs["tela_aberta"] = False
ilha._mudou("tela_aberta")
ilha.mudar("ouvindo", "")
assentar()
confere("tela pequena continua disponível", ilha.h < 120)
prefs["tela_aberta"] = True
ilha.mudar("dormindo", "")
prefs.update(tema="preto", cor="azul", lado="centro", borda="topo", tamanho=100)
ilha._mudou("tema")
ilha.posicionar()

# ---------- cérebro ----------
import conversas  # noqa: E402

for i, (pergunta, resposta, ferramenta) in enumerate((
        ("Quando plantar tomate?", "Entre agosto e janeiro.", ""), ("Como podar tomate cereja?", "Tire os brotos laterais.", ""),
        ("Quanto está o dólar?", "O dólar está em R$ 5,65.", "cotacao"), ("Quanto está o euro?", "O euro está em R$ 6,06.", "cotacao"),
        ("Como está o clima?", "Sol, 28 graus.", "previsao_do_tempo"), ("Vai chover amanhã?", "Pouca chance.", "previsao_do_tempo"),
        ("Quais praias ficam perto da Ana Souza?", "Boa Viagem é a mais próxima.", ""), ("Receita de café gelado", "Café coado, gelo e leite.", ""),
        ("Que adubo usar na Horta Viva?", "Composto orgânico.", ""), ("Quem foi Santos Dumont?", "Um inventor brasileiro.", ""))):
    conversas.guardar(pergunta, resposta, ferramenta, datetime(2026, 12, 1 + i, 10 + i, 15))
ilha.abrir_cerebro()
QTest.qWait(300)
janela = ilha.janela
mapa = janela.cerebro.mapa
esperar(lambda: (mapa.entrou >= 1).all())
confere("tudo entra no globo e fica dentro dele", bool((mapa.entrou >= 1).all()) and float((mapa.pos**2).sum(1).max()) <= 1)
nos = mapa.g.nos
giro = mapa.giro
QTest.qWait(200)
confere("o globo gira sozinho", mapa.giro > giro)
qual = lambda nome: next(i for i, no in enumerate(nos) if no.nome == nome)  # noqa: E731
fotos["cerebro"] = janela.grab().toImage()
mapa.relogio.stop()  # parado, para o clique acertar
mapa._virar_para(qual("Horta Viva"))
(mapa.giro, mapa.inclinacao), mapa.alvo = mapa.alvo, None
mapa._projetar()
QTest.mouseClick(mapa, Qt.LeftButton, Qt.NoModifier, mapa._tela(qual("Horta Viva")).toPoint())
mapa.relogio.start()
esperar(mapa.assentado)
confere("clique mostra os detalhes", (janela.cerebro.cartao.isVisible(), janela.cerebro.nome.text()), (True, "Horta Viva"))
confere("o cartão não cobre o ponto escolhido", mapa._tela(mapa.escolha).x() < janela.cerebro.cartao.x())
confere("o escolhido vem para a frente", mapa.tz[mapa.escolha] > 0)
fotos["cerebro_escolha"] = janela.grab().toImage()
mapa.escolher(-1)
memoria.lembrar("Eu gosto de samba")
mapa._vigiar()
confere("lembrança nova entra com o globo aberto", [mapa.g.nos[i].nome for i in mapa.novos], ["Eu gosto de samba"])
nos = mapa.g.nos
janela.cerebro.campo.setText("euro")
QTest.keyClick(janela.cerebro.campo, Qt.Key_Return)
confere("busca chega à conversa", janela.cerebro.nome.text(), "Quanto está o euro?")
antes = len(conversas.todas())
janela.cerebro.tirar.click()
confere("apagar pede segundo clique", len(conversas.todas()), antes)
janela.cerebro.tirar.click()
confere("apaga pelo cérebro", len(conversas.todas()), antes - 1)
janela.cerebro.ligar.click()
confere("liga guardar conversas", prefs["conversas"])
janela.close()
esperar(lambda: ilha.janela is None)
confere("janela do cérebro fecha", ilha.janela, None)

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

# ---------- música na ilha ----------
from PySide6.QtCore import QBuffer, QIODevice  # noqa: E402
from PySide6.QtGui import QLinearGradient  # noqa: E402

desenho = QImage(300, 300, QImage.Format_RGB32)
tinta, cores = QPainter(desenho), QLinearGradient(0, 0, 300, 300)
cores.setColorAt(0, QColor("#ff5f6d"))
cores.setColorAt(1, QColor("#ffc371"))
tinta.fillRect(desenho.rect(), cores)
tinta.end()
bytes_ = QBuffer()
bytes_.open(QIODevice.WriteOnly)
desenho.save(bytes_, "PNG")
Faixa = ilha_.tocando.Faixa
ilha_.desempenho.tela_cheia = lambda: False
ilha.sobre = False
ilha.mudar("dormindo", "")
for _ in range(200):
    ilha.ondas.passo(0.033)
faixa = Faixa("Uma música de nome bem comprido para caber aqui", "Banda de Teste", True, bytes(bytes_.data()))
ilha.musica(faixa)
assentar()
confere("música nova mostra o cartão", (ilha._musica_a_mostra(), round(ilha.w)), ("cartao", 300))
foto("musica_cartao")
ilha.cartao.stop()
ilha._ajustar()
assentar()
confere("depois fica só o nome", (ilha._musica_a_mostra(), round(ilha.h)), ("nome", 28))
foto("musica_nome")
prefs["ilha_minima"] = True
ilha._mudou("ilha_minima")
confere("na ilha mínima, o nome não fica", ilha._musica_a_mostra(), "")
prefs["ilha_minima"] = False
ilha._mudou("ilha_minima")
ilha.musica(Faixa(faixa.titulo, faixa.artista, False, faixa.capa))
confere("pausada, some", ilha._musica_a_mostra(), "")
ilha_.desempenho.tela_cheia = lambda: True
ilha.musica(faixa)
confere("em tela cheia, o cartão não aparece", ilha.cartao.isActive(), False)
ilha.musica(None)
ilha.mudar("mensagem", "Ana Souza: você vem hoje?", "mensagem")
assentar()
confere("mensagem usa a ilha pequena", (ilha._aberta(), ilha.h < 120), (False, True))
foto("mensagem")
prefs["tela_aberta"] = True
ilha._mudou("tela_aberta")
ilha.mudar("pensando", "Manda mensagem pra Ana perguntando se ela vem hoje")
ilha.mudar("falando", "Para Ana Souza: “Você vem hoje?” Posso mandar?", "mensagem")
assentar()
foto("confirmar")

if "--imagens" in sys.argv:
    prefs.update(cor="azul", tema="preto", lado="centro", tamanho=100, opacidade=100, altura="cima", ondas_da_cor=True, tela_aberta=True)
    for nome, cor, tema in (("capa", "azul", "preto"), ("tema0", "azul", "preto"), ("tema1", "verde", "grafite"), ("tema2", "laranja", "noite"), ("tema3", "roxo", "claro")):
        prefs.update(cor=cor, tema=tema)
        ilha._mudou("tema")
        ilha.mudar("ouvindo", "")
        ilha.mudar("pensando", "Como está o clima em Curitiba?")
        ilha.mudar("falando", "Agora em Curitiba faz 27 graus, parcialmente nublado.", "clima")
        assentar()
        foto(nome, "#0D1117" if nome == "capa" else "#4A6B8A")
    def montar(arquivo, nomes, colunas, larg, alt, fundo="#4A6B8A"):
        linhas = -(-len(nomes) // colunas)
        folha = QImage(larg * colunas * 2, alt * linhas * 2, QImage.Format_RGB32)
        folha.fill(QColor(fundo))
        p = QPainter(folha)
        for i, nome in enumerate(nomes):
            f = fotos[nome].copy((ilha.width() - larg), 0, larg * 2, min(alt * 2, ilha.height() * 2))
            f.setDevicePixelRatio(1)
            p.drawImage(i % colunas * larg * 2, i // colunas * alt * 2 + 16, f)
        p.end()
        folha.save(str(arquivo))
    destino = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "docs"
    fotos["painel8"].save(str(destino / "painel-whatsapp.png"))
    fotos["cerebro"].save(str(destino / "cerebro.png"))
    if len(sys.argv) > 2:  # só para conferir
        for nome in ("painel2", "painel_sons", "painel0", "cerebro_escolha"):
            fotos[nome].save(str(destino / f"{nome}.png"))
    montar(destino / "ilha.png", ["ouvindo", "internet", "clima", "abrir"], 2, 680, 392)
    montar(destino / "musica.png", ["musica_cartao", "musica_nome"], 2, 340, 100)
    montar(destino / "whatsapp.png", ["confirmar", "mensagem"], 2, 680, 400)
    montar(destino / "temas.png", [f"tema{i}" for i in range(4)], 2, 680, 392)
    montar(destino / "primeiros-ajustes.png", ["painel4", "painel6", "painel7", "painel0"], 2, 724, 550)
    montar(destino / "capa.png", ["capa"], 1, 680, 392, "#0D1117")
    montar(destino / "configuracoes.png", [f"painel{i}" for i in (0, 1, 3, 5)], 2, 724, 550)
    montar(destino / "apresentacao.png", [f"apresentacao{i}" for i in range(4)], 2, 724, 550)
ilha.hide()
fim()
