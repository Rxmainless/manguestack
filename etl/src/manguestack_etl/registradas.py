"""Empresas registradas: empresas de TI do Recife fora do diretório do Porto Digital (Proposta 003).

O cadastro da Prefeitura indica as candidatas; a Receita (via BrasilAPI) confirma cada uma;
só entra quem passa nas regras da seção 4 da proposta. Os sócios são lidos só para contar
quantos são e descartados na hora. Os CNPJs recusados só são guardados como código
irreversível (HMAC com o segredo REGISTRO_SEGREDO).
"""

import argparse
import hashlib
import hmac
import json
import os
import re
import sys
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml

from . import config
from .automatica import ler_automatica, palavras_do_nome
from .cliente_http import ClienteHttp, ClienteRequests
from .curadoria import cnpj_valido, ler_curadoria, normalizar_cnpj
from .erros import ErroCuradoria, ErroFonte, ErroPipeline
from .fontes.prefeitura import coletar_empresas
from .modelos import RegistroEmpresa
from .pessoas import nome_de_pessoa
from .transformacao import normalizar_bairro, unicos_por_cnpj

VARIAVEL_SEGREDO = "REGISTRO_SEGREDO"
LOTE_SEMANAL = 500
SEMANAS_PARA_RECONFERIR = 12
SEMANAS_PARA_TENTAR_RECUSADA_DE_NOVO = 52
LIMITE_DE_SAIDAS = 0.10
MINIMO_PARA_O_LIMITE = 50
AREA_POR_CNAE = {"62": "Consultoria e Desenvolvimento de Sistemas", "63": "Dados e Internet"}
CABECALHO = (
    "# Empresas registradas (Proposta 003). Gerado pelo bot; não edite à mão.\n"
    "# Para tirar uma empresa do site, ponha o id dela em curadoria/ignorar.yaml.\n"
)
CABECALHO_RECUSADAS = (
    "# CNPJs consultados e recusados (Proposta 003), só como código irreversível\n"
    "# (HMAC com o segredo REGISTRO_SEGREDO) e a data da consulta. Gerado pelo bot.\n"
)
_ID = re.compile(r"^rg-(\d{4,})$")
_MICRO = "MICRO EMPRESA"


# ---------------------------------------------------------------------------
# Etapa 1: quem entra
# ---------------------------------------------------------------------------


class Motivo(StrEnum):
    ACEITA = "aceita"
    PESSOA_FISICA = "pessoa_fisica"
    INATIVA = "inativa"
    FORA_DO_RECIFE = "fora_do_recife"
    FORA_DE_TI = "fora_de_ti"
    SEM_NOME = "sem_nome"
    NOME_DE_PESSOA = "nome_de_pessoa"
    UMA_PESSOA = "uma_pessoa"
    DUPLICADA = "duplicada"
    RESPOSTA_INVALIDA = "resposta_invalida"


@dataclass(frozen=True, slots=True)
class Avaliacao:
    motivo: Motivo
    nome: str | None = None
    atividade: str | None = None
    cnae: str | None = None
    abertura: int | None = None

    @property
    def aceita(self) -> bool:
        return self.motivo is Motivo.ACEITA


def _texto(corpo: Mapping[str, Any], campo: str) -> str:
    valor = corpo.get(campo)
    return valor.strip() if isinstance(valor, str) else ""


