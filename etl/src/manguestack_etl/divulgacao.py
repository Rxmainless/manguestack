"""Visibilidade (Proposta 002, seção 8): imagens de compartilhamento e o post semanal.

Gera, a partir dos arquivos já publicados em `data/`:
- `data/og/<id>.png`: imagem 1200 x 627 de cada empresa, para o LinkedIn, o WhatsApp e buscadores;
- `data/og/novidades.png` e `data/og/padrao.png`: a imagem da semana e a do site;
- o texto do post semanal pronto para o LinkedIn, quando a semana tem novidades.

Sem serviço pago: Pillow desenha tudo. As fontes da marca são opcionais; sem elas, usa a fonte
embutida do Pillow.
"""

import argparse
import contextlib
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageFont

LARGURA, ALTURA = 1200, 627
FUNDO = (20, 28, 24)
SUPERFICIE = (28, 39, 34)
TEXTO = (241, 236, 226)
SECUNDARIO = (176, 186, 178)
VERDE = (31, 122, 90)
VERDE_CLARO = (91, 197, 150)
CREME = (250, 246, 239)
OURO = (242, 197, 102)
PASTA = "og"
SITE_PADRAO = "https://manguestack.pages.dev"
NOMES_NO_POST = 12

Fonte = ImageFont.FreeTypeFont | ImageFont.ImageFont


@dataclass(frozen=True, slots=True)
class Fontes:
    titulo: Path | None = None
    texto: Path | None = None

    def carregar(self, tamanho: int, titulo: bool = False) -> Fonte:
        arquivo = self.titulo if titulo else self.texto
        if arquivo and arquivo.is_file():
            fonte = ImageFont.truetype(str(arquivo), tamanho)
            with contextlib.suppress(OSError, ValueError):
                nomes = [n.decode() if isinstance(n, bytes) else str(n) for n in fonte.get_variation_names()]
                preferidos = ("ExtraBold", "Bold") if titulo else ("Regular", "Medium")
                for nome in preferidos:
                    if nome in nomes:
                        fonte.set_variation_by_name(nome)
                        break
            return fonte
        return ImageFont.load_default(tamanho)


# ---------------------------------------------------------------------------
# Desenho
# ---------------------------------------------------------------------------


def _curva(
    inicio: tuple[float, float], controle: tuple[float, float], fim: tuple[float, float]
) -> list[tuple[float, float]]:
    pontos = []
    for i in range(21):
        t = i / 20
        x = (1 - t) ** 2 * inicio[0] + 2 * (1 - t) * t * controle[0] + t**2 * fim[0]
        y = (1 - t) ** 2 * inicio[1] + 2 * (1 - t) * t * controle[1] + t**2 * fim[1]
        pontos.append((x, y))
    return pontos


def desenhar_simbolo(desenho: ImageDraw.ImageDraw, x: int, y: int, lado: int) -> None:
    """O símbolo da MangueStack (a ponte sobre a maré), a partir do favicon de 64 x 64."""
    e = lado / 64

    def p(px: float, py: float) -> tuple[float, float]:
        return (x + px * e, y + py * e)

    desenho.rounded_rectangle((x, y, x + lado, y + lado), radius=int(16 * e), fill=VERDE)
    largura = max(2, int(4 * e))
    desenho.line([p(10, 34), p(54, 34)], fill=CREME, width=largura)
    desenho.line(_curva(p(14, 34), p(23, 18), p(32, 34)), fill=CREME, width=largura, joint="curve")
    desenho.line(_curva(p(32, 34), p(41, 18), p(50, 34)), fill=CREME, width=largura, joint="curve")
    for px in (20, 32, 44):
        desenho.line([p(px, 34), p(px, 40)], fill=CREME, width=max(2, int(3 * e)))
    onda = _curva(p(12, 47), p(22, 41), p(32, 47)) + _curva(p(32, 47), p(42, 53), p(52, 47))
    desenho.line(onda, fill=OURO, width=max(2, int(3.5 * e)), joint="curve")


