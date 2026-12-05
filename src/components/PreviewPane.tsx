import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  Check,
  Copy,
  ExternalLink,
  Star,
  StarOff,
  Trash2,
} from "lucide-react";
import { EmptyStateCard } from "./EmptyIllustrations";
import { popSpring } from "../lib/springs";
import {
  formatBytes,
  formatRelativeTime,
  hexToRgbString,
} from "../lib/tauri";
import type { ClipItem } from "../types";

interface PreviewPaneProps {
  item: ClipItem | null;
  isJustCopied: boolean;
  onCopy: (item: ClipItem) => void;
  onTogglePin: (item: ClipItem) => void;
  onDelete: (item: ClipItem) => void;
}

export function PreviewPane({
  item,
  isJustCopied,
  onCopy,
  onTogglePin,
  onDelete,
}: PreviewPaneProps) {
  const [copiedSubValue, setCopiedSubValue] = useState<string | null>(null);

  const handleCopySubValue = async (val: string) => {
    try {
      await navigator.clipboard.writeText(val);
      setCopiedSubValue(val);
      setTimeout(() => setCopiedSubValue(null), 1200);
    } catch {
      // Ignore if browser clipboard API isn't available
    }
  };

  return (
    <div className="flex-1 h-full flex flex-col min-w-0 bg-[var(--clippy-panel)]">
      <AnimatePresence mode="wait">
        {!item ? (
          <motion.div
            key="empty"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.16 }}
            className="flex-1 flex flex-col items-center justify-center p-6"
          >
            <EmptyStateCard
              variant="clipboard"
              title="No clip selected"
              subtitle="Copy text, colors, links, code, or screenshots and they'll appear here automatically."
            />
          </motion.div>
        ) : (
          <motion.div
            key={item.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.16, ease: "easeOut" }}
            className="flex-1 flex flex-col min-h-0"
          >
            <div className="flex-1 overflow-y-auto clippy-scroll p-4">
              {item.kind === "color" && (
                <ColorPreview
                  item={item}
                  copiedSubValue={copiedSubValue}
                  onCopySubValue={handleCopySubValue}
                />
              )}
              {item.kind === "image" && <ImagePreview item={item} />}
              {item.kind === "code" && <CodePreview item={item} />}
              {item.kind === "link" && <LinkPreview item={item} />}
              {item.kind === "text" && <TextPreview item={item} />}
            </div>

            <div className="px-4 py-2.5 border-t border-[var(--clippy-border)] bg-[var(--clippy-surface)] flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-[11px] text-[var(--clippy-text-muted)] truncate">
                <span className="capitalize font-medium text-[var(--clippy-text-secondary)]">
                  {item.kind}
                </span>
                <span>•</span>
                <span>{formatRelativeTime(item.updated_at)}</span>
                {item.kind !== "image" && (
                  <>
                    <span>•</span>
                    <span>{item.char_count.toLocaleString()} chars</span>
                  </>
                )}
              </div>

              <div className="flex items-center gap-1.5 shrink-0">
                <motion.button
                  type="button"
                  whileHover={{ scale: 1.04 }}
                  whileTap={{ scale: 0.94 }}
                  onClick={() => onTogglePin(item)}
                  className={`flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11.5px] font-medium border transition-colors cursor-pointer ${
                    item.pinned
                      ? "bg-amber-500/20 border-amber-400/40 text-amber-400"
                      : "bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border-[var(--clippy-border)] text-[var(--clippy-text-secondary)]"
                  }`}
                >
                  {item.pinned ? (
                    <StarOff className="w-3.5 h-3.5 text-amber-400" />
                  ) : (
                    <Star className="w-3.5 h-3.5" />
                  )}
                  <span>{item.pinned ? "Unstar" : "Star"}</span>
                </motion.button>

                <motion.button
                  type="button"
                  whileHover={{ scale: 1.04 }}
                  whileTap={{ scale: 0.94 }}
                  onClick={() => onDelete(item)}
                  aria-label="Delete clip"
                  className="flex items-center justify-center w-8 h-8 rounded-lg bg-[var(--clippy-surface)] hover:bg-rose-500/20 border border-[var(--clippy-border)] hover:border-rose-400/40 text-[var(--clippy-text-muted)] hover:text-rose-400 transition-colors cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </motion.button>

                <motion.button
                  type="button"
                  whileHover={{ scale: 1.03 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => onCopy(item)}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11.5px] font-semibold border transition-colors cursor-pointer ${
                    isJustCopied
                      ? "bg-emerald-500/25 border-emerald-400/45 text-emerald-400"
                      : "bg-[var(--clippy-accent)] hover:bg-[var(--clippy-accent-hover)] border-[var(--clippy-accent-border)] text-white shadow-[0_2px_12px_var(--clippy-accent-glow)]"
                  }`}
                >
                  <AnimatePresence mode="wait">
                    {isJustCopied ? (
                      <motion.span
                        key="check"
                        initial={{ scale: 0.5, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        exit={{ scale: 0.6, opacity: 0 }}
                        transition={popSpring}
                        className="inline-flex items-center gap-1"
                      >
                        <Check className="w-3.5 h-3.5" />
                        Copied
                      </motion.span>
                    ) : (
                      <motion.span
                        key="copy"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="inline-flex items-center gap-1.5"
                      >
                        <Copy className="w-3.5 h-3.5" />
                        Copy
                      </motion.span>
                    )}
                  </AnimatePresence>
                </motion.button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function ColorPreview({
  item,
  copiedSubValue,
  onCopySubValue,
}: {
  item: ClipItem;
  copiedSubValue: string | null;
  onCopySubValue: (val: string) => void;
}) {
  const hex = item.color_hex ?? item.content.trim();
  const rgb = hexToRgbString(hex);

  return (
    <div className="space-y-3">
      <motion.div
        initial={{ scale: 0.96, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={popSpring}
        className="relative h-40 rounded-2xl border border-white/20 overflow-hidden flex items-end p-4"
        style={{
          backgroundColor: hex,
          boxShadow: `0 18px 40px -12px ${hex}66, inset 0 1px 0 rgba(255,255,255,0.35)`,
        }}
      >
        <div className="px-3 py-1.5 rounded-xl bg-black/45 backdrop-blur-md border border-white/15 text-white font-mono text-[13px] font-semibold tracking-wide">
          {hex}
        </div>
      </motion.div>

      <div className="grid grid-cols-2 gap-2">
        <motion.button
          type="button"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.97 }}
          onClick={() => onCopySubValue(hex)}
          className="flex items-center justify-between px-3 py-2.5 rounded-xl bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-left cursor-pointer"
        >
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[var(--clippy-text-muted)]">
              HEX
            </div>
            <div className="text-[12.5px] font-mono text-[var(--clippy-text)] mt-0.5">
              {hex}
            </div>
          </div>
          {copiedSubValue === hex ? (
            <Check className="w-3.5 h-3.5 text-emerald-400" />
          ) : (
            <Copy className="w-3.5 h-3.5 text-[var(--clippy-text-muted)]" />
          )}
        </motion.button>

        {rgb && (
          <motion.button
            type="button"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => onCopySubValue(rgb)}
            className="flex items-center justify-between px-3 py-2.5 rounded-xl bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-left cursor-pointer"
          >
            <div className="min-w-0">
              <div className="text-[10px] uppercase tracking-wider text-[var(--clippy-text-muted)]">
                RGB
              </div>
              <div className="text-[12px] font-mono text-[var(--clippy-text)] mt-0.5 truncate">
                {rgb}
              </div>
            </div>
            {copiedSubValue === rgb ? (
              <Check className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            ) : (
              <Copy className="w-3.5 h-3.5 text-[var(--clippy-text-muted)] shrink-0" />
            )}
          </motion.button>
        )}
      </div>
    </div>
  );
}

function ImagePreview({ item }: { item: ClipItem }) {
  return (
    <div className="space-y-3">
      <motion.div
        initial={{ scale: 0.97, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={popSpring}
        className="checkerboard-bg rounded-2xl border border-[var(--clippy-border)] p-3 flex items-center justify-center min-h-[210px] max-h-[260px] overflow-hidden"
      >
        {item.image_data_url ? (
          <img
            src={item.image_data_url}
            alt={item.preview}
            className="max-h-[235px] max-w-full rounded-lg object-contain shadow-xl"
          />
        ) : (
          <span className="text-xs text-[var(--clippy-text-muted)]">Image preview unavailable</span>
        )}
      </motion.div>

      <div className="flex items-center justify-between px-3 py-2 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)] text-[11.5px] text-[var(--clippy-text-secondary)]">
        <span>{item.content}</span>
        <span className="font-mono text-[var(--clippy-text-muted)]">
          {formatBytes(item.char_count)}
        </span>
      </div>
    </div>
  );
}

function CodePreview({ item }: { item: ClipItem }) {
  const lines = item.content.split("\n");
  return (
    <div className="rounded-2xl bg-[var(--clippy-code-bg)] border border-[var(--clippy-border)] overflow-hidden">
      <div className="flex items-center justify-between px-3.5 py-2 border-b border-[var(--clippy-border)] bg-[var(--clippy-surface)] text-[11px] text-[var(--clippy-text-muted)]">
        <span className="font-mono">snippet</span>
        <span>{lines.length} lines</span>
      </div>
      <pre className="p-3.5 text-[12px] leading-relaxed font-mono text-[var(--clippy-code-ink)] overflow-x-auto clippy-scroll">
        {lines.map((line, idx) => (
          <div key={idx} className="flex gap-3">
            <span className="select-none text-[var(--clippy-text-muted)] w-5 text-right shrink-0 tabular-nums">
              {idx + 1}
            </span>
            <code className="whitespace-pre-wrap break-all">{line || " "}</code>
          </div>
        ))}
      </pre>
    </div>
  );
}

function LinkPreview({ item }: { item: ClipItem }) {
  let hostname = item.content;
  try {
    hostname = new URL(item.content).hostname;
  } catch {
    // keep raw string
  }

  return (
    <div className="space-y-3">
      <div className="p-4 rounded-2xl bg-[var(--clippy-link-bg)] border border-sky-400/25 space-y-2.5">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--clippy-link-pill)] border border-sky-400/30 text-[11px] font-medium text-[var(--clippy-link-text)]">
          <ExternalLink className="w-3 h-3" />
          <span>{hostname}</span>
        </div>
        <p className="text-[13px] leading-relaxed text-[var(--clippy-text)] break-all font-mono">
          {item.content}
        </p>
      </div>
    </div>
  );
}

function TextPreview({ item }: { item: ClipItem }) {
  const words = item.content.trim() ? item.content.trim().split(/\s+/).length : 0;
  const lines = item.content.split("\n").length;

  return (
    <div className="space-y-3">
      <div className="p-4 rounded-2xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
        <p className="text-[13px] leading-relaxed text-[var(--clippy-text)] whitespace-pre-wrap break-words select-text">
          {item.content}
        </p>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <StatPill label="Words" value={words.toLocaleString()} />
        <StatPill label="Chars" value={item.char_count.toLocaleString()} />
        <StatPill label="Lines" value={lines.toLocaleString()} />
      </div>
    </div>
  );
}

function StatPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="px-3 py-2 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
      <div className="text-[10px] uppercase tracking-wider text-[var(--clippy-text-muted)]">
        {label}
      </div>
      <div className="text-[12.5px] font-semibold text-[var(--clippy-text-secondary)] tabular-nums mt-0.5">
        {value}
      </div>
    </div>
  );
}
