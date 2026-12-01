import ipaddress
import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urljoin, urlparse

import httpx

from app.schemas import UrlAnalysis, UrlRiskLevel

OFFICIAL_BRAND_DOMAINS: dict[str, tuple[str, ...]] = {
    "Nubank": ("nubank.com.br", "nu.com.br"),
    "Itaú": ("itau.com.br",),
    "Bradesco": ("bradesco.com.br", "banco.bradesco"),
    "Banco do Brasil": ("bb.com.br",),
    "Caixa": ("caixa.gov.br",),
    "Santander": ("santander.com.br",),
    "Inter": ("inter.co", "bancointer.com.br"),
    "PicPay": ("picpay.com",),
    "Gov.br": ("gov.br",),
    "Correios": ("correios.com.br",),
    "Mercado Livre": ("mercadolivre.com.br", "mercadopago.com.br"),
    "WhatsApp": ("whatsapp.com", "wa.me"),
    "Detran": ("detran.sp.gov.br", "gov.br"),
}

SHORTENER_DOMAINS: tuple[str, ...] = (
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "cutt.ly",
    "is.gd",
    "rebrand.ly",
    "encurtador.com.br",
    "shorturl.at",
    "rb.gy",
    "ow.ly",
)

SUSPICIOUS_TLDS: tuple[str, ...] = (
    ".xyz",
    ".top",
    ".click",
    ".site",
    ".online",
    ".shop",
    ".vip",
    ".club",
    ".info",
    ".icu",
    ".buzz",
    ".work",
    ".monster",
)

_BRAND_TOKENS: dict[str, tuple[str, ...]] = {
    "Nubank": ("nubank",),
    "Itaú": ("itau",),
    "Bradesco": ("bradesco",),
    "Banco do Brasil": ("bb", "bancodobrasil"),
    "Caixa": ("caixa",),
    "Santander": ("santander",),
    "Inter": ("inter",),
    "PicPay": ("picpay",),
    "Gov.br": ("gov",),
    "Correios": ("correios",),
    "Mercado Livre": ("mercadolivre", "mercadopago"),
    "WhatsApp": ("whatsapp",),
    "Detran": ("detran",),
}

_LEET_TRANSLATION = str.maketrans(
    {
        "0": "o",
        "1": "i",
        "3": "e",
        "4": "a",
        "5": "s",
        "@": "a",
    }
)

_SHORTENER_FLAG = "Link encurtado oculta o destino real."
_PUNYCODE_FLAG = "Domínio usa punycode/caracteres disfarçados."
_IP_FLAG = "Link aponta diretamente para um endereço IP."
_NO_HTTPS_FLAG = "Link sem criptografia HTTPS."
_MANY_SUBDOMAINS_FLAG = "Excesso de subdomínios para disfarçar o domínio real."

_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
_RISK_ORDER = {"baixo": 0, "medio": 1, "alto": 2}


def _dedupe(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _normalize_leet(text: str) -> str:
    return text.translate(_LEET_TRANSLATION)


def _clean_host(host: str) -> str:
    host = (host or "").strip().lower().strip(".")
    if host.startswith("[") and "]" in host:
        return host[1 : host.index("]")]
    if host.count(":") == 1:
        return host.split(":", 1)[0]
    return host


def _normalize_for_parse(url: str) -> str:
    if "://" in url:
        return url
    return "http://" + url


def _host_of(url: str) -> str:
    try:
        parsed = urlparse(_normalize_for_parse(url))
    except ValueError:
        return ""
    return (parsed.hostname or "").lower()


def _matches_domain(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def _is_official_host(host: str) -> bool:
    for domains in OFFICIAL_BRAND_DOMAINS.values():
        for domain in domains:
            if _matches_domain(host, domain):
                return True
    return False


def _is_shortener(host: str) -> bool:
    return any(_matches_domain(host, domain) for domain in SHORTENER_DOMAINS)


def _is_safe_public_host(host: str) -> bool:
    host = _clean_host(host)
    if not host:
        return False
    if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return True
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def _token_in_host(token: str, host: str) -> bool:
    if len(token) >= 6:
        return token in host
    pattern = r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])"
    return re.search(pattern, host) is not None


def _labels_similar(label: str, token: str) -> bool:
    if abs(len(label) - len(token)) > 2:
        return False
    return SequenceMatcher(None, label, token).ratio() >= 0.82


