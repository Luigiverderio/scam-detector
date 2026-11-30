import { useEffect, useState } from "react";
import { ShieldCheck, TriangleExclamationPoint } from "lucide-react";
import AnalyzerForm from "./components/AnalyzerForm";
import ExampleChips from "./components/ExampleChips";
import ResultCard from "./components/ResultCard";
import { SCAM_EXAMPLES } from "./data/examples";
import { analyzeSubmission, checkHealth } from "./services/api";
import type { AnalyzeResponse, ScamExample } from "./types";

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

function App() {
  const [text, setText] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");

  useEffect(() => {
    let active = true;

    checkHealth()
      .then(() => {
        if (active) setApiStatus("online");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });

    return () => {
      active = false;
    };
  }, []);

  async function runAnalysis(payload: {
    text: string;
    imageFile: File | null;
  }) {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await analyzeSubmission(payload);
      setResult(data);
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
    void runAnalysis({ text, imageFile });
  }

  function handleClear() {
    setText("");
    setImageFile(null);
    setResult(null);
    setError(null);
  }

  function handleExampleSelect(example: ScamExample) {
    if (loading) return;
    setText(example.text);
    setImageFile(null);
    void runAnalysis({ text: example.text, imageFile: null });
  }

  const status = API_STATUS[apiStatus];

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-3xl px-4 py-8">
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

          <div
            className="inline-flex shrink-0 items-center gap-2 rounded-full border border-slate-800 bg-slate-900/80 px-3 py-1.5 text-xs font-medium"
            role="status"
            aria-live="polite"
          >
            <span
              className={`h-2 w-2 rounded-full ${status.dot}`}
              aria-hidden="true"
            />
            <span className={status.text}>{status.label}</span>
          </div>
        </header>

        <section className="mt-8 space-y-5">
          <ExampleChips
            examples={SCAM_EXAMPLES}
            onSelect={handleExampleSelect}
            disabled={loading}
          />

          <AnalyzerForm
            text={text}
            onTextChange={setText}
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

          {result && <ResultCard result={result} />}
        </section>

        <footer className="mt-10 border-t border-slate-800 pt-5 text-center text-xs leading-relaxed text-slate-500">
          Hack Brasil MVP · Nunca clique em links suspeitos nem compartilhe
          códigos por mensagem.
        </footer>
      </div>
    </main>
  );
}

export default App;
