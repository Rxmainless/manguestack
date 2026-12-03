import argparse
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from . import config
from .automatica import combinar, ler_automatica, ler_ignoradas
from .cliente_http import ClienteHttp, ClienteRequests
from .curadoria import EntradaCuradoria, ler_curadoria
from .diretorio import (
    FONTE_AUTOMATICA,
    FONTE_CURADORIA,
    FONTE_VERIFICACAO,
    aplicar_pendencias,
    montar_diretorio,
)
from .disponibilidade import SiteVerificado, verificar_sites
from .erros import ErroPipeline
from .fontes.porto_digital import buscar_embarcadas
from .fontes.prefeitura import ColetaPrefeitura, ModoColeta, coletar_empresas
from .logos import LogosOtimizados, escrever_logos, otimizar_logos
from .modelos import Fonte
from .novidades import acumular, calcular, ler_historico
from .pessoas import cita_pessoa
from .privacidade import verificar_publicacao
from .publicacao import embarcadas_publicadas, empresas_publicadas, escrever
from .registradas import Registrada, ficha_registrada, ler_registradas, publicaveis
from .salvaguardas import verificar_mudancas, verificar_queda
from .transformacao import (
    contar_por_area,
    contar_por_bairro,
    ficha_empresa,
    no_polo,
    serie_anual,
    unicos_por_cnpj,
)
from .verificacao import verificar_cnpjs


@dataclass(frozen=True, slots=True)
class Publicacao:
    arquivos: dict[str, Any]
    avisos: list[str]
    ocultadas: int = 0
    logos: int = 0
    logos_com_falha: int = 0


def gerar_publicacao(
    cliente: ClienteHttp,
    chave: str,
    hoje: date,
    curadoria: Sequence[EntradaCuradoria] = (),
    esperar: Callable[[float], None] = time.sleep,
    checar_sites: Callable[[list[str]], dict[str, SiteVerificado]] | None = None,
    origem_bot: Mapping[str, set[str]] | None = None,
    registradas: Sequence[Registrada] = (),
) -> Publicacao:
    coletado_em = hoje.isoformat()
    prefeitura = Fonte(
        "Portal de Dados Abertos do Recife", "https://dados.recife.pe.gov.br", coletado_em, "ODbL"
    )
    porto_digital = Fonte(
        "Diretório de embarcadas do Porto Digital", "https://embarcadas.portodigital.org", coletado_em
    )

    coleta_ativas = coletar_empresas(cliente, config.PREFEITURA_EMPRESAS_ATIVAS)
    coleta_inativas = coletar_empresas(cliente, config.PREFEITURA_EMPRESAS_INATIVAS)
    ativas = unicos_por_cnpj(coleta_ativas.registros)
    inativas = coleta_inativas.registros
    embarcadas = buscar_embarcadas(cliente, chave)
    coleta = _resumo_da_coleta(coleta_ativas, coleta_inativas)

    panorama = {
        "gerado_em": coletado_em,
        "fontes": [_fonte(prefeitura), _fonte(porto_digital)],
        "coleta_prefeitura": coleta,
        "empresas_ti": {
            "ativas": len(ativas),
            "no_polo": sum(1 for r in ativas if no_polo(r)),
            "definicao": "Empresas ativas no Recife com atividade principal nos CNAEs 62 e 63",
            "fonte": prefeitura.nome,
        },
        "ecossistema": {
            "embarcadas_no_diretorio": len(embarcadas),
            "definicao": "Empresas listadas no diretório público de embarcadas, de qualquer área",
            "fonte": porto_digital.nome,
        },
        "por_bairro": contar_por_bairro(ativas),
        "serie_anual": serie_anual(ativas, inativas, hoje.year),
    }

    fichas = [ficha_empresa(e, porto_digital) for e in sorted(embarcadas, key=lambda e: e.id)]
    fichas += [ficha_registrada(r) for r in registradas]
    verificacao = verificar_cnpjs(
        cliente, (e.cnpj for e in curadoria if e.cnpj), (r.cnpj for r in ativas), esperar
    )
    diretorio = montar_diretorio(
        fichas, curadoria, verificacao.verificacoes, coletado_em, verificacao.ocultar, origem_bot
    )
    enderecos = [e["links"]["site"] for e in diretorio.empresas if e["links"].get("site")]
    sites = checar_sites(enderecos) if checar_sites else None
    empresas = aplicar_pendencias(diretorio.empresas, sites)

    avisos = list(diretorio.avisos)
    com_pessoas = sum(1 for e in embarcadas if cita_pessoa(e.descricao))
    if com_pessoas:
        avisos.append(f"{com_pessoas} descrição(ões) tinham nomes de pessoas; esses trechos foram removidos.")
    if verificacao.falhas:
        avisos.append(f"{verificacao.falhas} CNPJ(s) da curadoria não puderam ser verificados nesta coleta.")
    if coleta["aviso"]:
        avisos.append(coleta["aviso"])

    arquivos = {
        "panorama.json": panorama,
        "empresas.json": empresas,
        "areas.json": contar_por_area(embarcadas),
    }
    return Publicacao(arquivos, avisos, sum(diretorio.ocultadas.values()))


