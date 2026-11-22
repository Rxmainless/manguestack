from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .curadoria import EntradaCuradoria
from .transformacao import sem_contatos
from .verificacao import Verificacao

FONTE_CURADORIA = "Curadoria MangueStack"
FONTE_VERIFICACAO = "BrasilAPI (dados da Receita Federal)"


@dataclass(frozen=True, slots=True)
class Diretorio:
    empresas: list[dict[str, Any]]
    avisos: list[str]


def montar_diretorio(
    fichas: Sequence[dict[str, Any]],
    curadoria: Sequence[EntradaCuradoria],
    verificacoes: Mapping[str, Verificacao],
    hoje: str,
) -> Diretorio:
    ids_no_diretorio = {ficha["id"] for ficha in fichas}
    avisos = [
        f"A curadoria cita o id {entrada.id}, que não está no diretório; a entrada foi ignorada."
        for entrada in curadoria
        if not entrada.fora_do_diretorio and entrada.id not in ids_no_diretorio
    ]

    por_id = {entrada.id: entrada for entrada in curadoria}
    empresas = [_completar(ficha, por_id.get(ficha["id"]), verificacoes, hoje) for ficha in fichas]
    proprias = sorted((e for e in curadoria if e.fora_do_diretorio), key=lambda e: str(e.id))
    empresas.extend(_completar(_ficha_da_curadoria(e, hoje), e, verificacoes, hoje) for e in proprias)
    return Diretorio(empresas, avisos)


def _ficha_da_curadoria(entrada: EntradaCuradoria, hoje: str) -> dict[str, Any]:
    origem = {"fonte": FONTE_CURADORIA, "data": hoje}
    return {
        "id": entrada.id,
        "nome": entrada.nome,
        "logo": None,
        "descricao": sem_contatos(entrada.descricao or ""),
        "area_principal": entrada.area_principal,
        "area_secundaria": entrada.area_secundaria,
        "tipo": entrada.tipo or "Empresa",
        "tecnologias": [],
        "links": {},
        "origem": "curadoria",
        "fontes": {campo: origem for campo in ("nome", "descricao", "areas", "tipo")},
    }


def _completar(
    ficha: Mapping[str, Any],
    entrada: EntradaCuradoria | None,
    verificacoes: Mapping[str, Verificacao],
    hoje: str,
) -> dict[str, Any]:
    fontes = dict(ficha["fontes"])
    links: dict[str, str] = dict(ficha.get("links", {}))
    verificacao: dict[str, Any] | None = None

    if entrada is not None:
        candidatos = (
            ("site", entrada.site),
            ("linkedin", entrada.linkedin),
            ("vagas", entrada.pagina_de_vagas),
        )
        curados = {chave: valor for chave, valor in candidatos if valor}
        if curados:
            fontes["links"] = {"fonte": FONTE_CURADORIA, "data": hoje}
            if "site" in curados:
                fontes.pop("site", None)
        links.update(curados)
        encontrada = verificacoes.get(entrada.cnpj) if entrada.cnpj else None
        if encontrada is not None:
            verificacao = {**asdict(encontrada), "data": hoje}
            fontes["verificacao"] = {"fonte": FONTE_VERIFICACAO, "data": hoje}

    return {**ficha, "fontes": fontes, "links": links, "verificacao": verificacao}
