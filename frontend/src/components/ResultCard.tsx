import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import {
  Cpu,
  Flag,
  Gauge,
  Globe,
  Highlighter,
  Lightbulb,
  Link2,
  LoaderCircle,
  Phone,
  ScanSearch,
  ShieldCheck,
  ShieldExclamationPoint,
  ShieldX,
  Sparkles,
  TriangleExclamationPoint,
} from "lucide-react";
import type { AnalysisMode, AnalyzeResponse, Verdict } from "../types";

interface ResultCardProps {
  result?: AnalyzeResponse | null;
  loading?: boolean;
  error?: string | null;
}

interface VerdictStyle {
  label: string;
  icon: LucideIcon;
  accent: string;
  badge: string;
  bar: string;
  glow: string;
}

const VERDICT_STYLES: Record<Verdict, VerdictStyle> = {
  seguro: {
    label: "Seguro",
    icon: ShieldCheck,
    accent: "text-emerald-400",
    badge: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    bar: "bg-emerald-500",
    glow: "from-emerald-500/10",
  },
  suspeito: {
    label: "Suspeito",
    icon: ShieldExclamationPoint,
    accent: "text-amber-400",
    badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    bar: "bg-amber-500",
    glow: "from-amber-500/10",
  },
  provavel_golpe: {
    label: "Provável golpe",
    icon: ShieldX,
    accent: "text-red-400",
    badge: "border-red-500/30 bg-red-500/10 text-red-300",
    bar: "bg-red-500",
    glow: "from-red-500/10",
  },
};

const MODE_STYLES: Record<AnalysisMode, { label: string; icon: LucideIcon }> = {
  llm: { label: "Análise por IA", icon: Sparkles },
  heuristic_fallback: { label: "Análise heurística", icon: Cpu },
};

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
  loading = false,
  error = null,
}: ResultCardProps) {
  if (loading) {
    return <LoadingState />;
  }

  if (error) {
    return <ErrorState message={error} />;
  }

  if (!result) {
    return <EmptyState />;
  }

  const verdict = VERDICT_STYLES[result.verdict];
  const VerdictIcon = verdict.icon;
  const mode = MODE_STYLES[result.analysis_mode];
  const ModeIcon = mode.icon;
  const score = Math.max(0, Math.min(100, Math.round(result.risk_score)));

  return (
    <article className="relative overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl shadow-black/40">
      <div
        className={`pointer-events-none absolute inset-x-0 top-0 h-40 bg-linear-to-b ${verdict.glow} to-transparent`}
        aria-hidden="true"
      />

      <div className="relative p-6">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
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
                  <ModeIcon className="h-3.5 w-3.5" aria-hidden="true" />
                  {mode.label}
                </span>
              </div>
              <h2 className="mt-2 text-lg font-semibold text-white">
                {result.scam_type}
              </h2>
            </div>
          </div>

          <div className="shrink-0 sm:text-right">
            <div className="flex items-baseline gap-1 sm:justify-end">
              <span
                className={`text-4xl font-bold tabular-nums ${verdict.accent}`}
              >
                {score}
              </span>
              <span className="text-sm text-slate-500">/100</span>
            </div>
            <p className="flex items-center gap-1 text-xs font-medium uppercase tracking-wider text-slate-500 sm:justify-end">
              <Gauge className="h-3.5 w-3.5" aria-hidden="true" />
              Risco
            </p>
          </div>
        </div>

        <div className="mt-5">
          <div
            className="h-2 w-full overflow-hidden rounded-full bg-slate-800"
            role="meter"
            aria-valuenow={score}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Nível de risco"
          >
            <div
              className={`h-full rounded-full ${verdict.bar} transition-all duration-500`}
              style={{ width: `${score}%` }}
            />
          </div>
        </div>

        <p className="mt-5 text-sm leading-relaxed text-slate-300">
          {result.summary}
        </p>

        <div className="mt-6 grid gap-4">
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

          {result.highlighted_phrases.length > 0 && (
            <Section icon={Highlighter} title="Trechos destacados">
              <div className="flex flex-wrap gap-2">
                {result.highlighted_phrases.map((phrase, index) => (
                  <span
                    key={`${index}-${phrase}`}
                    className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-xs font-medium text-amber-200"
                  >
                    &ldquo;{phrase}&rdquo;
                  </span>
                ))}
              </div>
            </Section>
          )}

          {result.extracted_urls.length > 0 && (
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
        </div>

        <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
          <div className="flex items-start gap-3">
            <span
              className="rounded-lg bg-emerald-500/15 p-2 text-emerald-400"
              aria-hidden="true"
            >
              <Lightbulb className="h-5 w-5" />
            </span>
            <div>
              <h3 className="text-sm font-semibold text-emerald-300">
                O que fazer agora
              </h3>
              <p className="mt-1 text-sm leading-relaxed text-emerald-100/90">
                {result.safe_action}
              </p>
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
