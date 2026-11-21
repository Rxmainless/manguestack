from datetime import date

from manguestack_etl.modelos import Embarcada, Fonte, RegistroEmpresa
from manguestack_etl.transformacao import (
    contar_por_area,
    contar_por_bairro,
    ficha_empresa,
    no_polo,
    normalizar_bairro,
    sem_contatos,
    serie_anual,
    unicos_por_cnpj,
)


def empresa(
    cnpj: str = "1", bairro: str = "Recife", abertura: date | None = None, encerramento: date | None = None
) -> RegistroEmpresa:
    return RegistroEmpresa(cnpj, "6201501", bairro, abertura, encerramento)


def embarcada(id: int = 1, area: str = "Educação", descricao: str = "Plataforma.") -> Embarcada:
    return Embarcada(id, f"Empresa {id}", None, descricao, area, None, "Startup")


def test_normalizar_bairro_remove_acentos_espacos_e_caixa() -> None:
    assert normalizar_bairro("  Santo  Antônio ") == "SANTO ANTONIO"
    assert normalizar_bairro("são josé") == "SAO JOSE"


def test_unicos_por_cnpj_mantem_o_primeiro_registro() -> None:
    registros = [empresa("1", "Recife"), empresa("1", "Pina"), empresa("2", "Pina")]
    assert [(r.cnpj, r.bairro) for r in unicos_por_cnpj(registros)] == [("1", "Recife"), ("2", "Pina")]


def test_no_polo_reconhece_os_quatro_bairros() -> None:
    assert no_polo(empresa(bairro="Boa Vista"))
    assert no_polo(empresa(bairro="São José"))
    assert not no_polo(empresa(bairro="Boa Viagem"))


def test_contar_por_bairro_ordena_por_total_e_nome_e_marca_o_polo() -> None:
    registros = [empresa("1", "Pina"), empresa("2", "Recife"), empresa("3", "Pina"), empresa("4", "Graças")]
    assert contar_por_bairro(registros) == [
        {"bairro": "PINA", "empresas": 2, "no_polo": False},
        {"bairro": "GRACAS", "empresas": 1, "no_polo": False},
        {"bairro": "RECIFE", "empresas": 1, "no_polo": True},
    ]


def test_serie_anual_conta_aberturas_de_ativas_e_inativas_e_encerramentos_com_data() -> None:
    ativas = [empresa("1", abertura=date(2022, 5, 1)), empresa("2", abertura=date(2024, 1, 1))]
    inativas = [
        empresa("3", abertura=date(2022, 2, 1), encerramento=date(2023, 6, 1)),
        empresa("4", abertura=date(2023, 2, 1), encerramento=None),
    ]
    assert serie_anual(ativas, inativas, ano_final=2024) == [
        {"ano": 2022, "aberturas": 2, "encerramentos": 0},
        {"ano": 2023, "aberturas": 1, "encerramentos": 1},
        {"ano": 2024, "aberturas": 1, "encerramentos": 0},
    ]


def test_serie_anual_vazia_sem_datas() -> None:
    assert serie_anual([empresa()], [], ano_final=2024) == []


def test_sem_contatos_remove_email_e_telefone() -> None:
    texto = "Fale com contato@empresa.test ou (81) 99999-1234. Atuamos desde 2015."
    assert sem_contatos(texto) == "Fale com ou . Atuamos desde 2015."


def test_ficha_empresa_registra_fonte_e_data_e_limpa_contatos() -> None:
    fonte = Fonte("Diretório", "https://exemplo.test", "2026-11-21")
    ficha = ficha_empresa(embarcada(descricao="Contato: vendas@empresa.test"), fonte)
    assert ficha["origem"] == "porto-digital"
    assert ficha["descricao"] == "Contato:"
    assert ficha["fontes"]["nome"] == {"fonte": "Diretório", "data": "2026-11-21"}


def test_contar_por_area() -> None:
    embarcadas = [embarcada(1, "Saúde"), embarcada(2, "Educação"), embarcada(3, "Saúde")]
    assert contar_por_area(embarcadas) == [
        {"area": "Saúde", "empresas": 2},
        {"area": "Educação", "empresas": 1},
    ]
