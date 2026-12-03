from pathlib import Path
from typing import Any

import pytest

from manguestack_etl.automatica import EntradaAutomatica
from manguestack_etl.curadoria import EntradaCuradoria
from manguestack_etl.disponibilidade import SiteVerificado, verificar_site
from manguestack_etl.erros import MudancaBrusca
from manguestack_etl.salvaguardas import contar_mudancas, verificar_mudancas
from manguestack_etl.saude import (
    SEMANAS_INCERTAS_PARA_AVISAR,
    Historico,
    Link,
    Resposta,
    Situacao,
    atualizar,
    classificar,
    ler_saude,
    links_para_testar,
    rechecar,
    yaml_da_saude,
)

HOJE = "2026-12-07"
VAGAS = "https://alfa.test/vagas"
LINKEDIN = "https://www.linkedin.com/company/alfa-sistemas"


# ---------------------------------------------------------------------------
# Só erro definitivo é falha
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("resposta", "esperado"),
    [
        (Resposta(200, VAGAS), Situacao.OK),
        (Resposta(200, "https://alfa.gupy.io/"), Situacao.OK),
        (Resposta(404, VAGAS), Situacao.FALHA),
        (Resposta(410, VAGAS), Situacao.FALHA),
        (Resposta(200, "https://hospedagem-barata.test/parked"), Situacao.FALHA),
        (Resposta(None, None, "ConnectionError(NameResolutionError(...))"), Situacao.FALHA),
        (Resposta(403, VAGAS), Situacao.INCERTO),
        (Resposta(429, VAGAS), Situacao.INCERTO),
        (Resposta(503, VAGAS), Situacao.INCERTO),
        (Resposta(None, None, "ReadTimeout(...)"), Situacao.INCERTO),
    ],
)
def test_so_erro_definitivo_conta_como_falha(resposta: Resposta, esperado: Situacao) -> None:
    assert classificar(VAGAS, resposta, "Alfa Sistemas") is esperado


def test_site_que_recusa_robo_continua_no_ar() -> None:
    assert verificar_site("https://a.test", lambda _: "incerto") == SiteVerificado(
        "https://a.test", True, True
    )
    assert verificar_site("https://a.test", lambda _: "falha") == SiteVerificado(
        "https://a.test", False, True
    )
    so_http = verificar_site("https://b.test", lambda url: "ok" if url.startswith("http://") else "falha")
    assert so_http == SiteVerificado("http://b.test", True, False)


# ---------------------------------------------------------------------------
# Memória entre semanas
# ---------------------------------------------------------------------------


def test_memoria_conta_semanas_seguidas_e_zera_quando_volta() -> None:
    uma = atualizar(None, Situacao.FALHA, HOJE)
    duas = atualizar(uma, Situacao.FALHA, "2026-12-14")
    assert (duas.falhas, duas.desde) == (2, HOJE)
    assert atualizar(duas, Situacao.OK, "2026-12-21") == Historico()
    assert atualizar(uma, Situacao.INCERTO, "2026-12-14").incertas == 1


def test_arquivo_de_memoria_ida_e_volta(tmp_path: Path) -> None:
    arquivo = tmp_path / "saude.yaml"
    arquivo.write_text(yaml_da_saude({VAGAS: Historico(1, 0, HOJE), LINKEDIN: Historico()}), encoding="utf-8")
    assert ler_saude(arquivo) == {VAGAS: Historico(1, 0, HOJE)}


# ---------------------------------------------------------------------------
# Rechecagem
# ---------------------------------------------------------------------------


def _testar(mapa: dict[str, Resposta]) -> Any:
    return lambda url: mapa[url]


def _ler(html: str, status: int = 200) -> Any:
    return lambda url: (Resposta(status, url), html)


def test_link_do_bot_sai_na_segunda_semana_de_erro() -> None:
    automaticas = [EntradaAutomatica(1, pagina_de_vagas=VAGAS, linkedin=LINKEDIN)]
    links = links_para_testar([], automaticas, {"1": "Alfa Sistemas"})
    site = {"1": "https://alfa.test"}
    html = f'<a href="{LINKEDIN}">in</a>'
    erro = _testar({VAGAS: Resposta(404, VAGAS)})

    semana1 = rechecar(links, site, automaticas, {}, HOJE, erro, _ler(html))
    assert semana1.automaticas == automaticas
    assert semana1.saude[VAGAS].falhas == 1

    semana2 = rechecar(links, site, semana1.automaticas, semana1.saude, "2026-12-14", erro, _ler(html))
    [alfa] = semana2.automaticas
    assert alfa.pagina_de_vagas is None and alfa.linkedin == LINKEDIN
    assert [r.campo for r in semana2.removidos] == ["pagina_de_vagas"]
    assert VAGAS not in semana2.saude