def avaliar(corpo: Any) -> Avaliacao:
    """Aplica as regras da seção 4 da Proposta 003 à resposta da BrasilAPI."""
    if not isinstance(corpo, Mapping):
        return Avaliacao(Motivo.RESPOSTA_INVALIDA)
    natureza = _texto(corpo, "natureza_juridica").lower()
    if corpo.get("opcao_pelo_mei") is True or "empresário (individual)" in natureza:
        return Avaliacao(Motivo.PESSOA_FISICA)
    if _texto(corpo, "descricao_situacao_cadastral").upper() != "ATIVA":
        return Avaliacao(Motivo.INATIVA)
    if _texto(corpo, "municipio").upper() != "RECIFE":
        return Avaliacao(Motivo.FORA_DO_RECIFE)
    cnae = str(corpo.get("cnae_fiscal") or "").strip()
    if cnae[:2] not in AREA_POR_CNAE:
        return Avaliacao(Motivo.FORA_DE_TI)
    fantasia = _texto(corpo, "nome_fantasia")
    if len(_LETRAS.findall(fantasia)) < 2:
        fantasia = ""
    nome = fantasia or _texto(corpo, "razao_social")
    if len(_LETRAS.findall(nome)) < 2:
        return Avaliacao(Motivo.SEM_NOME)
    if nome_de_pessoa(nome):
        return Avaliacao(Motivo.NOME_DE_PESSOA)
    socios = corpo.get("qsa")
    quantos = len(socios) if isinstance(socios, list) else 0
    if quantos < 2 and _texto(corpo, "porte").upper() in ("", _MICRO):
        return Avaliacao(Motivo.UMA_PESSOA)
    inicio = _texto(corpo, "data_inicio_atividade")[:4]
    return Avaliacao(
        Motivo.ACEITA,
        nome=_titulo(nome),
        atividade=_texto(corpo, "cnae_fiscal_descricao") or None,
        cnae=cnae or None,
        abertura=int(inicio) if inicio.isdigit() else None,
    )


_LIGACOES = frozenset({"DE", "DA", "DO", "DOS", "DAS", "E", "EM", "NO", "NA", "COM", "PARA", "A", "O"})
_SUFIXOS = (
    re.compile(r"[\s,.-]*\(?\s*EM\s+RECUPERA[CÇ][AÃ]O\s+JUDICIAL\s*\)?$", re.IGNORECASE),
    re.compile(r"[\s,.-]*INOVA\s+SIMPLES\s*(\(\s*I\.?\s*S\.?\s*\))?$", re.IGNORECASE),
    re.compile(r"[\s,.-]+(LTDA|S\.?/?A\.?|ME|EPP|EIRELI|SLU|SS)\.?$", re.IGNORECASE),
)
_LETRAS = re.compile(r"[^\W\d_]", re.UNICODE)


def _titulo(nome: str) -> str:
    """Tira o sufixo jurídico; em nomes só em maiúsculas, siglas de até 3 letras ficam como estão."""
    anterior = None
    while anterior != nome:
        anterior = nome
        for sufixo in _SUFIXOS:
            nome = sufixo.sub("", nome).strip()
    if nome != nome.upper():
        return nome
    saida = []
    for posicao, palavra in enumerate(nome.split()):
        if posicao and palavra in _LIGACOES:
            saida.append(palavra.lower())
            continue
        if len(palavra) <= 3:
            saida.append(palavra)
        else:
            saida.append(palavra.capitalize())
    return " ".join(saida)


def area_do_cnae(cnae: str | None) -> str:
    return AREA_POR_CNAE.get((cnae or "")[:2], AREA_POR_CNAE["62"])


def duplicada(nome: str, cnpj: str, cnpjs_conhecidos: set[str], nomes_do_diretorio: Iterable[str]) -> bool:
    """Já está no diretório: mesmo CNPJ, ou as palavras fortes de um nome estão todas no outro.

    "Pitang" e "PITANG Consultoria e sistemas S.A." são a mesma; "Hub Lab" e "Hub Plural" não.
    """
    if cnpj in cnpjs_conhecidos:
        return True
    fortes = palavras_do_nome(nome)
    if not fortes:
        return False
    for outro in nomes_do_diretorio:
        delas = palavras_do_nome(outro)
        if delas and (fortes <= delas or delas <= fortes):
            return True
    return False


# ---------------------------------------------------------------------------
# Etapa 2: estado entre semanas
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Registrada:
    id: str
    cnpj: str
    nome: str
    atividade: str | None
    cnae: str | None
    bairro: str | None
    abertura: int | None
    verificado_em: str
    saiu_em: str | None = None

    @property
    def ativa(self) -> bool:
        return self.saiu_em is None


