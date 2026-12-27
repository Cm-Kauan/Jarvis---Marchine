"""Refaz docs/instalar.png e docs/verificar.png com a saída verdadeira do instalador. Não instala nada. Precisa do Pillow."""
import os
import subprocess
import tempfile

from apoio import RAIZ
from PIL import Image, ImageDraw, ImageFont

FONTE = ImageFont.truetype("consola.ttf", 28)
CORES = {"[ok]": "#3FB950", "[falta]": "#D29922"}


def rodar(*opcoes, **ambiente) -> list[str]:
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RAIZ / "instalar.ps1"), *opcoes],
                       input="n\n", capture_output=True, text=True, encoding="utf-8", env=os.environ | ambiente, timeout=90)
    return r.stdout.rstrip().splitlines()


def desenhar(arquivo: str, linhas: list[str]) -> None:
    largura = int(max(FONTE.getlength(linha) for linha in linhas)) + 80
    img = Image.new("RGB", (largura, 120 + 40 * len(linhas)), "#0C0C0C")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, largura, 56), fill="#2B2B2B")
    d.text((40, 12), "Instalar.cmd", font=FONTE, fill="#CCCCCC")
    for i, linha in enumerate(linhas):
        d.text((40, 88 + 40 * i), linha, font=FONTE, fill=CORES.get(linha.split(" ")[0], "#F2F2F2"))
    img.save(RAIZ / "docs" / arquivo, optimize=True)


with tempfile.TemporaryDirectory(prefix="jarvis-vazio-") as vazio:  # como se o Jarvis nunca tivesse sido instalado
    linhas = [linha for linha in rodar(LOCALAPPDATA=vazio, JARVIS_MODELOS=os.path.join(vazio, "modelos")) if linha.strip() != "n"]
desenhar("instalar.png", [*linhas, "Continuar? (s/n): s"])  # a pergunta não sai no texto capturado
desenhar("verificar.png", rodar("-Verificar"))
