import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from manguestack_etl import automatica
from manguestack_etl.automatica import (
    EntradaAutomatica,
    Ignoradas,
    Robots,
    cnpj_confere,
    combinar,
    descobrir,
    escolher_linkedin,
    ler_automatica,
    ler_ignoradas,
    limpar,
    remover_creditos,
    vagas_aceitavel,
    validar_automatica,
    yaml_da_automatica,
)
from manguestack_etl.curadoria import EntradaCuradoria, ler_curadoria
from manguestack_etl.diretorio import FONTE_AUTOMATICA, FONTE_CURADORIA, aplicar_pendencias, montar_diretorio
from manguestack_etl.erros import ErroCuradoria
from manguestack_etl.sugestoes import Pagina

from .conftest import ClienteFalso, resposta_brasilapi

CNPJ_A = "11222333000181"
CNPJ_B = "22333444000181"
RAIZ = Path(__file__).resolve().parents[2]

RODAPE_COM_AGENCIA = """
<footer>
  <a href="https://www.linkedin.com/company/alfa-sistemas">LinkedIn</a>
  <a href="/carreiras">Trabalhe conosco</a>
  <p>Alfa Sistemas Ltda · CNPJ 11.222.333/0001-81</p>
  <p>Desenvolvido por <a href="https://www.linkedin.com/company/agencia-pixel">Agência Pixel</a></p>
</footer>
"""


def empresa(id_: int, nome: str, site: str | None = None) -> dict[str, Any]:
    return {"id": id_, "nome": nome, "links": {"site": site} if site else {}}


def permitir_tudo() -> Robots:
    return Robots(lambda _: None)


# ---------------------------------------------------------------------------
# Regras por campo
# ---------------------------------------------------------------------------


def test_remove_links_de_credito_da_agencia() -> None:
    limpo = remover_creditos(RODAPE_COM_AGENCIA)
    assert "agencia-pixel" not in limpo
    assert "alfa-sistemas" in limpo
    assert "/carreiras" in limpo


@pytest.mark.parametrize(
    "credito",
    [
        'Site por <a href="https://pixel.test">Pixel</a>',
        '<a href="https://pixel.test" title="Developed by Pixel">Pixel</a>',
        'Powered by <span><a href="https://pixel.test">Pixel</a></span>',
        'Feito com carinho pela <a href="https://pixel.test">Pixel</a>',
    ],
)
def test_reconhece_formas_comuns_de_credito(credito: str) -> None:
    assert "pixel.test" not in remover_creditos(f"<p>{credito}</p>")


def test_linkedin_precisa_citar_o_nome_da_empresa() -> None:
    agencia = "https://www.linkedin.com/company/agencia-pixel"
    propria = "https://www.linkedin.com/company/alfa-sistemas"
    assert escolher_linkedin([agencia], "Alfa Sistemas") is None
    assert escolher_linkedin([agencia, propria], "Alfa Sistemas") == propria


def test_linkedin_numerico_ou_generico_nao_e_aprovado() -> None:
    assert escolher_linkedin(["https://www.linkedin.com/company/1616270"], "Alfa") is None
    assert escolher_linkedin(["https://www.linkedin.com/company/recife-digital"], "Recife Digital") is None


def test_linkedin_ambiguo_e_omitido() -> None:
    opcoes = [
        "https://www.linkedin.com/company/alfa-sistemas",
        "https://www.linkedin.com/company/alfa-educacao",
    ]
    assert escolher_linkedin(opcoes, "Alfa") is None


def test_nome_colado_no_endereco_e_reconhecido() -> None:
    assert escolher_linkedin(["https://www.linkedin.com/company/mexxai"], "Mexx.ai") is not None
    assert escolher_linkedin(["https://www.linkedin.com/company/di2win"], "Di2win") is not None


def test_cnpj_exige_palavra_forte_do_nome() -> None:
    assert cnpj_confere("Alfa Sistemas", {"razao_social": "ALFA SISTEMAS LTDA"})
    assert cnpj_confere("Lunio", {"razao_social": "PROVTEL LTDA", "nome_fantasia": "LUNIO"})
    assert not cnpj_confere("2D Telecom", {"razao_social": "OUTRA TELECOM LTDA"})
    assert not cnpj_confere("Alfa", None)