def detect_impersonated_brand(host: str) -> str | None:
    host = _clean_host(host)
    if not host:
        return None

    for domains in OFFICIAL_BRAND_DOMAINS.values():
        for domain in domains:
            if _matches_domain(host, domain):
                return None

    parts = host.split(".")
    host_without_tld = ".".join(parts[:-1]) if len(parts) > 1 else host
    normalized_host = _normalize_leet(host_without_tld)

    labels = [_normalize_leet(label) for label in parts[:-1]] if len(parts) > 1 else []

    for brand, tokens in _BRAND_TOKENS.items():
        for token in tokens:
            if _token_in_host(token, normalized_host):
                return brand
            for label in labels:
                if _labels_similar(label, token):
                    return brand

    return None


def _extract_tld(host: str) -> str | None:
    if "." not in host:
        return None
    return "." + host.rsplit(".", 1)[-1]


def _compute_risk(
    flags: list[str],
    impersonated_brand: str | None,
    is_shortener: bool,
) -> UrlRiskLevel:
    severe = (
        impersonated_brand is not None
        or _PUNYCODE_FLAG in flags
        or _IP_FLAG in flags
    )
    if severe or len(flags) >= 2:
        return "alto"
    if is_shortener or len(flags) == 1:
        return "medio"
    return "baixo"


def inspect_url_static(url: str, final_url: str | None = None) -> UrlAnalysis:
    parsed = urlparse(_normalize_for_parse(url))
    host = (parsed.hostname or "").lower()
    uses_https = url.lower().startswith("https://")

    flags: list[str] = []
    is_shortener = _is_shortener(host)
    impersonated_brand = detect_impersonated_brand(host)
    is_official = _is_official_host(host)

    if is_shortener:
        flags.append(_SHORTENER_FLAG)

    if impersonated_brand:
        flags.append(f"Domínio não oficial imitando {impersonated_brand}.")

    if "xn--" in host:
        flags.append(_PUNYCODE_FLAG)

    try:
        ipaddress.ip_address(host)
        flags.append(_IP_FLAG)
    except ValueError:
        pass

    tld = _extract_tld(host)
    if tld and tld in SUSPICIOUS_TLDS:
        flags.append(f"Extensão de domínio frequentemente usada em golpes ({tld}).")

    if host.count(".") >= 3 and not is_official:
        flags.append(_MANY_SUBDOMAINS_FLAG)

    if url.lower().startswith("http://"):
        flags.append(_NO_HTTPS_FLAG)

    flags = _dedupe(flags)

    return UrlAnalysis(
        url=url,
        final_url=final_url,
        host=host,
        uses_https=uses_https,
        is_shortener=is_shortener,
        impersonated_brand=impersonated_brand,
        risk_level=_compute_risk(flags, impersonated_brand, is_shortener),
        flags=flags,
    )


def _redirect_target(current_url: str, response) -> str | None:
    location = response.headers.get("location")
    if response.status_code in _REDIRECT_CODES and location:
        return urljoin(current_url, location)
    return None


async def _next_hop(client: httpx.AsyncClient, current_url: str) -> str | None:
    response = await client.head(current_url)
    if response.status_code == 405:
        async with client.stream("GET", current_url) as streamed:
            return _redirect_target(current_url, streamed)
    return _redirect_target(current_url, response)


async def expand_short_url(
    url: str,
    timeout: float = 2.5,
    max_hops: int = 3,
) -> str | None:
    host = _host_of(url)
    if not host or not _is_shortener(host) or not _is_safe_public_host(host):
        return None

    current_url = url
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
        ) as client:
            for _ in range(max_hops):
                next_url = await _next_hop(client, current_url)
                if not next_url:
                    break
                next_host = _host_of(next_url)
                if not next_host or not _is_safe_public_host(next_host):
                    return None
                current_url = next_url
    except Exception:
        return None

    return current_url


async def inspect_urls(
    urls: list[str],
    expand_shorteners: bool = True,
) -> list[UrlAnalysis]:
    results: list[UrlAnalysis] = []

    for url in list(urls)[:5]:
        analysis = inspect_url_static(url)

        if expand_shorteners and analysis.is_shortener:
            final_url = await expand_short_url(url)
            if final_url and final_url != url:
                final_analysis = inspect_url_static(final_url, final_url=final_url)
                analysis.final_url = final_url
                analysis.flags = _dedupe(analysis.flags + final_analysis.flags)
                if not analysis.impersonated_brand and final_analysis.impersonated_brand:
                    analysis.impersonated_brand = final_analysis.impersonated_brand
                merged_risk = _compute_risk(
                    analysis.flags,
                    analysis.impersonated_brand,
                    analysis.is_shortener,
                )
                if _RISK_ORDER[final_analysis.risk_level] > _RISK_ORDER[merged_risk]:
                    merged_risk = final_analysis.risk_level
                analysis.risk_level = merged_risk

        results.append(analysis)

    return results
