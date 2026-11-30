import re

from app.schemas import HeuristicResult

_URL_RE = re.compile(
    r'https?://[^\s<>"]+'
    r'|www\.[^\s<>"]+'
    r'|(?:[a-z0-9-]+\.)+(?:xyz|top|click|site|online|shop|vip|info|club|link|me|ly)(?:/[^\s<>"]*)?',
    re.IGNORECASE,
)

_PHONE_RE = re.compile(
    r'(?:\+?55\s?)?(?:\(?\d{2}\)?\s?)?(?:9\d{4}|\d{4})[-\s]?\d{4}'
)

_SHORTENER_RE = re.compile(
    r'(?:https?://)?(?:www\.)?'
    r'(?:bit\.ly|tinyurl\.com|t\.co|cutt\.ly|is\.gd|rebrand\.ly|encurtador\.com\.br|shorturl\.at)'
    r'(?:/[^\s<>"]*)?',
    re.IGNORECASE,
)

_SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".site", ".online", ".shop", ".vip")

_BRAND_WORDS = (
    "nubank",
    "itau",
    "bradesco",
    "santander",
    "bb",
    "caixa",
    "gov",
    "correios",
    "receita",
    "mercadolivre",
    "pix",
)

_OFFICIAL_DOMAINS = (
    ".gov.br",
    "correios.com.br",
    "nubank.com.br",
    "itau.com.br",
    "bradesco.com.br",
    "santander.com.br",
    "bb.com.br",
    "caixa.gov.br",
    "mercadolivre.com.br",
)

_URGENCY_PATTERNS = (
    r"bloquead[oa]",
    r"bloquei[oa]",
    r"ser[áa] cancelad[oa]",
    r"em \d+ minutos",
    r"urgente",
    r"imediatamente",
    r"[úu]ltimo aviso",
    r"hoje mesmo",
    r"suspens[oa]",
    r"regularize agora",
    r"evite multa",
)

_PAYMENT_PATTERNS = (
    r"\bpix\b",
    r"chave pix",
    r"transfer[eê]ncia",
    r"pague agora",
    r"taxa alfandeg",
    r"liberar entrega",
    r"boleto",
    r"comprovante",
)

_SENSITIVE_PATTERNS = (
    r"c[óo]digo de \d+ d[íi]gitos",
    r"c[óo]digo sms",
    r"\btoken\b",
    r"senha",
    r"cvv",
    r"cart[ãa]o",
    r"\bcpf\b",
    r"dados banc[áa]rios",
    r"confirmar identidade",
)

_RELATIVE_PATTERNS = (
    r"troquei de n[úu]mero",
    r"meu n[úu]mero novo",
    r"oi m[ãa]e",
    r"oi pai",
    r"salva esse n[úu]mero",
    r"t[ôo] sem limite",
    r"faz um pix pra mim",
    r"depois te devolvo",
)

_PRIZE_PATTERNS = (
    r"voc[eê] ganhou",
    r"resgate seu pr[eê]mio",
    r"sorteio",
    r"pix premiado",
    r"renda extra",
    r"ganhe por dia",
    r"dinheiro esquecido",
)

_TRAILING_PUNCTUATION = ".,);:!?'\""


def _dedupe(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _clean_url(url):
    return url.rstrip(_TRAILING_PUNCTUATION)


def _extract_host(url):
    host = re.sub(r"^https?://", "", url, flags=re.IGNORECASE)
    host = re.sub(r"^www\.", "", host, flags=re.IGNORECASE)
    host = re.split(r"[/?#]", host, maxsplit=1)[0]
    host = host.split(":")[0]
    return host.lower().strip(".")


def _is_suspicious_host(host):
    if any(host.endswith(tld) for tld in _SUSPICIOUS_TLDS):
        return True
    if any(host.endswith(domain) for domain in _OFFICIAL_DOMAINS):
        return False
    return any(brand in host for brand in _BRAND_WORDS)


def _find_phrases(text, patterns):
    found = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE | re.UNICODE):
            snippet = match.group(0).strip()
            if snippet:
                found.append(snippet)
    return _dedupe(found)