def ler_registradas(caminho: Path) -> list[Registrada]:
    if not caminho.exists():
        return []
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    if conteudo is None:
        return []
    if not isinstance(conteudo, list):
        raise ErroCuradoria(f"{caminho} precisa ser uma lista.")
    registradas: list[Registrada] = []
    for indice, item in enumerate(conteudo):
        rotulo = f"registradas[{indice}]"
        if not isinstance(item, Mapping) or not isinstance(item.get("id"), str) or not _ID.match(item["id"]):
            raise ErroCuradoria(f"{rotulo}: id precisa ter o formato rg-0001.")
        cnpj = normalizar_cnpj(str(item.get("cnpj") or ""))
        nome = str(item.get("nome") or "").strip()
        if not cnpj_valido(cnpj) or not nome:
            raise ErroCuradoria(f"{rotulo}: CNPJ inválido ou nome ausente.")
        abertura = item.get("abertura")
        registradas.append(
            Registrada(
                id=item["id"],
                cnpj=cnpj,
                nome=nome,
                atividade=item.get("atividade"),
                cnae=str(item["cnae"]) if item.get("cnae") else None,
                bairro=item.get("bairro"),
                abertura=abertura if isinstance(abertura, int) else None,
                verificado_em=str(item.get("verificado_em") or ""),
                saiu_em=str(item["saiu_em"]) if item.get("saiu_em") else None,
            )
        )
    ids = [r.id for r in registradas]
    cnpjs = [r.cnpj for r in registradas]
    if len(set(ids)) != len(ids) or len(set(cnpjs)) != len(cnpjs):
        raise ErroCuradoria(f"{caminho}: id ou CNPJ repetido.")
    return registradas


def yaml_das_registradas(registradas: Sequence[Registrada]) -> str:
    itens = []
    for r in sorted(registradas, key=lambda r: r.id):
        item: dict[str, Any] = {"id": r.id, "cnpj": _formatar_cnpj(r.cnpj), "nome": r.nome}
        for campo in ("atividade", "cnae", "bairro", "abertura"):
            if getattr(r, campo) is not None:
                item[campo] = getattr(r, campo)
        item["verificado_em"] = r.verificado_em
        if r.saiu_em:
            item["saiu_em"] = r.saiu_em
        itens.append(item)
    corpo = yaml.safe_dump(itens, allow_unicode=True, sort_keys=False, width=200) if itens else "[]\n"
    return CABECALHO + corpo


def _formatar_cnpj(cnpj: str) -> str:
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def codigo(cnpj: str, segredo: str) -> str:
    """Código irreversível do CNPJ: sem o segredo, não leva de volta ao número."""
    return hmac.new(segredo.encode(), normalizar_cnpj(cnpj).encode(), hashlib.sha256).hexdigest()[:32]


def ler_recusadas(caminho: Path) -> dict[str, str]:
    if not caminho.exists():
        return {}
    recusadas: dict[str, str] = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        partes = linha.split()
        if len(partes) != 2 or not re.fullmatch(r"[0-9a-f]{32}", partes[0]):
            raise ErroCuradoria(f"{caminho}: linha fora do formato 'codigo data'.")
        recusadas[partes[0]] = partes[1]
    return recusadas


def texto_das_recusadas(recusadas: Mapping[str, str]) -> str:
    return CABECALHO_RECUSADAS + "".join(f"{c} {d}\n" for c, d in sorted(recusadas.items()))


# ---------------------------------------------------------------------------
# Etapa 2: lote da semana
# ---------------------------------------------------------------------------


