export type Verdict = "seguro" | "suspeito" | "provavel_golpe";
export type AnalysisMode = "llm" | "heuristic_fallback";

export interface AnalyzeResponse {
  risk_score: number;
  verdict: Verdict;
  scam_type: string;
  summary: string;
  red_flags: string[];
  highlighted_phrases: string[];
  safe_action: string;
  extracted_urls: string[];
  extracted_phones: string[];
  analysis_mode: AnalysisMode;
}

export interface ScamExample {
  id: string;
  label: string;
  channel: "WhatsApp" | "SMS" | "E-mail";
  expected: Verdict;
  text: string;
}
