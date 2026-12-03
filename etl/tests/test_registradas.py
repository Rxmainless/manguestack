from datetime import date
from pathlib import Path
from typing import Any

import pytest

from manguestack_etl import registradas as modulo
from manguestack_etl.curadoria import validar_curadoria
from manguestack_etl.diretorio import aplicar_pendencias, montar_diretorio
from manguestack_etl.erros import DadoPessoalEncontrado
from manguestack_etl.modelos import RegistroEmpresa
from manguestack_etl.pessoas import nome_de_pessoa
from manguestack_etl.privacidade import verificar_publicacao
from manguestack_etl.registradas import (
    Motivo,
    Registrada,
    area_do_cnae,
    avaliar,
    codigo,
    duplicada,
    escolher_lote,
    ficha_registrada,
    ler_recusadas,
    ler_registradas,
    processar_lote,
    publicaveis,
    texto_das_recusadas,
    yaml_das_registradas,
)
from manguestack_etl.salvaguardas import contar_mudancas

from .conftest import ClienteFalso

SEGREDO = "segredo-de-teste"
HOJE = "2026-12-07"
CNPJ_A = "11222333000181"
CNPJ_B = "22333444000181"
CNPJ_C = "33444555000181"
RAIZ = Path(__file__).resolve().parents[2]


def receita(**campos: Any) -> dict[str, Any]:
    """Resposta fictícia da BrasilAPI para uma empresa que deve entrar."""
    padrao = {
        "natureza_juridica": "Sociedade Empresária Limitada",
        "opcao_pelo_mei": False,
        "descricao_situacao_cadastral": "ATIVA",
        "municipio": "RECIFE",
        "nome_fantasia": "NUVEM ALFA",
        "razao_social": "NUVEM ALFA TECNOLOGIA LTDA",
        "porte": "MICRO EMPRESA",
        "qsa": [{"nome_socio": "Fictício Um"}, {"nome_socio": "Fictício Dois"}],
        "cnae_fiscal": 6201501,
        "cnae_fiscal_descricao": "Desenvolvimento de programas de computador sob encomenda",
        "data_inicio_atividade": "2019-04-01",
    }
    return {**padrao, **campos}


def registrada(id_: str, cnpj: str, verificado_em: str = HOJE, **campos: Any) -> Registrada:
    padrao: dict[str, Any] = {
        "nome": "Nuvem Alfa",
        "atividade": "Desenvolvimento de programas de computador sob encomenda",
        "cnae": "6201501",
        "bairro": "Boa Viagem",
        "abertura": 2019,
        "verificado_em": verificado_em,
    }
    return Registrada(id=id_, cnpj=cnpj, **{**padrao, **campos})


# ---------------------------------------------------------------------------
# Etapa 1: quem entra
# ---------------------------------------------------------------------------


def test_aceita_sociedade_ativa_do_recife_com_socios() -> None:
    avaliacao = avaliar(receita())
    assert avaliacao.aceita
    assert avaliacao.nome == "Nuvem Alfa"
    assert avaliacao.cnae == "6201501"
    assert avaliacao.abertura == 2019


@pytest.mark.parametrize(
    ("campos", "motivo"),
    [
        ({"opcao_pelo_mei": True}, Motivo.PESSOA_FISICA),
        ({"natureza_juridica": "Empresário (Individual)"}, Motivo.PESSOA_FISICA),
        ({"descricao_situacao_cadastral": "BAIXADA"}, Motivo.INATIVA),
        ({"municipio": "OLINDA"}, Motivo.FORA_DO_RECIFE),
        ({"cnae_fiscal": 4761001}, Motivo.FORA_DE_TI),
        ({"cnae_fiscal": None}, Motivo.FORA_DE_TI),
        ({"nome_fantasia": "", "razao_social": ""}, Motivo.SEM_NOME),
        ({"nome_fantasia": "SILVA CONSULTORIA"}, Motivo.NOME_DE_PESSOA),
        ({"nome_fantasia": "", "razao_social": "JOAO PEDRO TECNOLOGIA LTDA"}, Motivo.NOME_DE_PESSOA),
        ({"qsa": [{"nome_socio": "Fictício"}]}, Motivo.UMA_PESSOA),
        ({"qsa": []}, Motivo.UMA_PESSOA),
    ],
)
def test_regras_de_quem_fica_de_fora(campos: dict[str, Any], motivo: Motivo) -> None:
    assert avaliar(receita(**campos)).motivo is motivo


