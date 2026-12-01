export type Verdict = "seguro" | "suspeito" | "provavel_golpe";
export type AnalysisMode = "llm" | "heuristic_fallback";
export type Channel = "whatsapp" | "sms" | "email" | "social" | "other";
export type UrlRiskLevel = "baixo" | "medio" | "alto";

export interface UrlAnalysis {
  url: string;
  final_url?: string | null;
  host: string;
  uses_https: boolean;
  is_shortener: boolean;
  impersonated_brand?: string | null;
  risk_level: UrlRiskLevel;
  flags: string[];
}

export interface ManipulationTactic {
  name: string;
  description: string;
}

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
  channel?: Channel;
  manipulation_tactics?: ManipulationTactic[];
  url_analyses?: UrlAnalysis[];
  extracted_values?: string[];
  emergency_steps?: string[];
  family_alert?: string;
  llm_fallback_reason?: string | null;
}

export interface ScamExample {
  id: string;
  label: string;
  category?: string;
  channel: Channel | string;
  expected: Verdict;
  text: string;
}

export interface HistoryEntry {
  id: string;
  createdAt: string;
  channel: Channel;
  inputText: string;
  hasImage: boolean;
  result: AnalyzeResponse;
}