def _quebrar(texto: str, fonte: Fonte, largura: int, linhas: int) -> list[str]:
    palavras = texto.split()
    resultado: list[str] = []
    atual = ""
    for palavra in palavras:
        tentativa = f"{atual} {palavra}".strip()
        if fonte.getlength(tentativa) <= largura:
            atual = tentativa
            continue
        if atual:
            resultado.append(atual)
        atual = palavra
        if len(resultado) == linhas:
            break
    if atual and len(resultado) < linhas:
        resultado.append(atual)
    if len(resultado) == linhas and " ".join(resultado) != " ".join(palavras):
        ultima = resultado[-1]
        while ultima and fonte.getlength(f"{ultima}…") > largura:
            ultima = ultima[:-1]
        resultado[-1] = f"{ultima.rstrip()}…"
    return resultado


def _rodape(desenho: ImageDraw.ImageDraw, fontes: Fontes, site: str) -> None:
    desenho.rectangle((0, ALTURA - 96, LARGURA, ALTURA), fill=SUPERFICIE)
    desenhar_simbolo(desenho, 64, ALTURA - 80, 64)
    desenho.text((148, ALTURA - 76), "MangueStack", font=fontes.carregar(34, titulo=True), fill=TEXTO)
    desenho.text(
        (148, ALTURA - 36),
        "Todo o ecossistema de tecnologia do Recife",
        font=fontes.carregar(20),
        fill=SECUNDARIO,
    )
    endereco = site.removeprefix("https://")
    fonte = fontes.carregar(22)
    desenho.text(
        (LARGURA - 64 - fonte.getlength(endereco), ALTURA - 60), endereco, font=fonte, fill=VERDE_CLARO
    )


def _etiquetas(desenho: ImageDraw.ImageDraw, fontes: Fontes, x: int, y: int, rotulos: Sequence[str]) -> None:
    fonte = fontes.carregar(24)
    for rotulo in rotulos:
        largura = int(fonte.getlength(rotulo)) + 36
        desenho.rounded_rectangle(
            (x, y, x + largura, y + 44), radius=22, fill=SUPERFICIE, outline=VERDE_CLARO, width=2
        )
        desenho.text((x + 18, y + 9), rotulo, font=fonte, fill=VERDE_CLARO)
        x += largura + 14