def escolher_lote(
    candidatos: Sequence[str],
    registradas: Sequence[Registrada],
    recusadas: Mapping[str, str],
    segredo: str,
    hoje: date,
    tamanho: int = LOTE_SEMANAL,
) -> list[str]:
    """Primeiro os CNPJs nunca consultados; depois as registradas e recusadas mais antigas."""
    por_cnpj = {r.cnpj: r for r in registradas}
    limite_registrada = (hoje - timedelta(weeks=SEMANAS_PARA_RECONFERIR)).isoformat()
    limite_recusada = (hoje - timedelta(weeks=SEMANAS_PARA_TENTAR_RECUSADA_DE_NOVO)).isoformat()
    novos: list[tuple[str, str]] = []
    vencidos: list[tuple[str, str]] = []
    for cnpj in candidatos:
        chave = codigo(cnpj, segredo)
        if (r := por_cnpj.get(cnpj)) is not None:
            if r.ativa and nome_de_pessoa(r.nome):
                vencidos.append(("", cnpj))  # o filtro de nomes cresceu: reavaliar logo
            elif r.ativa and r.verificado_em <= limite_registrada:
                vencidos.append((r.verificado_em, cnpj))
        elif chave in recusadas:
            if recusadas[chave] <= limite_recusada:
                vencidos.append((recusadas[chave], cnpj))
        else:
            novos.append((chave, cnpj))
    # Ativas que saíram do cadastro da Prefeitura também são reconferidas.
    candidatos_set = set(candidatos)
    for r in registradas:
        if r.ativa and r.cnpj not in candidatos_set and r.verificado_em <= limite_registrada:
            vencidos.append((r.verificado_em, r.cnpj))
    novos.sort()  # ordem pelo código: estável e sem viés de bairro ou de data
    vencidos.sort()
    return [c for _, c in novos + vencidos][:tamanho]


@dataclass(frozen=True, slots=True)
class ResultadoDoLote:
    registradas: list[Registrada]
    recusadas: dict[str, str]
    entraram: int
    sairam: int
    motivos: dict[str, int]
    consultadas: int
    falhas: int
    disjuntor: str | None = None


def processar_lote(
    lote: Sequence[str],
    registros: Mapping[str, RegistroEmpresa],
    registradas: Sequence[Registrada],
    recusadas: Mapping[str, str],
    cnpjs_conhecidos: set[str],
    nomes_do_diretorio: Sequence[str],
    segredo: str,
    cliente: ClienteHttp,
    hoje: str,
    esperar: Callable[[float], None] = time.sleep,
) -> ResultadoDoLote:
    por_cnpj = {r.cnpj: r for r in registradas}
    novas_recusadas = dict(recusadas)
    proximo = max((int(m.group(1)) for r in registradas if (m := _ID.match(r.id))), default=0) + 1
    motivos: dict[str, int] = {}
    entraram = sairam = falhas = 0
    for indice, cnpj in enumerate(lote):
        if indice:
            esperar(config.INTERVALO_BRASILAPI)
        try:
            corpo = cliente.obter(f"{config.BRASILAPI_CNPJ}{cnpj}", {}).corpo
        except ErroFonte:
            falhas += 1
            continue
        avaliacao = avaliar(corpo)
        if avaliacao.motivo is Motivo.RESPOSTA_INVALIDA:
            falhas += 1
            continue
        if avaliacao.aceita and duplicada(avaliacao.nome or "", cnpj, cnpjs_conhecidos, nomes_do_diretorio):
            avaliacao = Avaliacao(Motivo.DUPLICADA)
        motivos[avaliacao.motivo.value] = motivos.get(avaliacao.motivo.value, 0) + 1
        anterior = por_cnpj.get(cnpj)
        if avaliacao.aceita:
            registro = registros.get(cnpj)
            bairro = (
                normalizar_bairro(registro.bairro).title() if registro and registro.bairro.strip() else None
            )
            abertura = avaliacao.abertura or (
                registro.abertura.year if registro and registro.abertura else None
            )
            if anterior is None:
                entraram += 1
                identificador = f"rg-{proximo:04d}"
                proximo += 1
            else:
                entraram += 0 if anterior.ativa else 1
                identificador = anterior.id
            por_cnpj[cnpj] = Registrada(
                identificador,
                cnpj,
                avaliacao.nome or "",
                avaliacao.atividade,
                avaliacao.cnae,
                bairro or (anterior.bairro if anterior else None),
                abertura,
                hoje,
            )
            novas_recusadas.pop(codigo(cnpj, segredo), None)
        else:
            if anterior is not None and anterior.ativa:
                sairam += 1
                por_cnpj[cnpj] = replace(anterior, saiu_em=hoje, verificado_em=hoje)
            novas_recusadas[codigo(cnpj, segredo)] = hoje

    ativas_antes = sum(1 for r in registradas if r.ativa)
    if ativas_antes >= MINIMO_PARA_O_LIMITE and sairam / ativas_antes > LIMITE_DE_SAIDAS:
        motivo = (
            f"{sairam} de {ativas_antes} empresas registradas sairiam nesta semana "
            f"({sairam / ativas_antes:.0%}), acima do limite de {LIMITE_DE_SAIDAS:.0%}. Nada mudou."
        )
        return ResultadoDoLote(list(registradas), dict(recusadas), 0, 0, motivos, len(lote), falhas, motivo)
    return ResultadoDoLote(
        sorted(por_cnpj.values(), key=lambda r: r.id),
        novas_recusadas,
        entraram,
        sairam,
        motivos,
        len(lote),
        falhas,
    )


