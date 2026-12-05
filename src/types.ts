export type ClipKind = "text" | "code" | "link" | "color" | "image";

export type FilterTab = "all" | "pinned" | ClipKind;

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
