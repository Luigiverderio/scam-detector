import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import {
  Mail,
  MessageCircle,
  MessageSquare,
  Share2,
  Smartphone,
} from "lucide-react";
import type { Channel } from "../types";

interface AnnotatedMessageProps {
  text: string;
  highlightedPhrases: string[];
  channel?: Channel;
}

interface ChannelMeta {
  label: string;
  icon: LucideIcon;
}

const CHANNEL_META: Record<Channel, ChannelMeta> = {
  whatsapp: { label: "WhatsApp", icon: MessageCircle },
  sms: { label: "SMS", icon: Smartphone },
  email: { label: "E-mail", icon: Mail },
  social: { label: "Redes Sociais", icon: Share2 },
  other: { label: "Mensagem", icon: MessageSquare },
};

const MARK_CLASS =
  "rounded bg-amber-500/25 px-1 py-0.5 font-medium text-amber-200 ring-1 ring-amber-500/40";

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function buildHighlightRegex(phrases: string[]): RegExp | null {
  const unique = Array.from(
    new Set(
      phrases
        .map((phrase) => phrase.trim())
        .filter((phrase) => phrase.length > 0),
    ),
  );

  if (unique.length === 0) {
    return null;
  }

  unique.sort((a, b) => b.length - a.length);

  return new RegExp(`(${unique.map(escapeRegExp).join("|")})`, "gi");
}

function renderAnnotated(text: string, regex: RegExp | null): ReactNode {
  if (!regex) {
    return <span className="whitespace-pre-wrap">{text}</span>;
  }

  const parts = text.split(regex);

  return (
    <span className="whitespace-pre-wrap">
      {parts.map((part, index) =>
        index % 2 === 1 ? (
          <mark key={index} className={MARK_CLASS}>
            {part}
          </mark>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </span>
  );
}

export default function AnnotatedMessage({
  text,
  highlightedPhrases,
  channel,
}: AnnotatedMessageProps) {
  if (text.trim().length === 0) {
    return null;
  }

  const meta = channel ? CHANNEL_META[channel] : CHANNEL_META.other;
  const ChannelIcon = meta.icon;
  const regex = buildHighlightRegex(highlightedPhrases);

  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-2xl shadow-black/40">
      <header className="mb-3 flex items-center gap-3">
        <span
          className="rounded-lg bg-slate-800/60 p-2 text-slate-300"
          aria-hidden="true"
        >
          <ChannelIcon className="h-4 w-4" />
        </span>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Mensagem analisada
          </p>
          <p className="text-sm font-medium text-slate-200">{meta.label}</p>
        </div>
      </header>

      <div className="rounded-2xl rounded-tl-sm border border-slate-800 bg-slate-950/60 p-4 text-sm leading-relaxed text-slate-200">
        {renderAnnotated(text, regex)}
      </div>
    </article>
  );
}
