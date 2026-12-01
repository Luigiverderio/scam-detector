import re

from app.schemas import HeuristicResult, ManipulationTactic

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

_VALUE_RE = re.compile(
    r"R\$\s?\d[\d\.\,]*"
    r"|\b\d{1,3}(?:\.\d{3})+(?:,\d{2})?\s*reais\b"
    r"|\b\d+(?:,\d{2})?\s*reais\b",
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
    r"parab[ée]ns",
    r"acaba de ganhar",
    r"voc[eê] ganhou",
    r"ganhou",
    r"pr[eê]mios?",
    r"recompensas?",
    r"resgate seu pr[eê]mio",
    r"sorteio",
    r"pix premiado",
    r"renda extra",
    r"ganhe por dia",
    r"dinheiro esquecido",
    r"valores a receber",
    r"saque liberado",
)

_BAIT_PATTERNS = (
    r"responda\s+[\"']?(?:sim|confirma|confirmar|ok|quero|aceito)",
    r"digite\s+\d",
    r"clique no link",
    r"acesse o link",
    r"chame no whatsapp",
    r"envie (?:agora|j[áa])",
)

_GOV_SCAM_PATTERNS = (
    r"cnh suspensa",
    r"suspens[ãa]o da cnh",
    r"multa de tr[âa]nsito",
    r"detran",
    r"cpf irregular",
    r"receita federal",
    r"malha fina",
    r"d[íi]vida ativa",
)

_COMMERCE_SCAM_PATTERNS = (
    r"empr[ée]stimo (?:aprovado|liberado|sem consulta)",
    r"negativado",
    r"taxa de libera[çc][ãa]o",
    r"taxa de cadastro",
    r"leil[ãa]o",
    r"sinal via pix",
)

_WRONG_NUMBER_PATTERNS = (
    r"n[úu]mero errado",
    r"peguei o n[úu]mero errado",
    r"acho que (?:peguei|errei) o n[úu]mero",
    r"n[úu]mero trocado",
    r"disquei errado",
)

