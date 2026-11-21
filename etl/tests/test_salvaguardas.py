import pytest

from manguestack_etl.erros import DadoPessoalEncontrado, QuedaBrusca
from manguestack_etl.privacidade import verificar_publicacao
from manguestack_etl.salvaguardas import verificar_queda


@pytest.mark.parametrize(
    ("texto", "tipo"),
    [
        ("Responsável: 123.456.789-09", "CPF"),
        ("Escreva para fulano@exemplo.test", "e-mail"),
        ("Ligue (81) 98888-7777", "telefone"),
    ],
)
def test_privacidade_bloqueia_dado_pessoal_sem_expor_o_valor(texto: str, tipo: str) -> None:
    with pytest.raises(DadoPessoalEncontrado, match=tipo) as erro:
        verificar_publicacao({"empresas.json": [{"id": 1, "descricao": texto}]})
    assert texto not in str(erro.value)


def test_privacidade_aceita_publicacao_limpa_e_ignora_urls() -> None:
    verificar_publicacao(
        {
            "panorama.json": {"empresas_ti": {"ativas": 3747}, "gerado_em": "2026-11-21"},
            "empresas.json": [{"id": 1, "nome": "Empresa", "logo": "https://cdn.test/1712081214/logo.png"}],
        }
    )


def test_privacidade_bloqueia_campo_fora_da_lista() -> None:
    with pytest.raises(DadoPessoalEncontrado, match="cnpj"):
        verificar_publicacao({"empresas.json": [{"id": 1, "cnpj": "00000000000100"}]})


def test_queda_acima_do_limite_bloqueia() -> None:
    with pytest.raises(QuedaBrusca):
        verificar_queda(atual=380, anterior=438)


@pytest.mark.parametrize(("atual", "anterior"), [(400, 438), (438, 438), (500, 438), (10, None)])
def test_queda_dentro_do_limite_ou_sem_historico_passa(atual: int, anterior: int | None) -> None:
    verificar_queda(atual, anterior)
