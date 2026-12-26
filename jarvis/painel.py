"""Configurações, dentro da própria ilha. Cada mudança vale na hora."""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import Property, QPointF, QPropertyAnimation, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget, QVBoxLayout, QWidget)

import atalhos
import desenhos
import memoria
import preferencias
import vozes

CORES = {"azul": "#0A84FF", "roxo": "#BF5AF2", "verde": "#30D158", "laranja": "#FF9F0A", "rosa": "#FF375F"}


def estilo(cor: str) -> str:
    return f"""
        * {{ font-family: 'Segoe UI Variable Text','Segoe UI'; font-size: 13px; color: #F2F2F7; background: transparent; }}
        QToolTip {{ background: #2C2C2E; border: 1px solid #48484A; padding: 4px; }}
        #titulo {{ font-size: 18px; font-weight: 600; }}
        #grande {{ font-size: 24px; font-weight: 600; }}
        #fraco {{ color: #A1A1A8; font-size: 12px; }}
        #secao {{ color: #A1A1A8; font-size: 12px; font-weight: 600; }}
        #cartao {{ background: #1C1C1E; border-radius: 12px; }}
        QPushButton {{ background: #2C2C2E; border: 1px solid transparent; border-radius: 10px; padding: 8px 12px; }}
        QPushButton:hover {{ background: #3A3A3C; }}
        QPushButton:focus {{ border-color: {cor}; }}
        QPushButton:checked {{ background: #3A3A3C; border-color: {cor}; }}
        QPushButton:disabled {{ color: #6E6E73; }}
        #principal {{ background: {cor}; color: {'black' if QColor(cor).lightnessF() > 0.5 and cor in ('#30D158', '#FF9F0A') else 'white'}; font-weight: 600; padding: 7px 16px; }}
        #aba {{ background: transparent; color: #C7C7CC; padding: 9px 10px 9px 42px; text-align: left; }}
        #aba:hover {{ background: #1C1C1E; }}
        #aba:checked {{ background: #2C2C2E; color: white; border-color: transparent; font-weight: 600; }}
        #aba:focus {{ border-color: {cor}; }}
        #discreto {{ background: transparent; color: #A1A1A8; text-align: left; padding: 7px 10px; }}
        #discreto:hover {{ background: #1C1C1E; color: white; }}
        #voz {{ font-size: 12px; padding: 6px 2px; }}
        #miudo {{ font-size: 12px; padding: 4px 9px; border-radius: 8px; }}
        QLineEdit {{ background: #1C1C1E; border: 1px solid #48484A; border-radius: 9px; padding: 7px 10px; selection-background-color: {cor}; }}
        QLineEdit:focus {{ border-color: {cor}; }}
        QScrollArea {{ border: none; }}
        QScrollBar:vertical {{ width: 6px; background: transparent; }}
        QScrollBar::handle:vertical {{ background: #48484A; border-radius: 3px; min-height: 30px; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QSlider::groove:horizontal {{ height: 4px; background: #48484A; border-radius: 2px; }}
        QSlider::sub-page:horizontal {{ background: {cor}; border-radius: 2px; }}
        QSlider::handle:horizontal {{ width: 18px; height: 18px; margin: -7px 0; border-radius: 9px; background: white; }}
    """


