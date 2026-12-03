from pathlib import Path
from typing import Any

from manguestack_etl.novidades import LIMITE_DE_ENTRADAS, acumular, calcular, ler_historico
from manguestack_etl.privacidade import verificar_publicacao

HOJE = "2026-12-07"


def empresa(
    id_: Any, nome: str, origem: str = "porto-digital", verificada: bool = False, **links: str
) -> dict[str, Any]:
    return {
        "id": id_,
        "nome": nome,
        "origem": origem,
        "links": dict(links),
        "verificacao": {"situacao": "ATIVA"} if verificada else None,
    }


def test_conta_o_que_mudou_e_cita_so_boas_noticias() -> None:
    antes = [
        empresa(1, "Alfa"),
        empresa(2, "Beta", vagas="https://beta.test/vagas"),
        empresa(3, "Gama"),
        empresa("rg-0001", "Delta", "registro", verificada=True),
    ]
    depois = [
        empresa(1, "Alfa", verificada=True, linkedin="https://www.linkedin.com/company/alfa"),
        empresa(2, "Beta"),
        empresa(4, "Épsilon", vagas="https://epsilon.test/vagas"),
        empresa("rg-0001", "Delta", "registro", verificada=True),
        empresa("rg-0002", "Zeta", "registro", verificada=True),
        empresa("rg-0003", "Eta", "registro", verificada=True),
    ]

    semana = calcular(antes, depois, HOJE)

    assert semana is not None
    assert semana["chegaram"] == [{"id": 4, "nome": "Épsilon"}]
    assert semana["registradas"] == 2
    assert semana["verificadas"] == [{"id": 1, "nome": "Alfa"}]
    assert semana["linkedin"] == [{"id": 1, "nome": "Alfa"}]
    assert semana["vagas"] == []
    assert semana["sairam_empresas"] == 1
    assert semana["sairam_links"] == 1
    assert "Gama" not in repr(semana) and "Beta" not in repr(semana)
    verificar_publicacao({"novidades.json": [semana]})


def test_empresa_que_pediu_para_nao_ser_citada_fica_sem_nome() -> None:
    antes = [empresa(1, "Alfa")]
    depois = [empresa(1, "Alfa", verificada=True), empresa(2, "Beta")]
    semana = calcular(antes, depois, HOJE, {"1", "2"})
    assert semana is None or ("Alfa" not in repr(semana) and "Beta" not in repr(semana))


def test_semana_sem_mudanca_nao_gera_entrada() -> None:
    lista = [empresa(1, "Alfa")]
    assert calcular(lista, lista, HOJE) is None
    assert acumular([{"data": "2026-11-30"}], None) == [{"data": "2026-11-30"}]


def test_registradas_nunca_sao_citadas_pelo_nome_ao_chegar() -> None:
    semana = calcular(
        [empresa(1, "Alfa")], [empresa(1, "Alfa"), empresa("rg-0001", "Delta", "registro")], HOJE
    )
    assert semana is not None
    assert semana["registradas"] == 1
    assert "Delta" not in repr(semana)


def test_nova_semana_vai_para_o_topo_e_mesmo_dia_soma() -> None:
    primeira = calcular([empresa(1, "Alfa")], [empresa(1, "Alfa"), empresa(2, "Beta")], HOJE)
    segunda = calcular(
        [empresa(1, "Alfa"), empresa(2, "Beta")],
        [empresa(1, "Alfa"), empresa(2, "Beta"), empresa(3, "Gama"), empresa("rg-0001", "D", "registro")],
        HOJE,
    )
    historico = acumular([{"data": "2026-11-30", "chegaram": [], "registradas": 5}], primeira)
    historico = acumular(historico, segunda)
    assert [e["data"] for e in historico] == [HOJE, "2026-11-30"]
    assert [c["nome"] for c in historico[0]["chegaram"]] == ["Beta", "Gama"]
    assert historico[0]["registradas"] == 1


def test_historico_tem_limite() -> None:
    historico = [{"data": f"2020-01-{i:02d}"} for i in range(1, 29)] * 4
    semana = {"data": HOJE, "registradas": 1, "sairam_empresas": 0, "sairam_links": 0}
    semana |= {campo: [] for campo in ("chegaram", "verificadas", "vagas", "linkedin")}
    assert len(acumular(historico, semana)) == LIMITE_DE_ENTRADAS


def test_le_historico_publicado_com_tolerancia(tmp_path: Path) -> None:
    arquivo = tmp_path / "novidades.json"
    assert ler_historico(None) == []
    assert ler_historico(arquivo) == []
    arquivo.write_text('[{"data": "2026-11-30"}, {"sem": "data"}, 3]', encoding="utf-8")
    assert ler_historico(arquivo) == [{"data": "2026-11-30"}]
    arquivo.write_text("quebrado", encoding="utf-8")
    assert ler_historico(arquivo) == []