def test_empresa_maior_com_um_socio_entra() -> None:
    assert avaliar(receita(qsa=[{"nome_socio": "Fictício"}], porte="EMPRESA DE PEQUENO PORTE")).aceita


def test_resposta_estranha_nao_vira_decisao() -> None:
    assert avaliar(None).motivo is Motivo.RESPOSTA_INVALIDA


def test_nada_dos_socios_sai_da_avaliacao() -> None:
    avaliacao = avaliar(receita())
    assert "Fictício" not in repr(avaliacao)


def test_nome_de_pessoa_cobre_primeiros_nomes_e_sobrenomes() -> None:
    assert nome_de_pessoa("SILVA CONSULTORIA")
    assert nome_de_pessoa("Cavalcanti Sistemas")
    assert nome_de_pessoa("ANA TECH")
    assert nome_de_pessoa("GABBIE LUNA PRODUCOES")
    assert not nome_de_pessoa("NUVEM ALFA")
    assert not nome_de_pessoa("Pitang")


def test_area_vem_da_atividade() -> None:
    assert area_do_cnae("6201501") == "Consultoria e Desenvolvimento de Sistemas"
    assert area_do_cnae("6311900") == "Dados e Internet"
    assert area_do_cnae(None) == "Consultoria e Desenvolvimento de Sistemas"


def test_repetida_pelo_cnpj_ou_por_palavra_forte_do_nome() -> None:
    assert duplicada("Pitang", CNPJ_A, {CNPJ_A}, [])
    assert duplicada("Pitang", CNPJ_A, set(), ["PITANG Consultoria e sistemas S.A."])
    assert not duplicada("Nuvem Alfa", CNPJ_A, set(), ["PITANG Consultoria e sistemas S.A."])
    assert not duplicada("Recife Tecnologia", CNPJ_A, set(), ["Recife Digital Sistemas"])
    assert not duplicada("Hub Lab", CNPJ_A, set(), ["Hub Plural"])
    assert duplicada("Hub Plural Inovação", CNPJ_A, set(), ["Hub Plural"])


def test_nome_fantasia_vazio_de_fato_usa_a_razao_social() -> None:
    assert avaliar(receita(nome_fantasia="----", razao_social="NUVEM ALFA LTDA")).nome == "Nuvem Alfa"
    assert avaliar(receita(nome_fantasia="***", razao_social="--")).motivo is Motivo.SEM_NOME


@pytest.mark.parametrize(
    ("receita_nome", "exibido"),
    [
        ("NUVEM ALFA", "Nuvem Alfa"),
        ("SKJA SOLUCOES EM TECNOLOGIA LTDA", "Skja Solucoes em Tecnologia"),
        ("IMPAR SOLUCOES LTDA.", "Impar Solucoes"),
        ("Nuvem Alfa S/A", "Nuvem Alfa"),
        ("PCG TECNOLOGIA LTDA - EM RECUPERACAO JUDICIAL", "PCG Tecnologia"),
        ("SCIFLOW TECNOLOGIA INOVA SIMPLES (I.S.)", "Sciflow Tecnologia"),
    ],
)
def test_nome_exibido_sem_sufixo_juridico(receita_nome: str, exibido: str) -> None:
    assert avaliar(receita(nome_fantasia=receita_nome)).nome == exibido


# ---------------------------------------------------------------------------
# Etapa 2: arquivos e lote
# ---------------------------------------------------------------------------


def test_arquivo_das_registradas_ida_e_volta(tmp_path: Path) -> None:
    arquivo = tmp_path / "registradas.yaml"
    entradas = [registrada("rg-0002", CNPJ_B, saiu_em=HOJE), registrada("rg-0001", CNPJ_A)]
    arquivo.write_text(yaml_das_registradas(entradas), encoding="utf-8")
    lidas = ler_registradas(arquivo)
    assert [r.id for r in lidas] == ["rg-0001", "rg-0002"]
    assert lidas[1].saiu_em == HOJE and not lidas[1].ativa


