import json
from datetime import date
from pathlib import Path

import pytest

from manguestack_etl import config
from manguestack_etl.curadoria import EntradaCuradoria
from manguestack_etl.erros import DadoPessoalEncontrado, ErroFonte, QuedaBrusca
from manguestack_etl.pipeline import executar, resumo

from .conftest import (
    ClienteFalso,
    embarcada_bruta,
    linha_csv,
    montar_csv,
    resposta_brasilapi,
)

HOJE = date(2026, 11, 21)


def ler(pasta: Path, nome: str) -> object:
    return json.loads((pasta / nome).read_text(encoding="utf-8"))


def test_pipeline_publica_agregados_e_fichas(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)

    panorama = ler(tmp_path, "panorama.json")
    assert isinstance(panorama, dict)
    assert panorama["empresas_ti"]["ativas"] == 2
    assert panorama["empresas_ti"]["no_polo"] == 1
    assert panorama["ecossistema"]["embarcadas_no_diretorio"] == 2
    assert {f["licenca"] for f in panorama["fontes"]} == {"ODbL", None}

    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert [e["id"] for e in empresas] == [1, 2]
    assert all("cnpj" not in e for e in empresas)


def test_pipeline_avisa_quando_usa_a_api_reserva(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)
    panorama = ler(tmp_path, "panorama.json")
    assert isinstance(panorama, dict)
    assert panorama["coleta_prefeitura"]["ativas"] == "API de consulta"
    assert panorama["coleta_prefeitura"]["aviso"]


def test_pipeline_usa_o_arquivo_completo_sem_aviso(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.arquivos = {
        config.PREFEITURA_EMPRESAS_ATIVAS: montar_csv([linha_csv(cnpj="1"), linha_csv(cnpj="5")]),
        config.PREFEITURA_EMPRESAS_INATIVAS: montar_csv(
            [linha_csv(cnpj="6", data_encerramento="2024-02-01")]
        ),
    }
    executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)
    panorama = ler(tmp_path, "panorama.json")
    assert isinstance(panorama, dict)
    assert panorama["coleta_prefeitura"] == {
        "ativas": "arquivo completo",
        "inativas": "arquivo completo",
        "aviso": None,
    }
    assert panorama["empresas_ti"]["ativas"] == 2


def test_pipeline_nao_publica_quando_o_diretorio_cai_demais(
    cliente_completo: ClienteFalso, tmp_path: Path
) -> None:
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"ecossistema": {"embarcadas_no_diretorio": 100}}), encoding="utf-8")
    saida = tmp_path / "saida"
    with pytest.raises(QuedaBrusca):
        executar(saida, anterior, "chave-de-teste", cliente_completo, HOJE)
    assert not saida.exists()


def test_pipeline_nao_publica_dado_pessoal(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [embarcada_bruta(name="Empresa 123.456.789-09")]
    saida = tmp_path / "saida"
    with pytest.raises(DadoPessoalEncontrado):
        executar(saida, None, "chave-de-teste", cliente_completo, HOJE)
    assert not saida.exists()


def test_pipeline_publica_links_e_selo_da_curadoria(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.cnpjs["11222333000181"] = resposta_brasilapi()
    curadoria = [
        EntradaCuradoria(id=1, cnpj="11222333000181", linkedin="https://www.linkedin.com/company/a"),
        EntradaCuradoria(id="md-001", nome="Própria", area_principal="Educação"),
    ]
    publicacao = executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE, curadoria, lambda _: None)
    avisos = publicacao.avisos

    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert [e["id"] for e in empresas] == [1, 2, "md-001"]
    assert empresas[0]["links"] == {"linkedin": "https://www.linkedin.com/company/a"}
    assert empresas[0]["verificacao"]["situacao"] == "ATIVA"
    assert all("cnpj" not in e and "qsa" not in json.dumps(e) for e in empresas)
    texto = (tmp_path / "empresas.json").read_text(encoding="utf-8")
    assert "Pessoa Fictícia" not in texto

    panorama = ler(tmp_path, "panorama.json")
    assert isinstance(panorama, dict)
    assert panorama["ecossistema"]["embarcadas_no_diretorio"] == 2
    assert any("API de consulta" in aviso for aviso in avisos)


def test_pipeline_bloqueia_perfil_pessoal_mesmo_fora_da_curadoria(
    cliente_completo: ClienteFalso, tmp_path: Path
) -> None:
    cliente_completo.embarcadas = [
        embarcada_bruta(description="Fale com https://www.linkedin.com/in/pessoa-ficticia")
    ]
    saida = tmp_path / "saida"
    with pytest.raises(DadoPessoalEncontrado, match="LinkedIn"):
        executar(saida, None, "chave-de-teste", cliente_completo, HOJE)
    assert not saida.exists()


def test_pipeline_publica_tecnologias_e_site(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [
        embarcada_bruta(id=1, technologies_names_list=["Mobile", "Cloud"], website="empresa.com.br"),
    ]
    executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)
    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    [empresa] = empresas
    assert empresa["tecnologias"] == ["Cloud", "Mobile"]
    assert empresa["links"] == {"site": "https://empresa.com.br"}
    assert "site" in empresa["fontes"]


def test_pipeline_recusa_colunas_fora_da_lista(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [embarcada_bruta(email="contato@empresa.test")]
    with pytest.raises(ErroFonte, match="colunas fora da lista"):
        executar(tmp_path / "saida", None, "chave-de-teste", cliente_completo, HOJE)


def test_resumo_mostra_o_que_foi_coletado(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [
        embarcada_bruta(id=1, technologies_names_list=["Web"], website="um.test"),
        embarcada_bruta(id=2),
    ]
    publicacao = executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)
    texto = "\n".join(resumo(publicacao, tmp_path))
    assert "Coleta de 2026-11-21 concluída." in texto
    assert "Diretório do Porto Digital: 2 empresas" in texto
    assert "1 com tecnologias, 1 com site" in texto
    assert "Prefeitura do Recife: 2 empresas de TI ativas" in texto
    assert "Aviso:" in texto


def test_resumo_conta_entrada_da_curadoria_so_com_cnpj(
    cliente_completo: ClienteFalso, tmp_path: Path
) -> None:
    cliente_completo.cnpjs["11222333000181"] = resposta_brasilapi()
    curadoria = [EntradaCuradoria(id=1, cnpj="11222333000181")]
    publicacao = executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE, curadoria, lambda _: None)
    texto = "\n".join(resumo(publicacao, tmp_path))
    assert "Curadoria: 1 empresas" in texto


def test_pipeline_tira_da_descricao_as_frases_com_nomes_de_pessoas(
    cliente_completo: ClienteFalso, tmp_path: Path
) -> None:
    cliente_completo.embarcadas = [
        embarcada_bruta(
            id=1,
            description="Consultoria de dados do Recife. Surgiu dos sócios Leonardo Ferreira e Ana Lucas.",
        ),
        embarcada_bruta(id=2),
    ]
    publicacao = executar(tmp_path, None, "chave-de-teste", cliente_completo, HOJE)

    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert empresas[0]["descricao"] == "Consultoria de dados do Recife."
    assert "Leonardo" not in json.dumps(empresas)
    assert any("nomes de pessoas" in aviso for aviso in publicacao.avisos)
