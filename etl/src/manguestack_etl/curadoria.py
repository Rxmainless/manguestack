import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from .erros import ErroCuradoria

_CNPJ = re.compile(r"^[A-Z0-9]{12}\d{2}$")
_ID_PROPRIO = re.compile(r"^md-\d{3,}$")
_ID_REGISTRADA = re.compile(r"^rg-\d{4,}$")
_SEPARADORES_CNPJ = re.compile(r"[.\-/\s]")

CAMPOS_LINK = ("site", "linkedin", "pagina_de_vagas")
CAMPOS_DESCRITIVOS = ("nome", "descricao", "area_principal", "area_secundaria", "tipo")
CAMPOS_PERMITIDOS = frozenset({"id", "cnpj", "ocultar", "citar", *CAMPOS_LINK, *CAMPOS_DESCRITIVOS})
MOTIVOS_PARA_OCULTAR = frozenset({"pessoa_fisica", "cnpj_baixado"})
OBRIGATORIOS_SEM_DIRETORIO = ("nome", "area_principal")


@dataclass(frozen=True, slots=True)
class EntradaCuradoria:
    id: int | str
    cnpj: str | None = None
    site: str | None = None
    linkedin: str | None = None
    pagina_de_vagas: str | None = None
    nome: str | None = None
    descricao: str | None = None
    area_principal: str | None = None
    area_secundaria: str | None = None
    tipo: str | None = None
    ocultar: str | None = None
    citar: bool | None = None

    @property
    def fora_do_diretorio(self) -> bool:
        return isinstance(self.id, str) and self.id.startswith("md-")


def normalizar_cnpj(valor: str) -> str:
    return _SEPARADORES_CNPJ.sub("", valor).upper()


def cnpj_valido(cnpj: str) -> bool:
    if not _CNPJ.match(cnpj) or len(set(cnpj)) == 1:
        return False
    valores = [ord(caractere) - 48 for caractere in cnpj]
    for tamanho in (12, 13):
        pesos = [*range(tamanho - 7, 1, -1), *range(9, 1, -1)]
        resto = sum(v * p for v, p in zip(valores[:tamanho], pesos, strict=True)) % 11
        digito = 0 if resto < 2 else 11 - resto
        if valores[tamanho] != digito:
            return False
    return True


def ler_curadoria(caminho: Path) -> list[EntradaCuradoria]:
    try:
        conteudo = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except OSError as erro:
        raise ErroCuradoria(f"Não foi possível ler {caminho}: {erro}") from erro
    except yaml.YAMLError as erro:
        raise ErroCuradoria(f"{caminho} não é um YAML válido: {erro}") from erro
    return validar_curadoria(conteudo)


def validar_curadoria(conteudo: Any) -> list[EntradaCuradoria]:
    if conteudo is None:
        return []
    if not isinstance(conteudo, list):
        raise ErroCuradoria("A curadoria precisa ser uma lista de empresas.")

    problemas: list[str] = []
    entradas: list[EntradaCuradoria] = []
    for indice, item in enumerate(conteudo):
        rotulo = f"curadoria[{indice}]"
        if not isinstance(item, Mapping):
            problemas.append(f"{rotulo}: cada item precisa ser um mapa de campos.")
            continue
        erros_do_item, entrada = _validar_item(item, rotulo)
        problemas.extend(erros_do_item)
        if entrada is not None:
            entradas.append(entrada)

    problemas.extend(_duplicados(entradas))
    if problemas:
        raise ErroCuradoria("Curadoria inválida:\n- " + "\n- ".join(problemas))
    return entradas