def test_recusadas_so_guardam_codigo_irreversivel(tmp_path: Path) -> None:
    arquivo = tmp_path / "recusadas.txt"
    arquivo.write_text(texto_das_recusadas({codigo(CNPJ_A, SEGREDO): HOJE}), encoding="utf-8")
    texto = arquivo.read_text(encoding="utf-8")
    assert CNPJ_A not in texto and "11.222.333" not in texto
    assert ler_recusadas(arquivo) == {codigo(CNPJ_A, SEGREDO): HOJE}
    assert codigo(CNPJ_A, SEGREDO) != codigo(CNPJ_A, "outro-segredo")


def test_lote_prioriza_nunca_consultados_e_depois_os_mais_antigos() -> None:
    hoje = date(2026, 12, 7)
    antiga = registrada("rg-0001", CNPJ_A, verificado_em="2026-08-01")
    recente = registrada("rg-0002", CNPJ_B, verificado_em="2026-11-30")
    recusada_recente = {codigo(CNPJ_C, SEGREDO): "2026-11-30"}
    lote = escolher_lote(
        [CNPJ_A, CNPJ_B, CNPJ_C, "44555666000181"], [antiga, recente], recusada_recente, SEGREDO, hoje
    )
    assert lote == ["44555666000181", CNPJ_A]
    assert escolher_lote([CNPJ_A, CNPJ_B], [], {}, SEGREDO, hoje, tamanho=1) != []


def _registros(*cnpjs: str) -> dict[str, RegistroEmpresa]:
    return {c: RegistroEmpresa(c, "6201501", "BOA VIAGEM", date(2019, 4, 1), None) for c in cnpjs}


