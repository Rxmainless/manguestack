from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .curadoria import EntradaCuradoria
from .disponibilidade import SiteVerificado
from .pessoas import sem_pessoas
from .transformacao import sem_contatos
from .verificacao import Verificacao

FONTE_CURADORIA = "Curadoria MangueStack"
FONTE_AUTOMATICA = "Site oficial da empresa (verificação automática)"
FONTE_VERIFICACAO = "BrasilAPI (dados da Receita Federal)"


@dataclass(frozen=True, slots=True)
class Diretorio:
    empresas: list[dict[str, Any]]
    avisos: list[str]
    ocultadas: Counter[str]


def montar_diretorio(
    fichas: Sequence[dict[str, Any]],
    curadoria: Sequence[EntradaCuradoria],
    verificacoes: Mapping[str, Verificacao],
    hoje: str,
    ocultar_cnpjs: Mapping[str, str] | None = None,
    origem_bot: Mapping[str, set[str]] | None = None,
) -> Diretorio:
    ids_no_diretorio = {ficha["id"] for ficha in fichas}
    avisos = [
        f"A curadoria cita o id {entrada.id}, que não está no diretório; a entrada foi ignorada."
        for entrada in curadoria
        if not entrada.fora_do_diretorio and entrada.id not in ids_no_diretorio
    ]

    por_id = {entrada.id: entrada for entrada in curadoria}
    bloqueados = ocultar_cnpjs or {}
    do_bot = origem_bot or {}
    ocultadas: Counter[str] = Counter()

    def motivo(entrada: EntradaCuradoria | None) -> str | None:
        if entrada is None:
            return None
        return entrada.ocultar or (bloqueados.get(entrada.cnpj) if entrada.cnpj else None)

    empresas: list[dict[str, Any]] = []
    for ficha in fichas:
        entrada = por_id.get(ficha["id"])
        if razao := motivo(entrada):
            ocultadas[razao] += 1
            continue
        automaticos = do_bot.get(str(ficha["id"]), set())
        empresas.append(_completar(ficha, entrada, verificacoes, hoje, automaticos))
    proprias = sorted((e for e in curadoria if e.fora_do_diretorio), key=lambda e: str(e.id))
    for entrada in proprias:
        if razao := motivo(entrada):
            ocultadas[razao] += 1
            continue
        empresas.append(_completar(_ficha_da_curadoria(entrada, hoje), entrada, verificacoes, hoje))
    return Diretorio(empresas, avisos, ocultadas)


def _ficha_da_curadoria(entrada: EntradaCuradoria, hoje: str) -> dict[str, Any]:
    origem = {"fonte": FONTE_CURADORIA, "data": hoje}
    return {
        "id": entrada.id,
        "nome": entrada.nome,
        "logo": None,
        "descricao": sem_pessoas(sem_contatos(entrada.descricao or "")),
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
    automaticos: set[str] | frozenset[str] = frozenset(),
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
        do_bot = {"vagas" if c == "pagina_de_vagas" else c for c in automaticos}
        if any(chave not in do_bot for chave in curados):
            fontes["links"] = {"fonte": FONTE_CURADORIA, "data": hoje}
        if any(chave in do_bot for chave in curados):
            fontes["links_automaticos"] = {"fonte": FONTE_AUTOMATICA, "data": hoje}
        if "site" in curados:
            fontes.pop("site", None)
        links.update(curados)
        encontrada = verificacoes.get(entrada.cnpj) if entrada.cnpj else None
        if encontrada is not None:
            verificacao = {**asdict(encontrada), "data": hoje}
            fontes["verificacao"] = {"fonte": FONTE_VERIFICACAO, "data": hoje}

    if verificacao is None:
        verificacao = ficha.get("verificacao_registro")
    resultado = {**ficha, "fontes": fontes, "links": links, "verificacao": verificacao}
    resultado.pop("verificacao_registro", None)
    return resultado


PENDENCIA_SEM_SITE = "sem_site"
PENDENCIA_SITE_FORA_DO_AR = "site_fora_do_ar"
PENDENCIA_SITE_SEM_HTTPS = "site_sem_https"
PENDENCIA_SEM_TECNOLOGIAS = "sem_tecnologias"
PENDENCIA_SEM_LINK_DIRETO = "sem_link_direto"
PENDENCIA_LINKS_NAO_REVISADOS = "links_nao_revisados"
PENDENCIA_CADASTRO_NAO_VERIFICADO = "cadastro_nao_verificado"
PENDENCIA_REGISTRO_SEM_SITE = "registro_sem_site"


def aplicar_pendencias(
    empresas: Sequence[dict[str, Any]], sites: Mapping[str, SiteVerificado] | None
) -> list[dict[str, Any]]:
    resultado: list[dict[str, Any]] = []
    for empresa in empresas:
        links = dict(empresa["links"])
        fontes = dict(empresa["fontes"])
        pendencias: list[str] = []
        site = links.get("site")
        registro = empresa.get("origem") == "registro"
        if not site:
            pendencias.append(PENDENCIA_REGISTRO_SEM_SITE if registro else PENDENCIA_SEM_SITE)
        elif sites is not None and site in sites:
            verificado = sites[site]
            if not verificado.responde:
                pendencias.append(PENDENCIA_SITE_FORA_DO_AR)
                links.pop("site")
                fontes.pop("site", None)
            else:
                links["site"] = verificado.endereco
                if not verificado.seguro:
                    pendencias.append(PENDENCIA_SITE_SEM_HTTPS)
        if not empresa["tecnologias"] and not registro:
            pendencias.append(PENDENCIA_SEM_TECNOLOGIAS)
        if "links" not in fontes and "links_automaticos" not in fontes:
            if not registro:
                pendencias.append(PENDENCIA_LINKS_NAO_REVISADOS)
        elif not (links.get("linkedin") or links.get("vagas")):
            pendencias.append(PENDENCIA_SEM_LINK_DIRETO)
        if empresa["verificacao"] is None:
            pendencias.append(PENDENCIA_CADASTRO_NAO_VERIFICADO)
        resultado.append({**empresa, "links": links, "fontes": fontes, "pendencias": pendencias})
    return resultado
