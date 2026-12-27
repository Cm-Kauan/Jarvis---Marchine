"""Cores e temas da interface."""

from __future__ import annotations

from PySide6.QtGui import QColor

import preferencias

CORES = {"azul": "#0A84FF", "roxo": "#BF5AF2", "verde": "#30D158", "laranja": "#FF9F0A", "rosa": "#FF375F",
         "ciano": "#40C8E0", "amarelo": "#FFD60A", "cinza": "#98989D"}
# fundo de cima e de baixo, cartão, botão, realce, borda, texto e texto secundário
TEMAS = {
    "preto": ("#04050D", "#0B0D18", "#1C1C1E", "#2C2C2E", "#3A3A3C", "#48484A", "#F2F2F7", "#A1A1A8"),
    "grafite": ("#232326", "#2B2B2F", "#36363B", "#424248", "#505057", "#62626A", "#F5F5F7", "#BABAC2"),
    "noite": ("#0A1120", "#101A2E", "#18243C", "#22314F", "#2E4067", "#435681", "#EEF3FF", "#9FB0D0"),
    "claro": ("#FFFFFF", "#F4F4F8", "#E9E9EF", "#DFDFE6", "#CFCFD8", "#A9A9B4", "#1C1C1E", "#5A5A62"),
}
NOMES = {"preto": "Preto", "grafite": "Grafite", "noite": "Noite", "claro": "Claro"}


def cor(p: dict) -> str:
    if p["cor"] == "livre" and QColor(p["cor_livre"]).isValid():
        return p["cor_livre"]
    return CORES.get(p["cor"], CORES["azul"])


def ondas(p: dict) -> dict:
    """As quatro cores das ondas. Seguem a cor da interface até a pessoa escolher outras."""
    if not p["ondas_da_cor"]:
        return dict(p["cores_ondas"])
    erro = {"erro": p["cores_ondas"]["erro"]}
    if p["cor"] == "azul":  # o par da marca
        return preferencias.PADRAO["cores_ondas"] | erro
    c = QColor(cor(p))
    h, s, v, _ = c.getHsv()
    if s > 40:  # vizinha no círculo de cores: frias vão para o roxo, quentes para o vermelho
        h = (h + (45 if 100 <= h < 300 else -40)) % 360
    segunda = QColor.fromHsv(max(h, 0), s, v if s > 40 else round(v * .7))
    luz = QColor(*(round(x + (255 - x) * .85) for x in c.getRgb()[:3]))
    return {"principal": c.name(), "secundaria": segunda.name(), "luz": luz.name()} | erro


def tema(p: dict) -> tuple:
    return TEMAS.get(p["tema"], TEMAS["preto"])


def _luz(c: str) -> float:
    partes = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in QColor(c).getRgbF()[:3]]
    return 0.2126 * partes[0] + 0.7152 * partes[1] + 0.0722 * partes[2]


def contraste(a: str, b: str) -> float:
    claro, escuro = sorted((_luz(a), _luz(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def tinta_sobre(c: str) -> str:
    """Preto ou branco, o que ler melhor em cima da cor."""
    return "#FFFFFF" if contraste("#FFFFFF", c) >= 3.4 else "#000000"


def estilo(p: dict) -> str:
    c, (_, fundo, cartao, botao, realce, borda, texto, fraco) = cor(p), tema(p)
    return f"""
        * {{ font-family: 'Segoe UI Variable Text','Segoe UI'; font-size: 13px; color: {texto}; background: transparent; }}
        QToolTip {{ background: {botao}; border: 1px solid {borda}; padding: 4px; }}
        #janela {{ background: {fundo}; }}
        #titulo {{ font-size: 18px; font-weight: 600; }}
        #grande {{ font-size: 24px; font-weight: 600; }}
        #fraco {{ color: {fraco}; font-size: 12px; }}
        #cartao {{ background: {cartao}; border-radius: 12px; }}
        QPushButton {{ background: {botao}; border: 1px solid transparent; border-radius: 10px; padding: 8px 12px; }}
        QPushButton:hover {{ background: {realce}; }}
        QPushButton:focus {{ border-color: {c}; }}
        QPushButton:checked {{ background: {realce}; border-color: {c}; }}
        QPushButton:disabled {{ color: {fraco}; }}
        #principal {{ background: {c}; color: {tinta_sobre(c)}; font-weight: 600; padding: 7px 16px; }}
        #aba {{ background: transparent; color: {texto}; padding: 9px 10px 9px 42px; text-align: left; }}
        #aba:hover {{ background: {cartao}; }}
        #aba:checked {{ background: {botao}; border-color: transparent; font-weight: 600; }}
        #aba:focus {{ border-color: {c}; }}
        #discreto {{ background: transparent; color: {fraco}; text-align: left; padding: 7px 10px; }}
        #discreto:hover {{ background: {cartao}; color: {texto}; }}
        #voz {{ font-size: 12px; padding: 6px 2px; }}
        #miudo {{ font-size: 12px; padding: 4px 9px; border-radius: 8px; }}
        QLineEdit {{ background: {cartao}; border: 1px solid {borda}; border-radius: 9px; padding: 7px 10px; selection-background-color: {c}; }}
        QLineEdit:focus {{ border-color: {c}; }}
        QScrollArea {{ border: none; }}
        QScrollBar:vertical {{ width: 6px; background: transparent; }}
        QScrollBar::handle:vertical {{ background: {borda}; border-radius: 3px; min-height: 30px; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QSlider::groove:horizontal {{ height: 4px; background: {borda}; border-radius: 2px; }}
        QSlider::sub-page:horizontal {{ background: {c}; border-radius: 2px; }}
        QSlider::handle:horizontal {{ width: 18px; height: 18px; margin: -7px 0; border-radius: 9px; background: white; border: 1px solid {borda}; }}
    """