def _milhar(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def _salvar(imagem: Image.Image, destino: Path) -> None:
    """PNG com paleta: as imagens são de cores chapadas, e o arquivo fica bem menor."""
    imagem.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(destino, optimize=True)


def _iniciais(nome: str) -> str:
    palavras = [p for p in nome.split() if p[:1].isalnum()]
    return "".join(p[0] for p in palavras[:2]).upper() or "?"


def imagem_da_empresa(empresa: Mapping[str, Any], dados: Path, fontes: Fontes, site: str) -> Image.Image:
    imagem = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    desenho = ImageDraw.Draw(imagem)
    caixa = (64, 72, 64 + 200, 72 + 200)
    logo = _abrir_logo(empresa, dados)
    if logo is not None:
        desenho.rounded_rectangle(caixa, radius=28, fill=CREME)
        logo.thumbnail((168, 168))
        imagem.paste(logo, (caixa[0] + (200 - logo.width) // 2, caixa[1] + (200 - logo.height) // 2), logo)
    else:
        desenho.rounded_rectangle(caixa, radius=28, fill=SUPERFICIE, outline=VERDE_CLARO, width=3)
        fonte = fontes.carregar(80, titulo=True)
        letras = _iniciais(str(empresa.get("nome", "")))
        desenho.text((caixa[0] + 100, caixa[1] + 100), letras, font=fonte, fill=VERDE_CLARO, anchor="mm")
    x = 304
    titulo = fontes.carregar(64, titulo=True)
    y = 72
    for linha in _quebrar(str(empresa.get("nome", "")), titulo, LARGURA - x - 64, 2):
        desenho.text((x, y), linha, font=titulo, fill=TEXTO)
        y += 76
    subtitulo = str(empresa.get("atividade") or empresa.get("area_principal") or "")
    texto = fontes.carregar(28)
    for linha in _quebrar(subtitulo, texto, LARGURA - x - 64, 2):
        desenho.text((x, y + 8), linha, font=texto, fill=SECUNDARIO)
        y += 38
    rotulos = []
    if empresa.get("origem") == "registro":
        rotulos.append("Registro oficial")
    if (empresa.get("verificacao") or {}).get("situacao") == "ATIVA":
        rotulos.append("Verificada")
    if (empresa.get("links") or {}).get("vagas"):
        rotulos.append("Página de vagas")
    topo_das_etiquetas = max(y + 40, 312)
    _etiquetas(desenho, fontes, x, topo_das_etiquetas, rotulos)
    convite = "Veja o perfil: o que a empresa faz, links oficiais e a fonte de cada dado"
    fonte = fontes.carregar(26)
    for indice, linha in enumerate(_quebrar(convite, fonte, LARGURA - 128, 2)):
        desenho.text((64, 440 + indice * 34), linha, font=fonte, fill=SECUNDARIO)
    _rodape(desenho, fontes, site)
    return imagem


def _abrir_logo(empresa: Mapping[str, Any], dados: Path) -> Image.Image | None:
    caminho = str(empresa.get("logo") or "")
    if not caminho.startswith("/data/"):
        return None
    arquivo = dados / caminho.removeprefix("/data/")
    try:
        with Image.open(arquivo) as original:
            return original.convert("RGBA")
    except OSError:
        return None


def imagem_da_semana(semana: Mapping[str, Any] | None, total: int, fontes: Fontes, site: str) -> Image.Image:
    imagem = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    desenho = ImageDraw.Draw(imagem)
    desenho.text((64, 64), "O que há de novo", font=fontes.carregar(68, titulo=True), fill=TEXTO)
    data = str(semana["data"]) if semana else datetime.now(UTC).date().isoformat()
    dia = "/".join(reversed(data.split("-")))
    desenho.text((64, 150), f"Semana de {dia}", font=fontes.carregar(30), fill=SECUNDARIO)
    numeros = numeros_da_semana(semana) if semana else []
    numeros = numeros[:3] or [(_milhar(total), "empresas de tecnologia do Recife")]
    x = 64
    largura = (LARGURA - 128 - 2 * 24) // 3
    for valor, rotulo in numeros:
        desenho.rounded_rectangle((x, 230, x + largura, 420), radius=24, fill=SUPERFICIE)
        desenho.text((x + 28, 250), valor, font=fontes.carregar(72, titulo=True), fill=VERDE_CLARO)
        fonte = fontes.carregar(24)
        for indice, linha in enumerate(_quebrar(rotulo, fonte, largura - 56, 2)):
            desenho.text((x + 28, 348 + indice * 32), linha, font=fonte, fill=SECUNDARIO)
        x += largura + 24
    _rodape(desenho, fontes, site)
    return imagem


def imagem_do_site(total: int, fontes: Fontes, site: str) -> Image.Image:
    imagem = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    desenho = ImageDraw.Draw(imagem)
    desenhar_simbolo(desenho, 64, 72, 160)
    titulo = fontes.carregar(72, titulo=True)
    desenho.text((260, 92), "MangueStack", font=titulo, fill=TEXTO)
    texto = fontes.carregar(34)
    linhas = _quebrar(
        f"{_milhar(total)} empresas de tecnologia do Recife, com fonte e data em cada informação",
        texto,
        LARGURA - 128,
        3,
    )
    for indice, linha in enumerate(linhas):
        desenho.text((64, 300 + indice * 46), linha, font=texto, fill=SECUNDARIO)
    _rodape(desenho, fontes, site)
    return imagem


# ---------------------------------------------------------------------------
# Post semanal
# ---------------------------------------------------------------------------


def numeros_da_semana(semana: Mapping[str, Any]) -> list[tuple[str, str]]:
    def conta(campo: str) -> int:
        valor = semana.get(campo, 0)
        return len(valor) if isinstance(valor, list) else int(valor or 0)

    candidatos = [
        (
            conta("registradas"),
            "empresa registrada chegou ao diretório",
            "empresas registradas chegaram ao diretório",
        ),
        (conta("chegaram"), "empresa chegou pelo Porto Digital", "empresas chegaram pelo Porto Digital"),
        (conta("vagas"), "nova página de vagas", "novas páginas de vagas"),
        (conta("linkedin"), "empresa agora com LinkedIn", "empresas agora com LinkedIn"),
        (
            conta("verificadas"),
            "empresa ganhou o selo de verificada",
            "empresas ganharam o selo de verificada",
        ),
    ]
    return [(f"+{n}", um if n == 1 else varios) for n, um, varios in candidatos if n > 0]


def _nomes(lista: Any) -> list[str]:
    return (
        [str(c["nome"]) for c in lista if isinstance(c, Mapping) and c.get("nome")]
        if isinstance(lista, list)
        else []
    )


def post_da_semana(semana: Mapping[str, Any], total: int, site: str) -> str:
    """Texto pronto para o LinkedIn. Cita só empresas (nunca pessoas) e só boas notícias."""
    campanha = urlencode({"utm_source": "linkedin", "utm_campaign": f"semana-{semana['data']}"})
    linhas = ["O que há de novo no MangueStack esta semana:", ""]
    for valor, rotulo in numeros_da_semana(semana):
        linhas.append(f"• {valor} {rotulo}")
    vagas = _nomes(semana.get("vagas"))
    if vagas:
        linhas += [
            "",
            "Novas páginas de vagas: "
            + ", ".join(vagas[:NOMES_NO_POST])
            + ("…" if len(vagas) > NOMES_NO_POST else ""),
        ]
    linhas += [
        "",
        f"São {_milhar(total)} empresas de tecnologia do Recife num só lugar, "
        "com a fonte e a data de cada informação.",
        f"{site}/novidades?{campanha}",
    ]
    marcar = []
    for campo in ("chegaram", "verificadas", "vagas", "linkedin"):
        for nome in _nomes(semana.get(campo)):
            if nome not in marcar:
                marcar.append(nome)
    texto = "\n".join(linhas)
    if marcar:
        texto += (
            "\n\n---\nPáginas de empresa para marcar no LinkedIn (só empresas, nunca pessoas):\n"
            + "\n".join(f"- {nome}" for nome in marcar[:30])
        )
    return texto + "\n"


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


def gerar(dados: Path, fontes: Fontes, site: str, hoje: str) -> tuple[int, str | None]:
    empresas: list[dict[str, Any]] = json.loads((dados / "empresas.json").read_text(encoding="utf-8"))
    novidades_arquivo = dados / "novidades.json"
    historico: list[dict[str, Any]] = (
        json.loads(novidades_arquivo.read_text(encoding="utf-8")) if novidades_arquivo.is_file() else []
    )
    pasta = dados / PASTA
    pasta.mkdir(parents=True, exist_ok=True)
    for empresa in empresas:
        nome = f"{empresa['id']}.png"
        _salvar(imagem_da_empresa(empresa, dados, fontes, site), pasta / nome)
    semana = historico[0] if historico and historico[0].get("data") == hoje else None
    _salvar(
        imagem_da_semana(historico[0] if historico else None, len(empresas), fontes, site),
        pasta / "novidades.png",
    )
    _salvar(imagem_do_site(len(empresas), fontes, site), pasta / "padrao.png")
    post = post_da_semana(semana, len(empresas), site) if semana else None
    return len(empresas), post


def main(argv: Sequence[str] | None = None) -> int:
    argumentos = _argumentos().parse_args(argv)
    fontes = Fontes(argumentos.fonte_titulo, argumentos.fonte_texto)
    hoje = datetime.now(UTC).date().isoformat()
    try:
        total, post = gerar(argumentos.dados, fontes, argumentos.site.rstrip("/"), hoje)
    except (OSError, ValueError, KeyError) as erro:
        print(f"Não foi possível gerar as imagens de compartilhamento: {erro}", file=sys.stderr)
        return 1
    print(f"{total} imagens de empresas geradas em {argumentos.dados / PASTA}.")
    if argumentos.post:
        argumentos.post.write_text(post or "", encoding="utf-8")
    print("Post da semana pronto." if post else "Sem novidades nesta publicação: nenhum post.")
    return 0


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manguestack-divulgar")
    parser.add_argument("--dados", type=Path, default=Path("../web/public/data"))
    parser.add_argument("--site", default=SITE_PADRAO)
    parser.add_argument("--fonte-titulo", type=Path, default=None)
    parser.add_argument("--fonte-texto", type=Path, default=None)
    parser.add_argument("--post", type=Path, default=None)
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
