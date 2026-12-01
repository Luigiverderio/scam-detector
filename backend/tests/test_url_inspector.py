import asyncio
from unittest.mock import patch

import app.url_inspector as url_inspector
from app.url_inspector import (
    _is_safe_public_host,
    inspect_url_static,
    inspect_urls,
)


class _FakeResponse:
    def __init__(self, status_code, headers=None):
        self.status_code = status_code
        self.headers = headers or {}
        self.is_redirect = status_code in (301, 302, 303, 307, 308)


class _FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        self._head_calls = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def head(self, url):
        self._head_calls += 1
        if self._head_calls == 1:
            return _FakeResponse(302, {"location": "http://itau-verificar.xyz"})
        return _FakeResponse(200, {})

    async def get(self, url):
        return _FakeResponse(200, {})

    def stream(self, method, url):
        raise AssertionError("stream não deveria ser usado neste mock")


def test_dominio_oficial_baixo_risco():
    analysis = inspect_url_static("https://nubank.com.br/ajuda")

    assert analysis.risk_level == "baixo"
    assert analysis.impersonated_brand is None
    assert analysis.uses_https is True
    assert analysis.flags == []


def test_imitacao_de_marca_com_tld_suspeito():
    analysis = inspect_url_static("http://nubank-seguro.xyz/validar")

    assert analysis.risk_level == "alto"
    assert analysis.impersonated_brand == "Nubank"
    assert analysis.uses_https is False
    assert any("nubank" in flag.lower() for flag in analysis.flags)


def test_typosquatting_com_leetspeak():
    analysis = inspect_url_static("https://c0rreios-entrega.top/pagar")

    assert analysis.impersonated_brand == "Correios"
    assert analysis.risk_level == "alto"


def test_punycode_gera_alto_risco():
    analysis = inspect_url_static("https://xn--nubnk-9qa.com/login")

    assert any("punycode" in flag.lower() for flag in analysis.flags)
    assert analysis.risk_level == "alto"


def test_bloqueio_anti_ssrf_para_ips_privados():
    assert _is_safe_public_host("127.0.0.1") is False
    assert _is_safe_public_host("192.168.0.1") is False
    assert _is_safe_public_host("10.0.0.5") is False
    assert _is_safe_public_host("localhost") is False
    assert _is_safe_public_host("nubank.com.br") is True


def test_expansao_mockada_de_encurtador():
    with patch.object(url_inspector.httpx, "AsyncClient", _FakeAsyncClient):
        results = asyncio.run(inspect_urls(["https://bit.ly/promo"]))

    assert len(results) == 1
    analysis = results[0]
    assert analysis.final_url == "http://itau-verificar.xyz"
    assert analysis.impersonated_brand == "Itaú"
    assert analysis.risk_level == "alto"