def test_lote_cria_ids_recusa_com_codigo_e_marca_saidas(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = receita()
    cliente.cnpjs[CNPJ_B] = receita(opcao_pelo_mei=True)
    cliente.cnpjs[CNPJ_C] = receita(descricao_situacao_cadastral="BAIXADA")
    existente = registrada("rg-0007", CNPJ_C, verificado_em="2026-08-01")

    resultado = processar_lote(
        [CNPJ_A, CNPJ_B, CNPJ_C],
        _registros(CNPJ_A, CNPJ_B, CNPJ_C),
        [existente],
        {},
        set(),
        [],
        SEGREDO,
        cliente,
        HOJE,
        lambda _: None,
    )

    por_cnpj = {r.cnpj: r for r in resultado.registradas}
    assert por_cnpj[CNPJ_A].id == "rg-0008"
    assert por_cnpj[CNPJ_A].bairro == "Boa Viagem"
    assert por_cnpj[CNPJ_C].saiu_em == HOJE and por_cnpj[CNPJ_C].id == "rg-0007"
    assert CNPJ_B not in por_cnpj
    assert set(resultado.recusadas) == {codigo(CNPJ_B, SEGREDO), codigo(CNPJ_C, SEGREDO)}
    assert (resultado.entraram, resultado.sairam) == (1, 1)


def test_empresa_que_volta_recupera_o_mesmo_id(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = receita()
    saiu = registrada("rg-0003", CNPJ_A, saiu_em="2026-09-01")
    resultado = processar_lote(
        [CNPJ_A], _registros(CNPJ_A), [saiu], {codigo(CNPJ_A, SEGREDO): "2026-09-01"},
        set(), [], SEGREDO, cliente, HOJE, lambda _: None,
    )  # fmt: skip
    [volta] = resultado.registradas
    assert volta.id == "rg-0003" and volta.ativa
    assert resultado.recusadas == {}


def test_repetida_do_porto_digital_nao_entra(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = receita(nome_fantasia="PITANG")
    resultado = processar_lote(
        [CNPJ_A], _registros(CNPJ_A), [], {}, set(), ["PITANG Consultoria e sistemas S.A."],
        SEGREDO, cliente, HOJE, lambda _: None,
    )  # fmt: skip
    assert resultado.registradas == []
    assert resultado.motivos == {"duplicada": 1}


def test_disjuntor_de_saidas_nao_muda_nada(cliente: ClienteFalso) -> None:
    ativas = [registrada(f"rg-{i:04d}", f"{i:012d}00", verificado_em="2026-01-01") for i in range(1, 61)]
    for r in ativas[:7]:
        cliente.cnpjs[r.cnpj] = receita(descricao_situacao_cadastral="BAIXADA")
    lote = [r.cnpj for r in ativas[:7]]
    resultado = processar_lote(lote, {}, ativas, {}, set(), [], SEGREDO, cliente, HOJE, lambda _: None)
    assert resultado.disjuntor is not None
    assert resultado.registradas == ativas
    assert resultado.recusadas == {}


def test_sem_segredo_nao_coleta_e_avisa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(modulo.VARIAVEL_SEGREDO, raising=False)
    excecoes = tmp_path / "excecoes.md"
    assert modulo.main(["--excecoes", str(excecoes)]) == 0
    assert "REGISTRO_SEGREDO" in excecoes.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Etapa 3: o que vai para o site
# ---------------------------------------------------------------------------


def test_registrada_publicada_com_fontes_e_sem_cnpj() -> None:
    fichas = [ficha_registrada(registrada("rg-0001", CNPJ_A))]
    diretorio = montar_diretorio(fichas, [], {}, HOJE)
    [empresa] = aplicar_pendencias(diretorio.empresas, None)
    assert empresa["origem"] == "registro"
    assert empresa["area_principal"] == "Consultoria e Desenvolvimento de Sistemas"
    assert empresa["verificacao"]["situacao"] == "ATIVA"
    assert empresa["pendencias"] == ["registro_sem_site"]
    assert "verificacao_registro" not in empresa
    assert CNPJ_A not in repr(empresa) and "11.222.333" not in repr(empresa)
    assert {"nome", "atividade", "bairro", "abertura", "verificacao"} <= set(empresa["fontes"])
    verificar_publicacao({"empresas.json": [empresa]})


def test_curadoria_humana_pode_dar_site_a_uma_registrada() -> None:
    [entrada] = validar_curadoria([{"id": "rg-0001", "site": "https://nuvemalfa.test"}])
    assert not entrada.fora_do_diretorio
    fichas = [ficha_registrada(registrada("rg-0001", CNPJ_A))]
    [empresa] = aplicar_pendencias(montar_diretorio(fichas, [entrada], {}, HOJE).empresas, None)
    assert empresa["links"]["site"] == "https://nuvemalfa.test"
    assert empresa["pendencias"] == ["sem_link_direto"]


def test_curadoria_recusa_campos_descritivos_em_registrada() -> None:
    with pytest.raises(Exception, match="já vêm do diretório"):
        validar_curadoria([{"id": "rg-0001", "nome": "Outro nome"}])


def test_checagem_de_privacidade_barra_nome_de_pessoa_em_registrada() -> None:
    empresa = {**ficha_registrada(registrada("rg-0001", CNPJ_A)), "nome": "Silva Sistemas"}
    empresa.pop("verificacao_registro")
    with pytest.raises(DadoPessoalEncontrado):
        verificar_publicacao({"empresas.json": [empresa]})


def test_ignoradas_e_quem_saiu_nao_aparecem() -> None:
    entradas = [
        registrada("rg-0001", CNPJ_A),
        registrada("rg-0002", CNPJ_B, saiu_em=HOJE),
        registrada("rg-0003", CNPJ_C),
    ]
    assert [r.id for r in publicaveis(entradas, {"rg-0003"})] == ["rg-0001"]


def test_nome_que_passou_a_ser_de_pessoa_sai_do_site_sem_travar() -> None:
    antiga = registrada("rg-0009", CNPJ_A, nome="Brooman e Viana Solucoes")
    assert nome_de_pessoa(antiga.nome)
    assert publicaveis([antiga], set()) == []


def test_registradas_nao_contam_no_disjuntor_de_15_por_cento() -> None:
    antes: list[dict[str, Any]] = [{"id": i, "links": {}, "verificacao": None} for i in range(100)]
    novas: list[dict[str, Any]] = [
        *antes,
        *({"id": f"rg-{i:04d}", "links": {}, "verificacao": None} for i in range(1, 200)),
    ]
    assert contar_mudancas(antes, novas) == (0, 100)


def test_arquivos_do_repositorio_sao_validos() -> None:
    ler_registradas(RAIZ / "curadoria" / "registradas.yaml")
    ler_recusadas(RAIZ / "curadoria" / "recusadas.txt")
