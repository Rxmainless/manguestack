from datetime import date

import pytest

from manguestack_etl import config
from manguestack_etl.erros import ErroFonte
from manguestack_etl.fontes.porto_digital import (
    buscar_embarcadas,
    converter_embarcada,
    endereco_do_logo,
    endereco_do_site,
    total_informado,
)
from manguestack_etl.fontes.prefeitura import buscar_empresas_na_api, converter_registro

from .conftest import ClienteFalso, embarcada_bruta, registro_prefeitura


def test_prefeitura_pede_so_as_colunas_permitidas_e_filtra_por_cnae(cliente: ClienteFalso) -> None:
    buscar_empresas_na_api(cliente, config.PREFEITURA_EMPRESAS_ATIVAS)
    _, parametros = cliente.chamadas[0]
    assert parametros["fields"] == ",".join(config.PREFEITURA_CAMPOS)
    assert '"atividade_principal": "S"' in str(parametros["filters"])
    assert "6201501" in str(parametros["filters"])


def test_prefeitura_percorre_todas_as_paginas(cliente: ClienteFalso, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "TAMANHO_PAGINA", 2)
    cliente.prefeitura[config.PREFEITURA_EMPRESAS_ATIVAS] = [
        registro_prefeitura(_id=i, cnpj=f"{i:014d}") for i in range(1, 6)
    ]
    registros = buscar_empresas_na_api(cliente, config.PREFEITURA_EMPRESAS_ATIVAS)
    assert len(registros) == 5
    assert len(cliente.chamadas) == 3


def test_prefeitura_recusa_coluna_fora_da_lista(cliente: ClienteFalso) -> None:
    cliente.prefeitura[config.PREFEITURA_EMPRESAS_ATIVAS] = [registro_prefeitura(razao_social="Fulano")]
    with pytest.raises(ErroFonte, match="razao_social"):
        buscar_empresas_na_api(cliente, config.PREFEITURA_EMPRESAS_ATIVAS)


def test_registro_trata_cnpj_como_texto_e_datas_ausentes() -> None:
    registro = converter_registro(registro_prefeitura(cnpj=" 12ABC34501DE35 ", data_encerramento=None))
    assert registro is not None
    assert registro.cnpj == "12ABC34501DE35"
    assert registro.cnae == "6201501"
    assert registro.abertura == date(2021, 3, 10)
    assert registro.encerramento is None


def test_registro_sem_cnpj_e_descartado() -> None:
    assert converter_registro(registro_prefeitura(cnpj="")) is None


def test_diretorio_pagina_pelo_total_informado(
    cliente: ClienteFalso, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "TAMANHO_PAGINA", 2)
    cliente.embarcadas = [embarcada_bruta(id=i, name=f"Empresa {i}") for i in range(1, 5)]
    embarcadas = buscar_embarcadas(cliente, "chave-de-teste")
    assert [e.id for e in embarcadas] == [1, 2, 3, 4]
    assert cliente.chamadas[0][1]["order"] == "id.asc"


def test_diretorio_recusa_coluna_fora_da_lista(cliente: ClienteFalso) -> None:
    cliente.embarcadas = [embarcada_bruta(email="contato@exemplo.test")]
    with pytest.raises(ErroFonte, match="email"):
        buscar_embarcadas(cliente, "chave-de-teste")


def test_embarcada_sem_nome_e_descartada_e_vazios_viram_padrao() -> None:
    assert converter_embarcada(embarcada_bruta(name="   ")) is None
    embarcada = converter_embarcada(embarcada_bruta(primary_area=None, company_type="", logo=""))
    assert embarcada is not None
    assert embarcada.area_principal == "Não informada"
    assert embarcada.tipo == "Não informado"
    assert embarcada.logo is None


def test_total_informado_le_content_range() -> None:
    assert total_informado({"content-range": "0-499/438"}) == 438
    assert total_informado({"Content-Range": "*/*"}) is None
    assert total_informado({}) is None


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("logbits_1772231153358.png", f"{config.PORTO_DIGITAL_LOGOS}logbits_1772231153358.png"),
        ("Empresa Ltda.JPG", None),
        ("https://exemplo.test/logo.png", "https://exemplo.test/logo.png"),
        ("http://exemplo.test/logo.png", None),
        ("../segredo.png", None),
        ("javascript:alert(1)", None),
        ("", None),
    ],
)
def test_monta_endereco_do_logo(valor: str, esperado: str | None) -> None:
    assert endereco_do_logo(valor) == esperado


def test_corrige_tipo_no_plural() -> None:
    embarcada = converter_embarcada(embarcada_bruta(company_type="Empresas"))
    assert embarcada is not None
    assert embarcada.tipo == "Empresa"


def test_le_tecnologias_sem_repeticao_e_em_ordem() -> None:
    embarcada = converter_embarcada(
        embarcada_bruta(technologies_names_list=["Web", "  Cloud   Computing ", "web", "Outras", None, 3, ""])
    )
    assert embarcada is not None
    assert embarcada.tecnologias == ("Cloud Computing", "Web")


def test_tecnologias_ausentes_viram_lista_vazia() -> None:
    embarcada = converter_embarcada(embarcada_bruta(technologies_names_list=None))
    assert embarcada is not None
    assert embarcada.tecnologias == ()


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("https://empresa.com.br", "https://empresa.com.br"),
        ("http://empresa.com.br/sobre", "https://empresa.com.br/sobre"),
        ("empresa.com.br", "https://empresa.com.br"),
        ("www.empresa.io?ref=pd", "https://www.empresa.io?ref=pd"),
        ("https://www.linkedin.com/in/pessoa", None),
        ("javascript:alert(1)", None),
        ("empresa", None),
        ("empresa .com", None),
        ("", None),
    ],
)
def test_normaliza_site_da_empresa(valor: str, esperado: str | None) -> None:
    assert endereco_do_site(valor) == esperado
