import { invoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import { DEFAULT_SHORTCUT } from "./shortcuts";
import type { AppSettings, ClipItem } from "../types";

export const DEFAULT_SETTINGS: AppSettings = {
  theme: "obsidian",
  accent: "indigo",
  shortcut: DEFAULT_SHORTCUT,
  direct_paste: false,
  performance_mode: false,
  max_history: 200,
  ignore_sensitive: true,
  has_seen_onboarding: false,
};

const MOCK_SETTINGS_KEY = "clippy.mock.settings.v1";

export function isTauriRuntime(): boolean {
  return typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
}

const now = Date.now();
let mockClips: ClipItem[] = [
  {
    id: 1,
    kind: "text",
    content:
      "Welcome to Clippy! Copy text, links, colors, code, or screenshots — press ⇧⌘V anytime to open.",
    preview:
      "Welcome to Clippy! Copy text, links, colors, code, or screenshots — press ⇧⌘V anytime to open.",
    image_data_url: null,
    color_hex: null,
    content_hash: "mock-1",
    char_count: 95,
    pinned: true,
    created_at: now - 60_000,
    updated_at: now - 60_000,
  },
  {
    id: 2,
    kind: "color",
    content: "#6366F1",
    preview: "#6366F1",
    image_data_url: null,
    color_hex: "#6366F1",
    content_hash: "mock-2",
    char_count: 7,
    pinned: true,
    created_at: now - 120_000,
    updated_at: now - 120_000,
  },
  {
    id: 3,
    kind: "link",
    content: "https://v2.tauri.app",
    preview: "https://v2.tauri.app",
    image_data_url: null,
    color_hex: null,
    content_hash: "mock-3",
    char_count: 20,
    pinned: false,
    created_at: now - 240_000,
    updated_at: now - 240_000,
  },
  {
    id: 4,
    kind: "code",
    content:
      "fn spring_pop(scale: f32) -> f32 {\n    let stiffness = 460.0;\n    scale * stiffness.sqrt()\n}",
    preview: "fn spring_pop(scale: f32) -> f32 { let stiffness = 460.0; scale * stiffness.sqrt() }",
    image_data_url: null,
    color_hex: null,
    content_hash: "mock-4",
    char_count: 89,
    pinned: false,
    created_at: now - 480_000,
    updated_at: now - 480_000,
  },
  {
    id: 5,
    kind: "color",
    content: "#10B981",
    preview: "#10B981",
    image_data_url: null,
    color_hex: "#10B981",
    content_hash: "mock-5",
    char_count: 7,
    pinned: false,
    created_at: now - 900_000,
    updated_at: now - 900_000,
  },
];
let mockKeepOpen = false;
let mockAutostart = false;

export async function fetchClips(query?: string, kind?: string): Promise<ClipItem[]> {
  if (isTauriRuntime()) {
    return invoke<ClipItem[]>("get_clips", {
      query: query?.trim() || null,
      kind: kind && kind !== "all" ? kind : null,
    });
  }
  const q = query?.trim().toLowerCase() ?? "";
  return mockClips
    .filter((item) => {
      if (kind === "starred" && !item.pinned) return false;
      if (kind && kind !== "all" && kind !== "starred" && item.kind !== kind) return false;
      if (
        q &&
        !item.content.toLowerCase().includes(q) &&
        !item.preview.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    })
    .sort((a, b) => Number(b.pinned) - Number(a.pinned) || b.updated_at - a.updated_at);
}

export async function copyClipById(id: number): Promise<ClipItem> {
  if (isTauriRuntime()) {
    return invoke<ClipItem>("copy_clip", { id });
  }
  const target = mockClips.find((c) => c.id === id);
  if (!target) throw new Error("Clip not found");
  target.updated_at = Date.now();
  if (navigator.clipboard?.writeText && target.kind !== "image") {
    await navigator.clipboard.writeText(target.content).catch(() => {});
  }
  return { ...target };
}

export async function togglePinById(id: number): Promise<ClipItem> {
  if (isTauriRuntime()) {
    return invoke<ClipItem>("toggle_pin", { id });
  }
  mockClips = mockClips.map((c) => (c.id === id ? { ...c, pinned: !c.pinned } : c));
  const updated = mockClips.find((c) => c.id === id);
  if (!updated) throw new Error("Clip not found");
  return { ...updated };
}

export async function deleteClipById(id: number): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("delete_clip", { id });
  }
  mockClips = mockClips.filter((c) => c.id !== id);
}

