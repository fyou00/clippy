import type { RefObject } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Pin, Search, X } from "lucide-react";
import { popSpring } from "../lib/springs";

interface SearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  inputRef: RefObject<HTMLInputElement | null>;
  keepOpen: boolean;
  onToggleKeepOpen: () => void;
}

export function SearchBar({
  query,
  onQueryChange,
  inputRef,
  keepOpen,
  onToggleKeepOpen,
}: SearchBarProps) {
  return (
    <div
      data-tauri-drag-region
      className="flex items-center gap-3 px-4 py-3 border-b border-white/[0.08] bg-white/[0.02]"
    >
      <div className="relative flex items-center justify-center w-6 h-6 rounded-lg bg-indigo-500/15 border border-indigo-400/25 shrink-0">
        <Search className="w-3.5 h-3.5 text-indigo-300" />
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
        className="flex-1 bg-transparent text-[14px] text-white placeholder:text-white/35 outline-none selection:bg-indigo-500/40"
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
            className="flex items-center justify-center w-6 h-6 rounded-md bg-white/[0.08] hover:bg-white/[0.15] text-white/70 hover:text-white transition-colors cursor-pointer"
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
              ? "bg-amber-500/20 border-amber-400/40 text-amber-200 shadow-[0_0_14px_rgba(245,158,11,0.25)]"
              : "bg-white/[0.05] border-white/[0.08] text-white/55 hover:text-white/85 hover:bg-white/[0.09]"
          }`}
        >
          <motion.span
            animate={{ rotate: keepOpen ? -35 : 0 }}
            transition={popSpring}
            className="inline-flex"
          >
            <Pin className="w-3 h-3" />
          </motion.span>
          <span>{keepOpen ? "Pinned" : "Float"}</span>
        </motion.button>

        <span
          data-tauri-drag-region
          className="px-2 py-1 rounded-lg bg-white/[0.05] border border-white/[0.08] text-[10.5px] font-medium tracking-wider text-white/45"
        >
          ⇧⌘V
        </span>
      </div>
    </div>
  );
}
