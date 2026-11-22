import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote, urlparse

from .. import config
from ..cliente_http import ClienteHttp
from ..erros import ErroFonte
from ..modelos import Embarcada

CAMPOS_ACEITOS = frozenset(config.PORTO_DIGITAL_CAMPOS)


def buscar_embarcadas(cliente: ClienteHttp, chave: str) -> list[Embarcada]:
    cabecalhos = {"apikey": chave, "Authorization": f"Bearer {chave}", "Prefer": "count=exact"}
    embarcadas: list[Embarcada] = []
    deslocamento = 0

    while True:
        resposta = cliente.obter(
            config.PORTO_DIGITAL_API,
            {
                "select": ",".join(config.PORTO_DIGITAL_CAMPOS),
                "order": "id.asc",
                "limit": config.TAMANHO_PAGINA,
                "offset": deslocamento,
            },
            cabecalhos,
        )
        if not isinstance(resposta.corpo, list):
            raise ErroFonte("Resposta do diretório do Porto Digital fora do formato esperado.")

        lote: list[Mapping[str, Any]] = resposta.corpo
        for bruto in lote:
            _validar_campos(bruto)
            embarcada = converter_embarcada(bruto)
            if embarcada is not None:
                embarcadas.append(embarcada)

        deslocamento += len(lote)
        total = total_informado(resposta.cabecalhos)
        if len(lote) < config.TAMANHO_PAGINA or (total is not None and deslocamento >= total):
            return embarcadas


def converter_embarcada(bruto: Mapping[str, Any]) -> Embarcada | None:
    nome = _texto(bruto.get("name"))
    identificador = bruto.get("id")
    if not nome or not isinstance(identificador, int):
        return None
    return Embarcada(
        id=identificador,
        nome=nome,
        logo=endereco_do_logo(_texto(bruto.get("logo"))),
        descricao=_texto(bruto.get("description")),
        area_principal=_texto(bruto.get("primary_area")) or "Não informada",
        area_secundaria=_texto(bruto.get("secondary_area")) or None,
        tipo=_TIPOS_CORRIGIDOS.get(tipo, tipo)
        if (tipo := _texto(bruto.get("company_type")))
        else "Não informado",
    )


_TIPOS_CORRIGIDOS = {"Empresas": "Empresa"}
_ARQUIVO_DE_IMAGEM = re.compile(r"^[\w.-]+\.(?:png|jpe?g|webp|svg|gif)$", re.IGNORECASE)


def endereco_do_logo(valor: str) -> str | None:
    if not valor:
        return None
    if valor.startswith("https://"):
        return valor if urlparse(valor).netloc else None
    if _ARQUIVO_DE_IMAGEM.match(valor):
        return f"{config.PORTO_DIGITAL_LOGOS}{quote(valor)}"
    return None


def total_informado(cabecalhos: Mapping[str, str]) -> int | None:
    intervalo = next((v for k, v in cabecalhos.items() if k.lower() == "content-range"), "")
    _, _, total = intervalo.partition("/")
    return int(total) if total.isdigit() else None


def _validar_campos(bruto: Mapping[str, Any]) -> None:
    extras = set(bruto) - CAMPOS_ACEITOS
    if extras:
        raise ErroFonte(f"O diretório devolveu colunas fora da lista permitida: {sorted(extras)}")


def _texto(valor: Any) -> str:
    return " ".join(valor.split()) if isinstance(valor, str) else ""
