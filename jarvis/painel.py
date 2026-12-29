"""Configurações, dentro da própria ilha. Cada mudança vale na hora."""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QColorDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget, QVBoxLayout, QWidget)

import atalhos
import desenhos
import efeitos
import memoria
import preferencias
import temas
import vozes
import whatsapp
from cerebro import Cerebro
from ondas_visual import Ondas


class Previa(QWidget):
    """A ilha em miniatura, conversando e parada: mostra cada mudança na hora, já que o painel cobre a ilha."""

    def __init__(self, painel: Painel) -> None:
        super().__init__()
        self.painel, self.tempo = painel, 0.0
        self.setFixedHeight(92)
        self.setAccessibleName("Prévia da ilha")
        self.ondas = Ondas()
        self.ondas.fixar("falando")
        self.relogio = QTimer(self)
        self.relogio.timeout.connect(self._quadro)
        self.atualizar()

    def atualizar(self) -> None:
        p = self.painel.p
        self.ondas.cores(temas.ondas(p))
        self.relogio.setInterval(33 if p["animacoes"] else 120)
        self.update()

    def showEvent(self, _) -> None:
        self.relogio.start()

    def hideEvent(self, _) -> None:
        self.relogio.stop()

    def _quadro(self) -> None:
        dt = self.relogio.interval() / 1000
        self.tempo += dt
        self.ondas.nivel(.45 + .35 * desenhos.math.sin(self.tempo * 5))
        self.ondas.passo(dt)
        self.update()

    def paintEvent(self, _) -> None:
        pref, p = self.painel.p, QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        tema, e = temas.tema(pref), pref["tamanho"] / 100
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#4A6B8A"))  # faz as vezes da área de trabalho
        p.drawRoundedRect(QRectF(self.rect()), 12, 12)
        fechada = (44, 8) if pref["ilha_minima"] else (64, 20)
        for (w, h), x, aberta in (((230, 62), self.width() * .36, True), (fechada, self.width() * .84, False)):
            r = QRectF(x - w * e / 2, self.height() / 2 - h * e / 2, w * e, h * e)
            p.setOpacity(1 if aberta else pref["opacidade"] / 100)
            fundo = QLinearGradient(r.topLeft(), r.bottomLeft())
            fundo.setColorAt(0, QColor(tema[0]))
            fundo.setColorAt(1, QColor(tema[1]))
            p.setBrush(fundo)
            p.setPen(QPen(QColor(self.painel.cor if aberta else tema[5]), 1.4 if aberta else 1))
            p.drawRoundedRect(r, min(r.height() / 2, 18), min(r.height() / 2, 18))
            if aberta:
                self.ondas.pintar(p, r.adjusted(10, 4, -10, -4), pref["tema"] == "claro")
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#30D158"))
                p.drawEllipse(r.center(), 2 * e, 2 * e)


