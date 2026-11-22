import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Any

from . import config
from .modelos import Embarcada, Fonte, RegistroEmpresa
from .pessoas import sem_pessoas

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TELEFONE = re.compile(r"(?:\+?55[\s-]?)?\(?\b\d{2}\)?[\s-]?9?\d{4}[\s-]?\d{4}\b")


def normalizar_bairro(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    return " ".join(sem_acento.upper().split())


def unicos_por_cnpj(registros: Iterable[RegistroEmpresa]) -> list[RegistroEmpresa]:
    vistos: set[str] = set()
    unicos: list[RegistroEmpresa] = []
    for registro in registros:
        if registro.cnpj not in vistos:
            vistos.add(registro.cnpj)
            unicos.append(registro)
    return unicos


def no_polo(registro: RegistroEmpresa) -> bool:
    return normalizar_bairro(registro.bairro) in config.BAIRROS_POLO


def contar_por_bairro(registros: Iterable[RegistroEmpresa]) -> list[dict[str, Any]]:
    contagem = Counter(normalizar_bairro(r.bairro) for r in registros if r.bairro.strip())
    ordenado = sorted(contagem.items(), key=lambda item: (-item[1], item[0]))
    return [
        {"bairro": bairro, "empresas": total, "no_polo": bairro in config.BAIRROS_POLO}
        for bairro, total in ordenado
    ]


def serie_anual(
    ativas: Sequence[RegistroEmpresa], inativas: Sequence[RegistroEmpresa], ano_final: int
) -> list[dict[str, int]]:
    todas = unicos_por_cnpj([*ativas, *inativas])
    aberturas = Counter(r.abertura.year for r in todas if r.abertura)
    encerramentos = Counter(r.encerramento.year for r in unicos_por_cnpj(inativas) if r.encerramento)
    anos = [ano for ano in (*aberturas, *encerramentos) if config.ANO_INICIAL_SERIE <= ano <= ano_final]
    if not anos:
        return []
    return [
        {"ano": ano, "aberturas": aberturas[ano], "encerramentos": encerramentos[ano]}
        for ano in range(min(anos), ano_final + 1)
    ]


def sem_contatos(texto: str) -> str:
    limpo = _TELEFONE.sub("", _EMAIL.sub("", texto))
    return " ".join(limpo.split())


def ficha_empresa(embarcada: Embarcada, fonte: Fonte) -> dict[str, Any]:
    origem = {"fonte": fonte.nome, "data": fonte.coletado_em}
    campos_com_fonte = ["nome", "logo", "descricao", "areas", "tipo"]
    if embarcada.tecnologias:
        campos_com_fonte.append("tecnologias")
    if embarcada.site:
        campos_com_fonte.append("site")
    return {
        "id": embarcada.id,
        "nome": embarcada.nome,
        "logo": embarcada.logo,
        "descricao": sem_pessoas(sem_contatos(embarcada.descricao)),
        "area_principal": embarcada.area_principal,
        "area_secundaria": embarcada.area_secundaria,
        "tipo": embarcada.tipo,
        "tecnologias": list(embarcada.tecnologias),
        "links": {"site": embarcada.site} if embarcada.site else {},
        "origem": "porto-digital",
        "fontes": {campo: origem for campo in campos_com_fonte},
    }


def contar_por_area(embarcadas: Iterable[Embarcada]) -> list[dict[str, Any]]:
    contagem = Counter(e.area_principal for e in embarcadas)
    ordenado = sorted(contagem.items(), key=lambda item: (-item[1], item[0]))
    return [{"area": area, "empresas": total} for area, total in ordenado]