export async function clearUnpinnedClips(): Promise<number> {
  if (isTauriRuntime()) {
    return invoke<number>("clear_unpinned");
  }
  const before = mockClips.length;
  mockClips = mockClips.filter((c) => c.pinned);
  return before - mockClips.length;
}

export async function hideAppWindow(): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("hide_window");
  }
}

export async function setKeepOpenState(keepOpen: boolean): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("set_keep_open", { keepOpen });
  }
  mockKeepOpen = keepOpen;
}

export async function getKeepOpenState(): Promise<boolean> {
  if (isTauriRuntime()) {
    return invoke<boolean>("get_keep_open");
  }
  return mockKeepOpen;
}

export async function fetchSettings(): Promise<AppSettings> {
  if (isTauriRuntime()) {
    return invoke<AppSettings>("get_settings");
  }
  try {
    const raw = window.localStorage.getItem(MOCK_SETTINGS_KEY);
    if (raw) {
      return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
    }
  } catch {
    // ignore storage errors
  }
  return { ...DEFAULT_SETTINGS };
}

export async function saveSettings(settings: AppSettings): Promise<AppSettings> {
  if (isTauriRuntime()) {
    return invoke<AppSettings>("update_settings", { settings });
  }
  try {
    window.localStorage.setItem(MOCK_SETTINGS_KEY, JSON.stringify(settings));
  } catch {
    // ignore storage errors
  }
  return settings;
}

export async function setShortcutRecording(recording: boolean): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("set_shortcut_recording", { recording });
  }
}

export async function updateGlobalShortcut(shortcut: string): Promise<AppSettings> {
  if (isTauriRuntime()) {
    return invoke<AppSettings>("update_shortcut", { shortcut });
  }
  const current = await fetchSettings();
  return saveSettings({ ...current, shortcut });
}

export async function fetchAutostart(): Promise<boolean> {
  if (isTauriRuntime()) {
    return invoke<boolean>("get_autostart");
  }
  return mockAutostart;
}

export async function setAutostartEnabled(enabled: boolean): Promise<boolean> {
  if (isTauriRuntime()) {
    return invoke<boolean>("set_autostart", { enabled });
  }
  mockAutostart = enabled;
  return mockAutostart;
}

export async function checkAccessibilityPermission(): Promise<boolean> {
  if (isTauriRuntime()) {
    return invoke<boolean>("check_accessibility");
  }
  return true;
}

export async function openAccessibilitySettings(): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("open_accessibility_settings");
  }
}

export async function triggerDirectPaste(): Promise<void> {
  if (isTauriRuntime()) {
    return invoke<void>("trigger_paste");
  }
}

export async function subscribeEvent<T>(
  eventName: string,
  handler: (payload: T) => void,
): Promise<UnlistenFn> {
  if (isTauriRuntime()) {
    return listen<T>(eventName, (event) => handler(event.payload));
  }
  return () => {};
}

export function formatRelativeTime(timestampMs: number): string {
  const diffSec = Math.max(0, Math.floor((Date.now() - timestampMs) / 1000));
  if (diffSec < 10) return "Just now";
  if (diffSec < 60) return `${diffSec}s ago`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDays = Math.floor(diffHr / 24);
  if (diffDays < 7) return `${diffDays}d ago`;
  return new Date(timestampMs).toLocaleDateString();
}

export function hexToRgbString(hex: string): string | null {
  const clean = hex.replace("#", "").trim();
  if (clean.length !== 6 && clean.length !== 8) return null;
  const r = Number.parseInt(clean.slice(0, 2), 16);
  const g = Number.parseInt(clean.slice(2, 4), 16);
  const b = Number.parseInt(clean.slice(4, 6), 16);
  if ([r, g, b].some(Number.isNaN)) return null;
  return `rgb(${r}, ${g}, ${b})`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
