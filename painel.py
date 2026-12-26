"""Configurações, dentro da própria ilha. Cada mudança vale na hora."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Property, QPropertyAnimation, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QSlider, QStackedWidget, QVBoxLayout, QWidget)

import preferencias

CORES = {"azul": "#0A84FF", "roxo": "#BF5AF2", "verde": "#30D158", "laranja": "#FF9F0A", "rosa": "#FF375F"}
VOZES = {"pf_dora": ("Dora", "feminina"), "pm_alex": ("Alex", "masculina"), "pm_santa": ("Santa", "masculina grave")}
ATALHO = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup\Assistente de voz.lnk"


def iniciar_com_windows(ligar: bool) -> None:
    if not ligar:
        ATALHO.unlink(missing_ok=True)
        return
    ilha = Path(__file__).with_name("ilha.pyw")
    ambiente = os.environ | {"J_LNK": str(ATALHO), "J_EXE": str(Path(sys.executable).with_name("pythonw.exe")),
                             "J_ARG": f'"{ilha}"', "J_DIR": str(ilha.parent)}
    subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                    "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:J_LNK);$s.TargetPath=$env:J_EXE;"
                    "$s.Arguments=$env:J_ARG;$s.WorkingDirectory=$env:J_DIR;$s.Save()"],
                   env=ambiente, creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)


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


class Painel(QWidget):
    fechar = Signal()
    provar_voz = Signal()
    calibrar = Signal()
    pausar = Signal()
    sair = Signal()
    mudou = Signal(str)

    def __init__(self, dono: QWidget) -> None:
        super().__init__(dono)
        self.montar()

    def montar(self) -> None:
        self.p = preferencias.ler()
        self.cor = CORES.get(self.p["cor"], CORES["azul"])
        self._estilo()
        fora = QVBoxLayout(self)
        fora.setContentsMargins(24, 16, 24, 18)
        fora.setSpacing(12)

        topo = QHBoxLayout()
        titulo = QLabel("Configurações")
        titulo.setObjectName("titulo")
        pronto = QPushButton("Pronto")
        pronto.setObjectName("principal")
        pronto.clicked.connect(self.fechar)
        topo.addWidget(titulo)
        topo.addStretch()
        topo.addWidget(pronto)
        fora.addLayout(topo)

        abas, self.paginas, grupo = QHBoxLayout(), QStackedWidget(), QButtonGroup(self)
        abas.setSpacing(6)
        for i, (nome, pagina) in enumerate((("Voz", self._voz()), ("Chamada", self._chamada()),
                                            ("Permissões", self._permissoes()), ("Geral", self._geral()))):
            aba = QPushButton(nome)
            aba.setObjectName("aba")
            aba.setCheckable(True)
            aba.setChecked(i == 0)
            aba.clicked.connect(lambda _, n=i: self.paginas.setCurrentIndex(n))
            grupo.addButton(aba)
            abas.addWidget(aba)
            self.paginas.addWidget(pagina)
        fora.addLayout(abas)
        fora.addWidget(self.paginas, 1)

        base = QHBoxLayout()
        for texto, sinal in (("Pausar assistente", self.pausar), ("Fechar assistente", self.sair)):
            b = QPushButton(texto)
            b.clicked.connect(sinal)
            base.addWidget(b)
        fora.addLayout(base)

    def _estilo(self) -> None:
        self.setStyleSheet(f"""
            * {{ font-family: 'Segoe UI Variable Text','Segoe UI'; font-size: 13px; color: #F2F2F7; background: transparent; }}
            #titulo {{ font-size: 17px; font-weight: 600; }}
            #fraco {{ color: #A1A1A8; font-size: 12px; }}
            QPushButton {{ background: #2C2C2E; border: 1px solid transparent; border-radius: 10px; padding: 8px 12px; }}
            QPushButton:hover {{ background: #3A3A3C; }}
            QPushButton:focus {{ border-color: {self.cor}; }}
            QPushButton:checked {{ background: #3A3A3C; border-color: {self.cor}; }}
            #principal {{ background: {self.cor}; font-weight: 600; padding: 7px 16px; }}
            #aba {{ background: transparent; color: #A1A1A8; padding: 6px 8px; }}
            #aba:checked {{ background: #2C2C2E; color: white; border-color: transparent; font-weight: 600; }}
            QLineEdit {{ background: #1C1C1E; border: 1px solid #48484A; border-radius: 9px; padding: 7px 10px; }}
            QLineEdit:focus {{ border-color: {self.cor}; }}
            QSlider::groove:horizontal {{ height: 4px; background: #48484A; border-radius: 2px; }}
            QSlider::sub-page:horizontal {{ background: {self.cor}; border-radius: 2px; }}
            QSlider::handle:horizontal {{ width: 18px; height: 18px; margin: -7px 0; border-radius: 9px; background: white; }}
        """)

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
        self.mudou.emit(chave)

    @staticmethod
    def _pagina() -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 4, 0, 0)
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

    def _regua(self, texto: str, chave: str, minimo: int, maximo: int, fator: float, sufixo: str) -> QHBoxLayout:
        h, s, valor = QHBoxLayout(), QSlider(Qt.Horizontal), QLabel()
        s.setRange(minimo, maximo)
        s.setAccessibleName(texto)
        s.setValue(round(self.p[chave] * fator))
        mostrar = lambda v: valor.setText(f"{v}{sufixo}")  # noqa: E731
        mostrar(s.value())
        s.valueChanged.connect(mostrar)
        s.valueChanged.connect(lambda v: self._salvar(chave, v / fator if fator != 1 else v))
        nome = QLabel(texto)
        nome.setFixedWidth(96)
        valor.setFixedWidth(44)
        valor.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for w in (nome, s, valor):
            h.addWidget(w)
        return h

    # ---------- páginas ----------
    def _voz(self) -> QWidget:
        w, v = self._pagina()
        cartoes, grupo = QHBoxLayout(), QButtonGroup(w)
        for codigo, (nome, tipo) in VOZES.items():
            b = QPushButton(f"{nome}\n{tipo}")
            b.setCheckable(True)
            b.setChecked(self.p["voz"] == codigo)
            b.setMinimumHeight(56)
            b.clicked.connect(lambda _, c=codigo: (self._salvar("voz", c), self.provar_voz.emit()))
            grupo.addButton(b)
            cartoes.addWidget(b)
        v.addLayout(cartoes)
        v.addLayout(self._regua("Velocidade", "velocidade", 70, 140, 100, "%"))
        v.addLayout(self._regua("Tom", "tom", 80, 120, 100, "%"))
        ouvir = QPushButton("Ouvir esta voz")
        ouvir.clicked.connect(self.provar_voz)
        v.addWidget(ouvir)
        v.addStretch()
        return w

    def _chamada(self) -> QWidget:
        w, v = self._pagina()
        v.addLayout(self._chave("Hey Jarvis", "Fale o H soprado, quase “rei Jarvis”", "ouvir_nome"))
        v.addLayout(self._regua("Sensibilidade", "sensibilidade_nome", 10, 95, 1, "%"))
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
        inicio = Chave(ATALHO.exists(), self.cor)
        inicio.toggled.connect(iniciar_com_windows)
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
        v.addStretch()
        return w
