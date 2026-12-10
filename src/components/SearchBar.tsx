import type { RefObject } from "react";
import { AnimatePresence, motion, useReducedMotionConfig } from "motion/react";
import { Search, Settings, X } from "lucide-react";
import { popSpring } from "../lib/springs";

interface SearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  inputRef: RefObject<HTMLInputElement | null>;
  onOpenSettings: () => void;
  hasUpdate?: boolean;
}

export function SearchBar({
  query,
  onQueryChange,
  inputRef,
  onOpenSettings,
  hasUpdate = false,
}: SearchBarProps) {
  const reduceMotion = Boolean(useReducedMotionConfig());

  return (
    <div
      data-tauri-drag-region
      className="flex items-center gap-3 px-4 py-3 border-b border-[var(--clippy-border)] bg-[var(--clippy-surface)]"
    >
      <div className="relative flex items-center justify-center w-6 h-6 rounded-lg bg-[var(--clippy-accent-soft)] border border-[var(--clippy-accent-border)] shrink-0">
        <Search className="w-3.5 h-3.5 text-[var(--clippy-accent-text)]" />
        {reduceMotion ? (
          <span
            aria-hidden="true"
            className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400"
          />
        ) : (
          <motion.span
            aria-hidden="true"
            animate={{ scale: [1, 1.35, 1], opacity: [0.85, 0.35, 0.85] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
            className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]"
          />
        )}
      </div>

      <input
        ref={inputRef}
        type="text"
        value={query}
        onChange={(e) => onQueryChange(e.target.value)}
        placeholder="Search clipboard history, #hex, links, snippets..."
        spellCheck={false}
        autoComplete="off"
        className="flex-1 bg-transparent text-[14px] text-[var(--clippy-text)] placeholder:text-[var(--clippy-text-muted)] outline-none selection:bg-[var(--clippy-accent-selection)]"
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

      <motion.button
        type="button"
        onClick={onOpenSettings}
        whileHover={{ scale: 1.08, rotate: 28 }}
        whileTap={{ scale: 0.9 }}
        transition={popSpring}
        title={hasUpdate ? "Settings (⌘,) — Update available" : "Settings (⌘,)"}
        aria-label="Open settings"
        className="relative flex items-center justify-center w-7 h-7 rounded-lg bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text)] transition-colors cursor-pointer shrink-0"
      >
        <Settings className="w-3.5 h-3.5" />
        {hasUpdate && (
          <span
            aria-hidden="true"
            className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-[var(--clippy-accent)] shadow-[0_0_8px_var(--clippy-accent-glow)]"
          />
        )}
      </motion.button>
    </div>
  );
}
