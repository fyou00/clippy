import { AnimatePresence, motion } from "motion/react";
import { Trash } from "lucide-react";
import { popSpring } from "../lib/springs";

interface FooterBarProps {
  totalCount: number;
  statusMessage: string | null;
  onClearUnpinned: () => void;
}

export function FooterBar({
  totalCount,
  statusMessage,
  onClearUnpinned,
}: FooterBarProps) {
  return (
    <div className="flex items-center justify-between gap-3 px-4 py-2 border-t border-[var(--clippy-border)] bg-[var(--clippy-footer)] text-[11px] text-[var(--clippy-text-muted)]">
      <div className="flex items-center gap-2.5 overflow-hidden">
        <ShortcutHint keys="↑↓" label="Navigate" />
        <ShortcutHint keys="↵" label="Copy" />
        <ShortcutHint keys="Tab" label="Filter" />
        <ShortcutHint keys="⌘S" label="Star" />
        <ShortcutHint keys="⌘," label="Settings" />
        <ShortcutHint keys="Esc" label="Hide" />
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <AnimatePresence mode="wait">
          {statusMessage ? (
            <motion.span
              key={statusMessage}
              initial={{ opacity: 0, y: 4, scale: 0.94 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -4, scale: 0.94 }}
              transition={popSpring}
              className="px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-400/35 text-emerald-400 font-medium"
            >
              {statusMessage}
            </motion.span>
          ) : (
            <motion.span
              key="count"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="tabular-nums text-[var(--clippy-text-muted)]"
            >
              {totalCount} {totalCount === 1 ? "item" : "items"}
            </motion.span>
          )}
        </AnimatePresence>

        <motion.button
          type="button"
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.93 }}
          onClick={onClearUnpinned}
          title="Clear all unstarred items"
          className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-[var(--clippy-surface)] hover:bg-rose-500/20 border border-[var(--clippy-border)] hover:border-rose-400/35 text-[var(--clippy-text-muted)] hover:text-rose-400 transition-colors cursor-pointer"
        >
          <Trash className="w-3 h-3" />
          <span>Clear</span>
        </motion.button>
      </div>
    </div>
  );
}

function ShortcutHint({ keys, label }: { keys: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1 shrink-0">
      <kbd className="px-1.5 py-0.5 rounded bg-[var(--clippy-kbd-bg)] border border-[var(--clippy-border)] font-mono text-[10px] text-[var(--clippy-text-secondary)]">
        {keys}
      </kbd>
      <span className="text-[var(--clippy-text-muted)]">{label}</span>
    </span>
  );
}