def executar(
    destino: Path,
    anterior: Path | None,
    chave: str,
    cliente: ClienteHttp,
    hoje: date,
    curadoria: Sequence[EntradaCuradoria] = (),
    esperar: Callable[[float], None] = time.sleep,
    checar_sites: Callable[[list[str]], dict[str, SiteVerificado]] | None = None,
    preparar_logos: Callable[[list[dict[str, Any]]], LogosOtimizados] | None = None,
    origem_bot: Mapping[str, set[str]] | None = None,
    anterior_empresas: Path | None = None,
    aceitar_mudancas: bool = False,
    registradas: Sequence[Registrada] = (),
    anterior_novidades: Path | None = None,
) -> Publicacao:
    publicacao = gerar_publicacao(
        cliente, chave, hoje, curadoria, esperar, checar_sites, origem_bot, registradas
    )
    embarcadas = publicacao.arquivos["panorama.json"]["ecossistema"]["embarcadas_no_diretorio"]
    verificar_queda(embarcadas, embarcadas_publicadas(anterior))
    anteriores = empresas_publicadas(anterior_empresas)
    if not aceitar_mudancas:
        verificar_mudancas(anteriores, publicacao.arquivos["empresas.json"])
    historico = ler_historico(anterior_novidades)
    semana = (
        calcular(
            anteriores,
            publicacao.arquivos["empresas.json"],
            hoje.isoformat(),
            {str(e.id) for e in curadoria if e.citar is False},
        )
        if anteriores is not None
        else None
    )
    publicacao.arquivos["novidades.json"] = acumular(historico, semana)
    logos = preparar_logos(publicacao.arquivos["empresas.json"]) if preparar_logos else None
    if logos:
        publicacao.arquivos["empresas.json"] = logos.empresas
    verificar_publicacao(publicacao.arquivos)
    escrever(destino, publicacao.arquivos)
    if logos:
        escrever_logos(destino, logos.arquivos)
        return replace(publicacao, logos=len(logos.arquivos), logos_com_falha=logos.falhas)
    return publicacao


def _tem_fonte_da_curadoria(empresa: dict[str, Any]) -> bool:
    return any(
        f["fonte"] in (FONTE_CURADORIA, FONTE_AUTOMATICA, FONTE_VERIFICACAO)
        for f in empresa["fontes"].values()
    )


