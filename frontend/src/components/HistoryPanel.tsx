import type { LucideIcon } from "lucide-react";
import {
  Eraser,
  History,
  Inbox,
  ShieldCheck,
  ShieldExclamationPoint,
  ShieldX,
  Trash2,
} from "lucide-react";
import type { Channel, HistoryEntry, Verdict } from "../types";
import { computeHistoryStats } from "../services/history";

interface HistoryPanelProps {
  entries: HistoryEntry[];
  activeId: string | null;
  onSelect: (entry: HistoryEntry) => void;
  onDelete: (id: string) => void;
  onClear: () => void;
}

interface VerdictStyle {
  label: string;
  icon: LucideIcon;
  badge: string;
}

const VERDICT_STYLES: Record<Verdict, VerdictStyle> = {
  seguro: {
    label: "Seguro",
    icon: ShieldCheck,
    badge: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
  },
  suspeito: {
    label: "Suspeito",
    icon: ShieldExclamationPoint,
    badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  },
  provavel_golpe: {
    label: "Provável golpe",
    icon: ShieldX,
    badge: "border-red-500/30 bg-red-500/10 text-red-300",
  },
};

const CHANNEL_LABELS: Record<Channel, string> = {
  whatsapp: "WhatsApp",
  sms: "SMS",
  email: "E-mail",
  social: "Redes Sociais",
  other: "Mensagem",
};

function formatTimestamp(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/40 p-3 text-center">
      <p className="text-lg font-bold tabular-nums text-white">{value}</p>
      <p className="mt-0.5 text-[11px] font-medium uppercase tracking-wider text-slate-500">
        {label}
      </p>
    </div>
  );
}

export default function HistoryPanel({
  entries,
  activeId,
  onSelect,
  onDelete,
  onClear,
}: HistoryPanelProps) {
  const stats = computeHistoryStats(entries);
  const scamRatePercent = Math.round(stats.scamRate * 100);

  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-2xl shadow-black/40">
      <header className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="rounded-lg bg-slate-800/60 p-2 text-slate-300"
            aria-hidden="true"
          >
            <History className="h-4 w-4" />
          </span>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Histórico
            </p>
            <p className="text-sm font-medium text-slate-200">
              {stats.total}{" "}
              {stats.total === 1 ? "análise salva" : "análises salvas"}
            </p>
          </div>
        </div>

        {entries.length > 0 && (
          <button
            type="button"
            onClick={onClear}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-1.5 text-xs font-semibold text-slate-300 transition hover:border-red-500/40 hover:bg-red-500/10 hover:text-red-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400/60"
          >
            <Eraser className="h-3.5 w-3.5" aria-hidden="true" />
            Limpar tudo
          </button>
        )}
      </header>

      {entries.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-slate-800 bg-slate-950/40 p-8 text-center">
          <Inbox className="h-8 w-8 text-slate-600" aria-hidden="true" />
          <p className="max-w-xs text-sm leading-relaxed text-slate-400">
            Nenhuma análise salva ainda. As análises ficam apenas no seu
            navegador.
          </p>
        </div>
      ) : (
        <>
          <div className="mb-4 rounded-xl border border-slate-800 bg-slate-950/40 p-3">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Resumo da Sessão
            </p>
            <div className="grid grid-cols-3 gap-2">
              <StatCard label="Analisadas" value={String(stats.total)} />
              <StatCard label="Golpes" value={String(stats.scams)} />
              <StatCard label="Taxa de golpe" value={`${scamRatePercent}%`} />
            </div>
            {stats.topScamType && (
              <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-400">
                <span className="font-semibold text-slate-300">
                  Mais frequente:
                </span>
                <span className="truncate">{stats.topScamType}</span>
              </p>
            )}
          </div>

          <ul className="space-y-2">
            {entries.map((entry) => {
              const verdict =
                VERDICT_STYLES[entry.result.verdict] ?? VERDICT_STYLES.suspeito;
              const VerdictIcon = verdict.icon;
              const score = Math.max(
                0,
                Math.min(100, Math.round(entry.result.risk_score)),
              );
              const channelLabel =
                CHANNEL_LABELS[entry.channel] ?? CHANNEL_LABELS.other;
              const snippet =
                entry.inputText.trim().length > 0
                  ? entry.inputText
                  : "Imagem enviada";
              const isActive = activeId === entry.id;

              return (
                <li key={entry.id} className="group relative">
                  <button
                    type="button"
                    onClick={() => onSelect(entry)}
                    aria-pressed={isActive}
                    className={`w-full rounded-xl border p-3 pr-12 text-left transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
                      isActive
                        ? "border-emerald-500/50 bg-slate-800/70"
                        : "border-slate-800 bg-slate-950/40 hover:border-slate-700 hover:bg-slate-800/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${verdict.badge}`}
                      >
                        <VerdictIcon className="h-3 w-3" aria-hidden="true" />
                        {verdict.label}
                      </span>
                      <span className="shrink-0 text-xs font-semibold tabular-nums text-slate-300">
                        {score}/100
                      </span>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-0.5">
                      <span className="truncate text-sm font-semibold text-slate-100">
                        {entry.result.scam_type}
                      </span>
                      <span className="text-xs text-slate-500">
                        &middot; {channelLabel}
                      </span>
                    </div>

                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-400">
                      {snippet}
                    </p>

                    <p className="mt-1.5 text-[11px] font-medium text-slate-500">
                      {formatTimestamp(entry.createdAt)}
                    </p>
                  </button>

                  <button
                    type="button"
                    onClick={(event) => {
                      event.stopPropagation();
                      onDelete(entry.id);
                    }}
                    aria-label="Remover análise do histórico"
                    className="absolute right-2.5 top-2.5 rounded-lg p-1.5 text-slate-500 transition hover:bg-red-500/10 hover:text-red-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400/60"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </article>
  );
}
