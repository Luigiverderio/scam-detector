import type { LucideIcon } from "lucide-react";
import {
  Globe,
  Mail,
  MessageCircle,
  MessageSquare,
  Share2,
} from "lucide-react";
import type { Channel, ScamExample, Verdict } from "../types";

interface ExampleChipsProps {
  examples: ScamExample[];
  onSelect: (example: ScamExample) => void;
  disabled?: boolean;
}

const CHANNEL_ICONS: Record<Channel, LucideIcon> = {
  whatsapp: MessageCircle,
  sms: MessageSquare,
  email: Mail,
  social: Share2,
  other: Globe,
};

function normalizeChannel(value: string): Channel {
  switch (value.trim().toLowerCase()) {
    case "whatsapp":
      return "whatsapp";
    case "sms":
      return "sms";
    case "email":
    case "e-mail":
      return "email";
    case "social":
    case "redes sociais":
      return "social";
    default:
      return "other";
  }
}

const VERDICT_DOT: Record<Verdict, string> = {
  seguro: "bg-emerald-400",
  suspeito: "bg-amber-400",
  provavel_golpe: "bg-red-400",
};

const VERDICT_LABEL: Record<Verdict, string> = {
  seguro: "Seguro",
  suspeito: "Suspeito",
  provavel_golpe: "Provável golpe",
};

export default function ExampleChips({
  examples,
  onSelect,
  disabled = false,
}: ExampleChipsProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {examples.map((example) => {
        const exampleChannel = normalizeChannel(example.channel);
        const ChannelIcon = CHANNEL_ICONS[exampleChannel];

        return (
          <button
            key={example.id}
            type="button"
            onClick={() => onSelect(example)}
            disabled={disabled}
            title={example.text}
            className="group inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/80 px-4 py-2 text-sm font-medium text-slate-200 transition hover:border-slate-700 hover:bg-slate-800 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400/60 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-slate-800 disabled:hover:bg-slate-900/80 disabled:hover:text-slate-200"
          >
            <ChannelIcon
              className="h-4 w-4 text-slate-400 transition group-hover:text-emerald-400"
              aria-hidden="true"
            />
            <span>{example.label}</span>
            <span
              className={`h-2 w-2 rounded-full ${VERDICT_DOT[example.expected]}`}
              aria-hidden="true"
            />
            <span className="sr-only">
              Canal {example.channel}. Cenário esperado:{" "}
              {VERDICT_LABEL[example.expected]}.
            </span>
          </button>
        );
      })}
    </div>
  );
}
