"""Autocorreção dos links publicados (Proposta 002, seção 5).

Toda semana cada link da curadoria é testado de novo. Só erros definitivos contam
como falha; recusas, anti-robô, demora e erros do servidor são "não deu para saber".
Um link do bot que falha duas semanas seguidas sai do arquivo do bot; um link escrito
por pessoas nunca é apagado, só vira aviso na issue "Exceções da semana".
"""

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
import yaml

from . import config
from .automatica import (
    AGENTE,
    EntradaAutomatica,
    endereco_cita_o_nome,
    ler_automatica,
    remover_creditos,
    yaml_da_automatica,
)
from .curadoria import EntradaCuradoria, ler_curadoria
from .erros import ErroCuradoria, ErroPipeline
from .sugestoes import extrair_sinais

SEMANAS_PARA_SAIR = 2
SEMANAS_INCERTAS_PARA_AVISAR = 8
LIMITE_DE_FALHAS_NA_SEMANA = 0.30
MINIMO_PARA_O_LIMITE = 20
_TEMPO_LIMITE = (8, 15)
_PARALELISMO = 10
_SINAIS_DE_DNS = ("NameResolutionError", "Name or service not known", "getaddrinfo failed", "nodename nor")
CABECALHO = (
    "# Gerado pela autocorreção (Proposta 002). Não edite à mão.\n"
    "# Links que falharam ou não puderam ser testados nas últimas semanas.\n"
)


class Situacao(StrEnum):
    OK = "ok"
    FALHA = "falha"
    INCERTO = "incerto"


@dataclass(frozen=True, slots=True)
class Resposta:
    status: int | None
    endereco_final: str | None
    erro: str | None = None


def _dominio(endereco: str) -> str:
    return urlparse(endereco).netloc.lower().removeprefix("www.")


def classificar(original: str, resposta: Resposta, nome: str = "") -> Situacao:
    """Só erro definitivo é falha: página que não existe, domínio sumido, desvio para outro site."""
    if resposta.status is None:
        erro = resposta.erro or ""
        return Situacao.FALHA if any(s in erro for s in _SINAIS_DE_DNS) else Situacao.INCERTO
    if resposta.status in (404, 410):
        return Situacao.FALHA
    if resposta.status >= 400:
        return Situacao.INCERTO
    final = resposta.endereco_final or original
    de, para = _dominio(original), _dominio(final)
    mesmo_site = para == de or para.endswith(f".{de}") or de.endswith(f".{para}")
    if not mesmo_site and not (nome and endereco_cita_o_nome(para, nome)):
        return Situacao.FALHA
    return Situacao.OK


def obter(endereco: str) -> Resposta:
    try:
        with requests.get(
            endereco,
            headers={"User-Agent": AGENTE},
            timeout=_TEMPO_LIMITE,
            allow_redirects=True,
            stream=True,
        ) as resposta:
            return Resposta(resposta.status_code, resposta.url)
    except requests.RequestException as erro:
        return Resposta(None, None, repr(erro))


def ler_html(endereco: str) -> tuple[Resposta, str]:
    try:
        resposta = requests.get(
            endereco, headers={"User-Agent": AGENTE}, timeout=_TEMPO_LIMITE, allow_redirects=True
        )
    except requests.RequestException as erro:
        return Resposta(None, None, repr(erro)), ""
    return Resposta(resposta.status_code, resposta.url), resposta.text[:1_000_000]


# ---------------------------------------------------------------------------
# Memória entre semanas
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Historico:
    falhas: int = 0
    incertas: int = 0
    desde: str | None = None


def ler_saude(caminho: Path) -> dict[str, Historico]:
    if not caminho.exists():
        return {}
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    if conteudo is None:
        return {}
    if not isinstance(conteudo, list):
        raise ErroCuradoria(f"{caminho} precisa ser uma lista.")
    saude: dict[str, Historico] = {}
    for item in conteudo:
        if not isinstance(item, Mapping) or not isinstance(item.get("url"), str):
            raise ErroCuradoria(f"{caminho}: cada item precisa de url.")
        saude[item["url"]] = Historico(
            int(item.get("falhas") or 0), int(item.get("incertas") or 0), item.get("desde")
        )
    return saude


