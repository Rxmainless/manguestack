import argparse
import json
import re
import sys
import time
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
import yaml

from . import config
from .cliente_http import ClienteHttp, ClienteRequests
from .curadoria import cnpj_valido, ler_curadoria, normalizar_cnpj, validar_curadoria
from .erros import ErroCuradoria, ErroFonte, ErroPipeline

_LINKEDIN = re.compile(r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/company/([A-Za-z0-9_\-%.]+)", re.IGNORECASE)
_CNPJ_FORMATADO = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")
_HREF = re.compile(r"""href\s*=\s*["']([^"'#]+)["']""", re.IGNORECASE)
_CAMINHO_DE_VAGAS = re.compile(
    r"(carreira|vagas?\b|trabalhe|careers?|jobs?\b|faca-parte|junte-se|talentos?)", re.IGNORECASE
)
_PLATAFORMAS_DE_VAGAS = (
    "gupy.io",
    "solides.com.br",
    "inhire.app",
    "inhire.com.br",
    "greenhouse.io",
    "lever.co",
    "workable.com",
    "ashbyhq.com",
    "recrut.ai",
    "pandape.infojobs.com.br",
    "lg.com.br",
    "kenoby.com",
    "abler.com.br",
)
_EXTENSOES_IGNORADAS = re.compile(
    r"\.(css|js|png|jpe?g|gif|svg|webp|ico|pdf|woff2?|ttf|xml|json)(\?|$)", re.IGNORECASE
)
_PALAVRAS_GENERICAS = frozenset(
    {
        "ltda",
        "s.a",
        "s/a",
        "sa",
        "me",
        "epp",
        "eireli",
        "inova",
        "simples",
        "servicos",
        "solucoes",
        "tecnologia",
        "informatica",
        "sistemas",
        "brasil",
        "do",
        "da",
        "de",
        "e",
    }
)
_LIMITE_DA_PAGINA = 1_000_000
_TEMPO_LIMITE = 15
_PARALELISMO = 8


@dataclass(frozen=True, slots=True)
class Pagina:
    endereco: str
    status: int
    html: str


@dataclass(frozen=True, slots=True)
class Sinais:
    linkedin: tuple[str, ...] = ()
    vagas: tuple[str, ...] = ()
    cnpjs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AvaliacaoCnpj:
    cnpj: str
    aceito: bool
    motivo: str
    razao_social: str | None = None
    nome_confere: bool = False


@dataclass(slots=True)
class Sugestao:
    id: int | str
    nome: str
    site: str | None
    site_responde: bool = False
    linkedin: str | None = None
    linkedin_opcoes: tuple[str, ...] = ()
    vagas: str | None = None
    vagas_responde: bool = False
    cnpj: AvaliacaoCnpj | None = None
    cnpjs_descartados: list[AvaliacaoCnpj] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    @property
    def pronta(self) -> bool:
        """CNPJ ativo, razão social igual ao nome e nada a conferir: pode entrar sem revisão."""
        return self.cnpj is not None and self.cnpj.nome_confere and not self.conferir

    @property
    def pontos(self) -> int:
        cnpj = 3 if self.cnpj and self.cnpj.nome_confere else 1 if self.cnpj else 0
        return cnpj + (2 if self.vagas and self.vagas_responde else 0) + (1 if self.linkedin else 0)

    @property
    def conferir(self) -> list[str]:
        itens: list[str] = []
        if len(self.linkedin_opcoes) > 1:
            itens.append(f"o site cita mais de um LinkedIn: {', '.join(self.linkedin_opcoes)}")
        if self.cnpj and not self.cnpj.nome_confere:
            itens.append("razão social diferente do nome; confirme que o CNPJ é da empresa")
        if self.vagas and not self.vagas_responde:
            itens.append("página de vagas não respondeu")
        itens.extend(f"CNPJ descartado: {d.motivo}" for d in self.cnpjs_descartados)
        itens.extend(self.avisos)
        return itens


@dataclass(frozen=True, slots=True)
class Separacao:
    curadoria: str
    """Curadoria com as sugestões prontas já incluídas."""
    com_revisao: str
    """Curadoria com as prontas e as que precisam de revisão, para o PR."""
    prontas: list[Sugestao]
    revisar: list[Sugestao]


def normalizar_texto(valor: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", valor).encode("ascii", "ignore").decode("ascii")
    return " ".join(sem_acento.lower().split())


def palavras_marcantes(valor: str) -> set[str]:
    palavras = re.split(r"[^a-z0-9/.]+", normalizar_texto(valor))
    return {
        p.strip(".") for p in palavras if len(p.strip(".")) >= 3 and p.strip(".") not in _PALAVRAS_GENERICAS
    }


def nomes_conferem(nome: str, *candidatos: str | None) -> bool:
    alvo = palavras_marcantes(nome)
    return any(alvo & palavras_marcantes(c) for c in candidatos if c)


def extrair_sinais(html: str, endereco: str) -> Sinais:
    texto = unescape(html)
    linkedin = sorted(
        {f"https://www.linkedin.com/company/{m.group(1).rstrip('.')}" for m in _LINKEDIN.finditer(texto)}
    )
    cnpjs = sorted({normalizar_cnpj(m.group(0)) for m in _CNPJ_FORMATADO.finditer(texto)})
    host_do_site = urlparse(endereco).netloc.lower().removeprefix("www.")
    vagas: dict[str, int] = {}
    for href in _HREF.findall(texto):
        absoluto = urljoin(endereco, href.strip()).split("#")[0]
        partes = urlparse(absoluto)
        host = partes.netloc.lower()
        if (
            partes.scheme not in {"http", "https"}
            or "linkedin.com" in host
            or _EXTENSOES_IGNORADAS.search(absoluto)
        ):
            continue
        plataforma = any(host == p or host.endswith(f".{p}") for p in _PLATAFORMAS_DE_VAGAS)
        if plataforma or _CAMINHO_DE_VAGAS.search(partes.path):
            proprio = host.removeprefix("www.").endswith(host_do_site)
            vagas.setdefault(absoluto, 0 if plataforma else 1 if proprio else 2)
    ordenadas = sorted(vagas, key=lambda url: (vagas[url], len(url)))
    return Sinais(
        linkedin=tuple(linkedin), vagas=tuple(ordenadas[:3]), cnpjs=tuple(c for c in cnpjs if cnpj_valido(c))
    )


def avaliar_cnpj(cnpj: str, corpo: Any, nome_da_empresa: str) -> AvaliacaoCnpj:
    if not isinstance(corpo, Mapping):
        return AvaliacaoCnpj(cnpj, False, "resposta da BrasilAPI fora do formato")
    natureza = normalizar_texto(str(corpo.get("natureza_juridica") or ""))
    if corpo.get("opcao_pelo_mei") is True or "empresario (individual)" in natureza:
        return AvaliacaoCnpj(cnpj, False, "pessoa física (MEI ou empresário individual)")
    situacao = str(corpo.get("descricao_situacao_cadastral") or "").strip().upper()
    if situacao != "ATIVA":
        return AvaliacaoCnpj(cnpj, False, f"situação cadastral {situacao.lower() or 'desconhecida'}")
    razao = corpo.get("razao_social") if isinstance(corpo.get("razao_social"), str) else None
    fantasia = corpo.get("nome_fantasia") if isinstance(corpo.get("nome_fantasia"), str) else None
    return AvaliacaoCnpj(cnpj, True, "ativa", razao, nomes_conferem(nome_da_empresa, razao, fantasia))


def ordenar_candidatas(sugestoes: Iterable[Sugestao]) -> list[Sugestao]:
    return sorted(sugestoes, key=lambda s: (-s.pontos, normalizar_texto(s.nome)))


def yaml_das_sugestoes(sugestoes: Sequence[Sugestao]) -> str:
    blocos = [b for s in sorted(sugestoes, key=lambda s: str(s.id)) if (b := _bloco_yaml(s))]
    return "\n".join(blocos)


def _bloco_yaml(s: Sugestao) -> str:
    if not (s.cnpj or s.linkedin or (s.vagas and s.vagas_responde)):
        return ""
    linhas = [f"- id: {s.id}"]
    if s.cnpj:
        linhas.append(f'  cnpj: "{_formatar_cnpj(s.cnpj.cnpj)}"')
    if s.linkedin:
        linhas.append(f"  linkedin: {s.linkedin}")
    if s.vagas and s.vagas_responde:
        linhas.append(f"  pagina_de_vagas: {s.vagas}")
    return "\n".join(linhas) + "\n"


def _juntar(texto: str, bloco: str) -> str:
    base = texto.rstrip()
    return f"{base}\n\n{bloco}" if base else bloco


def _cabe_na_curadoria(texto: str) -> str | None:
    """Devolve o problema que impede o texto de ser uma curadoria válida, ou None."""
    try:
        validar_curadoria(yaml.safe_load(texto))
    except (ErroCuradoria, yaml.YAMLError) as erro:
        return str(erro).splitlines()[-1].removeprefix("- ")
    return None


def separar(texto_da_curadoria: str, sugestoes: Sequence[Sugestao]) -> Separacao:
    """Inclui na curadoria as sugestões prontas e prepara as demais para revisão.

    Cada bloco só entra se a curadoria continuar válida com ele (CNPJ repetido, link sem
    https e afins vão para revisão com o motivo). O texto original é preservado e as
    entradas novas vão no fim, uma a uma.
    """
    curadoria = texto_da_curadoria
    prontas: list[Sugestao] = []
    revisar: list[Sugestao] = []
    for s in sorted(sugestoes, key=lambda s: str(s.id)):
        if not s.pronta:
            revisar.append(s)
            continue
        candidata = _juntar(curadoria, _bloco_yaml(s))
        problema = _cabe_na_curadoria(candidata)
        if problema:
            s.avisos.append(f"não passou nas regras da curadoria: {problema}")
            revisar.append(s)
        else:
            curadoria = candidata
            prontas.append(s)

    com_revisao = curadoria
    for s in revisar:
        bloco = _bloco_yaml(s)
        if not bloco:
            continue
        candidata = _juntar(com_revisao, bloco)
        problema = _cabe_na_curadoria(candidata)
        if problema:
            if not any(a.startswith("não passou") for a in s.avisos):
                s.avisos.append(f"ficou fora do PR, corrija à mão: {problema}")
        else:
            com_revisao = candidata
    return Separacao(curadoria, com_revisao, prontas, revisar)


def ler_ignoradas(caminho: Path) -> set[str]:
    """Ids que a curadoria semanal não deve sugerir de novo (sugestões recusadas na revisão)."""
    if not caminho.exists():
        return set()
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    if conteudo is None:
        return set()
    if not isinstance(conteudo, list) or not all(
        isinstance(i, int | str) and not isinstance(i, bool) for i in conteudo
    ):
        raise ErroCuradoria(f"{caminho} precisa ser uma lista de ids.")
    return {str(i) for i in conteudo}


def resumo_da_separacao(separacao: Separacao, gerado_em: str) -> str:
    linhas = [
        f"## Curadoria semanal · {gerado_em}",
        "",
        f"- **{len(separacao.prontas)}** empresas incluídas automaticamente "
        "(CNPJ ativo, razão social igual ao nome e nada a conferir)",
        f"- **{len(separacao.revisar)}** sugestões aguardando revisão",
    ]
    if separacao.prontas:
        linhas += ["", "| id | Empresa | Razão social | LinkedIn | Vagas |", "|---|---|---|---|---|"]
        for s in separacao.prontas:
            razao = s.cnpj.razao_social or "" if s.cnpj else ""
            vagas = s.vagas if s.vagas and s.vagas_responde else ""
            celulas = [str(s.id), _celula(s.nome), _celula(razao), s.linkedin or "", vagas]
            linhas.append("| " + " | ".join(celulas) + " |")
    return "\n".join(linhas) + "\n"


def relatorio_das_sugestoes(
    sugestoes: Sequence[Sugestao], gerado_em: str, *, para_pull_request: bool = False
) -> str:
    if para_pull_request:
        instrucoes = [
            "Estas sugestões já estão em `curadoria/empresas.yaml` neste PR.",
            "Confira cada linha no site da empresa: o CNPJ é dela, o LinkedIn é a página oficial",
            "e a página de vagas é da própria empresa. Corrija ou apague o que estiver errado",
            "e, para não receber a mesma sugestão de novo, ponha o id em `curadoria/ignorar.yaml`.",
            "Ao fazer o merge, o site é publicado com as mudanças.",
        ]
    else:
        instrucoes = [
            "Revise cada linha antes de copiar o trecho de `sugestoes.yaml` para `curadoria/empresas.yaml`.",
            "Confira no site da empresa se o LinkedIn é a página oficial",
            "e se a página de vagas é da própria empresa.",
        ]
    linhas = [
        f"# Sugestões de curadoria · {gerado_em}",
        "",
        *instrucoes,
        "",
        "| id | Empresa | LinkedIn | Vagas | CNPJ | Razão social | Conferir |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in sugestoes:
        cnpj = _formatar_cnpj(s.cnpj.cnpj) if s.cnpj else ""
        razao = s.cnpj.razao_social or "" if s.cnpj else ""
        vagas = s.vagas if s.vagas and s.vagas_responde else ""
        conferir = "; ".join(s.conferir)
        celulas = [str(s.id), _celula(s.nome), s.linkedin or "", vagas, cnpj, _celula(razao), conferir]
        linhas.append("| " + " | ".join(celulas) + " |")
    return "\n".join(linhas) + "\n"


def _formatar_cnpj(cnpj: str) -> str:
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def _celula(valor: str) -> str:
    return valor.replace("|", "/")


def ler_pagina(endereco: str) -> Pagina | None:
    try:
        resposta = requests.get(
            endereco,
            headers={"User-Agent": "manguestack-curadoria"},
            timeout=_TEMPO_LIMITE,
            allow_redirects=True,
        )
    except requests.RequestException:
        return None
    return Pagina(resposta.url, resposta.status_code, resposta.text[:_LIMITE_DA_PAGINA])


def sugerir(
    empresas: Sequence[Mapping[str, Any]],
    ja_curadas: set[str],
    lote: int,
    cliente: ClienteHttp,
    buscar: Callable[[str], Pagina | None] = ler_pagina,
    esperar: Callable[[float], None] = time.sleep,
) -> list[Sugestao]:
    pendentes = [e for e in empresas if str(e["id"]) not in ja_curadas and e.get("links", {}).get("site")]

    def varrer(empresa: Mapping[str, Any]) -> tuple[Sugestao, Sinais]:
        site = empresa["links"]["site"]
        sugestao = Sugestao(id=empresa["id"], nome=empresa["nome"], site=site)
        pagina = buscar(site)
        if pagina is None or pagina.status >= 400:
            return sugestao, Sinais()
        sugestao.site_responde = True
        sinais = extrair_sinais(pagina.html, pagina.endereco)
        sugestao.linkedin = sinais.linkedin[0] if len(sinais.linkedin) == 1 else None
        sugestao.linkedin_opcoes = sinais.linkedin
        sugestao.vagas = sinais.vagas[0] if sinais.vagas else None
        return sugestao, sinais

    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        varridas = list(fila.map(varrer, pendentes))

    com_sinais = [(s, sinais) for s, sinais in varridas if sinais.cnpjs or sinais.linkedin or s.vagas]
    com_sinais.sort(key=lambda par: -(bool(par[1].cnpjs) + bool(par[0].vagas) + bool(par[0].linkedin)))
    candidatas = com_sinais[: lote * 2]

    primeira = True
    for sugestao, sinais in candidatas:
        for cnpj in sinais.cnpjs[:2]:
            if not primeira:
                esperar(config.INTERVALO_BRASILAPI)
            primeira = False
            try:
                corpo = cliente.obter(f"{config.BRASILAPI_CNPJ}{cnpj}", {}).corpo
            except ErroFonte:
                continue
            avaliacao = avaliar_cnpj(cnpj, corpo, sugestao.nome)
            if avaliacao.aceito and sugestao.cnpj is None:
                sugestao.cnpj = avaliacao
            elif not avaliacao.aceito:
                sugestao.cnpjs_descartados.append(avaliacao)
        if sugestao.vagas:
            pagina = buscar(sugestao.vagas)
            sugestao.vagas_responde = pagina is not None and pagina.status < 400

    escolhidas = [s for s in ordenar_candidatas(s for s, _ in candidatas) if s.pontos or s.linkedin_opcoes]
    return escolhidas[:lote]


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    try:
        empresas = json.loads(argumentos.empresas.read_text(encoding="utf-8"))
        curadoria = ler_curadoria(argumentos.curadoria)
        ignoradas = ler_ignoradas(argumentos.ignorar)
    except (OSError, json.JSONDecodeError, ErroPipeline) as erro:
        print(f"Não foi possível começar: {erro}", file=sys.stderr)
        return 1
    if not isinstance(empresas, list):
        print("O arquivo de empresas precisa ser uma lista.", file=sys.stderr)
        return 1

    ja_curadas = {str(e.id) for e in curadoria} | ignoradas
    pendentes = sum(1 for e in empresas if str(e.get("id")) not in ja_curadas)
    print(f"Varrendo os sites das empresas ainda sem curadoria ({pendentes})...")
    sugestoes = sugerir(empresas, ja_curadas, argumentos.lote, ClienteRequests(), ler_pagina, time.sleep)

    argumentos.saida.mkdir(parents=True, exist_ok=True)
    hoje = datetime.now(UTC).date().isoformat()
    if argumentos.aplicar:
        return _aplicar(argumentos, sugestoes, hoje)

    (argumentos.saida / "sugestoes.yaml").write_text(yaml_das_sugestoes(sugestoes), encoding="utf-8")
    (argumentos.saida / "sugestoes.md").write_text(relatorio_das_sugestoes(sugestoes, hoje), encoding="utf-8")
    prontas = sum(1 for s in sugestoes if s.pronta)
    print(f"{len(sugestoes)} sugestões, {prontas} sem pontos a conferir.")
    print(f"Revise {argumentos.saida / 'sugestoes.md'} e copie o que aprovar de sugestoes.yaml.")
    return 0


def _aplicar(argumentos: argparse.Namespace, sugestoes: Sequence[Sugestao], hoje: str) -> int:
    """Grava as prontas na curadoria e prepara, em `saida`, o material do PR de revisão."""
    texto = argumentos.curadoria.read_text(encoding="utf-8")
    separacao = separar(texto, sugestoes)
    if separacao.prontas:
        argumentos.curadoria.write_text(separacao.curadoria, encoding="utf-8")

    saida: Path = argumentos.saida
    revisao = saida / "empresas-com-revisao.yaml"
    if separacao.com_revisao != separacao.curadoria:
        revisao.write_text(separacao.com_revisao, encoding="utf-8")
    else:
        revisao.unlink(missing_ok=True)
    relatorio = relatorio_das_sugestoes(separacao.revisar, hoje, para_pull_request=True)
    (saida / "sugestoes.md").write_text(relatorio, encoding="utf-8")
    (saida / "resumo.md").write_text(resumo_da_separacao(separacao, hoje), encoding="utf-8")
    print(f"{len(separacao.prontas)} incluídas na curadoria, {len(separacao.revisar)} para revisão.")
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-sugerir")
    parser.add_argument("--empresas", type=Path, default=Path("../web/public/data/empresas.json"))
    parser.add_argument("--curadoria", type=Path, default=Path(config.CURADORIA_PADRAO))
    parser.add_argument("--lote", type=int, default=30, choices=range(1, 51), metavar="1-50")
    parser.add_argument("--saida", type=Path, default=Path("../curadoria/sugestoes"))
    parser.add_argument("--ignorar", type=Path, default=Path("../curadoria/ignorar.yaml"))
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="grava as sugestões prontas na curadoria e prepara as demais para um PR de revisão",
    )
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
