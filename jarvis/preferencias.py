"""Preferências do usuário e pastas do assistente. Ficam só neste computador."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

DADOS = Path(os.environ["LOCALAPPDATA"]) / "AssistenteVoz"
ARQUIVO = DADOS / "preferencias.json"
NO_SSD = DADOS / "modelos"
OUTROS_DISCOS = (Path(r"E:\OpenJarvis"), Path(r"D:\OpenJarvis"))  # a primeira que existir

PADRAO = {
    "voz": "pf_dora", "velocidade": 1.0, "tom": 1.0,
    "ouvir_nome": True, "ouvir_palmas": True, "sensibilidade_nome": 65, "palmas": {},
    "cidade": "", "cor": "azul",
    "internet": True, "arquivos": True, "computador": True,
    "localizacao": False, "claude": False, "conversas": False,  # só com a escolha da pessoa
    "claude_modelo": "rapido", "claude_pessoal": False, "claude_chat": {},  # claude_pessoal: pode ler memória e arquivos
    "whatsapp": False, "whatsapp_avisos": False, "whatsapp_falar": False, "whatsapp_estilo": "", "discord": False, "avisos_apps": [],  # também só com a escolha da pessoa
    "interromper": True, "avisos_pc": True, "resumo_do_dia": True, "ultimo_resumo": "", "agenda": False, "ver_tela": False,
    "desempenho": "equilibrado", "liberar_em_jogos": True,
    "tema": "preto", "cor_livre": "", "tamanho": 100, "lado": "centro", "borda": "topo", "opacidade": 100,
    "ilha_minima": False, "animacoes": True, "sons": True, "volume_sons": 100,
    "musica_na_ilha": True, "tela_aberta": True, "ondas_da_cor": True,  # ondas_da_cor: seguem a cor da interface; senão, valem as de baixo
    "cores_ondas": {"principal": "#2f74ff", "secundaria": "#7b3dff", "luz": "#dfe9ff", "erro": "#ff4a3d"},
    "memoria": True, "cofre": "",  # vazio = Documentos\\Jarvis
    "mistura": {"pf_dora": 50, "pm_alex": 50, "pm_santa": 0},
    "falar_digitado": True, "apresentado": False,
}
_trava = threading.Lock()


def pasta_modelos() -> Path:
    """JARVIS_MODELOS, senão a primeira de OUTROS_DISCOS que existir, senão a pasta de dados."""
    if escolhida := os.environ.get("JARVIS_MODELOS"):
        return Path(escolhida)
    return next((p for p in OUTROS_DISCOS if p.is_dir()), NO_SSD)


def pasta_modelo(nome: str) -> Path:
    """Onde está este modelo: o que já estiver na pasta de dados, que costuma ser o SSD, vem primeiro."""
    if not os.environ.get("JARVIS_MODELOS") and (NO_SSD / nome).is_dir():
        return NO_SSD / nome
    return pasta_modelos() / nome


def ler() -> dict:
    try:
        return PADRAO | json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return dict(PADRAO)


def guardar(**novas) -> None:
    with _trava:
        DADOS.mkdir(parents=True, exist_ok=True)
        temporario = ARQUIVO.with_suffix(".tmp")
        temporario.write_text(json.dumps(ler() | novas, ensure_ascii=False, indent=1), encoding="utf-8")
        temporario.replace(ARQUIVO)