class Chave(QAbstractButton):
    """Botão de liga e desliga."""

    def __init__(self, ligada: bool, cor: str) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(ligada)
        self.setFixedSize(40, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.cor, self._lugar = cor, float(ligada)
        self._anim = QPropertyAnimation(self, b"lugar", self, duration=180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._mover)

    def _mover(self, ligada: bool) -> None:
        self._anim.stop()
        if not preferencias.ler()["animacoes"]:
            self._gravar(float(ligada))
            return
        self._anim.setStartValue(self._lugar)
        self._anim.setEndValue(float(ligada))
        self._anim.start()

    def _ler(self) -> float:
        return self._lugar

    def _gravar(self, v: float) -> None:
        self._lugar = v
        self.update()

    lugar = Property(float, _ler, _gravar)  # "x" já é a posição do botão no Qt: com esse nome, a chave não se mexia

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        x, (r0, g0, b0, _), (r1, g1, b1, _) = self._lugar, QColor(temas.tema(preferencias.ler())[5]).getRgb(), QColor(self.cor).getRgb()
        p.setBrush(QColor(round(r0 + (r1 - r0) * x), round(g0 + (g1 - g0) * x), round(b0 + (b1 - b0) * x)))
        p.drawRoundedRect(QRectF(0, 1, 40, 22), 11, 11)
        p.setBrush(QColor("white"))
        estica = 5 * (1 - abs(2 * x - 1))  # a bolinha alonga no meio do caminho
        p.drawRoundedRect(QRectF(3 + 16 * x - estica / 2, 3, 18 + estica, 18), 9, 9)


class Aba(QPushButton):
    """Item do menu lateral, com o desenho da página."""

    def __init__(self, nome: str, desenho: str, painel: Painel) -> None:
        super().__init__(nome)
        self.setObjectName("aba")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.desenho, self.painel = desenho, painel

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        desenhos.desenhar(p, self.desenho, QPointF(22, self.height() / 2), 0.35, self.painel.cor if self.isChecked() else temas.tema(self.painel.p)[7], 0.25, 0.6)


class Lembrete(QFrame):
    """Uma lembrança na página Memória: editar ou esquecer."""

    def __init__(self, item: memoria.Lembranca, pagina: PaginaMemoria) -> None:
        super().__init__()
        self.setObjectName("cartao")
        self.item, self.pagina = item, pagina
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 8, 8, 8)
        textos = QVBoxLayout()
        textos.setSpacing(1)
        assunto = QLabel(item.assunto)
        assunto.setObjectName("fraco")
        self.texto = QLabel(item.texto)
        self.texto.setTextFormat(Qt.PlainText)
        self.texto.setWordWrap(True)
        self.campo = QLineEdit(item.texto)
        self.campo.setAccessibleName("Corrigir lembrança")
        self.campo.hide()
        self.campo.returnPressed.connect(self._confirmar)
        for w in (assunto, self.texto, self.campo):
            textos.addWidget(w)
        h.addLayout(textos, 1)
        self.editar, self.tirar = QPushButton("Editar"), QPushButton("Esquecer")
        self.editar.clicked.connect(self._editar)
        self.tirar.clicked.connect(self._tirar)
        for b in (self.editar, self.tirar):
            b.setObjectName("miudo")
            h.addWidget(b, 0, Qt.AlignTop)

    def _editar(self) -> None:
        if self.campo.isVisible():
            self._confirmar()
            return
        self.texto.hide()
        self.campo.show()
        self.campo.setFocus()
        self.editar.setText("Salvar")

    def _confirmar(self) -> None:
        self.pagina.mudar(lambda: memoria.corrigir(self.item, self.campo.text()))

    def _tirar(self) -> None:
        if self.tirar.text() == "Esquecer":  # o segundo clique confirma
            self.tirar.setText("Confirmar")
            return
        self.pagina.mudar(lambda: memoria.esquecer(self.item))


class PaginaMemoria(QWidget):
    MAXIMO = 60

    def __init__(self, painel: Painel) -> None:
        super().__init__()
        self.painel = painel
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addLayout(painel._chave("Usar a memória", "Lembranças: “lembra que…”, “anota uma ideia…”", "memoria"))
        linha = QHBoxLayout()
        self.campo = QLineEdit()
        self.campo.setPlaceholderText("Buscar ou escrever algo novo")
        self.campo.setAccessibleName("Buscar ou escrever uma lembrança")
        self.campo.textChanged.connect(self.listar)
        self.campo.returnPressed.connect(self._novo)
        guardar = QPushButton("Guardar")
        guardar.clicked.connect(self._novo)
        linha.addWidget(self.campo, 1)
        linha.addWidget(guardar)
        v.addLayout(linha)
        self.aviso = QLabel()
        self.aviso.setObjectName("fraco")
        self.aviso.setWordWrap(True)
        v.addWidget(self.aviso)
        self.rolagem = QScrollArea()
        self.rolagem.setWidgetResizable(True)
        self.rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        v.addWidget(self.rolagem, 1)
        base = QHBoxLayout()
        abrir = QPushButton("Abrir as notas")
        abrir.setToolTip("Abre no Obsidian, se ele já conhecer este cofre, ou no Explorador")
        abrir.clicked.connect(self._abrir)
        trocar = QPushButton("Trocar pasta")
        trocar.clicked.connect(self._trocar)
        base.addWidget(abrir)
        base.addWidget(trocar)
        v.addLayout(base)

    def showEvent(self, _) -> None:
        self.listar()

    def _dizer(self, texto: str = "") -> None:
        self.aviso.setText(texto or f"{self.total} {'lembrança' if self.total == 1 else 'lembranças'} em {'\\'.join(memoria.cofre().parts[-2:])}")
        self.aviso.setToolTip(str(memoria.cofre()))

    def listar(self) -> None:
        busca = self.campo.text().strip()
        try:
            todas = memoria.todas()
        except OSError:
            todas = []
        self.total = len(todas)
        itens = memoria.buscar(busca, self.MAXIMO) if busca else todas[::-1][:self.MAXIMO]
        dentro = QWidget()
        v = QVBoxLayout(dentro)
        v.setContentsMargins(0, 0, 8, 0)
        v.setSpacing(6)
        for item in itens:
            v.addWidget(Lembrete(item, self))
        if not itens:
            vazio = QLabel("Nada parecido. Aperte Enter para guardar isso." if busca else
                           "Ainda não guardei nada.\nDiga “lembra que eu gosto de café” ou escreva acima.")
            vazio.setObjectName("fraco")
            vazio.setAlignment(Qt.AlignCenter)
            v.addWidget(vazio, 1)
        else:
            v.addStretch()
        self.rolagem.setWidget(dentro)
        self._dizer()

    def mudar(self, acao) -> None:
        try:
            aviso = "" if acao() else "Essa nota mudou agora há pouco. A lista foi atualizada."
        except PermissionError as erro:
            aviso = "Isso parece uma senha ou um dado sensível, então não guardei." if erro.errno is None else "Sem permissão para gravar nessa pasta."
        except OSError:
            aviso = "Não consegui gravar nessa pasta."
        self.listar()
        if aviso:
            self._dizer(aviso)

    def _novo(self) -> None:
        texto = self.campo.text().strip()
        if texto:
            def acao():
                memoria.lembrar(texto)
                self.campo.clear()
                return True
            self.mudar(acao)

    def _abrir(self) -> None:
        try:
            memoria.abrir_cofre()
        except OSError:
            self._dizer("Não consegui abrir essa pasta.")

    def _trocar(self) -> None:
        pasta = QFileDialog.getExistingDirectory(self.window(), "Pasta da memória", str(memoria.cofre()))
        if pasta:
            self.painel._salvar("cofre", str(Path(pasta)))
            self.listar()