def run_heuristics(text: str) -> HeuristicResult:
    if not text or not text.strip():
        return HeuristicResult(
            base_score=0,
            suggested_scam_type="Sem indícios de golpe",
        )

    normalized = re.sub(r"\s+", " ", text).strip()
    lower = normalized.lower()

    urls = _dedupe(
        cleaned
        for cleaned in (_clean_url(match.group(0)) for match in _URL_RE.finditer(normalized))
        if cleaned
    )

    phones = _dedupe(
        snippet
        for snippet in (match.group(0).strip() for match in _PHONE_RE.finditer(normalized))
        if snippet
    )

    score = 0
    red_flags = []
    highlighted = []

    def add_flag(points, message, phrases):
        nonlocal score
        score += points
        red_flags.append(message)
        for phrase in phrases:
            cleaned = phrase.strip()
            if cleaned and cleaned not in highlighted:
                highlighted.append(cleaned)

    shortener_phrases = _dedupe(
        snippet
        for snippet in (match.group(0).strip() for match in _SHORTENER_RE.finditer(normalized))
        if snippet
    )
    shortener = bool(shortener_phrases)
    if shortener:
        add_flag(
            25,
            "Uso de link encurtado que oculta o destino real",
            shortener_phrases,
        )

    suspicious_urls = [url for url in urls if _is_suspicious_host(_extract_host(url))]
    suspicious_link = bool(suspicious_urls)
    if suspicious_link:
        add_flag(
            35,
            "Link aponta para domínio não oficial",
            suspicious_urls,
        )

    urgency_phrases = _find_phrases(normalized, _URGENCY_PATTERNS)
    urgency = bool(urgency_phrases)
    if urgency:
        add_flag(
            25,
            "Tom de urgência ou ameaça para pressionar decisão rápida",
            urgency_phrases,
        )

    payment_phrases = _find_phrases(normalized, _PAYMENT_PATTERNS)
    payment = bool(payment_phrases)
    if payment:
        add_flag(
            25,
            "Solicitação de Pix, transferência ou pagamento de taxa",
            payment_phrases,
        )

    sensitive_phrases = _find_phrases(normalized, _SENSITIVE_PATTERNS)
    sensitive = bool(sensitive_phrases)
    if sensitive:
        add_flag(
            30,
            "Pedido de código de verificação, senha ou dados sensíveis",
            sensitive_phrases,
        )

    relative_phrases = _find_phrases(normalized, _RELATIVE_PATTERNS)
    relative = bool(relative_phrases)
    if relative:
        add_flag(
            35,
            "Padrão clássico de golpe do número novo / falso parente",
            relative_phrases,
        )

    prize_phrases = _find_phrases(normalized, _PRIZE_PATTERNS)
    if prize_phrases:
        add_flag(
            25,
            "Promessa de prêmio, dinheiro fácil ou benefício inesperado",
            prize_phrases,
        )

    score = min(score, 100)

    bank_mention = bool(re.search(r"\b(banco|conta|cart[ãa]o)\b", lower))
    delivery_mention = any(
        word in lower
        for word in ("correios", "entrega", "encomenda", "alfândega", "alfandega", "taxa")
    )
    pix_mention = "pix" in lower
    link_suspeito = suspicious_link or shortener

    if relative:
        scam_type = "Golpe do Parente / Número Novo"
    elif bank_mention and (link_suspeito or urgency or sensitive):
        scam_type = "Falsa Central do Banco"
    elif delivery_mention:
        scam_type = "Entrega Falsa / Taxa Alfandegária"
    elif pix_mention and (urgency or payment):
        scam_type = "Falso Pix / Transferência Indevida"
    elif score >= 30 and urls:
        scam_type = "Phishing de Link"
    elif score >= 30:
        scam_type = "Golpe Digital Suspeito"
    else:
        scam_type = "Sem indícios de golpe"

    return HeuristicResult(
        base_score=score,
        suggested_scam_type=scam_type,
        extracted_urls=urls,
        extracted_phones=phones,
        red_flags=red_flags,
        highlighted_phrases=highlighted,
    )
