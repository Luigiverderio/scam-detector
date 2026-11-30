import type { AnalyzeResponse } from "../types";

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function analyzeSubmission(params: {
  text: string;
  imageFile?: File | null;
}): Promise<AnalyzeResponse> {
  const formData = new FormData();

  const trimmedText = params.text.trim();
  if (trimmedText) {
    formData.append("text", trimmedText);
  }

  if (params.imageFile) {
    formData.append("image", params.imageFile);
  }

  const response = await fetch(`${API_BASE_URL}/analyze`, {
    method: "POST",
    body: formData,
  });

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
  mode: string;
}> {
  const response = await fetch(`${API_BASE_URL}/health`);

  if (!response.ok) {
    throw new Error("Não foi possível verificar o status do serviço.");
  }

  return (await response.json()) as { status: string; mode: string };
}