def resumo(resultado: ResultadoDoLote, total_ativas: int, hoje: str) -> str:
    rotulos = {
        "aceita": "aceitas",
        "pessoa_fisica": "MEI ou empresário individual",
        "inativa": "inativas na Receita",
        "fora_do_recife": "fora do Recife",
        "fora_de_ti": "atividade principal fora de TI na Receita",
        "sem_nome": "sem nome",
        "nome_de_pessoa": "nome de pessoa",
        "uma_pessoa": "empresa de uma pessoa só",
        "duplicada": "já no diretório do Porto Digital",
    }
    detalhes = ", ".join(
        f"{n} {rotulos.get(m, m)}" for m, n in sorted(resultado.motivos.items(), key=lambda x: -x[1])
    )
    linhas = [
        f"## Empresas registradas · {hoje}",
        "",
        f"- {resultado.consultadas} CNPJs consultados, {resultado.falhas} sem resposta",
        f"- {resultado.entraram} empresas entraram, {resultado.sairam} saíram; {total_ativas} no total",
        f"- Resultado: {detalhes or 'nenhum'}",
    ]
    if resultado.disjuntor:
        linhas.append(f"- **Disjuntor:** {resultado.disjuntor}")
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------------------
# Etapa 3: o que vai para o site
# ---------------------------------------------------------------------------

FONTE_RECEITA = "Receita Federal (via BrasilAPI)"
FONTE_PREFEITURA = "Portal de Dados Abertos do Recife (ODbL)"


def ficha_registrada(registrada: Registrada) -> dict[str, Any]:
    receita = {"fonte": FONTE_RECEITA, "data": registrada.verificado_em}
    fontes: dict[str, dict[str, str]] = {"nome": receita, "atividade": receita, "areas": receita}
    if registrada.bairro:
        fontes["bairro"] = {"fonte": FONTE_PREFEITURA, "data": registrada.verificado_em}
    if registrada.abertura:
        fontes["abertura"] = receita
    fontes["verificacao"] = receita
    return {
        "id": registrada.id,
        "nome": registrada.nome,
        "logo": None,
        "descricao": "",
        "area_principal": area_do_cnae(registrada.cnae),
        "area_secundaria": None,
        "tipo": "Empresa",
        "tecnologias": [],
        "links": {},
        "origem": "registro",
        "atividade": registrada.atividade,
        "bairro": registrada.bairro,
        "abertura": registrada.abertura,
        "fontes": fontes,
        "verificacao_registro": {
            "situacao": "ATIVA",
            "municipio": "RECIFE",
            "uf": "PE",
            "cnae": registrada.cnae or "",
            "inicio_atividade": str(registrada.abertura) if registrada.abertura else None,
            "cadastro_municipal": True,
            "data": registrada.verificado_em,
        },
    }


