import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from manguestack_etl import config
from manguestack_etl import sugestoes as sugestoes_mod
from manguestack_etl.curadoria import validar_curadoria
from manguestack_etl.erros import ErroCuradoria
from manguestack_etl.sugestoes import (
    AvaliacaoCnpj,
    Pagina,
    Sugestao,
    avaliar_cnpj,
    extrair_sinais,
    ler_ignoradas,
    nomes_conferem,
    relatorio_das_sugestoes,
    separar,
    sugerir,
    yaml_das_sugestoes,
)

from .conftest import ClienteFalso, resposta_brasilapi

CNPJ_A = "11222333000181"
CNPJ_B = "22333444000181"

HTML_COMPLETO = """
<a href="https://br.linkedin.com/company/empresa-a/?trk=x">LinkedIn</a>
<a href="https://www.linkedin.com/in/pessoa-ficticia">Fundadora</a>
<a href="/trabalhe-conosco/">Trabalhe conosco</a>
<a href="https://empresa-a.gupy.io/">Vagas</a>
<a href="https://www.linkedin.com/company/empresa-a/jobs/">Vagas no LinkedIn</a>
<link href="/wp-content/plugins/joinchat-btn.min.css?ver=1">
<footer>Empresa A Tecnologia Ltda · CNPJ 11.222.333/0001-81</footer>
<p>nota 12.439999580383 · 11.222.333/0001-82</p>
"""


def empresa(id_: int, nome: str, site: str | None = None) -> dict[str, Any]:
    return {"id": id_, "nome": nome, "links": {"site": site} if site else {}}


def test_extrai_linkedin_vagas_e_cnpj_do_site_oficial() -> None:
    sinais = extrair_sinais(HTML_COMPLETO, "https://empresa-a.com.br/")
    assert sinais.linkedin == ("https://www.linkedin.com/company/empresa-a",)
    assert sinais.vagas[0] == "https://empresa-a.gupy.io/"
    assert "https://empresa-a.com.br/trabalhe-conosco/" in sinais.vagas
    assert all("linkedin" not in v and ".css" not in v for v in sinais.vagas)
    assert sinais.cnpjs == (CNPJ_A,)


def test_site_sem_sinais() -> None:
    sinais = extrair_sinais("<p>Bem-vindo</p>", "https://vazio.test")
    assert sinais.linkedin == sinais.vagas == sinais.cnpjs == ()


def test_recusa_mei_e_empresario_individual_sem_guardar_o_nome() -> None:
    mei = avaliar_cnpj(CNPJ_A, resposta_brasilapi(opcao_pelo_mei=True), "Empresa A")
    individual = avaliar_cnpj(
        CNPJ_A, resposta_brasilapi(natureza_juridica="Empresário (Individual)"), "Empresa A"
    )
    for avaliacao in (mei, individual):
        assert not avaliacao.aceito
        assert "pessoa física" in avaliacao.motivo
        assert avaliacao.razao_social is None


def test_recusa_cnpj_que_nao_esta_ativo() -> None:
    avaliacao = avaliar_cnpj(CNPJ_A, resposta_brasilapi(descricao_situacao_cadastral="BAIXADA"), "Empresa A")
    assert not avaliacao.aceito
    assert "baixada" in avaliacao.motivo


def test_aceita_empresa_ativa_e_compara_o_nome() -> None:
    confere = avaliar_cnpj(
        CNPJ_A, resposta_brasilapi(razao_social="EMPRESA A TECNOLOGIA LTDA"), "Empresa A Digital"
    )
    diferente = avaliar_cnpj(CNPJ_A, resposta_brasilapi(razao_social="VIACAO PROGRESSO LTDA"), "Borabus")
    assert confere.aceito and confere.nome_confere
    assert diferente.aceito and not diferente.nome_confere


def test_palavras_genericas_nao_contam_como_nome_igual() -> None:
    assert not nomes_conferem("Alfa Tecnologia Ltda", "BETA TECNOLOGIA LTDA")
    assert nomes_conferem("FSBR Fábrica de software", "FSBR FABRICA DE SOFTWARE DO BRASIL LTDA")


