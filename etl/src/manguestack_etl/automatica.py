"""Curadoria automática: descobre, decide e registra campos sem revisão humana.

Segue a Proposta 002. Cada campo (LinkedIn, página de vagas, CNPJ) é decidido sozinho
por regras conservadoras; na dúvida o campo é omitido e procurado de novo na semana
seguinte. O bot só escreve `curadoria/automatica.yaml`; o que pessoas escrevem em
`curadoria/empresas.yaml` sempre vence.
"""

import argparse
import json
import re
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.robotparser import RobotFileParser

import requests
import yaml

from . import config
from .cliente_http import ClienteHttp, ClienteRequests
from .curadoria import EntradaCuradoria, ler_curadoria, validar_curadoria
from .erros import ErroCuradoria, ErroFonte, ErroPipeline
from .sugestoes import (
    _PLATAFORMAS_DE_VAGAS,
    Pagina,
    avaliar_cnpj,
    extrair_sinais,
    normalizar_texto,
    palavras_marcantes,
)

AGENTE = "manguestack-curadoria"
CAMPOS_AUTOMATICOS = ("cnpj", "linkedin", "pagina_de_vagas")
CABECALHO = (
    "# Gerado pela curadoria automática (Proposta 002). Não edite à mão:\n"
    "# para corrigir, use curadoria/empresas.yaml, que sempre vence;\n"
    "# para impedir um campo, use curadoria/ignorar.yaml.\n"
)

