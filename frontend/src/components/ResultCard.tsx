import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import {
  Banknote,
  Brain,
  Check,
  Copy,
  Cpu,
  Download,
  Flag,
  Globe,
  Link2,
  LoaderCircle,
  Mail,
  MessageCircle,
  MessageSquare,
  Phone,
  ScanSearch,
  Share2,
  ShieldCheck,
  ShieldExclamationPoint,
  ShieldX,
  Smartphone,
  Sparkles,
  TriangleExclamationPoint,
  WifiOff,
} from "lucide-react";
import type { AnalysisMode, AnalyzeResponse, Channel, Verdict } from "../types";
import ActionChecklist from "./ActionChecklist";
import AnnotatedMessage from "./AnnotatedMessage";
import UrlInspectorPanel from "./UrlInspectorPanel";

interface ResultCardProps {
  result?: AnalyzeResponse | null;
  originalText?: string;
  loading?: boolean;
  error?: string | null;
}

interface VerdictStyle {
  label: string;
  icon: LucideIcon;
  accent: string;
  badge: string;
  ring: string;
  glow: string;
}

interface ChannelMeta {
  label: string;
  icon: LucideIcon;
}

const VERDICT_STYLES: Record<Verdict, VerdictStyle> = {
  seguro: {
    label: "Seguro",
    icon: ShieldCheck,
    accent: "text-emerald-400",
    badge: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    ring: "stroke-emerald-500",
    glow: "from-emerald-500/10",
  },
  suspeito: {
    label: "Suspeito",
    icon: ShieldExclamationPoint,
    accent: "text-amber-400",
    badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    ring: "stroke-amber-500",
    glow: "from-amber-500/10",
  },
  provavel_golpe: {
    label: "Provável golpe",
    icon: ShieldX,
    accent: "text-red-400",
    badge: "border-red-500/30 bg-red-500/10 text-red-300",
    ring: "stroke-red-500",
    glow: "from-red-500/10",
  },
};

const MODE_STYLES: Record<AnalysisMode, { label: string; icon: LucideIcon }> = {
  llm: { label: "IA Multimodal", icon: Sparkles },
  heuristic_fallback: { label: "Modo Heurístico", icon: Cpu },
};

const CHANNEL_META: Record<Channel, ChannelMeta> = {
  whatsapp: { label: "WhatsApp", icon: MessageCircle },
  sms: { label: "SMS", icon: Smartphone },
  email: { label: "E-mail", icon: Mail },
  social: { label: "Redes Sociais", icon: Share2 },
  other: { label: "Outro canal", icon: MessageSquare },
};

const GAUGE_RADIUS = 42;
const GAUGE_CIRCUMFERENCE = 2 * Math.PI * GAUGE_RADIUS;

function buildReport(
  result: AnalyzeResponse,
  score: number,
  verdictLabel: string,
): string {
  const lines: string[] = [
    "🛡️ Scam Detector — Relatório de análise",
    "",
    `Veredito: ${verdictLabel}`,
    `Score de risco: ${score}/100`,
    `Tipo de golpe: ${result.scam_type}`,
  ];

  if (result.channel) {
    lines.push(`Canal: ${CHANNEL_META[result.channel].label}`);
  }

  lines.push("", "Resumo:", result.summary);

  if (result.red_flags.length > 0) {
    lines.push("", "Sinais de alerta:");
    result.red_flags.forEach((flag) => lines.push(`• ${flag}`));
  }

  lines.push("", "Recomendação:", result.safe_action);
  lines.push("", "— Gerado pelo Scam Detector");

  return lines.join("\n");
}

function RiskGauge({
  score,
  ring,
  accent,
}: {
  score: number;
  ring: string;
  accent: string;
}) {
  const offset = GAUGE_CIRCUMFERENCE * (1 - score / 100);

  return (
    <div className="relative h-28 w-28 shrink-0">
      <svg
        viewBox="0 0 100 100"
        className="h-full w-full -rotate-90"
        role="img"
        aria-label={`Nível de risco ${score} de 100`}
      >
        <circle
          cx="50"
          cy="50"
          r={GAUGE_RADIUS}
          fill="none"
          strokeWidth="8"
          className="stroke-slate-800"
        />
        <circle
          cx="50"
          cy="50"
          r={GAUGE_RADIUS}
          fill="none"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={GAUGE_CIRCUMFERENCE}
          strokeDashoffset={offset}
          className={`${ring} transition-all duration-700`}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`text-3xl font-bold tabular-nums ${accent}`}>
          {score}
        </span>
        <span className="text-[10px] font-medium uppercase tracking-wider text-slate-500">
          /100 risco
        </span>
      </div>
    </div>
  );
}