def test_link_que_so_recusa_o_robo_nunca_sai() -> None:
    automaticas = [EntradaAutomatica(1, pagina_de_vagas=VAGAS)]
    links = links_para_testar([], automaticas, {"1": "Alfa"})
    saude: dict[str, Historico] = {}
    for _ in range(SEMANAS_INCERTAS_PARA_AVISAR):
        resultado = rechecar(links, {}, automaticas, saude, HOJE, _testar({VAGAS: Resposta(403, VAGAS)}))
        saude = resultado.saude
        assert resultado.automaticas == automaticas
    assert any("sem resposta clara" in a for a in resultado.avisos)


def test_linkedin_so_sai_quando_o_site_deixa_de_cita_lo() -> None:
    automaticas = [EntradaAutomatica(1, linkedin=LINKEDIN)]
    links = links_para_testar([], automaticas, {"1": "Alfa Sistemas"})
    site = {"1": "https://alfa.test"}
    sem_link = _ler("<p>Bem-vindo</p>")
    fora_do_ar = _ler("", status=503)

    incerto = rechecar(links, site, automaticas, {}, HOJE, ler=fora_do_ar)
    assert incerto.saude[LINKEDIN].falhas == 0

    semana1 = rechecar(links, site, automaticas, {}, HOJE, ler=sem_link)
    semana2 = rechecar(links, site, semana1.automaticas, semana1.saude, HOJE, ler=sem_link)
    assert semana2.automaticas == []


def test_link_humano_nunca_e_apagado_so_avisado() -> None:
    humanas = [EntradaCuradoria(id=7, nome="Beta", area_principal="X", pagina_de_vagas=VAGAS)]
    links = links_para_testar(humanas, [], {})
    erro = _testar({VAGAS: Resposta(404, VAGAS)})
    semana1 = rechecar(links, {}, [], {}, HOJE, erro)
    semana2 = rechecar(links, {}, [], semana1.saude, HOJE, erro)
    assert semana2.removidos == []
    assert semana2.saude[VAGAS].falhas == 2
    assert any("curadoria humana" in a and "Beta" in a for a in semana2.avisos)


def test_disjuntor_de_links_nao_muda_nada_quando_muitos_falham() -> None:
    automaticas = [EntradaAutomatica(i, pagina_de_vagas=f"https://e{i}.test/vagas") for i in range(1, 31)]
    links = links_para_testar([], automaticas, {})
    saude = {f"https://e{i}.test/vagas": Historico(1, 0, HOJE) for i in range(1, 31)}
    tudo_falha = lambda url: Resposta(None, None, "NameResolutionError")  # noqa: E731

    resultado = rechecar(links, {}, automaticas, saude, HOJE, tudo_falha)

    assert resultado.disjuntor is not None
    assert resultado.automaticas == automaticas
    assert resultado.saude == saude
    assert resultado.removidos == []


def test_links_para_testar_ignora_empresas_ocultadas() -> None:
    humanas = [EntradaCuradoria(id=1, ocultar="pessoa_fisica")]
    assert links_para_testar(humanas, [], {}) == []
    assert links_para_testar([], [EntradaAutomatica(2, linkedin=LINKEDIN)], {}) == [
        Link("2", "", "linkedin", LINKEDIN, True)
    ]


# ---------------------------------------------------------------------------
# Disjuntor de 15% na publicação
# ---------------------------------------------------------------------------


def _empresas(n: int, vagas_ate: int = 0) -> list[dict[str, Any]]:
    return [
        {"id": i, "links": {"vagas": f"https://e{i}.test"} if i < vagas_ate else {}, "verificacao": None}
        for i in range(n)
    ]


def test_conta_entradas_saidas_e_mudancas_de_links() -> None:
    antes = _empresas(100)
    depois = [*_empresas(99, vagas_ate=5), {"id": "novo", "links": {}, "verificacao": None}]
    assert contar_mudancas(antes, depois) == (7, 100)


def test_disjuntor_bloqueia_acima_de_15_por_cento() -> None:
    verificar_mudancas(_empresas(100), _empresas(100, vagas_ate=15))
    with pytest.raises(MudancaBrusca):
        verificar_mudancas(_empresas(100), _empresas(100, vagas_ate=16))


def test_disjuntor_nao_vale_sem_historico_suficiente() -> None:
    verificar_mudancas(None, _empresas(100, vagas_ate=90))
    verificar_mudancas(_empresas(10), _empresas(10, vagas_ate=10))
