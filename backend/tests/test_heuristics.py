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


def test_premio_classico_sem_link():
    text = (
        "Parabéns, você acaba de ganhar 10.000 reais em prêmios, "
        "responda confirma para receber suas recompensas"
    )
    result = run_heuristics(text)
    assert result.base_score >= 70
    assert "10.000 reais" in result.extracted_values
    assert result.manipulation_tactics
    assert result.family_alert


def test_golpe_detran_cnh():
    text = "DETRAN: sua CNH será suspensa hoje mesmo, regularize agora em detran-multa.xyz"
    result = run_heuristics(text)
    assert result.base_score >= 70


def test_golpe_pix_parente_inclui_med():
    text = "Oi mãe, troquei de número, faz um pix pra mim urgente"
    result = run_heuristics(text)
    assert any("MED" in step for step in result.emergency_steps)


def test_mensagem_segura_sem_taticas():
    text = "Oi, tudo bem? Vamos almoçar amanhã às 12h?"
    result = run_heuristics(text)
    assert result.base_score < 30
    assert result.manipulation_tactics == []


def test_numero_errado_com_elogio_vira_suspeito():
    text = (
        "Oi! Desculpa, acho que peguei o número errado. Mas já que você "
        "respondeu, seu nome é bonito. Você é daqui do bairro? Podemos "
        "conversar mais?"
    )
    result = run_heuristics(text)
    assert result.wrong_number_scam is True
    assert 30 <= result.base_score < 70
    assert result.suggested_scam_type == "Golpe do Número Errado / Engajamento"
    assert result.family_alert


def test_numero_errado_sem_isca_nao_dispara():
    text = "Oi, desculpa, acho que peguei o número errado. Tudo bem?"
    result = run_heuristics(text)
    assert result.wrong_number_scam is False
    assert result.base_score < 30
