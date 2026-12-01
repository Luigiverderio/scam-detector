import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import {
  Check,
  Copy,
  ListChecks,
  MessageCircle,
  ShieldCheck,
  Siren,
} from "lucide-react";
import type { Verdict } from "../types";

interface ActionChecklistProps {
  safeAction: string;
  verdict: Verdict;
  emergencySteps?: string[];
  familyAlert?: string;
}

type TabKey = "now" | "emergency";

const CHECKLIST_ACTIONS: Record<Verdict, string[]> = {
  seguro: [
    "Confira se o remetente é realmente quem diz ser",
    "Não compartilhe dados pessoais sem confirmar pelo canal oficial",
    "Na dúvida, acesse o app ou site oficial digitando o endereço",
  ],
  suspeito: [
    "Não clique em links nem baixe anexos da mensagem",
    "Não faça Pix nem transferências para esse contato",
    "Confira a informação no app oficial do banco ou da empresa",
    "Bloqueie e denuncie o remetente",
  ],
  provavel_golpe: [
    "Não clique em links nem responda à mensagem",
    "Não faça Pix, transferência nem pague boletos",
    "Confira no app oficial se há algo pendente",
    "Bloqueie e denuncie o remetente",
  ],
};

const DEFAULT_EMERGENCY_STEPS = [
  "Se fez um Pix, contate seu banco imediatamente e peça o bloqueio e o MED (Mecanismo Especial de Devolução).",
  "Registre um Boletim de Ocorrência (BO online) na delegacia virtual do seu estado.",
  "Troque as senhas das contas afetadas e ative a verificação em duas etapas (2FA).",
  "Avise pessoas próximas para que não caiam no mesmo golpe.",
];

const EMERGENCY_REGEX = /\b(MED|Pix|BO|2FA)\b/gi;

const EMERGENCY_MARK_CLASS =
  "rounded bg-amber-500/25 px-1 py-0.5 font-semibold text-amber-200";