function Section({
  icon: Icon,
  title,
  children,
}: {
  icon: LucideIcon;
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-950/40 p-4">
      <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <Icon className="h-4 w-4" aria-hidden="true" />
        {title}
      </h3>
      {children}
    </section>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
      <ScanSearch className="h-10 w-10 text-slate-600" aria-hidden="true" />
      <p className="max-w-sm text-sm text-slate-400">
        Cole uma mensagem ou envie um print para ver a análise de risco.
      </p>
    </div>
  );
}

function LoadingState() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <div className="flex items-center gap-3 text-slate-300">
        <LoaderCircle
          className="h-5 w-5 animate-spin text-emerald-400"
          aria-hidden="true"
        />
        <span className="text-sm font-medium">Analisando a mensagem...</span>
      </div>
      <div className="mt-6 space-y-3">
        <div className="h-3 w-2/3 animate-pulse rounded bg-slate-800" />
        <div className="h-3 w-full animate-pulse rounded bg-slate-800" />
        <div className="h-3 w-4/5 animate-pulse rounded bg-slate-800" />
      </div>
    </div>
  );
}

function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-red-500/30 bg-red-500/10 p-5">
      <TriangleExclamationPoint
        className="mt-0.5 h-5 w-5 shrink-0 text-red-400"
        aria-hidden="true"
      />
      <div>
        <h2 className="text-sm font-semibold text-red-300">
          Não foi possível concluir a análise
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-red-100/80">{message}</p>
      </div>
    </div>
  );
}

