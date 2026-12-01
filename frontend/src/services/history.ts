import type { HistoryEntry } from "../types";

const STORAGE_KEY = "scam_detector_history_v2";
const MAX_ENTRIES = 20;
const MAX_INPUT_LENGTH = 600;

function getStorage(): Storage | null {
  try {
    if (typeof window === "undefined") return null;
    return window.localStorage;
  } catch {
    return null;
  }
}

function persist(entries: HistoryEntry[]): void {
  const storage = getStorage();
  if (!storage) return;
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    return;
  }
}

export function loadHistory(): HistoryEntry[] {
  const storage = getStorage();
  if (!storage) return [];
  try {
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item): item is HistoryEntry =>
        Boolean(item) && typeof item === "object",
    );
  } catch {
    return [];
  }
}

export function saveHistoryEntry(
  entry: Omit<HistoryEntry, "id" | "createdAt">,
): HistoryEntry[] {
  const newEntry: HistoryEntry = {
    ...entry,
    inputText: entry.inputText.slice(0, MAX_INPUT_LENGTH),
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
    createdAt: new Date().toISOString(),
  };

  const updated = [newEntry, ...loadHistory()].slice(0, MAX_ENTRIES);
  persist(updated);
  return updated;
}

export function deleteHistoryEntry(id: string): HistoryEntry[] {
  const updated = loadHistory().filter((entry) => entry.id !== id);
  persist(updated);
  return updated;
}

export function clearHistory(): HistoryEntry[] {
  const storage = getStorage();
  if (storage) {
    try {
      storage.removeItem(STORAGE_KEY);
    } catch {
      return [];
    }
  }
  return [];
}

export function computeHistoryStats(entries: HistoryEntry[]): {
  total: number;
  scams: number;
  suspicious: number;
  safe: number;
  scamRate: number;
  topScamType: string | null;
} {
  const total = entries.length;
  let scams = 0;
  let suspicious = 0;
  let safe = 0;
  const scamTypeCounts = new Map<string, number>();

  for (const entry of entries) {
    const verdict = entry.result?.verdict;
    if (verdict === "provavel_golpe") {
      scams += 1;
      const scamType = entry.result?.scam_type;
      if (scamType) {
        scamTypeCounts.set(scamType, (scamTypeCounts.get(scamType) ?? 0) + 1);
      }
    } else if (verdict === "suspeito") {
      suspicious += 1;
    } else if (verdict === "seguro") {
      safe += 1;
    }
  }

  let topScamType: string | null = null;
  let topCount = 0;
  for (const [scamType, count] of scamTypeCounts) {
    if (count > topCount) {
      topScamType = scamType;
      topCount = count;
    }
  }

  return {
    total,
    scams,
    suspicious,
    safe,
    scamRate: total > 0 ? scams / total : 0,
    topScamType,
  };
}
