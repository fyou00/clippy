import type { RefObject } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Lock, Search, Settings, Unlock, X } from "lucide-react";
import { popSpring } from "../lib/springs";

interface SearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  inputRef: RefObject<HTMLInputElement | null>;
  keepOpen: boolean;
  onToggleKeepOpen: () => void;
  onOpenSettings: () => void;
}

export function SearchBar({
  query,
  onQueryChange,
  inputRef,
  keepOpen,
  onToggleKeepOpen,
  onOpenSettings,
}: SearchBarProps) {
  return (
    <div
      data-tauri-drag-region
      className="flex items-center gap-3 px-4 py-3 border-b border-[var(--clippy-border)] bg-[var(--clippy-surface)]"
    >
      <div className="relative flex items-center justify-center w-6 h-6 rounded-lg bg-indigo-500/15 border border-indigo-400/30 shrink-0">
        <Search className="w-3.5 h-3.5 text-indigo-400" />
        <motion.span
          aria-hidden="true"
          animate={{ scale: [1, 1.35, 1], opacity: [0.85, 0.35, 0.85] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
          className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]"
        />
      </div>

      <input
        ref={inputRef}
        type="text"
        value={query}
        onChange={(e) => onQueryChange(e.target.value)}
        placeholder="Search clipboard history, #hex, links, snippets..."
        spellCheck={false}
        autoComplete="off"
        className="flex-1 bg-transparent text-[14px] text-[var(--clippy-text)] placeholder:text-[var(--clippy-text-muted)] outline-none selection:bg-indigo-500/35"
      />

      <AnimatePresence>
        {query.length > 0 && (
          <motion.button
            type="button"
            initial={{ opacity: 0, scale: 0.7 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.7 }}
            transition={popSpring}
            whileHover={{ scale: 1.08 }}
            whileTap={{ scale: 0.9 }}
            onClick={() => {
              onQueryChange("");
              inputRef.current?.focus();
            }}
            aria-label="Clear search"
            className="flex items-center justify-center w-6 h-6 rounded-md bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] text-[var(--clippy-text-secondary)] hover:text-[var(--clippy-text)] transition-colors cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </motion.button>
        )}
      </AnimatePresence>

      <div className="flex items-center gap-1.5 shrink-0">
        <motion.button
          type="button"
          onClick={onToggleKeepOpen}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.92 }}
          title={keepOpen ? "Window stays open on blur" : "Keep window open"}
          className={`flex items-center gap-1.5 px-2 py-1 rounded-lg text-[11px] font-medium border transition-colors cursor-pointer ${
            keepOpen
              ? "bg-amber-500/20 border-amber-400/45 text-amber-400 shadow-[0_0_14px_rgba(245,158,11,0.22)]"
              : "bg-[var(--clippy-surface)] border-[var(--clippy-border)] text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text)] hover:bg-[var(--clippy-surface-hover)]"
          }`}
        >
          <motion.span
            animate={{ scale: keepOpen ? 1.05 : 1 }}
            transition={popSpring}
            className="inline-flex"
          >
            {keepOpen ? (
              <Lock className="w-3 h-3" />
            ) : (
              <Unlock className="w-3 h-3" />
            )}
          </motion.span>
          <span>{keepOpen ? "Locked" : "Float"}</span>
        </motion.button>

        <motion.button
          type="button"
          onClick={onOpenSettings}
          whileHover={{ scale: 1.08, rotate: 28 }}
          whileTap={{ scale: 0.9 }}
          transition={popSpring}
          title="Settings (⌘,)"
          aria-label="Open settings"
          className="flex items-center justify-center w-7 h-7 rounded-lg bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text)] transition-colors cursor-pointer"
        >
          <Settings className="w-3.5 h-3.5" />
        </motion.button>

        <span
          data-tauri-drag-region
          className="px-2 py-1 rounded-lg bg-[var(--clippy-surface)] border border-[var(--clippy-border)] text-[10.5px] font-medium tracking-wider text-[var(--clippy-text-muted)]"
        >
          ⇧⌘V
        </span>
      </div>
    </div>
  );
}
