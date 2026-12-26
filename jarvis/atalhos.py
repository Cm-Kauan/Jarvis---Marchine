"""Jarvis.exe e atalhos do Windows.

    python atalhos.py    monta o Jarvis.exe e cria o atalho da Área de Trabalho
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ICONE = RAIZ / "jarvis" / "icone.ico"
EXE = RAIZ / "Jarvis.exe"
INICIO = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup"
ANTIGO = INICIO / "Assistente de voz.lnk"  # nome usado até a versão 1
NO_INICIO = INICIO / "Jarvis.lnk"
SEM_JANELA = subprocess.CREATE_NO_WINDOW


def montar_exe() -> bool:
    """Compila o Jarvis.exe neste computador; feito aqui, não traz o alerta de arquivo baixado."""
    csc = Path(os.environ["WINDIR"]) / r"Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    if not csc.exists():
        return EXE.exists()
    r = subprocess.run([str(csc), "/nologo", "/target:winexe", "/codepage:65001", "/reference:System.Windows.Forms.dll",
                        f"/win32icon:{ICONE}", f"/out:{EXE}", str(RAIZ / "jarvis" / "Jarvis.cs")],
                       capture_output=True, text=True, errors="replace", creationflags=SEM_JANELA, timeout=60)
    if r.returncode:
        print("Jarvis.exe não foi montado:", r.stdout.strip()[:400])
    return EXE.exists()


def _criar(onde: str, alvo: Path, argumentos: str = "") -> None:
    """`onde` é um caminho .lnk ou "desktop", que o Windows pode ter movido para o OneDrive."""
    ambiente = os.environ | {"J_LNK": onde, "J_EXE": str(alvo), "J_ARG": argumentos, "J_DIR": str(RAIZ), "J_ICO": str(ICONE)}
    subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                    "$ErrorActionPreference='Stop';"
                    "$l=$env:J_LNK; if($l -eq 'desktop'){$l=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Jarvis.lnk'};"
                    "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($l);$s.TargetPath=$env:J_EXE;"
                    "$s.Arguments=$env:J_ARG;$s.WorkingDirectory=$env:J_DIR;$s.IconLocation=\"$env:J_ICO,0\";"
                    "$s.Description='Jarvis, assistente de voz';$s.Save()"],
                   env=ambiente, creationflags=SEM_JANELA, timeout=30, check=True)


def inicia_com_windows() -> bool:
    return NO_INICIO.exists() or ANTIGO.exists()


def iniciar_com_windows(ligar: bool) -> None:
    if ligar:
        # Direto no Python: continua funcionando se o Windows bloquear programas sem assinatura.
        python = Path(sys.executable).with_name("pythonw.exe")
        _criar(str(NO_INICIO), python, f'"{RAIZ / "jarvis" / "ilha.pyw"}"')
    else:
        NO_INICIO.unlink(missing_ok=True)
    ANTIGO.unlink(missing_ok=True)


def na_area_de_trabalho() -> None:
    if EXE.exists():
        _criar("desktop", EXE)
    else:
        _criar("desktop", Path(sys.executable).with_name("pythonw.exe"), f'"{RAIZ / "jarvis" / "ilha.pyw"}"')


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    montar_exe()
    na_area_de_trabalho()
    if inicia_com_windows():  # atualiza um atalho de versão anterior
        iniciar_com_windows(True)
    print("Atalho do Jarvis criado na Área de Trabalho.")
