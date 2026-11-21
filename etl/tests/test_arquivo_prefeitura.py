from dataclasses import fields

import pytest

from manguestack_etl import config
from manguestack_etl.erros import ErroFonte
from manguestack_etl.fontes.prefeitura import (
    ModoColeta,
    buscar_empresas_no_arquivo,
    coletar_empresas,
)
from manguestack_etl.modelos import RegistroEmpresa

from .conftest import ClienteFalso, linha_csv, montar_csv, registro_prefeitura

RECURSO = config.PREFEITURA_EMPRESAS_ATIVAS


def test_arquivo_guarda_so_empresas_de_tecnologia_com_atividade_principal(cliente: ClienteFalso) -> None:
    cliente.arquivos[RECURSO] = montar_csv(
        [
            linha_csv(cnpj="1"),
            linha_csv(cnpj="2", cnae="4753900"),
            linha_csv(cnpj="3", atividade_principal="N"),
            linha_csv(cnpj="4", cnae="6312603", nome_bairro="Boa Vista"),
        ]
    )
    registros = buscar_empresas_no_arquivo(cliente, RECURSO)
    assert [(r.cnpj, r.bairro) for r in registros] == [("1", "Recife"), ("4", "Boa Vista")]


def test_arquivo_descarta_colunas_com_dados_pessoais(cliente: ClienteFalso) -> None:
    cliente.arquivos[RECURSO] = montar_csv([linha_csv()])
    registro = buscar_empresas_no_arquivo(cliente, RECURSO)[0]
    assert {f.name for f in fields(RegistroEmpresa)} == {"cnpj", "cnae", "bairro", "abertura", "encerramento"}
    assert "Pessoa" not in repr(registro)
    assert "Rua" not in repr(registro)


def test_arquivo_com_coluna_ausente_e_recusado(cliente: ClienteFalso) -> None:
    colunas = ("cnpj", "nome_bairro", "cnae", "atividade_principal")
    cliente.arquivos[RECURSO] = montar_csv([linha_csv()], colunas)
    with pytest.raises(ErroFonte, match="data_abertura_empresa"):
        buscar_empresas_no_arquivo(cliente, RECURSO)


def test_arquivo_fora_do_portal_e_recusado(cliente: ClienteFalso) -> None:
    cliente.endereco_alterado = "https://outro-site.test/empresas.csv"
    with pytest.raises(ErroFonte, match="fora do portal"):
        buscar_empresas_no_arquivo(cliente, RECURSO)


def test_arquivo_sem_empresas_de_tecnologia_e_tratado_como_falha(cliente: ClienteFalso) -> None:
    cliente.arquivos[RECURSO] = montar_csv([linha_csv(cnae="4753900")])
    with pytest.raises(ErroFonte, match="nenhuma empresa"):
        buscar_empresas_no_arquivo(cliente, RECURSO)


def test_coleta_usa_o_arquivo_quando_disponivel(cliente: ClienteFalso) -> None:
    cliente.arquivos[RECURSO] = montar_csv([linha_csv(cnpj="1"), linha_csv(cnpj="2")])
    coleta = coletar_empresas(cliente, RECURSO)
    assert coleta.modo is ModoColeta.ARQUIVO
    assert coleta.falha_do_arquivo is None
    assert len(coleta.registros) == 2


def test_coleta_recorre_a_api_quando_o_arquivo_falha(cliente: ClienteFalso) -> None:
    cliente.prefeitura[RECURSO] = [registro_prefeitura(cnpj="9")]
    coleta = coletar_empresas(cliente, RECURSO)
    assert coleta.modo is ModoColeta.API
    assert coleta.falha_do_arquivo == "Arquivo indisponível."
    assert [r.cnpj for r in coleta.registros] == ["9"]