class Painel(QWidget):
    fechar = Signal()
    provar_voz = Signal()
    calibrar = Signal()
    apresentar = Signal()
    pausar = Signal()
    sair = Signal()
    mudou = Signal(str)
    cerebro = Signal()
    testou = Signal(str)
    baixou = Signal(str, float, str)  # voz, parte já baixada, erro

    def __init__(self, dono: QWidget) -> None:
        super().__init__(dono)
        self.montar()

    def montar(self) -> None:
        self.p = preferencias.ler()
        self.cor = temas.cor(self.p)
        self._estilo()
        fora = QHBoxLayout(self)
        fora.setContentsMargins(16, 20, 22, 20)
        fora.setSpacing(20)

        lado = QVBoxLayout()
        lado.setSpacing(4)
        titulo = QLabel("Jarvis")
        titulo.setObjectName("titulo")
        titulo.setContentsMargins(10, 0, 0, 8)
        lado.addWidget(titulo)
        self.paginas, self.abas = QStackedWidget(), QButtonGroup(self)
        for i, (nome, desenho, pagina) in enumerate((
                ("Voz", "ondas", self._voz()), ("Memória", "memoria", PaginaMemoria(self)), ("Cérebro", "internet", self._cerebro()),
                ("Aparência", "abrir", self._aparencia()), ("Chamada", "palmas", self._chamada()), ("Claude", "pensando", self._claude()),
                ("Permissões", "cadeado", self._permissoes()), ("Geral", "engrenagem", self._geral()), ("Aplicativos", "mensagem", self._whatsapp()))):
            aba = Aba(nome, desenho, self)
            aba.setChecked(i == 0)
            aba.clicked.connect(lambda _, n=i: self.ir(n))
            self.abas.addButton(aba, i)
            lado.addWidget(aba)
            self.paginas.addWidget(pagina)
        lado.addStretch()
        for texto, sinal in (("Pausar", self.pausar), ("Fechar Jarvis", self.sair)):
            b = QPushButton(texto)
            b.setObjectName("discreto")
            b.clicked.connect(sinal)
            lado.addWidget(b)
        menu = QWidget()
        menu.setFixedWidth(150)
        menu.setLayout(lado)
        lado.setContentsMargins(0, 0, 0, 0)
        fora.addWidget(menu)

        corpo, topo = QVBoxLayout(), QHBoxLayout()
        corpo.setSpacing(14)
        self.nome_pagina = QLabel("Voz")
        self.nome_pagina.setObjectName("titulo")
        pronto = QPushButton("Pronto")
        pronto.setObjectName("principal")
        pronto.clicked.connect(self.fechar)
        topo.addWidget(self.nome_pagina)
        topo.addStretch()
        topo.addWidget(pronto)
        corpo.addLayout(topo)
        corpo.addWidget(self.paginas, 1)
        fora.addLayout(corpo, 1)

    def ir(self, pagina: int) -> None:
        self.abas.button(pagina).setChecked(True)
        self.paginas.setCurrentIndex(pagina)
        self.nome_pagina.setText(self.abas.button(pagina).text())

    def _estilo(self) -> None:
        desenhos.BRANCO = QColor(temas.tema(self.p)[6])
        self.setStyleSheet(temas.estilo(self.p))

    # ---------- peças ----------
    def _salvar(self, chave: str, valor) -> None:
        novas = {chave: valor}
        if chave in ("cor", "cor_livre"):  # mudou a cor da interface: as ondas acompanham
            novas["ondas_da_cor"] = True
        self.p.update(novas)
        preferencias.guardar(**novas)
        if chave in ("cor", "cor_livre", "tema"):
            self.cor = temas.cor(self.p)
            self._estilo()
            for c in self.findChildren(Chave):
                c.cor = self.cor
                c.update()
            for a in self.findChildren(Aba):
                a.update()
            self._pintar_cor_livre()
            self._pintar_cores_das_ondas()
        self.previa.atualizar()
        self.mudou.emit(chave)

    @staticmethod
    def _pagina() -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(12)
        return w, v

    def _linha(self, texto: str, ajuda: str, peca: QWidget) -> QHBoxLayout:
        h, rotulos = QHBoxLayout(), QVBoxLayout()
        rotulos.setSpacing(1)
        rotulos.addWidget(QLabel(texto))
        if ajuda:
            a = QLabel(ajuda)
            a.setObjectName("fraco")
            rotulos.addWidget(a)
        h.addLayout(rotulos, 1)
        h.addWidget(peca)
        return h

    def _chave(self, texto: str, ajuda: str, chave: str) -> QHBoxLayout:
        c = Chave(self.p[chave], self.cor)
        c.setAccessibleName(texto)
        c.toggled.connect(lambda v: self._salvar(chave, v))
        return self._linha(texto, ajuda, c)

    def _regua(self, texto: str, valor: float, minimo: int, maximo: int, ao_mudar) -> QHBoxLayout:
        h, s, rotulo = QHBoxLayout(), QSlider(Qt.Horizontal), QLabel()
        s.setRange(minimo, maximo)
        s.setMinimumHeight(22)
        s.setAccessibleName(texto)
        s.setValue(round(valor))
        mostrar = lambda v: rotulo.setText(f"{v}%")  # noqa: E731
        mostrar(s.value())
        s.valueChanged.connect(mostrar)
        s.valueChanged.connect(ao_mudar)
        nome = QLabel(texto)
        nome.setFixedWidth(104)
        rotulo.setFixedWidth(44)
        rotulo.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for w in (nome, s, rotulo):
            h.addWidget(w)
        return h

    def _escolha(self, texto: str, ajuda: str, chave: str, opcoes: dict[str, str]) -> QHBoxLayout:
        """Botões lado a lado, um ligado por vez."""
        caixa, grupo = QWidget(), QButtonGroup(self)
        h = QHBoxLayout(caixa)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(5)
        for codigo, nome in opcoes.items():
            b = QPushButton(nome)
            b.setObjectName("miudo")
            b.setCheckable(True)
            b.setChecked(self.p[chave] == codigo)
            b.setAccessibleName(f"{texto}: {nome}")
            b.clicked.connect(lambda _, c=codigo: self._salvar(chave, c))
            grupo.addButton(b)
            h.addWidget(b)
        return self._linha(texto, ajuda, caixa)

    @staticmethod
    def _rolavel(w: QWidget) -> QScrollArea:
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        w.layout().setContentsMargins(0, 0, 8, 0)
        rolagem.setWidget(w)
        return rolagem

    @staticmethod
    def _nota(texto: str) -> QLabel:
        r = QLabel(texto)
        r.setObjectName("fraco")
        r.setWordWrap(True)
        return r

    # ---------- páginas ----------
    def _cerebro(self) -> QWidget:
        c = Cerebro()
        c.abrir_janela.connect(self.cerebro)
        c.ligar_conversas.connect(lambda: (self._salvar("conversas", True), c._contar()))
        return c

    def _aparencia(self) -> QWidget:
        fora, tudo = self._pagina()
        self.previa = Previa(self)
        tudo.addWidget(self.previa)
        w, v = self._pagina()
        v.addLayout(self._escolha("Tema", "", "tema", temas.NOMES))
        paleta, grupo = QWidget(), QButtonGroup(w)
        g = QHBoxLayout(paleta)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(7)
        for nome, cor in temas.CORES.items():
            b = self._bolinha(nome, cor)
            b.clicked.connect(lambda _, n=nome: self._salvar("cor", n))
            grupo.addButton(b)
            g.addWidget(b)
        self.cor_livre = self._bolinha("livre", "")
        self.cor_livre.setText("+")
        self.cor_livre.setToolTip("Escolher outra cor")
        self.cor_livre.clicked.connect(self._escolher_cor)
        grupo.addButton(self.cor_livre)
        g.addWidget(self.cor_livre)
        self._pintar_cor_livre()
        v.addLayout(self._linha("Cor", "", paleta))
        v.addLayout(self._cores_das_ondas())
        v.addLayout(self._escolha("Lugar na tela", "", "lado", {"esquerda": "Esquerda", "centro": "Centro", "direita": "Direita"}))
        v.addLayout(self._escolha("Altura na tela", "", "borda", {"topo": "Em cima", "base": "Embaixo"}))
        v.addLayout(self._regua("Tamanho", self.p["tamanho"], 80, 130, lambda n: self._salvar("tamanho", n)))
        v.addLayout(self._regua("Opacidade", self.p["opacidade"], 30, 100, lambda n: self._salvar("opacidade", n)))
        v.addWidget(self._nota("A opacidade vale para a ilha parada, sem o mouse em cima."))
        v.addLayout(self._chave("Tela grande na conversa", "Ondas grandes, pergunta, resposta e etapas", "tela_aberta"))
        v.addLayout(self._chave("Música na ilha", "Mostra a capa e o nome quando a música muda", "musica_na_ilha"))
        v.addLayout(self._chave("Ilha mínima", "Parada, vira só um traço; o mouse abre", "ilha_minima"))
        v.addLayout(self._chave("Animações", "Desligadas, gastam menos processador", "animacoes"))
        v.addLayout(self._chave("Sons", "Avisam quando o Jarvis ouve, pensa, termina ou erra", "sons"))
        amostra = QTimer(w, interval=250, singleShot=True)  # toca quando a régua para, para ouvir como ficou
        amostra.timeout.connect(lambda: threading.Thread(target=efeitos.tocar, args=("concluido",), daemon=True).start())
        v.addLayout(self._regua("Volume dos sons", self.p["volume_sons"], 0, 100, lambda n: (self._salvar("volume_sons", n), amostra.start())))
        v.addStretch()
        tudo.addWidget(self._rolavel(w), 1)
        return fora

    def _cores_das_ondas(self) -> QHBoxLayout:
        caixa, self.tintas = QWidget(), {}
        h = QHBoxLayout(caixa)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(7)
        for chave, nome in (("principal", "principal"), ("secundaria", "secundária"), ("luz", "luz"), ("erro", "erro")):
            b = self.tintas[chave] = QPushButton()
            b.setFixedSize(26, 26)
            b.setToolTip(nome.capitalize())
            b.setAccessibleName(f"Ondas: cor {nome}")
            b.clicked.connect(lambda _, c=chave: self._escolher_cor_das_ondas(c))
            h.addWidget(b)
        padrao = QPushButton("Igual à cor")
        padrao.setObjectName("miudo")
        padrao.setAccessibleName("Ondas: iguais à cor")
        padrao.clicked.connect(self._ondas_iguais_a_cor)
        h.addWidget(padrao)
        self._pintar_cores_das_ondas()
        return self._linha("Ondas", "Seguem a cor acima, ou escolha cada uma", caixa)

    def _pintar_cores_das_ondas(self) -> None:
        for chave, cor in temas.ondas(self.p).items():
            self._pintar(self.tintas[chave], cor)

    def _ondas_iguais_a_cor(self) -> None:
        self.p["cores_ondas"] = dict(preferencias.PADRAO["cores_ondas"])
        preferencias.guardar(cores_ondas=self.p["cores_ondas"])
        self._salvar("ondas_da_cor", True)
        self._pintar_cores_das_ondas()

    def _guardar_cores_das_ondas(self, cores: dict) -> None:
        self.p["ondas_da_cor"] = False
        preferencias.guardar(ondas_da_cor=False)
        self._salvar("cores_ondas", cores)
        self._pintar_cores_das_ondas()

    def _escolher_cor_das_ondas(self, chave: str) -> None:
        cor = QColorDialog.getColor(QColor(temas.ondas(self.p)[chave]), self.window(), "Cor das ondas")
        if cor.isValid():
            self._guardar_cores_das_ondas(temas.ondas(self.p) | {chave: cor.name()})

    def _bolinha(self, nome: str, cor: str) -> QPushButton:
        b = QPushButton()
        b.setCheckable(True)
        b.setChecked(self.p["cor"] == nome)
        b.setToolTip(nome.capitalize())
        b.setAccessibleName(f"Cor {nome}")
        b.setFixedSize(26, 26)
        if cor:
            self._pintar(b, cor)
        return b

    def _pintar(self, b: QPushButton, cor: str) -> None:
        anel = temas.tema(self.p)[6]
        b.setStyleSheet(f"QPushButton{{background:{cor};color:{temas.tinta_sobre(cor)};border-radius:13px;padding:0;border:2px solid transparent}}"
                        f"QPushButton:checked,QPushButton:focus{{border-color:{anel}}}")

    def _pintar_cor_livre(self) -> None:
        for b in self.cor_livre.parentWidget().findChildren(QPushButton) if self.cor_livre.parentWidget() else ():
            nome = b.accessibleName().removeprefix("Cor ")
            if nome in temas.CORES:
                self._pintar(b, temas.CORES[nome])
        self._pintar(self.cor_livre, self.p["cor_livre"] or temas.tema(self.p)[3])

    def _escolher_cor(self) -> None:
        cor = QColorDialog.getColor(QColor(self.p["cor_livre"] or self.cor), self.window(), "Cor do Jarvis")
        if cor.isValid():
            self._salvar("cor_livre", cor.name())
            self._salvar("cor", "livre")
        for b in self.cor_livre.group().buttons():
            b.setChecked(b.accessibleName() == f"Cor {self.p['cor']}")

    def _claude(self) -> QWidget:
        w, v = self._pagina()
        v.addWidget(self._nota("O Jarvis usa o Claude Code deste computador, com a sua assinatura: não precisa de chave de API. "
                               "A conversa fica no chat “Jarvis”, no histórico do Claude Code desta pasta."))
        v.addLayout(self._chave("Conversar pelo Claude", "O modelo local só é carregado se ele falhar", "claude"))
        v.addLayout(self._escolha("Modelo", "O melhor gasta mais do seu limite", "claude_modelo", {"rapido": "Rápido", "melhor": "Melhor"}))
        v.addLayout(self._chave("Deixar o Claude ler memória e arquivos", "Desligado, isso fica só no modelo local", "claude_pessoal"))
        v.addLayout(self._chave("Usar o Google Agenda", "Pela conexão da sua conta do Claude; marcar sempre pede um “sim”", "agenda"))
        v.addLayout(self._chave("Deixar ver a tela quando eu pedir", "Pergunta antes de cada foto; com banco ou senhas abertos, não olha", "ver_tela"))
        self.testar = QPushButton("Testar conexão")
        self.testar.clicked.connect(self._testar_claude)
        v.addWidget(self.testar)
        self.aviso_claude = self._nota("")
        v.addWidget(self.aviso_claude)
        self.testou.connect(lambda texto: (self.aviso_claude.setText(texto), self.testar.setEnabled(True)))
        v.addStretch()
        return self._rolavel(w)

    def _testar_claude(self) -> None:
        self.testar.setEnabled(False)
        self.aviso_claude.setText("Testando…")

        def testar() -> None:
            try:
                import claude

                resultado = claude.testar()
            except Exception as erro:
                resultado = f"Não consegui testar ({type(erro).__name__})."
            try:
                self.testou.emit(resultado)
            except RuntimeError:  # o painel foi fechado
                pass

        threading.Thread(target=testar, daemon=True).start()

    def _voz(self) -> QWidget:
        w, v = self._pagina()
        self.cartoes, grupo, grade = {}, QButtonGroup(w), QGridLayout()
        grade.setSpacing(8)
        for i, codigo in enumerate(vozes.VOZES):
            b = QPushButton()
            b.setCheckable(True)
            b.setMinimumHeight(50)
            b.setObjectName("voz")
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)  # as colunas dividem a largura
            b.clicked.connect(lambda _, c=codigo: self._escolher_voz(c))
            grupo.addButton(b)
            self.cartoes[codigo] = b
            self._rotular_voz(codigo)
            grade.addWidget(b, i // 4, i % 4)
        self.cartoes.get(self.p["voz"], self.cartoes["pf_dora"]).setChecked(True)
        self.baixou.connect(self._andamento)
        v.addLayout(grade)
        self.aviso_voz = QLabel()
        self.aviso_voz.setObjectName("fraco")
        self.aviso_voz.setWordWrap(True)
        self.aviso_voz.hide()
        v.addWidget(self.aviso_voz)

        self.mistura = QFrame()
        self.mistura.setObjectName("cartao")
        m = QVBoxLayout(self.mistura)
        m.setContentsMargins(12, 10, 12, 10)
        for codigo, nome in vozes.BASES.items():
            m.addLayout(self._regua(nome, self.p["mistura"].get(codigo, 0), 0, 100,
                                    lambda n, c=codigo: self._salvar("mistura", self.p["mistura"] | {c: n})))
        self.mistura.setVisible(self.p["voz"] == "mistura")
        v.addWidget(self.mistura)
        v.addLayout(self._regua("Velocidade", self.p["velocidade"] * 100, 70, 140, lambda n: self._salvar("velocidade", n / 100)))
        v.addLayout(self._regua("Tom", self.p["tom"] * 100, 80, 120, lambda n: self._salvar("tom", n / 100)))
        ouvir = QPushButton("Ouvir esta voz")
        ouvir.clicked.connect(self.provar_voz)
        v.addWidget(ouvir)
        v.addLayout(self._chave("Falar quando eu digitar", "Desligado, o que você digita é respondido só por escrito", "falar_digitado"))
        v.addStretch()
        return self._rolavel(w)

    def _rotular_voz(self, codigo: str, estado: str = "") -> None:
        nome, tipo, _ = vozes.VOZES[codigo]
        self.cartoes[codigo].setText(f"{nome}\n{estado or (tipo if vozes.instalada(codigo) else 'baixar, 63 MB')}")
        self.cartoes[codigo].setToolTip(tipo)

    def _escolher_voz(self, codigo: str) -> None:
        if vozes.instalada(codigo):
            self._salvar("voz", codigo)
            self.mistura.setVisible(codigo == "mistura")
            self.provar_voz.emit()
            return
        self.cartoes[self.p["voz"]].setChecked(True)  # só troca depois de baixar
        self.cartoes[codigo].setEnabled(False)
        self._andamento(codigo, 0.0, "")

        def baixar() -> None:
            try:
                vozes.baixar(codigo, lambda parte: self._informar(codigo, min(parte, 0.99), ""))
                self._informar(codigo, 1.0, "")
            except Exception as erro:
                print("Voz não baixada:", type(erro).__name__)
                self._informar(codigo, 0.0, "Não consegui baixar essa voz. Confira a internet e tente de novo.")

        threading.Thread(target=baixar, daemon=True).start()

    def _informar(self, *dados) -> None:
        try:
            self.baixou.emit(*dados)
        except RuntimeError:  # o painel foi fechado; o download continua
            pass

    def _andamento(self, codigo: str, parte: float, erro: str) -> None:
        self.aviso_voz.setText(erro)
        self.aviso_voz.setVisible(bool(erro))
        if erro or parte >= 1.0:
            self.cartoes[codigo].setEnabled(True)
            self._rotular_voz(codigo)
            if not erro:
                self.cartoes[codigo].setChecked(True)
                self._escolher_voz(codigo)
        else:
            self._rotular_voz(codigo, f"baixando {parte:.0%}")

    def _chamada(self) -> QWidget:
        w, v = self._pagina()
        v.addLayout(self._chave("Hey Jarvis", "Fale o H soprado, quase “rei Jarvis”", "ouvir_nome"))
        v.addLayout(self._regua("Sensibilidade", self.p["sensibilidade_nome"], 10, 95, lambda n: self._salvar("sensibilidade_nome", n)))
        v.addLayout(self._chave("Interromper falando", "Diga “Hey Jarvis” no meio da resposta: ele para e ouve", "interromper"))
        v.addLayout(self._chave("Duas palmas", "Com cerca de meio segundo entre elas", "ouvir_palmas"))
        self.estado_palmas = QLabel("Calibradas para você." if self.p["palmas"] else "Ainda não calibradas neste computador.")
        self.estado_palmas.setObjectName("fraco")
        v.addWidget(self.estado_palmas)
        b = QPushButton("Calibrar palmas")
        b.clicked.connect(self.calibrar)
        v.addWidget(b)
        v.addStretch()
        return w

    def _whatsapp(self) -> QWidget:
        w, v = self._pagina()
        v.addLayout(self._chave("Usar o WhatsApp", "Acha a pessoa pelo nome e envia. Toda mensagem é confirmada antes", "whatsapp"))
        linha = QHBoxLayout()
        self.aviso_contatos = self._nota("")
        self._contar_contatos()
        trazer = QPushButton("Importar contatos")
        trazer.clicked.connect(self._importar_contatos)
        linha.addWidget(self.aviso_contatos, 1)
        linha.addWidget(trazer)
        v.addLayout(linha)
        v.addLayout(self._chave("Avisar quando chegar mensagem", "Lê só os avisos do Windows; nada é gravado", "whatsapp_avisos"))
        v.addLayout(self._chave("Ler a mensagem em voz alta", "Quem estiver perto também vai ouvir", "whatsapp_falar"))
        if not whatsapp.acesso_aos_avisos():
            v.addWidget(self._nota("O Windows não está deixando ler os avisos. Libere em Configurações do Windows > Privacidade e segurança > Notificações."))
        v.addWidget(QLabel("Seu jeito de escrever"))
        estilo = QLineEdit(self.p["whatsapp_estilo"])
        estilo.setPlaceholderText("Ex.: informal, sem emoji, “blz” em vez de “tudo bem”")
        estilo.setAccessibleName("Seu jeito de escrever")
        estilo.setMaxLength(300)
        estilo.editingFinished.connect(lambda: self._salvar("whatsapp_estilo", estilo.text().strip()))
        v.addWidget(estilo)
        v.addWidget(self._nota("Diga “o que eu respondo?” para uma sugestão nesse estilo. Só nesse caso a mensagem recebida vai para o Claude."))
        v.addLayout(self._chave("Usar o Discord", "Abre a conversa e escreve; o Enter é seu", "discord"))
        v.addWidget(QLabel("Avisos de outros aplicativos"))
        v.addLayout(self._avisos_de_aplicativos())
        v.addWidget(self._nota("O Jarvis só vê o que os aplicativos mostram na tela ou nos avisos. Ele nunca lê bancos, carteiras, gerenciadores de senha "
                               "nem mensagens com códigos, e não abre os arquivos nem a conta de nenhum aplicativo."))
        v.addStretch()
        return self._rolavel(w)

    def _avisos_de_aplicativos(self) -> QGridLayout:
        """Um botão por aplicativo que já mostrou avisos. Só o ligado é lido."""
        grade = QGridLayout()
        grade.setSpacing(6)
        nomes = sorted(whatsapp.aplicativos_com_avisos() | {"Discord"} | set(self.p["avisos_apps"]) - {""}, key=str.lower)

        def trocar(nome: str, ligado: bool) -> None:
            self._salvar("avisos_apps", sorted(set(self.p["avisos_apps"]) - {nome} | ({nome} if ligado else set())))

        for i, nome in enumerate(n for n in nomes if n != "WhatsApp" and whatsapp.permitido(n)):
            b = QPushButton(nome if len(nome) <= 20 else nome[:19] + "…")
            b.setObjectName("miudo")
            b.setCheckable(True)
            b.setChecked(nome in self.p["avisos_apps"])
            b.setAccessibleName(f"Avisos de {nome}")
            b.toggled.connect(lambda ligado, n=nome: trocar(n, ligado))
            grade.addWidget(b, i // 3, i % 3)
        return grade

    def _contar_contatos(self) -> None:
        n = len(whatsapp.contatos())
        self.aviso_contatos.setText(f"{n} {'contato' if n == 1 else 'contatos'}. Aceita a agenda exportada do celular ou do Google, em .vcf ou .csv." if n
                                    else "Opcional: ele já procura pelo nome no WhatsApp. Se quiser, importe a agenda em .vcf ou .csv.")

    def _importar_contatos(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(self.window(), "Escolha a agenda exportada", "", "Contatos (*.vcf *.csv)")
        if not caminho:
            return
        try:
            novos = whatsapp.importar(caminho)
        except OSError:
            novos = 0
        self._contar_contatos()
        if not novos:
            self.aviso_contatos.setText("Não achei contatos com telefone nesse arquivo.")

    def _permissoes(self) -> QWidget:
        w, v = self._pagina()
        v.addLayout(self._chave("Usar a internet", "Clima, cotações e pesquisas; envia só o termo ou a cidade", "internet"))
        v.addLayout(self._chave("Usar minha localização", "Para o clima e o que está perto; vem do Windows", "localizacao"))
        v.addLayout(self._chave("Ler meus arquivos", "Documentos, Área de Trabalho e Downloads", "arquivos"))
        v.addLayout(self._chave("Controlar o computador", "Aplicativos, volume, música e desligar", "computador"))
        v.addLayout(self._chave("Guardar as conversas", "O texto fica no seu computador e alimenta o cérebro", "conversas"))
        v.addStretch()
        return w

    def _geral(self) -> QWidget:
        w, v = self._pagina()
        cidade = QLineEdit(self.p["cidade"])
        cidade.setPlaceholderText("Sua cidade")
        cidade.setFixedWidth(190)
        espera = QTimer(cidade, interval=600, singleShot=True)  # guarda sozinho quando a pessoa para de escrever
        espera.timeout.connect(lambda: self._salvar("cidade", cidade.text().strip()))
        cidade.textEdited.connect(lambda _: espera.start())
        cidade.editingFinished.connect(lambda: (espera.stop(), self._salvar("cidade", cidade.text().strip())))
        v.addLayout(self._linha("Cidade do clima", "", cidade))
        inicio = Chave(atalhos.inicia_com_windows(), self.cor)
        inicio.toggled.connect(atalhos.iniciar_com_windows)
        v.addLayout(self._linha("Iniciar com o Windows", "", inicio))
        v.addLayout(self._escolha("Desempenho", "", "desempenho", {"economico": "Econômico", "equilibrado": "Equilibrado", "rapido": "Rápido"}))
        v.addWidget(self._nota("Econômico libera a placa de vídeo após 2 minutos parado e Equilibrado, após 30; depois disso, a primeira "
                               "resposta demora mais. Rápido deixa tudo carregado."))
        v.addLayout(self._chave("Avisos do computador", "Disco enchendo, memória cheia, processador preso e bateria", "avisos_pc"))
        v.addLayout(self._chave("Resumo no primeiro “bom dia”", "Clima, agenda, lembretes, tarefas e dólar", "resumo_do_dia"))
        v.addLayout(self._chave("Sair da frente em tela cheia", "Libera a placa quando há um jogo ou vídeo em tela cheia", "liberar_em_jogos"))
        rever = QPushButton("Ver a apresentação de novo")
        rever.clicked.connect(self.apresentar)
        v.addWidget(rever)
        v.addStretch()
        return w