class Chave(QAbstractButton):
    """Botão de liga e desliga."""

    def __init__(self, ligada: bool, cor: str) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(ligada)
        self.setFixedSize(40, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.cor, self._x = cor, float(ligada)
        self._anim = QPropertyAnimation(self, b"x", self, duration=160)
        self.toggled.connect(self._mover)

    def _mover(self, ligada: bool) -> None:
        self._anim.stop()
        self._anim.setEndValue(float(ligada))
        self._anim.start()

    def _ler(self) -> float:
        return self._x

    def _gravar(self, v: float) -> None:
        self._x = v
        self.update()

    x = Property(float, _ler, _gravar)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.cor if self._x > 0.5 else "#3A3A3C"))
        p.drawRoundedRect(QRectF(0, 1, 40, 22), 11, 11)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(3 + 16 * self._x, 3, 18, 18))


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
        desenhos.desenhar(p, self.desenho, QPointF(22, self.height() / 2), 0.35, self.painel.cor if self.isChecked() else "#A1A1A8", 0.25, 0.6)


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
        v.addLayout(painel._chave("Usar a memória", "Só guarda o que você pedir: “lembra que…”", "memoria"))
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
    baixou = Signal(str, float, str)  # voz, parte já baixada, erro

    def __init__(self, dono: QWidget) -> None:
        super().__init__(dono)
        self.montar()

    def montar(self) -> None:
        self.p = preferencias.ler()
        self.cor = CORES.get(self.p["cor"], CORES["azul"])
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
                ("Voz", "ondas", self._voz()), ("Memória", "memoria", PaginaMemoria(self)), ("Chamada", "palmas", self._chamada()),
                ("Permissões", "cadeado", self._permissoes()), ("Geral", "engrenagem", self._geral()))):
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
        self.setStyleSheet(estilo(self.cor))

    # ---------- peças ----------
    def _salvar(self, chave: str, valor) -> None:
        self.p[chave] = valor
        preferencias.guardar(**{chave: valor})
        if chave == "cor":
            self.cor = CORES[valor]
            self._estilo()
            for c in self.findChildren(Chave):
                c.cor = self.cor
                c.update()
            for a in self.findChildren(Aba):
                a.update()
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
        nome.setFixedWidth(96)
        rotulo.setFixedWidth(44)
        rotulo.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for w in (nome, s, rotulo):
            h.addWidget(w)
        return h

    # ---------- páginas ----------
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
        v.addLayout(self._chave("Falar quando eu digitar", "Desligado, a resposta aparece só na tela", "falar_digitado"))
        v.addStretch()
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        v.setContentsMargins(0, 0, 8, 0)
        rolagem.setWidget(w)
        return rolagem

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
        v.addLayout(self._chave("Duas palmas", "Com cerca de meio segundo entre elas", "ouvir_palmas"))
        self.estado_palmas = QLabel("Calibradas para você." if self.p["palmas"] else "Ainda não calibradas neste computador.")
        self.estado_palmas.setObjectName("fraco")
        v.addWidget(self.estado_palmas)
        b = QPushButton("Calibrar palmas")
        b.clicked.connect(self.calibrar)
        v.addWidget(b)
        v.addStretch()
        return w

    def _permissoes(self) -> QWidget:
        w, v = self._pagina()
        v.addLayout(self._chave("Usar a internet", "Clima e pesquisas; envia só o termo ou a cidade", "internet"))
        v.addLayout(self._chave("Ler meus arquivos", "Documentos, Área de Trabalho e Downloads", "arquivos"))
        v.addLayout(self._chave("Controlar o computador", "Aplicativos, volume, música e desligar", "computador"))
        v.addStretch()
        return w

    def _geral(self) -> QWidget:
        w, v = self._pagina()
        cidade = QLineEdit(self.p["cidade"])
        cidade.setPlaceholderText("Sua cidade")
        cidade.setFixedWidth(190)
        cidade.editingFinished.connect(lambda: self._salvar("cidade", cidade.text().strip()))
        v.addLayout(self._linha("Cidade do clima", "", cidade))
        inicio = Chave(atalhos.inicia_com_windows(), self.cor)
        inicio.toggled.connect(atalhos.iniciar_com_windows)
        v.addLayout(self._linha("Iniciar com o Windows", "", inicio))
        v.addLayout(self._chave("Modelo sempre pronto", "Desligado, libera a placa, mas demora a acordar", "modelo_pronto"))
        paleta, grupo = QWidget(), QButtonGroup(w)
        g = QGridLayout(paleta)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(8)
        for i, (nome, cor) in enumerate(CORES.items()):
            b = QPushButton()
            b.setCheckable(True)
            b.setChecked(self.p["cor"] == nome)
            b.setToolTip(nome.capitalize())
            b.setAccessibleName(f"Cor {nome}")
            b.setFixedSize(26, 26)
            b.setStyleSheet(f"QPushButton{{background:{cor};border-radius:13px;padding:0;border:2px solid transparent}}"
                            "QPushButton:checked,QPushButton:focus{border-color:white}")
            b.clicked.connect(lambda _, n=nome: self._salvar("cor", n))
            grupo.addButton(b)
            g.addWidget(b, 0, i)
        v.addLayout(self._linha("Cor", "", paleta))
        rever = QPushButton("Ver a apresentação de novo")
        rever.clicked.connect(self.apresentar)
        v.addWidget(rever)
        v.addStretch()
        return w
