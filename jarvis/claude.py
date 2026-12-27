"""Claude como ajuda opcional para pesquisas e tarefas difíceis, pela API oficial.

Desligado por padrão. Usa a conta de API da própria pessoa, que é paga à parte. Só a
pergunta atual é enviada: nunca a memória, os arquivos ou as conversas anteriores.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import urlparse

import cofre_chaves

MODELO = "claude-opus-5-6"
INSTRUCAO = (
    "Você responde a um assistente de voz em português do Brasil. A resposta será lida em voz alta: use texto corrido, "
    "sem listas, símbolos, links ou emojis, em até quatro frases curtas, a menos que a pessoa peça algo mais longo. "
    "Para fatos que mudam, como preços, cargos, notícias e resultados, pesquise na internet e diga de quando é o dado. "
    "Se as fontes discordarem ou não trouxerem a resposta, diga isso claramente e não complete com suposições."
)


class ErroClaude(RuntimeError):
    """O texto do erro já é o que deve ser dito."""


@dataclass
class Resposta:
    texto: str
    fontes: list[str] = field(default_factory=list)


def _cliente(**extra):
    import anthropic

    chave = cofre_chaves.ler()
    opcoes = {"timeout": 90.0, "max_retries": 1} | extra
    # Sem chave guardada, o SDK procura ANTHROPIC_API_KEY ou o login feito com `ant auth login`.
    return anthropic.Anthropic(api_key=chave, **opcoes) if chave else anthropic.Anthropic(**opcoes)


def _site(url: str) -> str:
    return (urlparse(url).hostname or "").removeprefix("www.")


def perguntar(texto: str, cidade: str = "", interrompido=lambda: False, cliente=None) -> Resposta:
    import anthropic

    agora = datetime.now().astimezone()
    pergunta = f"{texto}\n\n(Agora são {agora:%H:%M de %d/%m/%Y}.{f' Estou em {cidade}.' if cidade else ''})"
    mensagens = [{"role": "user", "content": pergunta}]
    busca = {"type": "web_search_20260318", "name": "web_search", "max_uses": 4, "allowed_callers": ["direct"]}
    blocos = []
    try:
        cliente = cliente or _cliente()
        for _ in range(4):  # uma busca longa pode pausar e pedir para continuar
            with cliente.beta.messages.stream(
                    model=MODELO, max_tokens=16000, system=INSTRUCAO, messages=mensagens, tools=[busca],
                    output_config={"effort": "low"}, betas=["server-side-fallback-2026-07-01"], fallbacks="default") as fluxo:
                for _evento in fluxo:
                    if interrompido():
                        return Resposta("")
                final = fluxo.get_final_message()
            blocos += final.content
            if final.stop_reason != "pause_turn":
                break
            mensagens.append({"role": "assistant", "content": final.content})
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
        raise ErroClaude("O Claude não aceitou a sua chave. Confira nas configurações.") from None
    except anthropic.RateLimitError:
        raise ErroClaude("O limite de uso do Claude foi atingido por enquanto.") from None
    except anthropic.APIConnectionError:
        raise ErroClaude("Não consegui falar com o Claude agora.") from None
    except anthropic.APIStatusError as erro:
        print("Claude:", erro.status_code, erro.type)
        sem_credito = isinstance(erro, anthropic.PaymentRequiredError) or "credit" in str(erro).lower()
        raise ErroClaude("A sua conta do Claude está sem créditos." if sem_credito else "O Claude teve um problema agora.") from None
    except (anthropic.AnthropicError, TypeError):  # o SDK não achou nenhuma credencial
        raise ErroClaude("Falta configurar a conta do Claude nas configurações.") from None
    if final.stop_reason == "refusal":
        raise ErroClaude("O Claude preferiu não responder a isso.")
    if final.stop_reason == "pause_turn":
        raise ErroClaude("A pesquisa do Claude demorou demais.")
    # O texto antes da última busca é só o anúncio do que ele vai procurar.
    ultima = max((i for i, b in enumerate(blocos) if b.type == "web_search_tool_result"), default=-1)
    textos = [b for b in blocos[ultima + 1:] if b.type == "text"]
    fontes = [_site(c.url) for b in textos for c in (b.citations or []) if getattr(c, "url", None)]
    fala = "".join(b.text for b in textos).strip()
    if not fala:
        raise ErroClaude("O Claude não trouxe uma resposta.")
    return Resposta(fala, [f for f in dict.fromkeys(fontes) if f][:3])


def testar() -> str:
    """Confere a credencial consultando o modelo, o que não gera cobrança de uso."""
    import anthropic

    try:
        _cliente(timeout=20.0).models.retrieve(MODELO)
        return "Funcionou. O Claude está pronto para ajudar."
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
        return "A chave não foi aceita. Confira se copiou inteira."
    except anthropic.APIConnectionError:
        return "Não consegui falar com o Claude. Confira a internet."
    except anthropic.APIStatusError as erro:
        return f"O Claude respondeu com um erro ({erro.status_code})."
    except (anthropic.AnthropicError, TypeError):
        return "Nenhuma chave encontrada. Cole a sua acima."