function renderEmergencyStep(step: string): ReactNode {
  const parts = step.split(EMERGENCY_REGEX);

  return (
    <>
      {parts.map((part, index) =>
        index % 2 === 1 ? (
          <mark key={index} className={EMERGENCY_MARK_CLASS}>
            {part}
          </mark>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </>
  );
}

export default function ActionChecklist({
  safeAction,
  verdict,
  emergencySteps,
  familyAlert,
}: ActionChecklistProps) {
  const [tab, setTab] = useState<TabKey>("now");
  const [checkedByVerdict, setCheckedByVerdict] = useState<
    Record<Verdict, Record<number, boolean>>
  >({
    seguro: {},
    suspeito: {},
    provavel_golpe: {},
  });
  const [copied, setCopied] = useState(false);
  const copyTimer = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimer.current !== null) {
        window.clearTimeout(copyTimer.current);
      }
    };
  }, []);

  const actions = CHECKLIST_ACTIONS[verdict];
  const steps =
    emergencySteps && emergencySteps.length > 0
      ? emergencySteps
      : DEFAULT_EMERGENCY_STEPS;
  const showEmergency = steps.length > 0 || verdict !== "seguro";
  const activeTab: TabKey =
    tab === "emergency" && showEmergency ? "emergency" : "now";
  const alertText = familyAlert?.trim() ?? "";
  const checked = checkedByVerdict[verdict];

  function toggle(index: number) {
    setCheckedByVerdict((prev) => ({
      ...prev,
      [verdict]: { ...prev[verdict], [index]: !prev[verdict][index] },
    }));
  }

  async function handleCopy() {
    if (!alertText) {
      return;
    }

    try {
      await navigator.clipboard.writeText(alertText);
      setCopied(true);
      if (copyTimer.current !== null) {
        window.clearTimeout(copyTimer.current);
      }
      copyTimer.current = window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-2xl shadow-black/40">
      <header className="mb-4 flex items-center gap-3">
        <span
          className="rounded-lg bg-slate-800/60 p-2 text-slate-300"
          aria-hidden="true"
        >
          <ListChecks className="h-4 w-4" />
        </span>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Plano de ação
          </p>
          <p className="text-sm font-medium text-slate-200">
            Próximos passos recomendados
          </p>
        </div>
      </header>

      <div className="flex gap-1 rounded-xl border border-slate-800 bg-slate-950/60 p-1">
        <button
          type="button"
          onClick={() => setTab("now")}
          className={`flex-1 rounded-lg px-3 py-2 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
            activeTab === "now"
              ? "bg-slate-800 text-white"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          O que fazer agora
        </button>

        {showEmergency && (
          <button
            type="button"
            onClick={() => setTab("emergency")}
            className={`flex-1 rounded-lg px-3 py-2 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400/60 ${
              activeTab === "emergency"
                ? "bg-red-500/20 text-red-200"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Já cliquei / fiz o Pix
          </button>
        )}
      </div>

      {activeTab === "now" ? (
        <div className="mt-4">
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
            <div className="flex items-start gap-3">
              <span
                className="rounded-lg bg-emerald-500/15 p-2 text-emerald-400"
                aria-hidden="true"
              >
                <ShieldCheck className="h-5 w-5" />
              </span>
              <div>
                <h3 className="text-sm font-semibold text-emerald-300">
                  O que fazer agora
                </h3>
                <p className="mt-1 text-sm leading-relaxed text-emerald-100/90">
                  {safeAction}
                </p>
              </div>
            </div>
          </div>

          <ul className="mt-4 space-y-2">
            {actions.map((action, index) => {
              const isChecked = checked[index] ?? false;

              return (
                <li key={`${index}-${action}`}>
                  <label
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition ${
                      isChecked
                        ? "border-emerald-500/40 bg-emerald-500/10"
                        : "border-slate-800 bg-slate-950/40 hover:border-slate-700"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => toggle(index)}
                      className="peer sr-only"
                    />
                    <span
                      className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition peer-focus-visible:ring-2 peer-focus-visible:ring-emerald-400/60 ${
                        isChecked
                          ? "border-emerald-400 bg-emerald-500 text-slate-950"
                          : "border-slate-600 bg-slate-900 text-transparent"
                      }`}
                      aria-hidden="true"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </span>
                    <span
                      className={`text-sm leading-relaxed ${
                        isChecked
                          ? "text-slate-400 line-through"
                          : "text-slate-200"
                      }`}
                    >
                      {action}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </div>
      ) : (
        <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 p-4">
          <div className="flex items-start gap-3">
            <span
              className="rounded-lg bg-red-500/15 p-2 text-red-400"
              aria-hidden="true"
            >
              <Siren className="h-5 w-5" />
            </span>
            <div>
              <h3 className="text-sm font-semibold text-red-300">
                Já cliquei / fiz o Pix
              </h3>
              <p className="mt-1 text-sm leading-relaxed text-red-100/80">
                Aja rápido para reduzir o prejuízo:
              </p>
            </div>
          </div>

          <ol className="mt-4 space-y-2">
            {steps.map((step, index) => (
              <li
                key={`${index}-${step}`}
                className="flex gap-3 rounded-lg border border-red-500/20 bg-slate-950/40 p-3 text-sm leading-relaxed text-slate-200"
              >
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-red-500/20 text-xs font-bold text-red-300">
                  {index + 1}
                </span>
                <span>{renderEmergencyStep(step)}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {alertText.length > 0 && (
        <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950/40 p-4">
          <div className="flex items-start gap-3">
            <span
              className="rounded-lg bg-emerald-500/15 p-2 text-emerald-400"
              aria-hidden="true"
            >
              <MessageCircle className="h-5 w-5" />
            </span>
            <div className="min-w-0 flex-1">
              <h3 className="text-sm font-semibold text-slate-200">
                Alertar família no WhatsApp
              </h3>
              <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed text-slate-300">
                {alertText}
              </p>

              <button
                type="button"
                onClick={handleCopy}
                className={`mt-3 inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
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
                {copied ? "Copiado!" : "Copiar aviso"}
              </button>
            </div>
          </div>
        </div>
      )}
    </article>
  );
}
