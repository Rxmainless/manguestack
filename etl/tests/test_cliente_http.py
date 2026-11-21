import io
from collections.abc import Mapping

import pytest
import requests
from requests.adapters import BaseAdapter

from manguestack_etl.cliente_http import ClienteRequests
from manguestack_etl.erros import ErroFonte


class AdaptadorFalso(BaseAdapter):
    def __init__(self, status: int, conteudo: bytes) -> None:
        super().__init__()
        self.status = status
        self.conteudo = conteudo

    def send(
        self,
        request: requests.PreparedRequest,
        stream: bool = False,
        timeout: float | tuple[float, float] | tuple[float, None] | None = None,
        verify: bool | str = True,
        cert: bytes | str | tuple[bytes | str, bytes | str] | None = None,
        proxies: Mapping[str, str] | None = None,
    ) -> requests.Response:
        resposta = requests.Response()
        resposta.status_code = self.status
        resposta.raw = io.BytesIO(self.conteudo)
        resposta.url = request.url or ""
        resposta.request = request
        return resposta

    def close(self) -> None:
        pass


def cliente_com(status: int, conteudo: bytes) -> ClienteRequests:
    sessao = requests.Session()
    sessao.mount("https://", AdaptadorFalso(status, conteudo))
    return ClienteRequests(sessao)


def test_abrir_texto_le_o_arquivo_inteiro_e_remove_bom() -> None:
    conteudo = "\ufeffcnpj;cnae\n1;6201501\n2;6202300\n".encode()
    with cliente_com(200, conteudo).abrir_texto("https://exemplo.test/a.csv") as texto:
        assert texto.read().splitlines() == ["cnpj;cnae", "1;6201501", "2;6202300"]


def test_abrir_texto_converte_erro_http_em_erro_de_fonte() -> None:
    with (
        pytest.raises(ErroFonte, match=r"exemplo\.test"),
        cliente_com(503, b"").abrir_texto("https://exemplo.test/a.csv"),
    ):
        pass


def test_abrir_texto_converte_erro_de_leitura_em_erro_de_fonte() -> None:
    with (
        pytest.raises(ErroFonte),
        cliente_com(200, b"\xff\xfe\xfa").abrir_texto("https://exemplo.test/a.csv") as texto,
    ):
        texto.read()


def test_obter_devolve_json_e_cabecalhos() -> None:
    resposta = cliente_com(200, b'{"ok": true}').obter("https://exemplo.test/api", {"a": 1})
    assert resposta.corpo == {"ok": True}
    assert isinstance(resposta.cabecalhos, Mapping)


def test_obter_converte_json_invalido_em_erro_de_fonte() -> None:
    with pytest.raises(ErroFonte):
        cliente_com(200, b"<html>").obter("https://exemplo.test/api", {})
