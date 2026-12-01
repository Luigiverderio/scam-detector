import type { AnalyzeResponse, Channel } from "../types";

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function analyzeSubmission(params: {
  text: string;
  imageFile?: File | null;
  channel?: Channel;
}): Promise<AnalyzeResponse> {
  const channel: Channel = params.channel ?? "whatsapp";
  const trimmedText = params.text.trim();

  let response: Response;

  if (params.imageFile) {
    const formData = new FormData();

    if (trimmedText) {
      formData.append("text", trimmedText);
    }
    formData.append("channel", channel);
    formData.append("image", params.imageFile);

    response = await fetch(`${API_BASE_URL}/analyze`, {
      method: "POST",
      body: formData,
    });
  } else {
    response = await fetch(`${API_BASE_URL}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: trimmedText, channel }),
    });
  }

  if (!response.ok) {
    let detail: string | undefined;
    try {
      const errorBody = await response.json();
      detail = errorBody?.detail;
    } catch {
      detail = undefined;
    }
    throw new Error(detail || "Não foi possível analisar a mensagem.");
  }

  return (await response.json()) as AnalyzeResponse;
}

export async function checkHealth(): Promise<{
  status: string;
  llm_configured: boolean;
  model?: string | null;
  version?: string;
}> {
  const response = await fetch(`${API_BASE_URL}/health`);

  if (!response.ok) {
    throw new Error("Não foi possível verificar o status do serviço.");
  }

  return (await response.json()) as {
    status: string;
    llm_configured: boolean;
    model?: string | null;
    version?: string;
  };
}