def _validar_item(item: Mapping[str, Any], rotulo: str) -> tuple[list[str], EntradaCuradoria | None]:
    problemas: list[str] = []
    extras = set(item) - CAMPOS_PERMITIDOS
    if extras:
        problemas.append(f"{rotulo}: campos não permitidos {sorted(extras)}.")

    identificador = item.get("id")
    if isinstance(identificador, bool) or not (
        (isinstance(identificador, int) and identificador > 0)
        or (isinstance(identificador, str) and _ID_PROPRIO.match(identificador))
        or (isinstance(identificador, str) and _ID_REGISTRADA.match(identificador))
    ):
        problemas.append(
            f"{rotulo}: id precisa ser o número do diretório, o formato 'md-001' "
            "ou o de uma registrada ('rg-0001')."
        )
        return problemas, None

    textos: dict[str, str | None] = {}
    for campo in (*CAMPOS_LINK, *CAMPOS_DESCRITIVOS, "cnpj"):
        valor = item.get(campo)
        if valor is not None and not isinstance(valor, str):
            problemas.append(f"{rotulo}: {campo} precisa ser texto.")
            valor = None
        textos[campo] = valor.strip() if isinstance(valor, str) and valor.strip() else None

    citar = item.get("citar")
    if citar is not None and not isinstance(citar, bool):
        problemas.append(f"{rotulo}: citar aceita só true ou false.")
        citar = None
    ocultar = item.get("ocultar")
    if ocultar is not None and ocultar not in MOTIVOS_PARA_OCULTAR:
        problemas.append(f"{rotulo}: ocultar aceita só {sorted(MOTIVOS_PARA_OCULTAR)}.")
        ocultar = None
    proprio = isinstance(identificador, str) and identificador.startswith("md-")
    if ocultar is not None and proprio:
        problemas.append(f"{rotulo}: ocultar só vale para empresas do diretório.")

    cnpj = textos.pop("cnpj")
    if cnpj is not None:
        cnpj = normalizar_cnpj(cnpj)
        if not cnpj_valido(cnpj):
            problemas.append(f"{rotulo}: CNPJ inválido.")

    for campo in CAMPOS_LINK:
        problema = _problema_no_link(campo, textos[campo])
        if problema:
            problemas.append(f"{rotulo}: {problema}")

    if proprio:
        faltando = [campo for campo in OBRIGATORIOS_SEM_DIRETORIO if not textos[campo]]
        if faltando:
            problemas.append(f"{rotulo}: empresa fora do diretório precisa de {', '.join(faltando)}.")
    else:
        preenchidos = [campo for campo in CAMPOS_DESCRITIVOS if textos[campo]]
        if preenchidos:
            problemas.append(
                f"{rotulo}: {', '.join(preenchidos)} já vêm do diretório e não podem ser alterados aqui."
            )

    return problemas, EntradaCuradoria(id=identificador, cnpj=cnpj, ocultar=ocultar, citar=citar, **textos)


def _problema_no_link(campo: str, valor: str | None) -> str | None:
    if valor is None:
        return None
    endereco = urlparse(valor)
    if endereco.scheme != "https" or not endereco.netloc:
        return f"{campo} precisa começar com https://."
    if campo != "linkedin":
        return None
    host = endereco.netloc.lower()
    if not (host == "linkedin.com" or host.endswith(".linkedin.com")):
        return "linkedin precisa ser um endereço do linkedin.com."
    if endereco.path.startswith("/in/"):
        return "linkedin aponta para um perfil pessoal (/in/). Use a página da empresa (/company/)."
    if not endereco.path.startswith("/company/"):
        return "linkedin precisa ser uma página de empresa (/company/)."
    return None


def _duplicados(entradas: Sequence[EntradaCuradoria]) -> list[str]:
    problemas: list[str] = []
    ids = Counter(str(e.id) for e in entradas)
    problemas.extend(f"id {i} aparece {n} vezes." for i, n in sorted(ids.items()) if n > 1)
    cnpjs = Counter(e.cnpj for e in entradas if e.cnpj)
    problemas.extend("um mesmo CNPJ aparece em mais de uma empresa." for _, n in cnpjs.items() if n > 1)
    return problemas