def yaml_da_saude(saude: Mapping[str, Historico]) -> str:
    itens = [
        {"url": url, "falhas": h.falhas, "incertas": h.incertas, "desde": h.desde}
        for url, h in sorted(saude.items())
        if h.falhas or h.incertas
    ]
    corpo = yaml.safe_dump(itens, allow_unicode=True, sort_keys=False) if itens else "[]\n"
    return CABECALHO + corpo


def atualizar(anterior: Historico | None, situacao: Situacao, hoje: str) -> Historico:
    if situacao is Situacao.OK:
        return Historico()
    base = anterior or Historico(desde=hoje)
    if situacao is Situacao.FALHA:
        return Historico(base.falhas + 1, 0, base.desde or hoje)
    return Historico(base.falhas, base.incertas + 1, base.desde or hoje)


# ---------------------------------------------------------------------------
# Rechecagem
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Link:
    id: str
    nome: str
    campo: str
    url: str
    do_bot: bool


@dataclass(frozen=True, slots=True)
class ResultadoDaRechecagem:
    automaticas: list[EntradaAutomatica]
    saude: dict[str, Historico]
    removidos: list[Link]
    avisos: list[str]
    testados: int
    falhas: int
    disjuntor: str | None = None


def links_para_testar(
    humanas: Sequence[EntradaCuradoria],
    automaticas: Sequence[EntradaAutomatica],
    nomes: Mapping[str, str],
) -> list[Link]:
    links: list[Link] = []
    for h in humanas:
        if h.ocultar:
            continue
        nome = h.nome or nomes.get(str(h.id), "")
        for campo in ("site", "pagina_de_vagas"):
            if valor := getattr(h, campo):
                links.append(Link(str(h.id), nome, campo, valor, False))
    for a in automaticas:
        nome = nomes.get(str(a.id), "")
        if a.pagina_de_vagas:
            links.append(Link(str(a.id), nome, "pagina_de_vagas", a.pagina_de_vagas, True))
        if a.linkedin:
            links.append(Link(str(a.id), nome, "linkedin", a.linkedin, True))
    return links


def rechecar(
    links: Sequence[Link],
    sites: Mapping[str, str],
    automaticas: Sequence[EntradaAutomatica],
    saude: Mapping[str, Historico],
    hoje: str,
    testar: Callable[[str], Resposta] = obter,
    ler: Callable[[str], tuple[Resposta, str]] = ler_html,
) -> ResultadoDaRechecagem:
    """Testa cada link e decide o que sai. O LinkedIn só sai quando o site oficial deixa de citá-lo."""

    def avaliar(link: Link) -> Situacao:
        if link.campo != "linkedin":
            return classificar(link.url, testar(link.url), link.nome)
        site = sites.get(link.id)
        if not site:
            return Situacao.INCERTO
        resposta, html = ler(site)
        if classificar(site, resposta, link.nome) is not Situacao.OK or not html:
            return Situacao.INCERTO
        citados = extrair_sinais(remover_creditos(html), resposta.endereco_final or site).linkedin
        return Situacao.OK if link.url in citados else Situacao.FALHA

    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        situacoes = list(fila.map(avaliar, links))

    falhas = sum(1 for s in situacoes if s is Situacao.FALHA)
    testados = len(links)
    if testados >= MINIMO_PARA_O_LIMITE and falhas / testados > LIMITE_DE_FALHAS_NA_SEMANA:
        motivo = (
            f"{falhas} de {testados} links falharam na mesma semana ({falhas / testados:.0%}), "
            f"acima do limite de {LIMITE_DE_FALHAS_NA_SEMANA:.0%}. Isso costuma ser problema de rede "
            "do GitHub Actions, não das empresas: nada foi removido e a memória não mudou."
        )
        return ResultadoDaRechecagem(list(automaticas), dict(saude), [], [motivo], testados, falhas, motivo)

    nova: dict[str, Historico] = {}
    for link, situacao in zip(links, situacoes, strict=True):
        nova[link.url] = atualizar(saude.get(link.url), situacao, hoje)

    sair = {(k.id, k.campo) for k in links if k.do_bot and nova[k.url].falhas >= SEMANAS_PARA_SAIR}
    removidos = [k for k in links if (k.id, k.campo) in sair]
    restantes: list[EntradaAutomatica] = []
    for a in automaticas:
        restante = replace(
            a,
            linkedin=None if (str(a.id), "linkedin") in sair else a.linkedin,
            pagina_de_vagas=None if (str(a.id), "pagina_de_vagas") in sair else a.pagina_de_vagas,
        )
        if restante.campos():
            restantes.append(restante)
    for link in removidos:
        nova.pop(link.url, None)

    avisos: list[str] = []
    for link in links:
        h = nova.get(link.url)
        if h is None:
            continue
        rotulo = f"{link.nome or link.id} ({link.campo})"
        if not link.do_bot and h.falhas >= SEMANAS_PARA_SAIR:
            avisos.append(
                f"Link da curadoria humana com erro há {h.falhas} semanas: {rotulo} — {link.url}. "
                "Corrija ou apague em curadoria/empresas.yaml."
            )
        if h.incertas >= SEMANAS_INCERTAS_PARA_AVISAR:
            avisos.append(f"Link sem resposta clara há {h.incertas} semanas: {rotulo} — {link.url}.")
    return ResultadoDaRechecagem(restantes, nova, removidos, avisos, testados, falhas)


