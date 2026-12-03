from pathlib import Path
from typing import Any

import pytest

from manguestack_etl.curadoria import cnpj_valido, ler_curadoria, normalizar_cnpj, validar_curadoria
from manguestack_etl.erros import ErroCuradoria

CNPJ_NUMERICO = "11.222.333/0001-81"
CNPJ_ALFANUMERICO = "12.ABC.345/01DE-35"


@pytest.mark.parametrize("cnpj", [CNPJ_NUMERICO, CNPJ_ALFANUMERICO, "12abc34501de35"])
def test_aceita_cnpj_numerico_e_alfanumerico(cnpj: str) -> None:
    assert cnpj_valido(normalizar_cnpj(cnpj))


@pytest.mark.parametrize(
    "cnpj", ["11.222.333/0001-82", "00.000.000/0000-00", "1122233300018", "12.ABC.345/01DE-3X"]
)
def test_recusa_cnpj_invalido(cnpj: str) -> None:
    assert not cnpj_valido(normalizar_cnpj(cnpj))


def test_le_entrada_completa_do_diretorio() -> None:
    [entrada] = validar_curadoria(
        [
            {
                "id": 12,
                "cnpj": CNPJ_NUMERICO,
                "site": "https://empresa.test",
                "linkedin": "https://www.linkedin.com/company/empresa",
                "pagina_de_vagas": "https://empresa.test/carreiras",
            }
        ]
    )
    assert entrada.id == 12
    assert entrada.cnpj == "11222333000181"
    assert entrada.pagina_de_vagas == "https://empresa.test/carreiras"
    assert not entrada.fora_do_diretorio


def test_le_empresa_fora_do_diretorio() -> None:
    [entrada] = validar_curadoria([{"id": "md-001", "nome": "Empresa Própria", "area_principal": "Educação"}])
    assert entrada.fora_do_diretorio
    assert entrada.nome == "Empresa Própria"


def test_arquivo_vazio_vira_lista_vazia(tmp_path: Path) -> None:
    arquivo = tmp_path / "empresas.yaml"
    arquivo.write_text("[]\n", encoding="utf-8")
    assert ler_curadoria(arquivo) == []
    arquivo.write_text("", encoding="utf-8")
    assert ler_curadoria(arquivo) == []


@pytest.mark.parametrize(
    ("item", "trecho"),
    [
        ({"id": 1, "linkedin": "https://www.linkedin.com/in/pessoa"}, "perfil pessoal"),
        ({"id": 1, "linkedin": "https://www.linkedin.com/school/escola"}, "página de empresa"),
        ({"id": 1, "linkedin": "https://linkedin.com.golpe.test/company/x"}, "linkedin.com"),
        ({"id": 1, "site": "http://empresa.test"}, "https://"),
        ({"id": 1, "pagina_de_vagas": "empresa.test/vagas"}, "https://"),
        ({"id": 1, "cnpj": "11.222.333/0001-82"}, "CNPJ inválido"),
        ({"id": 1, "cnpj": 11222333000181}, "cnpj precisa ser texto"),
        ({"id": 1, "nome": "Outro nome"}, "já vêm do diretório"),
        ({"id": 1, "telefone": "81 99999-0000"}, "campos não permitidos"),
        ({"id": "md-001", "nome": "Sem área"}, "area_principal"),
        ({"id": "empresa-x"}, "id precisa"),
        ({"id": 0}, "id precisa"),
        ({"id": True}, "id precisa"),
    ],
)
def test_recusa_item_invalido(item: dict[str, Any], trecho: str) -> None:
    with pytest.raises(ErroCuradoria, match=trecho):
        validar_curadoria([item])


def test_recusa_ids_e_cnpjs_repetidos() -> None:
    with pytest.raises(ErroCuradoria) as erro:
        validar_curadoria([{"id": 1, "cnpj": CNPJ_NUMERICO}, {"id": 1}, {"id": 2, "cnpj": CNPJ_NUMERICO}])
    assert "id 1 aparece 2 vezes" in str(erro.value)
    assert "mesmo CNPJ" in str(erro.value)
    assert CNPJ_NUMERICO not in str(erro.value)


def test_lista_todos_os_problemas_de_uma_vez() -> None:
    with pytest.raises(ErroCuradoria) as erro:
        validar_curadoria([{"id": 1, "site": "http://a.test"}, {"id": 2, "cnpj": "123"}])
    mensagem = str(erro.value)
    assert "curadoria[0]" in mensagem
    assert "curadoria[1]" in mensagem


@pytest.mark.parametrize("conteudo", [{"id": 1}, "texto", 42])
def test_recusa_formato_que_nao_e_lista(conteudo: object) -> None:
    with pytest.raises(ErroCuradoria):
        validar_curadoria(conteudo)


def test_recusa_yaml_quebrado(tmp_path: Path) -> None:
    arquivo = tmp_path / "empresas.yaml"
    arquivo.write_text("- id: [1\n", encoding="utf-8")
    with pytest.raises(ErroCuradoria, match="YAML"):
        ler_curadoria(arquivo)


def test_citar_aceita_so_booleano() -> None:
    [entrada] = validar_curadoria([{"id": 1, "citar": False}])
    assert entrada.citar is False
    with pytest.raises(ErroCuradoria, match="citar"):
        validar_curadoria([{"id": 1, "citar": "não"}])


def test_curadoria_do_repositorio_e_valida() -> None:
    arquivo = Path(__file__).resolve().parents[2] / "curadoria" / "empresas.yaml"
    ler_curadoria(arquivo)
