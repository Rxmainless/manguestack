from typing import Any

from manguestack_etl import config
from manguestack_etl.curadoria import EntradaCuradoria
from manguestack_etl.diretorio import FONTE_CURADORIA, montar_diretorio
from manguestack_etl.verificacao import verificar_cnpjs

from .conftest import ClienteFalso, resposta_brasilapi

HOJE = "2026-11-21"
CNPJ = "11222333000181"


def ficha(id_: int) -> dict[str, Any]:
    origem = {"fonte": "Diretório de embarcadas do Porto Digital", "data": HOJE}
    return {
        "id": id_,
        "nome": f"Empresa {id_}",
        "logo": None,
        "descricao": "Descrição.",
        "area_principal": "Educação",
        "area_secundaria": None,
        "tipo": "Startup",
        "origem": "porto-digital",
        "fontes": {"nome": origem},
    }


def test_verificacao_guarda_so_dados_da_empresa(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ] = resposta_brasilapi()
    resultado = verificar_cnpjs(cliente, [CNPJ], [CNPJ], esperar=lambda _: None)
    verificacao = resultado.verificacoes[CNPJ]
    assert verificacao.situacao == "ATIVA"
    assert verificacao.municipio == "RECIFE"
    assert verificacao.cnae == "6201501"
    assert verificacao.cadastro_municipal is True
    assert not hasattr(verificacao, "qsa")
    assert "Pessoa" not in repr(verificacao)


def test_verificacao_conta_falhas_sem_interromper(cliente: ClienteFalso) -> None:
    cliente.cnpjs["22333444000150"] = resposta_brasilapi(uf=None)
    cliente.cnpjs[CNPJ] = resposta_brasilapi()
    pausas: list[float] = []
    resultado = verificar_cnpjs(
        cliente, [CNPJ, "99999999000191", "22333444000150"], [], esperar=pausas.append
    )
    assert list(resultado.verificacoes) == [CNPJ]
    assert resultado.verificacoes[CNPJ].cadastro_municipal is False
    assert resultado.falhas == 2
    assert pausas == [config.INTERVALO_BRASILAPI] * 2


def test_diretorio_junta_links_e_selo_a_ficha(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ] = resposta_brasilapi()
    verificacoes = verificar_cnpjs(cliente, [CNPJ], [], esperar=lambda _: None).verificacoes
    curadoria = [
        EntradaCuradoria(id=1, cnpj=CNPJ, site="https://um.test", pagina_de_vagas="https://um.test/vagas"),
    ]
    diretorio = montar_diretorio([ficha(1), ficha(2)], curadoria, verificacoes, HOJE)

    primeira, segunda = diretorio.empresas
    assert primeira["links"] == {"site": "https://um.test", "vagas": "https://um.test/vagas"}
    assert primeira["fontes"]["links"] == {"fonte": FONTE_CURADORIA, "data": HOJE}
    assert primeira["verificacao"]["situacao"] == "ATIVA"
    assert primeira["verificacao"]["data"] == HOJE
    assert "cnpj" not in primeira
    assert segunda["links"] == {}
    assert segunda["verificacao"] is None
    assert diretorio.avisos == []


def test_diretorio_inclui_empresas_da_curadoria_e_avisa_ids_perdidos() -> None:
    curadoria = [
        EntradaCuradoria(id="md-002", nome="Própria B", area_principal="Saúde", descricao="Fale: a@b.test"),
        EntradaCuradoria(id="md-001", nome="Própria A", area_principal="Educação"),
        EntradaCuradoria(id=99, site="https://sumiu.test"),
    ]
    diretorio = montar_diretorio([ficha(1)], curadoria, {}, HOJE)

    assert [e["id"] for e in diretorio.empresas] == [1, "md-001", "md-002"]
    propria = diretorio.empresas[2]
    assert propria["origem"] == "curadoria"
    assert propria["tipo"] == "Empresa"
    assert "@" not in propria["descricao"]
    assert len(diretorio.avisos) == 1
    assert "99" in diretorio.avisos[0]


def test_site_do_diretorio_aparece_e_curadoria_tem_prioridade() -> None:
    do_diretorio = {
        **ficha(1),
        "links": {"site": "https://antigo.test"},
        "fontes": {"site": {"fonte": "Diretório", "data": HOJE}},
    }
    so_diretorio = {
        **ficha(2),
        "links": {"site": "https://dois.test"},
        "fontes": {"site": {"fonte": "Diretório", "data": HOJE}},
    }
    curadoria = [EntradaCuradoria(id=1, site="https://novo.test", pagina_de_vagas="https://novo.test/vagas")]
    primeira, segunda = montar_diretorio([do_diretorio, so_diretorio], curadoria, {}, HOJE).empresas

    assert primeira["links"] == {"site": "https://novo.test", "vagas": "https://novo.test/vagas"}
    assert "site" not in primeira["fontes"]
    assert primeira["fontes"]["links"]["fonte"] == FONTE_CURADORIA
    assert segunda["links"] == {"site": "https://dois.test"}
    assert segunda["fontes"]["site"]["fonte"] == "Diretório"
