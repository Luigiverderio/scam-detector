import { useEffect, useState } from "react";
import { Cpu, ShieldCheck, TriangleExclamationPoint } from "lucide-react";
import AnalyzerForm from "./components/AnalyzerForm";
import ExampleChips from "./components/ExampleChips";
import HistoryPanel from "./components/HistoryPanel";
import ResultCard from "./components/ResultCard";
import { SCAM_EXAMPLES } from "./data/examples";
import { analyzeSubmission, checkHealth } from "./services/api";
import {
  clearHistory,
  deleteHistoryEntry,
  loadHistory,
  saveHistoryEntry,
} from "./services/history";
import type {
  AnalyzeResponse,
  Channel,
  HistoryEntry,
  ScamExample,
} from "./types";

type ApiStatus = "checking" | "online" | "offline";

const API_STATUS: Record<
  ApiStatus,
  { label: string; dot: string; text: string }
> = {
  checking: {
    label: "Verificando API...",
    dot: "bg-amber-400",
    text: "text-amber-300",
  },
  online: {
    label: "API online",
    dot: "bg-emerald-400",
    text: "text-emerald-300",
  },
  offline: {
    label: "API offline",
    dot: "bg-red-400",
    text: "text-red-300",
  },
};

const CHANNEL_ALIASES: Record<string, Channel> = {
  whatsapp: "whatsapp",
  sms: "sms",
  email: "email",
  "e-mail": "email",
  social: "social",
  "redes sociais": "social",
  other: "other",
  outro: "other",
};

function channelFromExample(value: string): Channel {
  const key = value.trim().toLowerCase();
  return CHANNEL_ALIASES[key] ?? "other";
}

function App() {
  const [text, setText] = useState("");
  const [channel, setChannel] = useState<Channel>("whatsapp");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [analyzedText, setAnalyzedText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  const [llmConfigured, setLlmConfigured] = useState<boolean | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>(() => loadHistory());
  const [activeHistoryId, setActiveHistoryId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    checkHealth()
      .then((health) => {
        if (!active) return;
        setApiStatus("online");
        setLlmConfigured(health.llm_configured);
      })
      .catch(() => {
        if (!active) return;
        setApiStatus("offline");
        setLlmConfigured(null);
      });

    return () => {
      active = false;
    };
  }, []);

  async function runAnalysis(payload: {
    text: string;
    imageFile: File | null;
    channel: Channel;
  }) {
    setLoading(true);
    setError(null);
    setResult(null);
    setActiveHistoryId(null);

    try {
      const data = await analyzeSubmission(payload);
      setResult(data);
      setAnalyzedText(payload.text.trim());

      const updated = saveHistoryEntry({
        channel: payload.channel,
        inputText: payload.text.trim(),
        hasImage: Boolean(payload.imageFile),
        result: data,
      });
      setHistory(updated);
      setActiveHistoryId(updated[0]?.id ?? null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível analisar a mensagem.",
      );
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit() {
    if (loading) return;
    if (!text.trim() && !imageFile) return;
    void runAnalysis({ text, imageFile, channel });
  }

  function handleClear() {
    setText("");
    setImageFile(null);
    setResult(null);
    setAnalyzedText("");
    setError(null);
    setActiveHistoryId(null);
  }

  function handleExampleSelect(example: ScamExample) {
    if (loading) return;
    const exampleChannel = channelFromExample(example.channel);
    setText(example.text);
    setChannel(exampleChannel);
    setImageFile(null);
    void runAnalysis({
      text: example.text,
      imageFile: null,
      channel: exampleChannel,
    });
  }

  function handleHistorySelect(entry: HistoryEntry) {
    setText(entry.inputText);
    setChannel(entry.channel);
    setAnalyzedText(entry.inputText);
    setResult(entry.result);
    setImageFile(null);
    setError(null);
    setActiveHistoryId(entry.id);
  }

  function handleHistoryDelete(id: string) {
    setHistory(deleteHistoryEntry(id));
    if (activeHistoryId === id) setActiveHistoryId(null);
  }

  function handleHistoryClear() {
    setHistory(clearHistory());
    setActiveHistoryId(null);
  }

  const status = API_STATUS[apiStatus];

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-6xl px-4 py-8">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-3">
            <span
              className="rounded-2xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-emerald-400"
              aria-hidden="true"
            >
              <ShieldCheck className="h-7 w-7" />
            </span>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white">
                Scam Detector
              </h1>
              <p className="mt-1 max-w-xl text-sm leading-relaxed text-slate-400">
                Analise mensagens e prints suspeitos (WhatsApp, SMS, e-mail) em
                segundos — foco em golpes no Brasil.
              </p>
            </div>
          </div>

          <div className="flex shrink-0 flex-col items-start gap-2 sm:items-end">
            <div
              className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/80 px-3 py-1.5 text-xs font-medium"
              role="status"
              aria-live="polite"
            >
              <span
                className={`h-2 w-2 rounded-full ${status.dot}`}
                aria-hidden="true"
              />
              <span className={status.text}>{status.label}</span>
            </div>

            {apiStatus === "online" && llmConfigured !== null && (
              <div
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                  llmConfigured
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                    : "border-slate-700 bg-slate-900/80 text-slate-400"
                }`}
              >
                <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
                {llmConfigured ? "IA ativa" : "Modo heurístico"}
              </div>
            )}
          </div>
        </header>

        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
          <section className="space-y-5">
            <ExampleChips
              examples={SCAM_EXAMPLES}
              onSelect={handleExampleSelect}
              disabled={loading}
            />

            <AnalyzerForm
              text={text}
              onTextChange={setText}
              channel={channel}
              onChannelChange={setChannel}
              imageFile={imageFile}
              onImageChange={setImageFile}
              onSubmit={handleSubmit}
              onClear={handleClear}
              loading={loading}
            />

            {error && (
              <div
                role="alert"
                className="flex items-start gap-3 rounded-2xl border border-red-500/30 bg-red-500/10 p-5"
              >
                <TriangleExclamationPoint
                  className="mt-0.5 h-5 w-5 shrink-0 text-red-400"
                  aria-hidden="true"
                />
                <div>
                  <h2 className="text-sm font-semibold text-red-300">
                    Não foi possível concluir a análise
                  </h2>
                  <p className="mt-1 text-sm leading-relaxed text-red-100/80">
                    {error}
                  </p>
                </div>
              </div>
            )}

            {result && (
              <ResultCard result={result} originalText={analyzedText} />
            )}
          </section>

          <aside className="lg:sticky lg:top-6">
            <HistoryPanel
              entries={history}
              activeId={activeHistoryId}
              onSelect={handleHistorySelect}
              onDelete={handleHistoryDelete}
              onClear={handleHistoryClear}
            />
          </aside>
        </div>

        <footer className="mt-10 border-t border-slate-800 pt-5 text-center text-xs leading-relaxed text-slate-500">
          Hack Brasil MVP · Nunca clique em links suspeitos nem compartilhe
          códigos por mensagem.
        </footer>
      </div>
    </main>
  );
}

export default App;