def test_sugere_so_quem_falta_e_ordena_pelos_dados_encontrados(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="EMPRESA A TECNOLOGIA LTDA")
    cliente.cnpjs[CNPJ_B] = resposta_brasilapi(opcao_pelo_mei=True, razao_social="Pessoa Fictícia")
    paginas = {
        "https://empresa-a.com.br": Pagina("https://empresa-a.com.br/", 200, HTML_COMPLETO),
        "https://empresa-a.gupy.io/": Pagina("https://empresa-a.gupy.io/", 200, ""),
        "https://b.test": Pagina("https://b.test/", 200, "CNPJ 22.333.444/0001-81"),
        "https://c.test": Pagina("https://c.test/", 200, '<a href="https://linkedin.com/company/c">in</a>'),
        "https://curada.test": Pagina("https://curada.test/", 200, HTML_COMPLETO),
    }
    empresas = [
        empresa(1, "Empresa A", "https://empresa-a.com.br"),
        empresa(2, "B", "https://b.test"),
        empresa(3, "C", "https://c.test"),
        empresa(4, "Fora do ar", "https://fora.test"),
        empresa(5, "Sem site"),
        empresa(6, "Já curada", "https://curada.test"),
    ]
    pausas: list[float] = []

    sugestoes = sugerir(empresas, {"6"}, 10, cliente, paginas.get, pausas.append)

    assert [s.id for s in sugestoes] == [1, 3]
    primeira = sugestoes[0]
    assert primeira.cnpj is not None and primeira.cnpj.nome_confere
    assert primeira.vagas == "https://empresa-a.gupy.io/" and primeira.vagas_responde
    assert primeira.linkedin == "https://www.linkedin.com/company/empresa-a"
    assert all(s.id != 6 for s in sugestoes)
    assert pausas == [config.INTERVALO_BRASILAPI]


def test_respeita_o_tamanho_do_lote(cliente: ClienteFalso) -> None:
    paginas = {
        f"https://{i}.test": Pagina(
            f"https://{i}.test/", 200, f'<a href="https://linkedin.com/company/e{i}">in</a>'
        )
        for i in range(5)
    }
    empresas = [empresa(i, f"Empresa {i}", f"https://{i}.test") for i in range(5)]
    assert len(sugerir(empresas, set(), 2, cliente, paginas.get, lambda _: None)) == 2


def test_yaml_sugerido_passa_nas_regras_da_curadoria(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="EMPRESA A TECNOLOGIA LTDA")
    paginas = {
        "https://empresa-a.com.br": Pagina("https://empresa-a.com.br/", 200, HTML_COMPLETO),
        "https://empresa-a.gupy.io/": Pagina("https://empresa-a.gupy.io/", 200, ""),
    }
    sugestoes = sugerir(
        [empresa(1, "Empresa A", "https://empresa-a.com.br")], set(), 5, cliente, paginas.get, lambda _: None
    )
    texto = yaml_das_sugestoes(sugestoes)
    [entrada] = validar_curadoria(yaml.safe_load(texto))
    assert entrada.id == 1
    assert entrada.cnpj == CNPJ_A
    assert entrada.pagina_de_vagas == "https://empresa-a.gupy.io/"


def test_relatorio_aponta_o_que_conferir_sem_nome_de_pessoa(cliente: ClienteFalso) -> None:
    cliente.cnpjs[CNPJ_B] = resposta_brasilapi(opcao_pelo_mei=True, razao_social="Pessoa Fictícia")
    html = (
        "CNPJ 22.333.444/0001-81 "
        '<a href="https://linkedin.com/company/um">a</a><a href="https://linkedin.com/company/dois">b</a>'
    )
    paginas = {"https://b.test": Pagina("https://b.test/", 200, html)}
    sugestoes = sugerir([empresa(2, "B", "https://b.test")], set(), 5, cliente, paginas.get, lambda _: None)
    relatorio = relatorio_das_sugestoes(sugestoes, "2026-11-22")
    assert "pessoa física" in relatorio
    assert "mais de um LinkedIn" in relatorio
    assert "Pessoa Fictícia" not in relatorio
    assert yaml_das_sugestoes(sugestoes) == ""


def _avaliada(id_: int, nome: str, cnpj: str, *, confere: bool = True, **campos: Any) -> Sugestao:
    avaliacao = AvaliacaoCnpj(cnpj, True, "ativa", nome.upper(), confere)
    return Sugestao(id=id_, nome=nome, site="https://x.test", site_responde=True, cnpj=avaliacao, **campos)


CURADORIA = """# comentário que precisa ficar
- id: 10
  cnpj: "11.222.333/0001-81"
  linkedin: https://www.linkedin.com/company/dez
"""


