export type ClipKind = "text" | "code" | "link" | "color" | "image";

export type FilterTab = "all" | "starred" | ClipKind;

export type ThemeId = "obsidian" | "frost" | "midnight";

export type AccentId = "indigo" | "emerald" | "rose" | "amber" | "sky";

export interface AppSettings {
  theme: ThemeId;
  accent: AccentId;
  shortcut: string;
  direct_paste: boolean;
  performance_mode: boolean;
  max_history: number;
  ignore_sensitive: boolean;
  has_seen_onboarding: boolean;
}

export interface ClipItem {
  id: number;
  kind: ClipKind;
  content: string;
  preview: string;
  image_data_url: string | null;
  color_hex: string | null;
  content_hash: string;
  char_count: number;
  pinned: boolean;
  created_at: number;
  updated_at: number;
}
