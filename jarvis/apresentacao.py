"""Apresentação mostrada na primeira abertura: quatro passos curtos."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import desenhos
import memoria
import preferencias
import temas
from ondas_visual import Ondas

PASSOS = (
    ("ondas", "Oi, eu sou o Jarvis", "Um assistente de voz que roda no seu computador.\nComo você quer ser chamado?"),
    ("palmas", "Para me chamar", "Diga “Hey Jarvis”, quase “rei Jarvis”, bata duas palmas ou clique na ilha.\n"
                                 "Passe o mouse nela para digitar ou abrir as configurações."),
    ("memoria", "Minha memória é sua", "Diga “lembra que…”, “anota uma ideia…” ou “o que você sabe sobre…”.\n"
                                       "Guardo só o que você pedir, em notas comuns que o Obsidian também abre."),
    ("cadeado", "Você decide", "O áudio nunca é gravado. Localização, Claude e guardar conversas começam desligados;\n"
                               "internet, arquivos e controle do computador podem ser desligados nas configurações."),
)


class Apresentacao(QWidget):
    fechar = Signal()

    def __init__(self, dono: QWidget) -> None:
        super().__init__(dono)
        p = preferencias.ler()
        self.cor, self.claro = temas.cor(p), p["tema"] == "claro"
        self.setStyleSheet(temas.estilo(p))
        self.ondas = Ondas(temas.ondas(p))
        self.ondas.fixar("falando")
        self.ondas.nivel(0.3)
        self.passo, self.tempo = 0, 0.0
        v = QVBoxLayout(self)
        v.setContentsMargins(60, 150, 60, 30)
        v.setSpacing(12)
        self.titulo, self.texto = QLabel(), QLabel()
        self.titulo.setObjectName("grande")
        for rotulo in (self.titulo, self.texto):
            rotulo.setAlignment(Qt.AlignCenter)
            rotulo.setWordWrap(True)
            v.addWidget(rotulo)
        self.nome = QLineEdit()
        self.nome.setPlaceholderText("Seu nome (opcional)")
        self.nome.setAccessibleName("Seu nome")
        self.nome.setMaxLength(40)
        self.nome.setFixedWidth(260)
        self.nome.returnPressed.connect(self.avancar)
        v.addWidget(self.nome, 0, Qt.AlignHCenter)
        v.addStretch()
        base = QHBoxLayout()
        pular = QPushButton("Pular")
        pular.setObjectName("discreto")
        pular.clicked.connect(self.concluir)
        self.proximo = QPushButton()
        self.proximo.setObjectName("principal")
        self.proximo.clicked.connect(self.avancar)
        base.addWidget(pular)
        base.addStretch()
        base.addWidget(self.proximo)
        v.addLayout(base)
        self.relogio = QTimer(self, interval=33)
        self.relogio.timeout.connect(self._quadro)
        self.mostrar()

    def showEvent(self, _) -> None:
        self.relogio.start()
        self.nome.setFocus()

    def _quadro(self) -> None:
        self.tempo += 0.033
        if self.passo == 0:
            self.ondas.passo(0.033)
        self.update()

    def mostrar(self) -> None:
        _, titulo, texto = PASSOS[self.passo]
        self.titulo.setText(titulo)
        self.texto.setText(texto)
        self.nome.setVisible(self.passo == 0)
        self.proximo.setText("Começar" if self.passo == len(PASSOS) - 1 else "Continuar")

    def avancar(self) -> None:
        if self.passo == 0 and (nome := self.nome.text().strip()):
            try:
                memoria.lembrar(f"Eu me chamo {nome}")
            except OSError as erro:  # inclui a recusa de dado sensível
                print("Nome não guardado:", type(erro).__name__)
        if self.passo == len(PASSOS) - 1:
            self.concluir()
            return
        self.passo += 1
        self.mostrar()
        self.proximo.setFocus()

    def concluir(self) -> None:
        preferencias.guardar(apresentado=True)
        self.fechar.emit()

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        meio = self.width() / 2
        if self.passo == 0:
            self.ondas.pintar(p, QRectF(meio - 130, 20, 260, 140), self.claro)
        else:
            desenhos.desenhar(p, PASSOS[self.passo][0], QPointF(meio, 90), self.tempo, self.cor, 0.3, 2.4)
        p.setPen(Qt.NoPen)
        for i in range(len(PASSOS)):
            p.setBrush(desenhos.BRANCO if i == self.passo else Qt.darkGray)
            p.drawEllipse(QPointF(self.width() / 2 + (i - 1.5) * 14, self.height() - 48), 3, 3)