_ENGAGEMENT_HOOK_PATTERNS = (
    r"nome (?:é|e) (?:bonito|bonita|lindo|linda)",
    r"voc[êe] (?:é|e) (?:bonito|bonita|lindo|linda)",
    r"podemos conversar",
    r"conversar mais",
    r"vamos conversar",
    r"me chama (?:no|na|aqui|depois)",
    r"posso te chamar",
    r"chama no privado",
    r"me adiciona",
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


def _find_values(text):
    found = []
    for match in _VALUE_RE.finditer(text):
        snippet = match.group(0).strip()
        if snippet:
            found.append(snippet)
    return _dedupe(found)


def _build_emergency_steps(
    scam_type: str, has_payment: bool, has_sensitive: bool
) -> list[str]:
    steps = []

    if has_payment:
        steps.append(
            "Acione o MED (Mecanismo Especial de Devolução) no app do seu banco "
            "imediatamente e peça o bloqueio da transação."
        )
        steps.append(
            "Registre um Boletim de Ocorrência online na delegacia virtual do seu estado."
        )
        steps.append(
            "Guarde comprovantes, prints da conversa e os dados de quem recebeu o Pix."
        )

    if has_sensitive:
        steps.append(
            "Troque agora as senhas do banco, e-mail e WhatsApp e ative a "
            "verificação em duas etapas."
        )
        steps.append(
            "Revogue sessões e dispositivos conectados desconhecidos e avise o "
            "banco pelo canal oficial."
        )

    if not has_payment and not has_sensitive:
        steps.append(
            "Não clique em links nem responda à mensagem; confirme a informação "
            "direto no canal oficial."
        )
        steps.append(
            "Guarde prints, número e horário do contato para uma eventual denúncia."
        )

    steps.append(
        "Bloqueie o remetente e denuncie a mensagem no app (WhatsApp) e à operadora."
    )

    return steps[:5]


def _build_family_alert(
    scam_type: str, verdict: str, red_flags: list[str]
) -> str:
    if not red_flags:
        return ""

    main_signal = red_flags[0].strip().rstrip(".")
    return (
        f"Atenção: recebi uma mensagem que parece golpe ({scam_type}). "
        f"Principal sinal de alerta: {main_signal.lower()}. "
        "Não clique em links, não faça Pix e confirme por um canal oficial. "
        "Compartilhe este aviso com a família."
    )


def run_heuristics(text: str, channel: str = "whatsapp") -> HeuristicResult:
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

    values = _find_values(normalized)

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
    prize = bool(prize_phrases)
    if prize:
        add_flag(
            30,
            "Promessa de prêmio, dinheiro fácil ou benefício inesperado",
            prize_phrases,
        )

    bait_phrases = _find_phrases(normalized, _BAIT_PATTERNS)
    bait = bool(bait_phrases)
    if bait:
        add_flag(
            20,
            "Isca de engajamento para confirmar alvo ativo",
            bait_phrases,
        )

    gov_phrases = _find_phrases(normalized, _GOV_SCAM_PATTERNS)
    gov = bool(gov_phrases)
    if gov:
        add_flag(
            25,
            "Uso de órgão público (Detran, Receita) para gerar medo",
            gov_phrases,
        )

    commerce_phrases = _find_phrases(normalized, _COMMERCE_SCAM_PATTERNS)
    commerce = bool(commerce_phrases)
    if commerce:
        add_flag(
            20,
            "Oferta de empréstimo fácil ou venda falsa",
            commerce_phrases,
        )

    wrong_number_phrases = _find_phrases(normalized, _WRONG_NUMBER_PATTERNS)
    engagement_phrases = _find_phrases(normalized, _ENGAGEMENT_HOOK_PATTERNS)
    engagement = bool(wrong_number_phrases and engagement_phrases)
    if engagement:
        add_flag(
            30,
            "Abertura por falso 'número errado' com elogio ou convite para "
            "engajar a vítima antes do golpe",
            wrong_number_phrases + engagement_phrases,
        )

    if prize and (values or bait):
        add_flag(
            20,
            "Combinação de prêmio com valor em dinheiro ou pedido de resposta",
            prize_phrases + bait_phrases + values,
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
    elif engagement:
        scam_type = "Golpe do Número Errado / Engajamento"
    elif gov:
        scam_type = "Golpe de Órgão Público / Multa Falsa"
    elif bank_mention and (link_suspeito or urgency or sensitive):
        scam_type = "Falsa Central do Banco"
    elif delivery_mention:
        scam_type = "Entrega Falsa / Taxa Alfandegária"
    elif prize:
        scam_type = "Prêmio / Recompensa Falsa"
    elif commerce:
        scam_type = "Empréstimo Fácil / Venda Falsa"
    elif pix_mention and (urgency or payment):
        scam_type = "Falso Pix / Transferência Indevida"
    elif score >= 30 and urls:
        scam_type = "Phishing de Link"
    elif score >= 30:
        scam_type = "Golpe Digital Suspeito"
    else:
        scam_type = "Sem indícios de golpe"

    if score < 30:
        verdict = "seguro"
    elif score < 70:
        verdict = "suspeito"
    else:
        verdict = "provavel_golpe"

    manipulation_tactics: list[ManipulationTactic] = []

    def add_tactic(name, description):
        if not any(tactic.name == name for tactic in manipulation_tactics):
            manipulation_tactics.append(
                ManipulationTactic(name=name, description=description)
            )

    if urgency:
        add_tactic(
            "Urgência artificial",
            "Pressiona para agir rápido sem tempo de conferir.",
        )
    if sensitive or gov or bank_mention:
        add_tactic(
            "Autoridade falsa",
            "Usa nome de banco, órgão público ou empresa para gerar confiança.",
        )
    if prize or commerce:
        add_tactic(
            "Ganância / Promessa fácil",
            "Oferece dinheiro, prêmio ou benefício improvável como isca.",
        )
    if relative:
        add_tactic(
            "Vínculo emocional",
            "Finge ser familiar ou amigo em apuros para pedir dinheiro.",
        )
    if engagement:
        add_tactic(
            "Isca de engajamento",
            "Começa com um falso engano e elogio para ganhar confiança antes de "
            "pedir dados, fotos ou dinheiro.",
        )
    if bait:
        add_tactic(
            "Isca de engajamento",
            "Pede resposta simples ou clique para confirmar alvo ativo e iniciar o golpe.",
        )
    if payment and urgency:
        add_tactic(
            "Pressão financeira",
            "Induz pagamento imediato por Pix ou boleto antes de verificação.",
        )

    if score >= 30:
        emergency_steps = _build_emergency_steps(
            scam_type,
            has_payment=payment,
            has_sensitive=sensitive or link_suspeito,
        )
        family_alert = _build_family_alert(scam_type, verdict, red_flags)
    else:
        emergency_steps = []
        family_alert = ""

    return HeuristicResult(
        base_score=score,
        suggested_scam_type=scam_type,
        extracted_urls=urls,
        extracted_phones=phones,
        red_flags=red_flags,
        highlighted_phrases=highlighted,
        extracted_values=values,
        manipulation_tactics=manipulation_tactics,
        emergency_steps=emergency_steps,
        family_alert=family_alert,
        wrong_number_scam=engagement,
    )
