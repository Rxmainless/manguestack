import json
from pathlib import Path

from PIL import Image

from manguestack_etl import divulgacao
from manguestack_etl.divulgacao import ALTURA, LARGURA, Fontes, gerar, numeros_da_semana, post_da_semana

HOJE = "2026-12-07"
SITE = "https://manguestack.pages.dev"


def semana(**campos: object) -> dict[str, object]:
    base: dict[str, object] = {
        "data": HOJE,
        "chegaram": [],
        "registradas": 0,
        "verificadas": [],
        "vagas": [],
        "linkedin": [],
        "sairam_empresas": 0,
        "sairam_links": 0,
    }
    return {**base, **campos}


def test_numeros_no_singular_e_no_plural() -> None:
    assert numeros_da_semana(
        semana(registradas=1, vagas=[{"id": 1, "nome": "A"}, {"id": 2, "nome": "B"}])
    ) == [
        ("+1", "empresa registrada chegou ao diretório"),
        ("+2", "novas páginas de vagas"),
    ]


def test_post_cita_so_empresas_e_tem_link_de_campanha() -> None:
    texto = post_da_semana(
        semana(registradas=150, vagas=[{"id": 1, "nome": "Alfa"}], chegaram=[{"id": 2, "nome": "Beta"}]),
        1780,
        SITE,
    )
    assert "+150 empresas registradas chegaram ao diretório" in texto
    assert "Novas páginas de vagas: Alfa" in texto
    assert "1.780 empresas de tecnologia do Recife" in texto
    assert f"{SITE}/novidades?utm_source=linkedin&utm_campaign=semana-{HOJE}" in texto
    assert "só empresas, nunca pessoas" in texto
    assert "- Alfa" in texto and "- Beta" in texto


def test_gera_imagens_de_todas_as_empresas_e_o_post_da_semana(tmp_path: Path) -> None:
    dados = tmp_path / "data"
    dados.mkdir()
    empresas = [
        {"id": 1, "nome": "Alfa Sistemas", "area_principal": "Consultoria", "links": {}, "verificacao": None},
        {
            "id": "rg-0001",
            "nome": "Nuvem Beta com um nome bem comprido para testar a quebra de linha do título",
            "area_principal": "Dados e Internet",
            "atividade": "Tratamento de dados",
            "origem": "registro",
            "links": {"vagas": "https://beta.test/vagas"},
            "verificacao": {"situacao": "ATIVA"},
        },
    ]
    (dados / "empresas.json").write_text(json.dumps(empresas), encoding="utf-8")
    (dados / "novidades.json").write_text(json.dumps([semana(registradas=1)]), encoding="utf-8")

    total, post = gerar(dados, Fontes(), SITE, HOJE)

    assert total == 2
    for nome in ("1.png", "rg-0001.png", "novidades.png", "padrao.png"):
        with Image.open(dados / divulgacao.PASTA / nome) as imagem:
            assert imagem.size == (LARGURA, ALTURA)
    assert post is not None and "+1 empresa registrada" in post


def test_sem_novidade_hoje_nao_ha_post(tmp_path: Path) -> None:
    dados = tmp_path / "data"
    dados.mkdir()
    (dados / "empresas.json").write_text("[]", encoding="utf-8")
    (dados / "novidades.json").write_text(
        json.dumps([semana(data="2026-11-30", registradas=3)]), encoding="utf-8"
    )
    _, post = gerar(dados, Fontes(), SITE, HOJE)
    assert post is None