def resumo(resultado: ResultadoDaRechecagem, hoje: str) -> str:
    linhas = [
        f"## Autocorreção · {hoje}",
        "",
        f"- {resultado.testados} links testados, {resultado.falhas} com erro definitivo nesta semana",
        f"- {len(resultado.removidos)} links do bot saíram do site "
        f"por erro em {SEMANAS_PARA_SAIR} semanas seguidas",
    ]
    if resultado.disjuntor:
        linhas.append(f"- **Disjuntor:** {resultado.disjuntor}")
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    hoje = datetime.now(UTC).date().isoformat()
    try:
        empresas: Any = json.loads(argumentos.empresas.read_text(encoding="utf-8"))
        humanas = ler_curadoria(argumentos.curadoria)
        automaticas = ler_automatica(argumentos.automatica)
        saude = ler_saude(argumentos.saude)
    except (OSError, json.JSONDecodeError, ErroPipeline) as erro:
        print(f"Não foi possível começar: {erro}", file=sys.stderr)
        return 1
    if not isinstance(empresas, list):
        print("O arquivo de empresas precisa ser uma lista.", file=sys.stderr)
        return 1

    nomes = {str(e.get("id")): str(e.get("nome") or "") for e in empresas if isinstance(e, Mapping)}
    sites = {
        str(e.get("id")): str(e["links"]["site"])
        for e in empresas
        if isinstance(e, Mapping) and isinstance(e.get("links"), Mapping) and e["links"].get("site")
    }
    links = links_para_testar(humanas, automaticas, nomes)
    resultado = rechecar(links, sites, automaticas, saude, hoje)

    argumentos.automatica.write_text(yaml_da_automatica(resultado.automaticas), encoding="utf-8")
    argumentos.saude.write_text(yaml_da_saude(resultado.saude), encoding="utf-8")
    relatorio = resumo(resultado, hoje)
    if argumentos.resumo:
        argumentos.resumo.write_text(relatorio, encoding="utf-8")
    if argumentos.excecoes and resultado.avisos:
        with argumentos.excecoes.open("a", encoding="utf-8") as arquivo:
            arquivo.write("".join(f"- {a}\n" for a in resultado.avisos))
    print(relatorio)
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-rechecar")
    parser.add_argument("--empresas", type=Path, default=Path("../web/public/data/empresas.json"))
    parser.add_argument("--curadoria", type=Path, default=Path(config.CURADORIA_PADRAO))
    parser.add_argument("--automatica", type=Path, default=Path(config.CURADORIA_AUTOMATICA_PADRAO))
    parser.add_argument("--saude", type=Path, default=Path(config.CURADORIA_SAUDE_PADRAO))
    parser.add_argument("--resumo", type=Path, default=None)
    parser.add_argument("--excecoes", type=Path, default=None)
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