def test_vagas_no_dominio_proprio_ou_em_plataforma_com_o_nome() -> None:
    site = "https://alfa.com.br/"
    assert vagas_aceitavel("https://alfa.com.br/carreiras", site, "Alfa")
    assert vagas_aceitavel("https://alfa.gupy.io/", site, "Alfa")
    assert not vagas_aceitavel("https://outra.gupy.io/", site, "Alfa")
    assert not vagas_aceitavel("https://empregos.test/alfa", site, "Alfa")
    assert not vagas_aceitavel("http://alfa.com.br/carreiras", site, "Alfa")


def test_respeita_o_robots_txt() -> None:
    robots = Robots(lambda _: "User-agent: *\nDisallow: /privado\n")
    assert robots.permite("https://alfa.test/")
    assert not robots.permite("https://alfa.test/privado/vagas")
    assert permitir_tudo().permite("https://qualquer.test/x")


# ---------------------------------------------------------------------------
# Arquivos
# ---------------------------------------------------------------------------


def test_le_ignoradas_por_empresa_e_por_campo(tmp_path: Path) -> None:
    arquivo = tmp_path / "ignorar.yaml"
    assert ler_ignoradas(arquivo) == Ignoradas()
    arquivo.write_text("- 12\n- id: 34\n  campos: [linkedin]\n", encoding="utf-8")
    ignoradas = ler_ignoradas(arquivo)
    assert ignoradas.bloqueia(12, "cnpj")
    assert ignoradas.bloqueia(34, "linkedin")
    assert not ignoradas.bloqueia(34, "cnpj")
    arquivo.write_text("- id: 34\n  campos: [site]\n", encoding="utf-8")
    with pytest.raises(ErroCuradoria):
        ler_ignoradas(arquivo)


def test_arquivo_do_bot_passa_nas_regras_da_curadoria() -> None:
    entradas = [
        EntradaAutomatica(2, linkedin="https://www.linkedin.com/company/beta", verificado_em="2026-12-07"),
        EntradaAutomatica(1, cnpj=CNPJ_A, pagina_de_vagas="https://alfa.test/vagas"),
    ]
    lidas = validar_automatica(yaml.safe_load(yaml_da_automatica(entradas)))
    assert [e.id for e in lidas] == [1, 2]
    assert lidas[0].cnpj == CNPJ_A
    assert lidas[1].verificado_em == "2026-12-07"


@pytest.mark.parametrize(
    "conteudo",
    [
        [{"id": "md-001", "linkedin": "https://www.linkedin.com/company/x"}],
        [{"id": 1, "site": "https://x.test"}],
        [{"id": 1, "linkedin": "https://www.linkedin.com/in/pessoa"}],
    ],
)
def test_arquivo_do_bot_recusa_o_que_nao_e_dele(conteudo: Any) -> None:
    with pytest.raises(ErroCuradoria):
        validar_automatica(conteudo)


def test_arquivos_do_repositorio_sao_validos() -> None:
    humanas = ler_curadoria(RAIZ / "curadoria" / "empresas.yaml")
    automaticas = ler_automatica(RAIZ / "curadoria" / "automatica.yaml")
    ignoradas = ler_ignoradas(RAIZ / "curadoria" / "ignorar.yaml")
    efetivas, _ = combinar(humanas, automaticas, ignoradas)
    assert len({str(e.id) for e in efetivas}) == len(efetivas)


# ---------------------------------------------------------------------------
# Combinação: a pessoa sempre vence
# ---------------------------------------------------------------------------


def test_curadoria_humana_vence_campo_a_campo() -> None:
    humanas = [EntradaCuradoria(id=1, linkedin="https://www.linkedin.com/company/humano")]
    automaticas = [
        EntradaAutomatica(
            1, linkedin="https://www.linkedin.com/company/bot", pagina_de_vagas="https://a.test/v"
        ),
        EntradaAutomatica(2, cnpj=CNPJ_B),
    ]
    efetivas, do_bot = combinar(humanas, automaticas)
    por_id = {str(e.id): e for e in efetivas}
    assert por_id["1"].linkedin == "https://www.linkedin.com/company/humano"
    assert por_id["1"].pagina_de_vagas == "https://a.test/v"
    assert do_bot == {"1": {"pagina_de_vagas"}, "2": {"cnpj"}}