def publicaveis(registradas: Sequence[Registrada], ignoradas: Iterable[str]) -> list[Registrada]:
    """Ativas, fora de ignorar.yaml e com nome que ainda passa no filtro de pessoas.

    O filtro de nomes cresce com o tempo; quem foi aprovada antes de uma palavra entrar na lista
    sai do site na hora, sem travar a publicação, e é reavaliada na próxima conferência.
    """
    fora = set(ignoradas)
    return [r for r in registradas if r.ativa and r.id not in fora and not nome_de_pessoa(r.nome)]


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    segredo = os.environ.get(VARIAVEL_SEGREDO, "").strip()
    if not segredo:
        aviso = (
            f"O segredo {VARIAVEL_SEGREDO} não está cadastrado no repositório; "
            "a coleta de empresas registradas ficou para a próxima semana."
        )
        print(aviso, file=sys.stderr)
        if argumentos.excecoes:
            with argumentos.excecoes.open("a", encoding="utf-8") as arquivo:
                arquivo.write(f"- {aviso}\n")
        return 0
    hoje = datetime.now(UTC).date()
    try:
        empresas: Any = json.loads(argumentos.empresas.read_text(encoding="utf-8"))
        humanas = ler_curadoria(argumentos.curadoria)
        automaticas = ler_automatica(argumentos.automatica)
        registradas = ler_registradas(argumentos.registradas)
        recusadas = ler_recusadas(argumentos.recusadas)
        cliente = ClienteRequests()
        ativas = unicos_por_cnpj(coletar_empresas(cliente, config.PREFEITURA_EMPRESAS_ATIVAS).registros)
    except (OSError, json.JSONDecodeError, ErroPipeline) as erro:
        print(f"Não foi possível começar: {erro}", file=sys.stderr)
        return 1

    registros = {normalizar_cnpj(r.cnpj).zfill(14): r for r in ativas}
    candidatos = sorted(c for c in registros if cnpj_valido(c))
    cnpjs_conhecidos = {c for c in [*(h.cnpj for h in humanas), *(a.cnpj for a in automaticas)] if c}
    nomes_do_diretorio = [
        str(e["nome"])
        for e in empresas
        if isinstance(e, Mapping) and e.get("origem") != "registro" and e.get("nome")
    ]
    lote = escolher_lote(candidatos, registradas, recusadas, segredo, hoje, argumentos.lote)
    resultado = processar_lote(
        lote,
        registros,
        registradas,
        recusadas,
        cnpjs_conhecidos,
        nomes_do_diretorio,
        segredo,
        cliente,
        hoje.isoformat(),
    )
    argumentos.registradas.write_text(yaml_das_registradas(resultado.registradas), encoding="utf-8")
    argumentos.recusadas.write_text(texto_das_recusadas(resultado.recusadas), encoding="utf-8")
    total = sum(1 for r in resultado.registradas if r.ativa)
    relatorio = resumo(resultado, total, hoje.isoformat())
    if argumentos.resumo:
        argumentos.resumo.write_text(relatorio, encoding="utf-8")
    if argumentos.excecoes and resultado.disjuntor:
        with argumentos.excecoes.open("a", encoding="utf-8") as arquivo:
            arquivo.write(f"- Empresas registradas: {resultado.disjuntor}\n")
    print(relatorio)
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-registrar")
    parser.add_argument("--empresas", type=Path, default=Path("../web/public/data/empresas.json"))
    parser.add_argument("--curadoria", type=Path, default=Path(config.CURADORIA_PADRAO))
    parser.add_argument("--automatica", type=Path, default=Path(config.CURADORIA_AUTOMATICA_PADRAO))
    parser.add_argument("--registradas", type=Path, default=Path(config.CURADORIA_REGISTRADAS_PADRAO))
    parser.add_argument("--recusadas", type=Path, default=Path(config.CURADORIA_RECUSADAS_PADRAO))
    parser.add_argument(
        "--lote", type=int, default=LOTE_SEMANAL, choices=range(1, LOTE_SEMANAL + 1), metavar="1-500"
    )
    parser.add_argument("--resumo", type=Path, default=None)
    parser.add_argument("--excecoes", type=Path, default=None)
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