def test_separa_prontas_das_que_precisam_de_revisao() -> None:
    pronta = _avaliada(1, "Alfa", CNPJ_B, linkedin="https://www.linkedin.com/company/alfa")
    nome_diferente = _avaliada(2, "Beta", "33444555000181", confere=False)
    dois_linkedins = _avaliada(
        3, "Gama", "44555666000181", linkedin_opcoes=("https://a.test", "https://b.test")
    )

    separacao = separar(CURADORIA, [dois_linkedins, nome_diferente, pronta])

    assert [s.id for s in separacao.prontas] == [1]
    assert [s.id for s in separacao.revisar] == [2, 3]
    assert separacao.curadoria.startswith(CURADORIA.rstrip())
    assert [e.id for e in validar_curadoria(yaml.safe_load(separacao.curadoria))] == [10, 1]
    assert [e.id for e in validar_curadoria(yaml.safe_load(separacao.com_revisao))] == [10, 1, 2, 3]


def test_pronta_que_quebra_a_curadoria_vai_para_revisao_com_o_motivo() -> None:
    cnpj_repetido = _avaliada(1, "Alfa", CNPJ_A)
    vagas_sem_https = _avaliada(2, "Beta", CNPJ_B, vagas="http://beta.test/vagas", vagas_responde=True)

    separacao = separar(CURADORIA, [cnpj_repetido, vagas_sem_https])

    assert separacao.prontas == []
    assert separacao.curadoria == CURADORIA
    assert separacao.com_revisao == CURADORIA
    for s in separacao.revisar:
        assert any("não passou nas regras" in a for a in s.conferir)


def test_sem_sugestoes_nada_muda() -> None:
    separacao = separar(CURADORIA, [])
    assert separacao.curadoria == separacao.com_revisao == CURADORIA


def test_le_os_ids_ignorados(tmp_path: Path) -> None:
    arquivo = tmp_path / "ignorar.yaml"
    assert ler_ignoradas(arquivo) == set()
    arquivo.write_text("[]\n", encoding="utf-8")
    assert ler_ignoradas(arquivo) == set()
    arquivo.write_text("- 12\n- md-001\n", encoding="utf-8")
    assert ler_ignoradas(arquivo) == {"12", "md-001"}
    arquivo.write_text("- id: 12\n", encoding="utf-8")
    with pytest.raises(ErroCuradoria):
        ler_ignoradas(arquivo)


def test_aplicar_grava_prontas_e_prepara_o_pr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cliente: ClienteFalso
) -> None:
    cliente.cnpjs[CNPJ_A] = resposta_brasilapi(razao_social="EMPRESA A TECNOLOGIA LTDA")
    cliente.cnpjs[CNPJ_B] = resposta_brasilapi(razao_social="VIACAO PROGRESSO LTDA")
    paginas = {
        "https://empresa-a.com.br": Pagina("https://empresa-a.com.br/", 200, HTML_COMPLETO),
        "https://empresa-a.gupy.io/": Pagina("https://empresa-a.gupy.io/", 200, ""),
        "https://b.test": Pagina("https://b.test/", 200, "CNPJ 22.333.444/0001-81"),
        "https://ignorada.test": Pagina("https://ignorada.test/", 200, HTML_COMPLETO),
    }
    monkeypatch.setattr(sugestoes_mod, "ler_pagina", paginas.get)
    monkeypatch.setattr(sugestoes_mod, "ClienteRequests", lambda: cliente)
    monkeypatch.setattr("time.sleep", lambda _: None)
    empresas = tmp_path / "empresas.json"
    empresas.write_text(
        json.dumps(
            [
                empresa(1, "Empresa A", "https://empresa-a.com.br"),
                empresa(2, "Borabus", "https://b.test"),
                empresa(3, "Ignorada", "https://ignorada.test"),
            ]
        ),
        encoding="utf-8",
    )
    curadoria = tmp_path / "curadoria.yaml"
    curadoria.write_text("- id: 9\n  linkedin: https://www.linkedin.com/company/nove\n", encoding="utf-8")
    ignorar = tmp_path / "ignorar.yaml"
    ignorar.write_text("- 3\n", encoding="utf-8")
    saida = tmp_path / "saida"

    codigo = sugestoes_mod.main(
        [
            "--empresas", str(empresas),
            "--curadoria", str(curadoria),
            "--ignorar", str(ignorar),
            "--saida", str(saida),
            "--aplicar",
        ]
    )  # fmt: skip

    assert codigo == 0
    assert [e.id for e in validar_curadoria(yaml.safe_load(curadoria.read_text("utf-8")))] == [9, 1]
    revisao = validar_curadoria(yaml.safe_load((saida / "empresas-com-revisao.yaml").read_text("utf-8")))
    assert [e.id for e in revisao] == [9, 1, 2]
    relatorio = (saida / "sugestoes.md").read_text("utf-8")
    assert "Borabus" in relatorio and "Empresa A" not in relatorio
    assert "**1** empresas incluídas" in (saida / "resumo.md").read_text("utf-8")