def test_ocultacao_e_ignorados_barram_o_bot() -> None:
    humanas = [EntradaCuradoria(id=1, ocultar="pessoa_fisica")]
    automaticas = [
        EntradaAutomatica(1, linkedin="https://www.linkedin.com/company/um"),
        EntradaAutomatica(2, linkedin="https://www.linkedin.com/company/dois", cnpj=CNPJ_B),
    ]
    ignoradas = Ignoradas(campos=frozenset({("2", "linkedin")}))
    efetivas, do_bot = combinar(humanas, automaticas, ignoradas)
    assert do_bot == {"2": {"cnpj"}}
    assert next(e for e in efetivas if e.id == 1).linkedin is None


def test_limpar_tira_do_arquivo_do_bot_o_que_a_pessoa_assumiu() -> None:
    humanas = [EntradaCuradoria(id=1, linkedin="https://www.linkedin.com/company/humano")]
    automaticas = [
        EntradaAutomatica(1, linkedin="https://www.linkedin.com/company/bot"),
        EntradaAutomatica(2, cnpj=CNPJ_B, linkedin="https://www.linkedin.com/company/dois"),
    ]
    limpas = limpar(automaticas, humanas, Ignoradas(empresas=frozenset({"2"})))
    assert limpas == []


def test_pagina_da_empresa_separa_fonte_automatica_da_curadoria() -> None:
    fichas = [
        {
            "id": 1,
            "nome": "Alfa",
            "fontes": {"nome": {"fonte": "Diretório", "data": "2026-12-07"}},
            "links": {},
            "tecnologias": ["Python"],
        }
    ]
    humanas = [EntradaCuradoria(id=1, linkedin="https://www.linkedin.com/company/alfa")]
    automaticas = [EntradaAutomatica(1, pagina_de_vagas="https://alfa.test/vagas")]
    efetivas, do_bot = combinar(humanas, automaticas)
    diretorio = montar_diretorio(fichas, efetivas, {}, "2026-12-07", None, do_bot)
    [alfa] = aplicar_pendencias(diretorio.empresas, None)
    assert alfa["links"] == {
        "linkedin": "https://www.linkedin.com/company/alfa",
        "vagas": "https://alfa.test/vagas",
    }
    assert alfa["fontes"]["links"]["fonte"] == FONTE_CURADORIA
    assert alfa["fontes"]["links_automaticos"]["fonte"] == FONTE_AUTOMATICA
    assert "links_nao_revisados" not in alfa["pendencias"]


# ---------------------------------------------------------------------------
# Descoberta de ponta a ponta
# ---------------------------------------------------------------------------


def _paginas() -> dict[str, Pagina]:
    return {
        "https://alfa.test": Pagina("https://alfa.test/", 200, RODAPE_COM_AGENCIA),
        "https://alfa.test/carreiras": Pagina("https://alfa.test/carreiras", 200, ""),
        "https://borabus.test": Pagina(
            "https://borabus.test/",
            200,
            '<a href="https://www.linkedin.com/company/borabus">in</a> CNPJ 22.333.444/0001-81',
        ),
        "https://fora.test": Pagina("https://fora.test/", 503, ""),
    }


