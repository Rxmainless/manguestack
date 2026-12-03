import re
from collections.abc import Iterator, Mapping
from typing import Any

from .erros import DadoPessoalEncontrado
from .pessoas import nome_de_pessoa

PADROES = {
    "CPF": re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),
    "e-mail": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "telefone": re.compile(r"(?:\+?55[\s-]?)?\(?\b\d{2}\)?[\s-]?9?\d{4}[\s-]?\d{4}\b"),
}

PERFIL_PESSOAL_LINKEDIN = re.compile(r"linkedin\.com/in/", re.IGNORECASE)

CAMPOS_EMPRESA = frozenset(
    {
        "id",
        "nome",
        "logo",
        "descricao",
        "area_principal",
        "area_secundaria",
        "tipo",
        "origem",
        "fontes",
        "links",
        "verificacao",
        "tecnologias",
        "pendencias",
        "atividade",
        "bairro",
        "abertura",
    }
)


def verificar_publicacao(arquivos: Mapping[str, Any]) -> None:
    for nome, conteudo in arquivos.items():
        for caminho, texto in _textos(conteudo, nome):
            if PERFIL_PESSOAL_LINKEDIN.search(texto):
                raise DadoPessoalEncontrado(f"Perfil pessoal do LinkedIn em {caminho}. Nada foi publicado.")
            if texto.startswith("https://"):
                continue
            for tipo, padrao in PADROES.items():
                if padrao.search(texto):
                    raise DadoPessoalEncontrado(f"Possível {tipo} em {caminho}. Nada foi publicado.")

    for indice, empresa in enumerate(arquivos.get("empresas.json", [])):
        extras = set(empresa) - CAMPOS_EMPRESA
        if extras:
            raise DadoPessoalEncontrado(
                f"Campos não permitidos em empresas.json[{indice}]: {sorted(extras)}. Nada foi publicado."
            )
        if empresa.get("origem") == "registro" and nome_de_pessoa(str(empresa.get("nome") or "")):
            raise DadoPessoalEncontrado(
                f"Nome de pessoa em empresas.json[{indice}] (empresa registrada). Nada foi publicado."
            )


def _textos(valor: Any, caminho: str) -> Iterator[tuple[str, str]]:
    if isinstance(valor, str):
        yield caminho, valor
    elif isinstance(valor, Mapping):
        for chave, item in valor.items():
            yield from _textos(item, f"{caminho}.{chave}")
    elif isinstance(valor, list | tuple):
        for indice, item in enumerate(valor):
            yield from _textos(item, f"{caminho}[{indice}]")