_CREDITO = re.compile(
    r"(desenvolvid[oa]s?\s+(por|pela|pelo)|criad[oa]s?\s+(por|pela|pelo)|feit[oa]s?\s+(por|pela|pelo|com)"
    r"|produzid[oa]s?\s+(por|pela|pelo)|site\s+(por|by)|design(ed)?\s+by|developed\s+by|made\s+by"
    r"|built\s+by|powered\s+by|criação\s+de\s+sites?|agência\s+responsável)",
    re.IGNORECASE,
)
_ANCORA = re.compile(r"<a\b[^>]*>.*?</a>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r"<[^>]+>")
_CONTEXTO_DO_CREDITO = 160
# Palavras comuns demais para provar que um endereço é desta empresa.
_GENERICAS_EM_LINKS = frozenset(
    {
        "recife",
        "pernambuco",
        "digital",
        "tech",
        "software",
        "solutions",
        "group",
        "grupo",
        "labs",
        "company",
        "studio",
        "agencia",
        "online",
        "app",
        "apps",
        "web",
        "consultoria",
        "brasil",
        "brazil",
        "empresa",
        "oficial",
        "telecom",
        "comunicacao",
        "solucoes",
        "servicos",
        "sistemas",
        "tecnologia",
        "tecnologias",
        "informatica",
        "inovacao",
        "engenharia",
        "energia",
        "educacao",
        "saude",
        "gestao",
        "instituto",
        "centro",
        "comercio",
        "industria",
        "participacoes",
        "holding",
        "parques",
    }
)
_TEMPO_LIMITE = 15
_PARALELISMO = 8
_LIMITE_DA_PAGINA = 1_000_000


# ---------------------------------------------------------------------------
# Regras de decisão (puras, testáveis)
# ---------------------------------------------------------------------------


def remover_creditos(html: str) -> str:
    """Tira da página os links que são crédito de terceiros ("desenvolvido por Agência X")."""
    texto = unescape(html)
    partes: list[str] = []
    ultimo = 0
    for ancora in _ANCORA.finditer(texto):
        antes = _TAG.sub(" ", texto[max(0, ancora.start() - _CONTEXTO_DO_CREDITO * 3) : ancora.start()])
        contexto = " ".join(antes.split())[-_CONTEXTO_DO_CREDITO:]
        proprio = " ".join(_TAG.sub(" ", ancora.group(0)).split())
        if _CREDITO.search(contexto) or _CREDITO.search(proprio) or _CREDITO.search(ancora.group(0)):
            partes.append(texto[ultimo : ancora.start()])
            ultimo = ancora.end()
    partes.append(texto[ultimo:])
    return "".join(partes)


def _compacto(valor: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normalizar_texto(unquote(valor)))


def palavras_do_nome(nome: str) -> set[str]:
    """Palavras do nome que bastam para reconhecer a empresa num endereço."""
    compactas = {_compacto(p) for p in palavras_marcantes(nome)}
    return {p for p in compactas if len(p) >= 3 and not p.isdigit() and p not in _GENERICAS_EM_LINKS}


def endereco_cita_o_nome(trecho: str, nome: str) -> bool:
    alvo = _compacto(trecho)
    return any(palavra in alvo for palavra in palavras_do_nome(nome))


def cnpj_confere(nome: str, corpo: Any) -> bool:
    """A razão social ou o nome fantasia cita uma palavra forte do nome (não só "telecom", "sistemas"…)."""
    if not isinstance(corpo, Mapping):
        return False
    candidatos = [corpo.get("razao_social"), corpo.get("nome_fantasia")]
    return any(isinstance(c, str) and endereco_cita_o_nome(c, nome) for c in candidatos)


def escolher_linkedin(opcoes: Iterable[str], nome: str) -> str | None:
    """Aprova só um /company/ que cite o nome da empresa e seja o único assim."""
    candidatos: list[str] = []
    for endereco in opcoes:
        slug = urlparse(endereco).path.removeprefix("/company/").strip("/")
        if not slug or _compacto(slug).isdigit():
            continue
        if endereco_cita_o_nome(slug, nome):
            candidatos.append(endereco)
    return candidatos[0] if len(set(candidatos)) == 1 else None


def _dominio(endereco: str) -> str:
    return urlparse(endereco).netloc.lower().removeprefix("www.")


def vagas_aceitavel(endereco: str, site: str, nome: str) -> bool:
    partes = urlparse(endereco)
    if partes.scheme != "https" or not partes.netloc:
        return False
    host = partes.netloc.lower()
    dominio_do_site = _dominio(site)
    if dominio_do_site and host.removeprefix("www.").endswith(dominio_do_site):
        return True
    plataforma = any(host == p or host.endswith(f".{p}") for p in _PLATAFORMAS_DE_VAGAS)
    return plataforma and endereco_cita_o_nome(f"{host} {partes.path}", nome)


# ---------------------------------------------------------------------------
# Estado: arquivos de curadoria
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EntradaAutomatica:
    id: int | str
    cnpj: str | None = None
    linkedin: str | None = None
    pagina_de_vagas: str | None = None
    verificado_em: str | None = None

    def campos(self) -> dict[str, str]:
        return {c: v for c in CAMPOS_AUTOMATICOS if (v := getattr(self, c))}


@dataclass(frozen=True, slots=True)
class Ignoradas:
    empresas: frozenset[str] = frozenset()
    campos: frozenset[tuple[str, str]] = frozenset()

    def bloqueia(self, id_: int | str, campo: str) -> bool:
        return str(id_) in self.empresas or (str(id_), campo) in self.campos


def ler_automatica(caminho: Path) -> list[EntradaAutomatica]:
    if not caminho.exists():
        return []
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    return validar_automatica(conteudo)


def validar_automatica(conteudo: Any) -> list[EntradaAutomatica]:
    if conteudo is None:
        return []
    if not isinstance(conteudo, list):
        raise ErroCuradoria("A curadoria automática precisa ser uma lista de empresas.")
    problemas: list[str] = []
    datas: dict[str, str | None] = {}
    sem_data: list[dict[str, Any]] = []
    for indice, item in enumerate(conteudo):
        if not isinstance(item, Mapping):
            problemas.append(f"automatica[{indice}]: cada item precisa ser um mapa de campos.")
            continue
        extras = set(item) - {"id", "verificado_em", *CAMPOS_AUTOMATICOS}
        if extras:
            problemas.append(f"automatica[{indice}]: campos não permitidos {sorted(extras)}.")
        if not _id_do_bot(item.get("id")):
            problemas.append(
                f"automatica[{indice}]: o bot só preenche empresas do diretório "
                "(id numérico) ou registradas (rg-)."
            )
            continue
        quando = item.get("verificado_em")
        datas[str(item["id"])] = str(quando) if quando is not None else None
        sem_data.append({k: v for k, v in item.items() if k != "verificado_em"})
    if problemas:
        raise ErroCuradoria("Curadoria automática inválida:\n- " + "\n- ".join(problemas))
    entradas = validar_curadoria(sem_data)
    return [
        EntradaAutomatica(
            id=e.id,
            cnpj=e.cnpj,
            linkedin=e.linkedin,
            pagina_de_vagas=e.pagina_de_vagas,
            verificado_em=datas.get(str(e.id)),
        )
        for e in entradas
    ]


def ler_ignoradas(caminho: Path) -> Ignoradas:
    """Lê `ignorar.yaml`: ids soltos tiram a empresa toda; `{id, campos}` tira só alguns campos."""
    if not caminho.exists():
        return Ignoradas()
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    if conteudo is None:
        return Ignoradas()
    if not isinstance(conteudo, list):
        raise ErroCuradoria(f"{caminho} precisa ser uma lista.")
    empresas: set[str] = set()
    campos: set[tuple[str, str]] = set()
    for item in conteudo:
        if isinstance(item, int | str) and not isinstance(item, bool):
            empresas.add(str(item))
        elif (
            isinstance(item, Mapping)
            and isinstance(item.get("id"), int | str)
            and isinstance(item.get("campos"), list)
            and set(item["campos"]) <= set(CAMPOS_AUTOMATICOS)
            and item["campos"]
        ):
            campos.update((str(item["id"]), c) for c in item["campos"])
        else:
            raise ErroCuradoria(
                f"{caminho}: cada item é um id ou {{id, campos}} com campos entre {list(CAMPOS_AUTOMATICOS)}."
            )
    return Ignoradas(frozenset(empresas), frozenset(campos))


def combinar(
    humanas: Sequence[EntradaCuradoria],
    automaticas: Sequence[EntradaAutomatica],
    ignoradas: Ignoradas = Ignoradas(),
) -> tuple[list[EntradaCuradoria], dict[str, set[str]]]:
    """Junta as duas curadorias campo a campo; a humana sempre vence.

    Devolve as entradas efetivas e, por id, os campos que vieram do bot.
    """
    por_id = {str(e.id): e for e in humanas}
    origem_bot: dict[str, set[str]] = {}
    cnpjs_humanos = {e.cnpj for e in humanas if e.cnpj}
    for auto in automaticas:
        chave = str(auto.id)
        humana = por_id.get(chave)
        if humana is not None and humana.ocultar:
            continue
        novos: dict[str, str] = {}
        for campo, valor in auto.campos().items():
            if ignoradas.bloqueia(auto.id, campo):
                continue
            if humana is not None and getattr(humana, campo):
                continue
            if campo == "cnpj" and valor in cnpjs_humanos:
                continue
            novos[campo] = valor
        if not novos:
            continue
        origem_bot[chave] = set(novos)
        base = humana or EntradaCuradoria(id=auto.id)
        por_id[chave] = replace(
            base,
            cnpj=novos.get("cnpj", base.cnpj),
            linkedin=novos.get("linkedin", base.linkedin),
            pagina_de_vagas=novos.get("pagina_de_vagas", base.pagina_de_vagas),
        )
    efetivas = [e for e in humanas if str(e.id) not in origem_bot]
    efetivas += [por_id[k] for k in origem_bot]
    return efetivas, origem_bot


def _id_do_bot(valor: Any) -> bool:
    if isinstance(valor, bool):
        return False
    return isinstance(valor, int) or (isinstance(valor, str) and valor.startswith("rg-"))


def _ordem(entrada: "EntradaAutomatica") -> tuple[int, int, str]:
    return (0, entrada.id, "") if isinstance(entrada.id, int) else (1, 0, entrada.id)


def yaml_da_automatica(entradas: Sequence[EntradaAutomatica]) -> str:
    blocos: list[str] = []
    for e in sorted(entradas, key=_ordem):
        if not e.campos():
            continue
        linhas = [f"- id: {e.id}"]
        if e.cnpj:
            linhas.append(f'  cnpj: "{_formatar_cnpj(e.cnpj)}"')
        if e.linkedin:
            linhas.append(f"  linkedin: {e.linkedin}")
        if e.pagina_de_vagas:
            linhas.append(f"  pagina_de_vagas: {e.pagina_de_vagas}")
        if e.verificado_em:
            linhas.append(f"  verificado_em: {e.verificado_em}")
        blocos.append("\n".join(linhas) + "\n")
    return CABECALHO + ("\n" + "\n".join(blocos) if blocos else "[]\n")


def _formatar_cnpj(cnpj: str) -> str:
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


# ---------------------------------------------------------------------------
# Rede: páginas e robots.txt
# ---------------------------------------------------------------------------


class Robots:
    """Respeita o robots.txt de cada site, com cache por host."""

    def __init__(self, ler: Callable[[str], str | None] | None = None) -> None:
        self._ler = ler or (lambda endereco: _ler_robots(endereco))
        self._cache: dict[str, RobotFileParser | None] = {}

    def permite(self, endereco: str) -> bool:
        partes = urlparse(endereco)
        origem = f"{partes.scheme}://{partes.netloc}"
        if origem not in self._cache:
            texto = self._ler(f"{origem}/robots.txt")
            analisador: RobotFileParser | None = None
            if texto is not None:
                analisador = RobotFileParser()
                analisador.parse(texto.splitlines())
            self._cache[origem] = analisador
        regras = self._cache[origem]
        return regras is None or regras.can_fetch(AGENTE, endereco)


def _ler_robots(endereco: str) -> str | None:
    try:
        resposta = requests.get(endereco, headers={"User-Agent": AGENTE}, timeout=10)
    except requests.RequestException:
        return None
    return resposta.text if resposta.status_code == 200 else None


def ler_pagina(endereco: str) -> Pagina | None:
    try:
        resposta = requests.get(
            endereco, headers={"User-Agent": AGENTE}, timeout=_TEMPO_LIMITE, allow_redirects=True
        )
    except requests.RequestException:
        return None
    return Pagina(resposta.url, resposta.status_code, resposta.text[:_LIMITE_DA_PAGINA])


# ---------------------------------------------------------------------------
# Descoberta
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class Descoberta:
    id: int | str
    nome: str
    linkedin: str | None = None
    pagina_de_vagas: str | None = None
    cnpj: str | None = None
    razao_social: str | None = None
    omitidos: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ResultadoDaCuradoria:
    entradas: list[EntradaAutomatica]
    novos: Counter[str]
    descobertas: list[Descoberta]
    varridas: int
    bloqueadas_por_robots: int


def descobrir(
    empresas: Sequence[Mapping[str, Any]],
    humanas: Sequence[EntradaCuradoria],
    automaticas: Sequence[EntradaAutomatica],
    ignoradas: Ignoradas,
    cliente: ClienteHttp,
    hoje: str,
    buscar: Callable[[str], Pagina | None] = ler_pagina,
    robots: Robots | None = None,
    esperar: Callable[[float], None] = time.sleep,
) -> ResultadoDaCuradoria:
    robots = robots or Robots()
    efetivas, _ = combinar(humanas, automaticas, ignoradas)
    por_id = {str(e.id): e for e in efetivas}
    ocultas = {str(e.id) for e in humanas if e.ocultar}

    def faltando(empresa: Mapping[str, Any]) -> list[str]:
        chave = str(empresa.get("id"))
        if not _id_do_bot(empresa.get("id")) or chave in ocultas:
            return []
        atual = por_id.get(chave)
        return [
            c
            for c in CAMPOS_AUTOMATICOS
            if not ignoradas.bloqueia(chave, c) and not (atual and getattr(atual, c))
        ]

    pendentes = [
        (e, campos)
        for e in empresas
        if (campos := faltando(e)) and isinstance(e.get("links"), Mapping) and e["links"].get("site")
    ]

    def varrer(par: tuple[Mapping[str, Any], list[str]]) -> tuple[Descoberta, bool, tuple[str, ...]]:
        empresa, campos = par
        descoberta = Descoberta(id=empresa["id"], nome=str(empresa["nome"]))
        site = str(empresa["links"]["site"])
        if not robots.permite(site):
            return descoberta, True, ()
        pagina = buscar(site)
        if pagina is None or pagina.status >= 400:
            return descoberta, False, ()
        sinais = extrair_sinais(remover_creditos(pagina.html), pagina.endereco)
        if "linkedin" in campos:
            descoberta.linkedin = escolher_linkedin(sinais.linkedin, descoberta.nome)
            if descoberta.linkedin is None and sinais.linkedin:
                descoberta.omitidos.append("linkedin")
        if "pagina_de_vagas" in campos:
            for candidata in sinais.vagas:
                if not vagas_aceitavel(candidata, pagina.endereco, descoberta.nome):
                    continue
                if not robots.permite(candidata):
                    continue
                resposta = buscar(candidata)
                if resposta is not None and resposta.status < 400:
                    descoberta.pagina_de_vagas = candidata
                    break
            if descoberta.pagina_de_vagas is None and sinais.vagas:
                descoberta.omitidos.append("pagina_de_vagas")
        return descoberta, False, sinais.cnpjs if "cnpj" in campos else ()

    with ThreadPoolExecutor(max_workers=_PARALELISMO) as fila:
        varridas = list(fila.map(varrer, pendentes))

    primeira = True
    for descoberta, _, cnpjs in varridas:
        for cnpj in cnpjs[:2]:
            if not primeira:
                esperar(config.INTERVALO_BRASILAPI)
            primeira = False
            try:
                corpo = cliente.obter(f"{config.BRASILAPI_CNPJ}{cnpj}", {}).corpo
            except ErroFonte:
                continue
            avaliacao = avaliar_cnpj(cnpj, corpo, descoberta.nome)
            if avaliacao.aceito and avaliacao.nome_confere and cnpj_confere(descoberta.nome, corpo):
                descoberta.cnpj = cnpj
                descoberta.razao_social = avaliacao.razao_social
                break
        if cnpjs and descoberta.cnpj is None:
            descoberta.omitidos.append("cnpj")

    descobertas = [d for d, _, _ in varridas]
    bloqueadas = sum(1 for _, bloqueada, _ in varridas if bloqueada)
    _descartar_cnpjs_repetidos(descobertas, efetivas)
    return _registrar(automaticas, descobertas, hoje, len(pendentes), bloqueadas)


def _descartar_cnpjs_repetidos(
    descobertas: Sequence[Descoberta], efetivas: Sequence[EntradaCuradoria]
) -> None:
    """Um CNPJ que aparece em duas empresas não é aprovado para nenhuma das novas."""
    existentes = {e.cnpj: str(e.id) for e in efetivas if e.cnpj}
    contagem = Counter(d.cnpj for d in descobertas if d.cnpj)
    for d in descobertas:
        if d.cnpj and (contagem[d.cnpj] > 1 or existentes.get(d.cnpj, str(d.id)) != str(d.id)):
            d.cnpj = None
            d.razao_social = None
            d.omitidos.append("cnpj")


def _registrar(
    automaticas: Sequence[EntradaAutomatica],
    descobertas: Sequence[Descoberta],
    hoje: str,
    varridas: int,
    bloqueadas: int,
) -> ResultadoDaCuradoria:
    por_id = {e.id: e for e in automaticas}
    novos: Counter[str] = Counter()
    for d in descobertas:
        achados = {
            c: v
            for c in CAMPOS_AUTOMATICOS
            if (v := getattr(d, c)) and not getattr(por_id.get(d.id), c, None)
        }
        if not achados:
            continue
        novos.update(achados.keys())
        atual = por_id.get(d.id) or EntradaAutomatica(id=d.id)
        por_id[d.id] = replace(atual, **achados, verificado_em=hoje)
    return ResultadoDaCuradoria(
        sorted(por_id.values(), key=_ordem), novos, list(descobertas), varridas, bloqueadas
    )


def limpar(
    automaticas: Sequence[EntradaAutomatica], humanas: Sequence[EntradaCuradoria], ignoradas: Ignoradas
) -> list[EntradaAutomatica]:
    """Tira do arquivo do bot o que uma pessoa já preencheu ou mandou ignorar."""
    por_id = {str(e.id): e for e in humanas}
    limpas: list[EntradaAutomatica] = []
    for auto in automaticas:
        humana = por_id.get(str(auto.id))
        apagar = [
            c
            for c in CAMPOS_AUTOMATICOS
            if ignoradas.bloqueia(auto.id, c) or (humana and (humana.ocultar or getattr(humana, c)))
        ]
        restante = replace(
            auto,
            cnpj=None if "cnpj" in apagar else auto.cnpj,
            linkedin=None if "linkedin" in apagar else auto.linkedin,
            pagina_de_vagas=None if "pagina_de_vagas" in apagar else auto.pagina_de_vagas,
        )
        if restante.campos():
            limpas.append(restante)
    return limpas


def resumo(resultado: ResultadoDaCuradoria, hoje: str) -> str:
    rotulos = {"linkedin": "LinkedIn", "pagina_de_vagas": "páginas de vagas", "cnpj": "CNPJs verificados"}
    omitidos = Counter(c for d in resultado.descobertas for c in d.omitidos)
    ordem = ("linkedin", "pagina_de_vagas", "cnpj")
    linhas = [
        f"## Curadoria automática · {hoje}",
        "",
        f"- {resultado.varridas} sites varridos "
        f"({resultado.bloqueadas_por_robots} bloqueados pelo robots.txt)",
        "- Aprovados: " + ", ".join(f"{resultado.novos[c]} {rotulos[c]}" for c in ordem),
        "- Omitidos por dúvida, tentados de novo na próxima semana: "
        + ", ".join(f"{omitidos[c]} {rotulos[c]}" for c in ordem),
    ]
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    hoje = datetime.now(UTC).date().isoformat()
    try:
        empresas = json.loads(argumentos.empresas.read_text(encoding="utf-8"))
        humanas = ler_curadoria(argumentos.curadoria)
        automaticas = ler_automatica(argumentos.automatica)
        ignoradas = ler_ignoradas(argumentos.ignorar)
    except (OSError, json.JSONDecodeError, ErroPipeline) as erro:
        print(f"Não foi possível começar: {erro}", file=sys.stderr)
        return 1
    if not isinstance(empresas, list):
        print("O arquivo de empresas precisa ser uma lista.", file=sys.stderr)
        return 1

    automaticas = limpar(automaticas, humanas, ignoradas)
    resultado = descobrir(
        empresas, humanas, automaticas, ignoradas, ClienteRequests(), hoje, ler_pagina, Robots(_ler_robots)
    )
    texto = yaml_da_automatica(resultado.entradas)
    try:
        validar_automatica(yaml.safe_load(texto))
    except ErroCuradoria as erro:
        print(f"O bot gerou uma curadoria inválida e nada foi gravado: {erro}", file=sys.stderr)
        return 1
    argumentos.automatica.write_text(texto, encoding="utf-8")
    relatorio = resumo(resultado, hoje)
    if argumentos.resumo:
        argumentos.resumo.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-curar")
    parser.add_argument("--empresas", type=Path, default=Path("../web/public/data/empresas.json"))
    parser.add_argument("--curadoria", type=Path, default=Path(config.CURADORIA_PADRAO))
    parser.add_argument("--automatica", type=Path, default=Path(config.CURADORIA_AUTOMATICA_PADRAO))
    parser.add_argument("--ignorar", type=Path, default=Path(config.CURADORIA_IGNORAR_PADRAO))
    parser.add_argument("--resumo", type=Path, default=None)
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