def test_descobre_aprova_e_omite_campo_a_campo(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="ALFA SISTEMAS LTDA")
    cliente.cnpjs[CNPJ_B] = resposta_brasilapi(razao_social="VIACAO PROGRESSO LTDA")
    empresas = [
        empresa(1, "Alfa Sistemas", "https://alfa.test"),
        empresa(2, "Borabus", "https://borabus.test"),
        empresa(3, "Fora do ar", "https://fora.test"),
        empresa(4, "Sem site"),
    ]

    resultado = descobrir(
        empresas, [], [], Ignoradas(), cliente, "2026-12-07", _paginas().get, permitir_tudo(), lambda _: None
    )

    por_id = {e.id: e for e in resultado.entradas}
    assert por_id[1] == EntradaAutomatica(
        1,
        cnpj=CNPJ_A,
        linkedin="https://www.linkedin.com/company/alfa-sistemas",
        pagina_de_vagas="https://alfa.test/carreiras",
        verificado_em="2026-12-07",
    )
    assert por_id[2].linkedin == "https://www.linkedin.com/company/borabus"
    assert por_id[2].cnpj is None
    assert 3 not in por_id and 4 not in por_id
    assert resultado.novos == {"linkedin": 2, "cnpj": 1, "pagina_de_vagas": 1}
    borabus = next(d for d in resultado.descobertas if d.id == 2)
    assert "cnpj" in borabus.omitidos


def test_so_procura_o_que_falta_e_respeita_ignorados(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="ALFA SISTEMAS LTDA")
    humanas = [EntradaCuradoria(id=1, cnpj=CNPJ_A)]
    ignoradas = Ignoradas(campos=frozenset({("1", "pagina_de_vagas")}))

    resultado = descobrir(
        [empresa(1, "Alfa Sistemas", "https://alfa.test")],
        humanas,
        [],
        ignoradas,
        cliente,
        "2026-12-07",
        _paginas().get,
        permitir_tudo(),
        lambda _: None,
    )

    [alfa] = resultado.entradas
    assert alfa.campos() == {"linkedin": "https://www.linkedin.com/company/alfa-sistemas"}
    assert not cliente.chamadas


def test_cnpj_que_ja_pertence_a_outra_empresa_nao_e_aprovado(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="ALFA SISTEMAS LTDA")
    humanas = [EntradaCuradoria(id=9, cnpj=CNPJ_A)]
    resultado = descobrir(
        [empresa(1, "Alfa Sistemas", "https://alfa.test")],
        humanas,
        [],
        Ignoradas(),
        cliente,
        "2026-12-07",
        _paginas().get,
        permitir_tudo(),
        lambda _: None,
    )
    [alfa] = resultado.entradas
    assert alfa.cnpj is None


def test_robots_que_proibe_impede_a_varredura(cliente: ClienteFalso) -> None:
    resultado = descobrir(
        [empresa(1, "Alfa Sistemas", "https://alfa.test")],
        [],
        [],
        Ignoradas(),
        cliente,
        "2026-12-07",
        _paginas().get,
        Robots(lambda _: "User-agent: manguestack-curadoria\nDisallow: /\n"),
        lambda _: None,
    )
    assert resultado.entradas == []
    assert resultado.bloqueadas_por_robots == 1


def test_comando_grava_so_o_arquivo_do_bot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cliente: ClienteFalso
) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="ALFA SISTEMAS LTDA")
    monkeypatch.setattr(automatica, "ClienteRequests", lambda: cliente)
    monkeypatch.setattr(automatica, "ler_pagina", _paginas().get)
    monkeypatch.setattr(automatica, "_ler_robots", lambda _: None)
    monkeypatch.setattr("time.sleep", lambda _: None)
    empresas = tmp_path / "empresas.json"
    empresas.write_text(json.dumps([empresa(1, "Alfa Sistemas", "https://alfa.test")]), encoding="utf-8")
    humanas = tmp_path / "empresas.yaml"
    humanas.write_text("- id: 7\n  linkedin: https://www.linkedin.com/company/sete\n", encoding="utf-8")
    antes = humanas.read_text(encoding="utf-8")
    bot = tmp_path / "automatica.yaml"
    resumo = tmp_path / "resumo.md"

    codigo = automatica.main(
        [
            "--empresas", str(empresas),
            "--curadoria", str(humanas),
            "--automatica", str(bot),
            "--ignorar", str(tmp_path / "nao-existe.yaml"),
            "--resumo", str(resumo),
        ]
    )  # fmt: skip

    assert codigo == 0
    assert humanas.read_text(encoding="utf-8") == antes
    [alfa] = ler_automatica(bot)
    assert alfa.cnpj == CNPJ_A
    assert "Aprovados: 1 LinkedIn, 1 páginas de vagas, 1 CNPJs verificados" in resumo.read_text("utf-8")
