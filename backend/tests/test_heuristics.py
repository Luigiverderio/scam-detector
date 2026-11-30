from app.heuristics import run_heuristics


def test_falsa_central_do_banco():
    text = (
        "Aviso do Banco: sua conta será bloqueada. Regularize agora e "
        "confirme o código de 6 dígitos em https://banco-seguro.xyz/verificacao"
    )
    result = run_heuristics(text)
    assert result.base_score >= 70
    assert result.extracted_urls
    assert result.suggested_scam_type == "Falsa Central do Banco"


def test_golpe_do_parente_numero_novo():
    text = "Oi mãe, troquei de número, faz um pix pra mim urgente"
    result = run_heuristics(text)
    assert result.base_score >= 70
    assert result.suggested_scam_type == "Golpe do Parente / Número Novo"


def test_entrega_falsa_correios():
    text = (
        "Correios: sua encomenda está suspensa. Pague a taxa alfandegária "
        "urgente e acesse bit.ly/3xYz para liberar entrega."
    )
    result = run_heuristics(text)
    assert result.base_score >= 70
    assert result.suggested_scam_type == "Entrega Falsa / Taxa Alfandegária"


def test_mensagem_legitima():
    text = "Oi, confirmando nossa reunião amanhã às 14h no Insper."
    result = run_heuristics(text)
    assert result.base_score < 30
    assert result.red_flags == []
    assert result.suggested_scam_type == "Sem indícios de golpe"


def test_texto_vazio():
    result = run_heuristics("")
    assert result.base_score == 0


def test_extrai_e_deduplica_telefones():
    text = "Ligue (11) 91234-5678 ou (11) 91234-5678 agora."
    result = run_heuristics(text)
    assert result.extracted_phones == ["(11) 91234-5678"]
