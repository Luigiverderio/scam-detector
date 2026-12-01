import { useEffect, useRef, useState } from "react";
import type { ClipboardEvent, DragEvent } from "react";
import {
  ClipboardPaste,
  FileImage,
  Globe,
  ImagePlus,
  LoaderCircle,
  Mail,
  MessageCircle,
  MessageSquare,
  Share2,
  Sparkles,
  TriangleExclamationPoint,
  X,
} from "lucide-react";
import type { Channel } from "../types";

interface AnalyzerFormProps {
  text: string;
  onTextChange: (value: string) => void;
  channel: Channel;
  onChannelChange: (channel: Channel) => void;
  imageFile: File | null;
  onImageChange: (file: File | null) => void;
  onSubmit: () => void;
  onClear: () => void;
  loading: boolean;
}

const MAX_FILE_SIZE = 5 * 1024 * 1024;
const ACCEPTED_TYPES = ["image/png", "image/jpeg", "image/webp"];
const ACCEPT_ATTR = ACCEPTED_TYPES.join(",");

const CHANNEL_OPTIONS: Array<{
  value: Channel;
  label: string;
  icon: typeof MessageCircle;
}> = [
  { value: "whatsapp", label: "WhatsApp", icon: MessageCircle },
  { value: "sms", label: "SMS", icon: MessageSquare },
  { value: "email", label: "E-mail", icon: Mail },
  { value: "social", label: "Redes Sociais", icon: Share2 },
  { value: "other", label: "Outro", icon: Globe },
];

export default function AnalyzerForm({
  text,
  onTextChange,
  channel,
  onChannelChange,
  imageFile,
  onImageChange,
  onSubmit,
  onClear,
  loading,
}: AnalyzerFormProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    if (!imageFile) {
      setPreviewUrl(null);
      return;
    }

    const url = URL.createObjectURL(imageFile);
    setPreviewUrl(url);

    return () => URL.revokeObjectURL(url);
  }, [imageFile]);

  function acceptFile(file: File | null | undefined) {
    if (!file) return;

    if (!ACCEPTED_TYPES.includes(file.type)) {
      setWarning("Formato não suportado. Envie uma imagem PNG, JPEG ou WebP.");
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setWarning("A imagem excede o limite de 5 MB. Escolha um arquivo menor.");
      return;
    }

    setWarning(null);
    onImageChange(file);
  }

  function handlePaste(event: ClipboardEvent<HTMLTextAreaElement>) {
    const items = event.clipboardData?.items;
    if (!items) return;

    for (let index = 0; index < items.length; index += 1) {
      const item = items[index];
      if (item.kind === "file" && item.type.startsWith("image/")) {
        const file = item.getAsFile();
        if (file) {
          event.preventDefault();
          acceptFile(file);
        }
        return;
      }
    }
  }

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    if (!dragging) setDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    acceptFile(event.dataTransfer?.files?.[0]);
  }

  function handleRemoveImage() {
    onImageChange(null);
    setWarning(null);
  }

  function handleClear() {
    setWarning(null);
    onClear();
  }

  const canSubmit = !loading && (text.trim().length > 0 || imageFile !== null);

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (canSubmit) onSubmit();
      }}
      className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-2xl shadow-black/40"
    >
      <div className="mb-4">
        <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
          Canal da mensagem
        </p>
        <div
          className="flex flex-wrap gap-2"
          role="group"
          aria-label="Canal da mensagem"
        >
          {CHANNEL_OPTIONS.map((option) => {
            const ChannelIcon = option.icon;
            const active = channel === option.value;

            return (
              <button
                key={option.value}
                type="button"
                onClick={() => onChannelChange(option.value)}
                aria-pressed={active}
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
                  active
                    ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                    : "border-slate-800 bg-slate-950/40 text-slate-400 hover:border-slate-700 hover:text-slate-200"
                }`}
              >
                <ChannelIcon className="h-3.5 w-3.5" aria-hidden="true" />
                {option.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mb-2 flex items-center justify-between gap-3">
        <label
          htmlFor="scam-text"
          className="text-sm font-semibold text-slate-200"
        >
          Mensagem suspeita
        </label>
        <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
          <ClipboardPaste className="h-3.5 w-3.5" aria-hidden="true" />
          Ctrl+V para colar um print
        </span>
      </div>

      <textarea
        id="scam-text"
        value={text}
        onChange={(event) => onTextChange(event.target.value)}
        onPaste={handlePaste}
        placeholder="Cole aqui a mensagem suspeita (WhatsApp, SMS, e-mail) ou pressione Ctrl+V para colar um print..."
        className="min-h-44 w-full resize-y rounded-xl border border-slate-800 bg-slate-950/60 p-4 text-sm leading-relaxed text-slate-100 placeholder:text-slate-500 focus:border-emerald-500/50 focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
      />

      <div className="mt-4">
        {imageFile ? (
          <div className="flex items-center gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-3">
            {previewUrl ? (
              <img
                src={previewUrl}
                alt="Pré-visualização do print selecionado"
                className="h-20 w-20 shrink-0 rounded-lg border border-slate-800 object-cover"
              />
            ) : (
              <span className="flex h-20 w-20 shrink-0 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-slate-500">
                <FileImage className="h-8 w-8" aria-hidden="true" />
              </span>
            )}

            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-slate-200">
                {imageFile.name}
              </p>
              <p className="text-xs text-slate-500">
                {(imageFile.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>

            <button
              type="button"
              onClick={handleRemoveImage}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-red-500/40 hover:bg-red-500/10 hover:text-red-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400/60"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
              Remover print
            </button>
          </div>
        ) : (
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT_ATTR}
              className="hidden"
              onChange={(event) => {
                acceptFile(event.target.files?.[0]);
                event.target.value = "";
              }}
            />
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              className={`flex w-full flex-col items-center justify-center gap-1.5 rounded-xl border border-dashed px-4 py-6 text-center transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 ${
                dragging
                  ? "border-emerald-500/60 bg-emerald-500/10"
                  : "border-slate-700 bg-slate-950/40 hover:border-slate-600 hover:bg-slate-900"
              }`}
            >
              <ImagePlus
                className={`h-6 w-6 ${dragging ? "text-emerald-400" : "text-slate-500"}`}
                aria-hidden="true"
              />
              <span className="text-sm font-medium text-slate-200">
                Enviar print
              </span>
              <span className="text-xs text-slate-500">
                Arraste e solte ou clique · PNG, JPEG ou WebP · até 5 MB
              </span>
            </button>
          </div>
        )}
      </div>

      {warning && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-200"
        >
          <TriangleExclamationPoint
            className="mt-0.5 h-4 w-4 shrink-0 text-amber-400"
            aria-hidden="true"
          />
          <span>{warning}</span>
        </div>
      )}

      <div className="mt-5 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-end">
        <button
          type="button"
          onClick={handleClear}
          disabled={loading}
          className="inline-flex items-center justify-center rounded-xl border border-slate-700 bg-slate-800/60 px-4 py-2.5 text-sm font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-400/60 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Limpar
        </button>

        <button
          type="submit"
          disabled={!canSubmit}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        >
          {loading ? (
            <>
              <LoaderCircle
                className="h-4 w-4 animate-spin"
                aria-hidden="true"
              />
              Analisando...
            </>
          ) : (
            <>
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Analisar mensagem
            </>
          )}
        </button>
      </div>
    </form>
  );
}
