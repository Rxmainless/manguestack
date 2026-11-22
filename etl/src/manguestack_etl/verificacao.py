import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from . import config
from .cliente_http import ClienteHttp
from .curadoria import normalizar_cnpj
from .erros import ErroFonte


@dataclass(frozen=True, slots=True)
class Verificacao:
    situacao: str
    municipio: str
    uf: str
    cnae: str
    inicio_atividade: str | None
    cadastro_municipal: bool


MOTIVO_PESSOA_FISICA = "pessoa_fisica"
MOTIVO_CNPJ_BAIXADO = "cnpj_baixado"
_SITUACOES_ENCERRADAS = frozenset({"BAIXADA", "NULA"})


@dataclass(frozen=True, slots=True)
class ResultadoVerificacao:
    verificacoes: dict[str, Verificacao]
    falhas: int
    ocultar: dict[str, str] = field(default_factory=dict)


def verificar_cnpjs(
    cliente: ClienteHttp,
    cnpjs: Iterable[str],
    cadastro_municipal: Iterable[str],
    esperar: Callable[[float], None] = time.sleep,
) -> ResultadoVerificacao:
    no_cadastro = {normalizar_cnpj(c) for c in cadastro_municipal}
    verificacoes: dict[str, Verificacao] = {}
    ocultar: dict[str, str] = {}
    falhas = 0
    for indice, cnpj in enumerate(sorted(set(cnpjs))):
        if indice:
            esperar(config.INTERVALO_BRASILAPI)
        try:
            resposta = cliente.obter(f"{config.BRASILAPI_CNPJ}{cnpj}", {})
        except ErroFonte:
            falhas += 1
            continue
        motivo = motivo_para_ocultar(resposta.corpo)
        if motivo:
            ocultar[cnpj] = motivo
            continue
        verificacao = _ler_resposta(resposta.corpo, cnpj in no_cadastro)
        if verificacao is None:
            falhas += 1
        else:
            verificacoes[cnpj] = verificacao
    return ResultadoVerificacao(verificacoes, falhas, ocultar)


def motivo_para_ocultar(corpo: Any) -> str | None:
    if not isinstance(corpo, Mapping):
        return None
    natureza = str(corpo.get("natureza_juridica") or "").lower()
    if corpo.get("opcao_pelo_mei") is True or "empresário (individual)" in natureza:
        return MOTIVO_PESSOA_FISICA
    situacao = str(corpo.get("descricao_situacao_cadastral") or "").strip().upper()
    if situacao in _SITUACOES_ENCERRADAS:
        return MOTIVO_CNPJ_BAIXADO
    return None


def _ler_resposta(corpo: Any, cadastro_municipal: bool) -> Verificacao | None:
    if not isinstance(corpo, Mapping):
        return None
    situacao = corpo.get("descricao_situacao_cadastral")
    municipio = corpo.get("municipio")
    uf = corpo.get("uf")
    cnae = corpo.get("cnae_fiscal")
    inicio = corpo.get("data_inicio_atividade")
    if not isinstance(situacao, str) or not isinstance(municipio, str) or not isinstance(uf, str):
        return None
    if not isinstance(cnae, int | str) or isinstance(cnae, bool):
        return None
    return Verificacao(
        situacao=situacao.strip().upper(),
        municipio=municipio.strip().upper(),
        uf=uf.strip().upper(),
        cnae=str(cnae),
        inicio_atividade=inicio if isinstance(inicio, str) and inicio else None,
        cadastro_municipal=cadastro_municipal,
    )
