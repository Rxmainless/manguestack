import argparse
import os
import sys
from collections.abc import Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from . import config
from .cliente_http import ClienteHttp, ClienteRequests
from .erros import ErroPipeline
from .fontes.porto_digital import buscar_embarcadas
from .fontes.prefeitura import ColetaPrefeitura, ModoColeta, coletar_empresas
from .modelos import Fonte
from .privacidade import verificar_publicacao
from .publicacao import embarcadas_publicadas, escrever
from .salvaguardas import verificar_queda
from .transformacao import (
    contar_por_area,
    contar_por_bairro,
    ficha_empresa,
    no_polo,
    serie_anual,
    unicos_por_cnpj,
)


def gerar_publicacao(cliente: ClienteHttp, chave: str, hoje: date) -> dict[str, Any]:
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

    panorama = {
        "gerado_em": coletado_em,
        "fontes": [_fonte(prefeitura), _fonte(porto_digital)],
        "coleta_prefeitura": _resumo_da_coleta(coleta_ativas, coleta_inativas),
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

    return {
        "panorama.json": panorama,
        "empresas.json": [ficha_empresa(e, porto_digital) for e in sorted(embarcadas, key=lambda e: e.id)],
        "areas.json": contar_por_area(embarcadas),
    }


def executar(destino: Path, anterior: Path | None, chave: str, cliente: ClienteHttp, hoje: date) -> None:
    publicacao = gerar_publicacao(cliente, chave, hoje)
    verificar_queda(len(publicacao["empresas.json"]), embarcadas_publicadas(anterior))
    verificar_publicacao(publicacao)
    escrever(destino, publicacao)
    aviso = publicacao["panorama.json"]["coleta_prefeitura"]["aviso"]
    if aviso:
        print(f"Aviso: {aviso}", file=sys.stderr)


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
        executar(argumentos.saida, argumentos.anterior, chave, ClienteRequests(), datetime.now(UTC).date())
    except ErroPipeline as erro:
        print(f"Pipeline interrompido: {erro}", file=sys.stderr)
        return 1
    print(f"Dados publicados em {argumentos.saida}.")
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-etl")
    parser.add_argument("--saida", type=Path, default=Path("../web/public/data"))
    parser.add_argument("--anterior", type=Path, default=None)
    return parser


def _fonte(fonte: Fonte) -> dict[str, str | None]:
    return {"nome": fonte.nome, "url": fonte.url, "coletado_em": fonte.coletado_em, "licenca": fonte.licenca}


if __name__ == "__main__":
    raise SystemExit(main())
