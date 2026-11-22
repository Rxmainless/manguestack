from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

from manguestack_etl.curadoria import EntradaCuradoria
from manguestack_etl.logos import (
    CAMINHO_PUBLICO,
    LADO_MAXIMO,
    escrever_logos,
    otimizar_logos,
    reduzir_logo,
)
from manguestack_etl.pipeline import executar, resumo

from .conftest import ClienteFalso, embarcada_bruta
from .test_pipeline import HOJE, ler


def png(largura: int, altura: int) -> bytes:
    saida = BytesIO()
    Image.new("RGBA", (largura, altura), (31, 122, 90, 255)).save(saida, format="PNG")
    return saida.getvalue()


def test_reduz_logo_grande_para_webp_pequeno() -> None:
    original = png(3400, 1200)
    reduzido = reduzir_logo(original)
    assert reduzido is not None
    assert reduzido[:4] == b"RIFF" and reduzido[8:12] == b"WEBP"
    assert len(reduzido) < len(original)
    with Image.open(BytesIO(reduzido)) as imagem:
        assert max(imagem.size) == LADO_MAXIMO
        assert abs(imagem.size[0] / imagem.size[1] - 3400 / 1200) < 0.05


def test_logo_pequeno_nao_e_ampliado() -> None:
    reduzido = reduzir_logo(png(40, 20))
    assert reduzido is not None
    with Image.open(BytesIO(reduzido)) as imagem:
        assert imagem.size == (40, 20)


def test_recusa_arquivo_que_nao_e_imagem() -> None:
    assert reduzir_logo(b"<html>erro</html>") is None
    assert reduzir_logo(b"") is None


def test_otimiza_logos_e_marca_falhas() -> None:
    empresas: list[dict[str, Any]] = [
        {"id": 1, "logo": "https://logos.test/um.png"},
        {"id": 2, "logo": "https://logos.test/quebrado.png"},
        {"id": 3, "logo": None},
        {"id": "md-001", "logo": "http://inseguro.test/x.png"},
    ]
    respostas = {"https://logos.test/um.png": png(500, 500), "https://logos.test/quebrado.png": b"nada"}
    resultado = otimizar_logos(empresas, respostas.get)

    um, dois, tres, quatro = resultado.empresas
    assert um["logo"] == f"{CAMINHO_PUBLICO}1.webp"
    assert dois["logo"] is None
    assert tres["logo"] is None
    assert quatro["logo"] == "http://inseguro.test/x.png"
    assert set(resultado.arquivos) == {"1.webp"}
    assert resultado.falhas == 1


def test_escreve_logos_e_remove_os_que_sairam(tmp_path: Path) -> None:
    pasta = tmp_path / "logos"
    pasta.mkdir()
    (pasta / "antigo.webp").write_bytes(b"x")
    escrever_logos(tmp_path, {"1.webp": b"novo"})
    assert sorted(p.name for p in pasta.iterdir()) == ["1.webp"]
    assert (pasta / "1.webp").read_bytes() == b"novo"


def test_pipeline_publica_logos_locais(cliente_completo: ClienteFalso, tmp_path: Path) -> None:
    cliente_completo.embarcadas = [embarcada_bruta(id=1, logo="logo_um.png"), embarcada_bruta(id=2, logo="")]
    conteudo = png(800, 400)

    publicacao = executar(
        tmp_path,
        None,
        "chave",
        cliente_completo,
        HOJE,
        [EntradaCuradoria(id=2, site="https://dois.test")],
        lambda _: None,
        None,
        lambda empresas: otimizar_logos(empresas, lambda _url: conteudo),
    )

    empresas = ler(tmp_path, "empresas.json")
    assert isinstance(empresas, list)
    assert empresas[0]["logo"] == f"{CAMINHO_PUBLICO}1.webp"
    assert empresas[1]["logo"] is None
    assert (tmp_path / "logos" / "1.webp").is_file()
    assert "1 logos otimizados, 0 não puderam ser baixados" in "\n".join(resumo(publicacao, tmp_path))
