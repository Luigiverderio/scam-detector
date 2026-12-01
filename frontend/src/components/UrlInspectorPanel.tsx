import type { LucideIcon } from "lucide-react";
import {
  Link2,
  Lock,
  LockOpen,
  Scissors,
  ShieldAlert,
  TriangleAlert,
} from "lucide-react";
import type { UrlAnalysis, UrlRiskLevel } from "../types";

interface UrlInspectorPanelProps {
  analyses: UrlAnalysis[];
}

interface RiskStyle {
  label: string;
  badge: string;
  icon: LucideIcon;
}

const RISK_STYLES: Record<UrlRiskLevel, RiskStyle> = {
  alto: {
    label: "Risco alto",
    badge: "border-red-500/30 bg-red-500/10 text-red-300",
    icon: ShieldAlert,
  },
  medio: {
    label: "Risco médio",
    badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    icon: ShieldAlert,
  },
  baixo: {
    label: "Risco baixo",
    badge: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    icon: ShieldAlert,
  },
};

const HTTPS_OK_CLASS =
  "border-emerald-500/30 bg-emerald-500/10 text-emerald-300";
const HTTPS_BAD_CLASS = "border-red-500/30 bg-red-500/10 text-red-300";

export default function UrlInspectorPanel({
  analyses,
}: UrlInspectorPanelProps) {
  if (analyses.length === 0) {
    return null;
  }

  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-2xl shadow-black/40">
      <header className="mb-4 flex items-center gap-3">
        <span
          className="rounded-lg bg-slate-800/60 p-2 text-slate-300"
          aria-hidden="true"
        >
          <Link2 className="h-4 w-4" />
        </span>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Inspetor de links
          </p>
          <p className="text-sm font-medium text-slate-200">
            {analyses.length} {analyses.length === 1 ? "link" : "links"}{" "}
            analisado{analyses.length === 1 ? "" : "s"}
          </p>
        </div>
      </header>

      <div className="space-y-3">
        {analyses.map((analysis, index) => {
          const risk = RISK_STYLES[analysis.risk_level];
          const RiskIcon = risk.icon;
          const showFinalUrl =
            Boolean(analysis.final_url) && analysis.final_url !== analysis.url;

          return (
            <div
              key={`${index}-${analysis.url}`}
              className="rounded-xl border border-slate-800 bg-slate-950/40 p-4"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${risk.badge}`}
                >
                  <RiskIcon className="h-3.5 w-3.5" aria-hidden="true" />
                  {risk.label}
                </span>

                <span className="break-all font-mono text-sm text-slate-200">
                  {analysis.host}
                </span>

                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${
                    analysis.uses_https ? HTTPS_OK_CLASS : HTTPS_BAD_CLASS
                  }`}
                >
                  {analysis.uses_https ? (
                    <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <LockOpen className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  {analysis.uses_https ? "HTTPS" : "Sem HTTPS"}
                </span>

                {analysis.is_shortener && (
                  <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-xs font-medium text-amber-300">
                    <Scissors className="h-3.5 w-3.5" aria-hidden="true" />
                    Encurtador
                  </span>
                )}
              </div>

              {analysis.impersonated_brand && (
                <div className="mt-3 flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">
                  <TriangleAlert
                    className="mt-0.5 h-4 w-4 shrink-0 text-red-400"
                    aria-hidden="true"
                  />
                  <span>
                    Imitando:{" "}
                    <strong className="font-semibold">
                      {analysis.impersonated_brand}
                    </strong>
                  </span>
                </div>
              )}

              <div className="mt-3 space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  URL
                </p>
                <p className="break-all font-mono text-xs leading-relaxed text-slate-300 select-all">
                  {analysis.url}
                </p>

                {showFinalUrl && (
                  <div className="pt-1">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Destino real:
                    </p>
                    <p className="mt-1 break-all font-mono text-xs leading-relaxed text-amber-200/90 select-all">
                      {analysis.final_url}
                    </p>
                  </div>
                )}
              </div>

              {analysis.flags.length > 0 && (
                <ul className="mt-3 space-y-1.5">
                  {analysis.flags.map((flag, flagIndex) => (
                    <li
                      key={`${flagIndex}-${flag}`}
                      className="flex gap-2 text-xs leading-relaxed text-slate-400"
                    >
                      <TriangleAlert
                        className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400"
                        aria-hidden="true"
                      />
                      <span>{flag}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </article>
  );
}
