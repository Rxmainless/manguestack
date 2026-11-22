import pytest

from manguestack_etl.pessoas import cita_pessoa, sem_pessoas


@pytest.mark.parametrize(
    "frase",
    [
        "Surgiu como spin off dos sócios Leonardo Ferreira e Jefferson Lucas, e logo ingressou no mercado.",
        "Fundada em 1987 pelo atual presidente Marco Stefanini, possui subsidiárias em 40 países.",
        "Teve como líder o professor José Janguiê Diniz, mais conhecido como Janguiê.",
        "Concretizou o sonho dos empreendedores Edson Mororó Moura e sua esposa, Conceição Moura.",
        "A empresa foi idealizada pela CEO Fulana Beltrana em 2015.",
    ],
)
def test_reconhece_frase_que_cita_pessoa(frase: str) -> None:
    assert cita_pessoa(frase)


@pytest.mark.parametrize(
    "frase",
    [
        "Une a expertise dos fundadores com tecnologia de ponta.",
        "Foi criada por fundadores da indústria automotiva.",
        "Criado por profissionais da ponta, venceu o Hacka Cidadão.",
        "É líder no mercado da América Latina desde 1987.",
        "Tem escritórios em São Paulo, Santa Catarina e Santo André.",
        "Atende clientes no Porto Digital e no Recife Antigo.",
    ],
)
def test_nao_confunde_empresa_lugar_ou_cargo_generico(frase: str) -> None:
    assert not cita_pessoa(frase)


def test_remove_so_as_frases_que_citam_pessoas() -> None:
    texto = (
        "A Capibaribe é uma consultoria de dados. "
        "Surgiu como spin off dos sócios Leonardo Ferreira e Jefferson Lucas. "
        "Atende empresas em todo o Brasil."
    )
    assert sem_pessoas(texto) == "A Capibaribe é uma consultoria de dados. Atende empresas em todo o Brasil."


def test_mantem_texto_sem_pessoas_intacto() -> None:
    texto = "Plataforma de saúde com inteligência artificial. Fundada no Recife."
    assert sem_pessoas(texto) == texto


def test_texto_vazio_continua_vazio() -> None:
    assert sem_pessoas("") == ""
