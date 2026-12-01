import type { ScamExample } from "../types";

export const SCAM_EXAMPLES: ScamExample[] = [
  {
    id: "falsa-central",
    label: "Falsa Central do Banco",
    channel: "SMS",
    expected: "provavel_golpe",
    text: "AVISO NUBANK/ITAÚ: identificamos uma movimentação suspeita na sua conta. Para evitar o bloqueio permanente em até 30 minutos, acesse https://regularize-conta-alerta.xyz/validar e confirme seus dados pessoais, senha e código de verificação. Não compartilhe este código com ninguém, apenas digite na página segura. Central de Atendimento 0800.",
  },
  {
    id: "parente-numero-novo",
    label: "Parente / Número Novo",
    channel: "WhatsApp",
    expected: "provavel_golpe",
    text: "Oi mãe, troquei de número porque meu celular quebrou. Salva esse número novo! Tô sem limite no banco, consegue fazer um Pix de R$ 1.450 agora? Amanhã cedo eu te devolvo.",
  },
  {
    id: "entrega-correios",
    label: "Entrega Falsa (Taxa)",
    channel: "SMS",
    expected: "provavel_golpe",
    text: "Correios: sua encomenda BR849102735 está retida na alfândega e será devolvida ao remetente em 24h. Regularize agora pagando a taxa de liberação de R$ 12,90 em https://bit.ly/liberar-encomenda-br. Pague hoje para não perder o pacote.",
  },
  {
    id: "link-suspeito",
    label: "Promoção / Prêmio Suspeito",
    channel: "WhatsApp",
    expected: "suspeito",
    text: "Parabéns! Você foi selecionado para resgatar R$ 500 em cashback e pontos que expiram HOJE. Acesse https://cutt.ly/resgate-pontos e informe seus dados para receber o prêmio antes que expire. É rápido e gratuito!",
  },
  {
    id: "mensagem-legitima",
    label: "Mensagem Legítima",
    channel: "WhatsApp",
    expected: "seguro",
    text: "Oi pessoal, confirmando nossa reunião de alinhamento do projeto amanhã às 14h na sala 302. Levem o notebook carregado!",
  },
  {
    id: "premio-10k",
    label: "Prêmio de R$ 10.000",
    category: "Prêmio Falso",
    channel: "sms",
    expected: "provavel_golpe",
    text: "Parabéns, você acaba de ganhar 10.000 reais em prêmios, responda confirma para receber suas recompensas",
  },
  {
    id: "cnh-detran",
    label: "CNH Suspensa / Detran",
    category: "Falso Governo",
    channel: "sms",
    expected: "provavel_golpe",
    text: "DETRAN-SP: Sua CNH entrou em processo de suspensão hoje mesmo. Regularize agora para evitar multa em http://detran-regularize.xyz/cnh",
  },
  {
    id: "numero-errado",
    label: "Número Errado / Conversa",
    category: "Engajamento",
    channel: "whatsapp",
    expected: "suspeito",
    text: "Oi! Desculpa, acho que peguei o número errado. Mas já que você respondeu, seu nome é bonito. Você é daqui do bairro? Podemos conversar mais?",
  },
];