def resumo(publicacao: Publicacao, destino: Path) -> list[str]:
    panorama = publicacao.arquivos["panorama.json"]
    empresas = publicacao.arquivos["empresas.json"]
    curadas = sum(1 for e in empresas if e["origem"] == "curadoria" or _tem_fonte_da_curadoria(e))
    registradas = sum(1 for e in empresas if e["origem"] == "registro")
    com_tecnologias = sum(1 for e in empresas if e["tecnologias"])
    com_site = sum(1 for e in empresas if e["links"].get("site"))
    fora_do_ar = sum(1 for e in empresas if "site_fora_do_ar" in e["pendencias"])
    parciais = sum(1 for e in empresas if e["pendencias"])
    verificadas = sum(1 for e in empresas if e["verificacao"])
    modo = panorama["coleta_prefeitura"]["ativas"]
    linhas = [
        f"Coleta de {panorama['gerado_em']} concluída.",
        f"  Diretório do Porto Digital: {panorama['ecossistema']['embarcadas_no_diretorio']} empresas",
        f"    {com_tecnologias} com tecnologias, {com_site} com site no ar, {fora_do_ar} com site fora do ar",
        f"    {len(empresas)} publicadas, {parciais} com dados parciais, {publicacao.ocultadas} ocultadas",
        f"    {publicacao.logos} logos otimizados, {publicacao.logos_com_falha} não puderam ser baixados",
        f"  Prefeitura do Recife: {panorama['empresas_ti']['ativas']} empresas de TI ativas ({modo})",
        f"  Curadoria: {curadas} empresas, {verificadas} verificadas pelo CNPJ",
        f"  Empresas registradas (Proposta 003): {registradas}",
        f"Arquivos gravados em {destino}.",
    ]
    linhas.extend(f"Aviso: {aviso}" for aviso in publicacao.avisos)
    return linhas


def _resumo_da_coleta(ativas: ColetaPrefeitura, inativas: ColetaPrefeitura) -> dict[str, str | None]:
    usou_api = ModoColeta.API in (ativas.modo, inativas.modo)
    return {
        "ativas": ativas.modo.value,
        "inativas": inativas.modo.value,
        "aviso": (
            "O arquivo completo da Prefeitura não pôde ser lido; os números vêm da API de consulta, "
            "que pode estar defasada."
            if usou_api
            else None
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    chave = os.environ.get(config.PORTO_DIGITAL_VARIAVEL_CHAVE, "").strip()
    if not chave:
        print(f"Defina a variável de ambiente {config.PORTO_DIGITAL_VARIAVEL_CHAVE}.", file=sys.stderr)
        return 2
    try:
        ignoradas = ler_ignoradas(argumentos.ignorar)
        curadoria, origem_bot = combinar(
            ler_curadoria(argumentos.curadoria),
            ler_automatica(argumentos.automatica),
            ignoradas,
        )
        registradas = publicaveis(ler_registradas(argumentos.registradas), ignoradas.empresas)
        publicacao = executar(
            argumentos.saida,
            argumentos.anterior,
            chave,
            ClienteRequests(),
            datetime.now(UTC).date(),
            curadoria,
            checar_sites=verificar_sites,
            preparar_logos=otimizar_logos,
            origem_bot=origem_bot,
            anterior_empresas=argumentos.anterior_empresas,
            aceitar_mudancas=argumentos.aceitar_mudancas,
            registradas=registradas,
            anterior_novidades=argumentos.anterior_novidades,
        )
    except ErroPipeline as erro:
        print(f"Pipeline interrompido: {erro}", file=sys.stderr)
        if argumentos.excecoes:
            with argumentos.excecoes.open("a", encoding="utf-8") as arquivo:
                arquivo.write(f"- Publicação bloqueada: {erro}\n")
        return 1
    print("\n".join(resumo(publicacao, argumentos.saida)))
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-etl")
    parser.add_argument("--saida", type=Path, default=Path("../web/public/data"))
    parser.add_argument("--anterior", type=Path, default=None)
    parser.add_argument("--curadoria", type=Path, default=Path(config.CURADORIA_PADRAO))
    parser.add_argument("--automatica", type=Path, default=Path(config.CURADORIA_AUTOMATICA_PADRAO))
    parser.add_argument("--ignorar", type=Path, default=Path(config.CURADORIA_IGNORAR_PADRAO))
    parser.add_argument("--anterior-empresas", type=Path, default=None)
    parser.add_argument("--anterior-novidades", type=Path, default=None)
    parser.add_argument("--registradas", type=Path, default=Path(config.CURADORIA_REGISTRADAS_PADRAO))
    parser.add_argument("--aceitar-mudancas", action="store_true")
    parser.add_argument("--excecoes", type=Path, default=None)
    return parser


def _fonte(fonte: Fonte) -> dict[str, str | None]:
    return {"nome": fonte.nome, "url": fonte.url, "coletado_em": fonte.coletado_em, "licenca": fonte.licenca}


if __name__ == "__main__":
    raise SystemExit(main())
