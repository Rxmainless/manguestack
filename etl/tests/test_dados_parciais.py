from pathlib import Path
from typing import Any

import pytest

from manguestack_etl.curadoria import EntradaCuradoria, validar_curadoria
from manguestack_etl.diretorio import aplicar_pendencias, montar_diretorio
from manguestack_etl.disponibilidade import SiteVerificado, verificar_site, verificar_sites
from manguestack_etl.erros import ErroCuradoria
from manguestack_etl.pipeline import executar, resumo
from manguestack_etl.verificacao import motivo_para_ocultar, verificar_cnpjs

from .conftest import ClienteFalso, embarcada_bruta, resposta_brasilapi
from .test_pipeline import HOJE, ler

CNPJ_MEI = "11222333000181"


def ficha(id_: int, **campos: Any) -> dict[str, Any]:
    base = {
        "id": id_,
        "nome": f"Empresa {id_}",
        "tecnologias": ["Web"],
        "links": {"site": f"https://{id_}.test"},
        "fontes": {"nome": {"fonte": "Diretório", "data": HOJE.isoformat()}},
        "verificacao": None,
    }
    return {**base, **campos}


@pytest.mark.parametrize(
    ("corpo", "esperado"),
    [
        (resposta_brasilapi(opcao_pelo_mei=True), "pessoa_fisica"),
        (resposta_brasilapi(natureza_juridica="Empresário (Individual)"), "pessoa_fisica"),
        (resposta_brasilapi(descricao_situacao_cadastral="BAIXADA"), "cnpj_baixado"),
        (resposta_brasilapi(descricao_situacao_cadastral="NULA"), "cnpj_baixado"),
        (resposta_brasilapi(), None),
        (resposta_brasilapi(descricao_situacao_cadastral="INAPTA"), None),
    ],
)
def test_identifica_o_que_deve_sair_do_site(corpo: dict[str, Any], esperado: str | None) -> None:
    assert motivo_para_ocultar(corpo) == esperado


def test_verificacao_nao_guarda_nada_de_pessoa_fisica(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_MEI] = resposta_brasilapi(opcao_pelo_mei=True)
    resultado = verificar_cnpjs(cliente, [CNPJ_MEI], [], esperar=lambda _: None)
    assert resultado.ocultar == {CNPJ_MEI: "pessoa_fisica"}
    assert resultado.verificacoes == {}
    assert resultado.falhas == 0


def test_curadoria_aceita_ocultar_com_motivo_conhecido() -> None:
    [entrada] = validar_curadoria([{"id": 7, "ocultar": "pessoa_fisica"}])
    assert entrada.ocultar == "pessoa_fisica"
    with pytest.raises(ErroCuradoria, match="ocultar aceita"):
        validar_curadoria([{"id": 7, "ocultar": "nao_gostei"}])
    with pytest.raises(ErroCuradoria, match="só vale para empresas do diretório"):
        validar_curadoria([{"id": "md-001", "nome": "X", "area_principal": "Y", "ocultar": "cnpj_baixado"}])


def test_diretorio_tira_empresas_ocultadas_e_conta_os_motivos() -> None:
    curadoria = [
        EntradaCuradoria(id=1, ocultar="pessoa_fisica"),
        EntradaCuradoria(id=2, cnpj=CNPJ_MEI),
        EntradaCuradoria(id=3, site="https://tres.test"),
    ]
    diretorio = montar_diretorio(
        [ficha(1), ficha(2), ficha(3), ficha(4)], curadoria, {}, HOJE.isoformat(), {CNPJ_MEI: "cnpj_baixado"}
    )
    assert [e["id"] for e in diretorio.empresas] == [3, 4]
    assert diretorio.ocultadas == {"pessoa_fisica": 1, "cnpj_baixado": 1}


def test_site_cai_para_http_quando_https_falha() -> None:
    assert verificar_site("https://a.test", lambda url: True) == SiteVerificado("https://a.test", True, True)
    so_http = verificar_site("https://b.test", lambda url: url.startswith("http://"))
    assert so_http == SiteVerificado("http://b.test", True, False)
    fora = verificar_site("https://c.test", lambda url: False)
    assert fora == SiteVerificado("https://c.test", False, True)
    assert set(verificar_sites(["https://a.test", "https://a.test"], lambda url: True)) == {"https://a.test"}


def test_pendencias_explicam_o_que_falta() -> None:
    curada = {"fonte": "Curadoria", "data": "2026-11-22"}
    empresas = [
        ficha(1, links={}, tecnologias=[]),
        ficha(2),
        ficha(3),
        ficha(
            4, fontes={"links": curada}, links={"site": "https://4.test"}, verificacao={"situacao": "ATIVA"}
        ),
        ficha(
            5,
            fontes={"links": curada},
            links={"site": "https://5.test", "vagas": "https://5.test/v"},
            verificacao={},
        ),
    ]
    sites = {
        "https://2.test": SiteVerificado("https://2.test", False, True),
        "https://3.test": SiteVerificado("http://3.test", True, False),
        "https://4.test": SiteVerificado("https://4.test", True, True),
        "https://5.test": SiteVerificado("https://5.test", True, True),
    }
    um, dois, tres, quatro, cinco = aplicar_pendencias(empresas, sites)

    assert um["pendencias"] == [
        "sem_site",
        "sem_tecnologias",
        "links_nao_revisados",
        "cadastro_nao_verificado",
    ]
    assert "site_fora_do_ar" in dois["pendencias"]
    assert "site" not in dois["links"]
    assert "site_sem_https" in tres["pendencias"]
    assert tres["links"]["site"] == "http://3.test"
    assert quatro["pendencias"] == ["sem_link_direto"]
    assert cinco["pendencias"] == []


def test_sem_checagem_de_sites_nao_marca_site_fora_do_ar() -> None:
    [empresa] = aplicar_pendencias([ficha(1)], None)
    assert "site_fora_do_ar" not in empresa["pendencias"]
    assert empresa["links"]["site"] == "https://1.test"


def test_pipeline_oculta_publica_pendencias_e_resume(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [
        embarcada_bruta(id=1, website="um.test", technologies_names_list=["Web"]),
        embarcada_bruta(id=2, website="dois.test"),
        embarcada_bruta(id=3),
    ]
    curadoria = [EntradaCuradoria(id=3, ocultar="cnpj_baixado")]

    def checar(enderecos: list[str]) -> dict[str, SiteVerificado]:
        return {e: SiteVerificado(e, "um" in e, True) for e in enderecos}

    publicacao = executar(tmp_path, None, "chave", cliente_completo, HOJE, curadoria, lambda _: None, checar)
    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert [e["id"] for e in empresas] == [1, 2]
    assert "site_fora_do_ar" in empresas[1]["pendencias"]
    texto = "\n".join(resumo(publicacao, tmp_path))
    assert "1 com site no ar, 1 com site fora do ar" in texto
    assert "2 publicadas, 2 com dados parciais, 1 ocultadas" in texto