export default function ResultCard({
  result = null,
  originalText = "",
  loading = false,
  error = null,
}: ResultCardProps) {
  const [copied, setCopied] = useState(false);
  const copyTimer = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimer.current !== null) {
        window.clearTimeout(copyTimer.current);
      }
    };
  }, []);

  if (loading) {
    return <LoadingState />;
  }

  if (error) {
    return <ErrorState message={error} />;
  }

  if (!result) {
    return <EmptyState />;
  }

  const analysis = result;
  const verdict = VERDICT_STYLES[analysis.verdict];
  const VerdictIcon = verdict.icon;
  const mode = MODE_STYLES[result.analysis_mode];
  const ModeIcon = mode.icon;
  const score = Math.max(0, Math.min(100, Math.round(result.risk_score)));

  const channelMeta = result.channel ? CHANNEL_META[result.channel] : null;
  const ChannelIcon = channelMeta?.icon ?? MessageSquare;
  const channelLabel = channelMeta?.label ?? "Canal não informado";

  const hasFallbackNote =
    result.analysis_mode === "heuristic_fallback" &&
    Boolean(result.llm_fallback_reason);
  const tactics = result.manipulation_tactics ?? [];
  const values = result.extracted_values ?? [];
  const urlAnalyses = result.url_analyses ?? [];
  const hasOriginalText = originalText.trim().length > 0;

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(
        buildReport(analysis, score, verdict.label),
      );
      setCopied(true);
      if (copyTimer.current !== null) {
        window.clearTimeout(copyTimer.current);
      }
      copyTimer.current = window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  function handleExport() {
    const blob = new Blob([JSON.stringify(result, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "scam-detector-analise.json";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <div className="space-y-4">
      <article className="relative overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl shadow-black/40">
        <div
          className={`pointer-events-none absolute inset-x-0 top-0 h-40 bg-linear-to-b ${verdict.glow} to-transparent`}
          aria-hidden="true"
        />

        <div className="relative p-6">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0 flex-1">
              <div className="flex items-start gap-3">
                <span
                  className={`rounded-xl border p-3 ${verdict.badge}`}
                  aria-hidden="true"
                >
                  <VerdictIcon className="h-7 w-7" />
                </span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${verdict.badge}`}
                    >
                      {verdict.label}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full border border-slate-700 bg-slate-800/60 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                      <ChannelIcon className="h-3.5 w-3.5" aria-hidden="true" />
                      {channelLabel}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full border border-slate-700 bg-slate-800/60 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                      <ModeIcon className="h-3.5 w-3.5" aria-hidden="true" />
                      {mode.label}
                    </span>
                    {hasFallbackNote && (
                      <span
                        title={result.llm_fallback_reason ?? undefined}
                        className="inline-flex cursor-help items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-300"
                      >
                        <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
                        Offline automático
                      </span>
                    )}
                  </div>
                  <h2 className="mt-2 text-lg font-semibold text-white">
                    {result.scam_type}
                  </h2>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={handleCopy}
                  className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
                    copied
                      ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                      : "border-slate-700 bg-slate-800/60 text-slate-200 hover:border-emerald-500/40 hover:bg-emerald-500/10 hover:text-emerald-300"
                  }`}
                >
                  {copied ? (
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  {copied ? "Copiado!" : "Copiar relatório"}
                </button>
                <button
                  type="button"
                  onClick={handleExport}
                  className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40 hover:bg-emerald-500/10 hover:text-emerald-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60"
                >
                  <Download className="h-3.5 w-3.5" aria-hidden="true" />
                  Exportar JSON
                </button>
              </div>
            </div>

            <RiskGauge score={score} ring={verdict.ring} accent={verdict.accent} />
          </div>

          <p className="mt-5 text-sm leading-relaxed text-slate-300">
            {result.summary}
          </p>

          <div className="mt-6 grid gap-4">
            {tactics.length > 0 && (
              <Section icon={Brain} title="Táticas de manipulação detectadas">
                <div className="grid gap-2 sm:grid-cols-2">
                  {tactics.map((tactic, index) => (
                    <div
                      key={`${index}-${tactic.name}`}
                      className="rounded-lg border border-purple-500/20 bg-purple-500/5 p-3"
                    >
                      <p className="text-sm font-semibold text-purple-200">
                        {tactic.name}
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-400">
                        {tactic.description}
                      </p>
                    </div>
                  ))}
                </div>
              </Section>
            )}

            {result.red_flags.length > 0 && (
              <Section icon={Flag} title="Sinais de alerta">
                <ul className="space-y-2">
                  {result.red_flags.map((flag, index) => (
                    <li
                      key={`${index}-${flag}`}
                      className="flex gap-2 text-sm leading-relaxed text-slate-300"
                    >
                      <TriangleExclamationPoint
                        className="mt-0.5 h-4 w-4 shrink-0 text-red-400"
                        aria-hidden="true"
                      />
                      <span>{flag}</span>
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            {values.length > 0 && (
              <Section icon={Banknote} title="Valores citados">
                <ul className="flex flex-wrap gap-2">
                  {values.map((value, index) => (
                    <li
                      key={`${index}-${value}`}
                      className="rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 font-mono text-xs font-semibold text-emerald-200 select-all"
                    >
                      {value}
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            {result.extracted_phones.length > 0 && (
              <Section icon={Phone} title="Telefones encontrados">
                <ul className="flex flex-wrap gap-2">
                  {result.extracted_phones.map((phone) => (
                    <li
                      key={phone}
                      className="rounded-md border border-slate-700 bg-slate-800/60 px-2 py-1 font-mono text-xs text-slate-200 select-all"
                    >
                      {phone}
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            {urlAnalyses.length === 0 && result.extracted_urls.length > 0 && (
              <Section icon={Link2} title="Links encontrados">
                <ul className="space-y-1.5">
                  {result.extracted_urls.map((url) => (
                    <li
                      key={url}
                      className="flex items-start gap-2 text-sm text-slate-300"
                    >
                      <Globe
                        className="mt-0.5 h-4 w-4 shrink-0 text-slate-500"
                        aria-hidden="true"
                      />
                      <span className="break-all font-mono text-xs leading-relaxed select-all">
                        {url}
                      </span>
                    </li>
                  ))}
                </ul>
              </Section>
            )}
          </div>
        </div>
      </article>

      {hasOriginalText && (
        <AnnotatedMessage
          text={originalText}
          highlightedPhrases={result.highlighted_phrases}
          channel={result.channel}
        />
      )}

      {urlAnalyses.length > 0 && (
        <UrlInspectorPanel analyses={urlAnalyses} />
      )}

      <ActionChecklist
        safeAction={result.safe_action}
        verdict={result.verdict}
        emergencySteps={result.emergency_steps}
        familyAlert={result.family_alert}
      />
    </div>
  );
}
