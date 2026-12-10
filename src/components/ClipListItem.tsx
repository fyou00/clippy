import { useEffect, useRef } from "react";
import { AnimatePresence, motion, useReducedMotionConfig } from "motion/react";
import { AlignLeft, Check, Code2, Link2, Star } from "lucide-react";
import { highlightSpring, popSpring } from "../lib/springs";
import { formatRelativeTime } from "../lib/tauri";
import type { ClipItem } from "../types";

interface ClipListItemProps {
  item: ClipItem;
  isSelected: boolean;
  isJustCopied: boolean;
  quickIndex?: number;
  onSelect: () => void;
  onActivate: () => void;
}

export function ClipListItem({
  item,
  isSelected,
  isJustCopied,
  quickIndex,
  onSelect,
  onActivate,
}: ClipListItemProps) {
  const rowRef = useRef<HTMLButtonElement>(null);
  const reduceMotion = Boolean(useReducedMotionConfig());

  useEffect(() => {
    if (isSelected && rowRef.current) {
      rowRef.current.scrollIntoView({
        block: "nearest",
        behavior: reduceMotion ? "auto" : "smooth",
      });
    }
  }, [isSelected, reduceMotion]);

  return (
    <motion.button
      ref={rowRef}
      type="button"
      layout={reduceMotion ? false : "position"}
      initial={reduceMotion ? false : { opacity: 0, y: 6, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, scale: 0.96, transition: { duration: 0.14 } }}
      transition={{ duration: 0.18 }}
      whileTap={reduceMotion ? undefined : { scale: 0.985 }}
      onMouseEnter={onSelect}
      onClick={onActivate}
      className="relative w-full flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left cursor-pointer group outline-none"
    >
      {isSelected && (
        <motion.div
          layoutId={reduceMotion ? undefined : "clip-selection-bg"}
          transition={highlightSpring}
          className="absolute inset-0 rounded-xl bg-[var(--clippy-pill-active)] border border-[var(--clippy-border-strong)] shadow-[inset_0_1px_0_rgba(255,255,255,0.09),0_4px_14px_rgba(0,0,0,0.16)]"
        />
      )}

      <div className="relative z-10 shrink-0">{renderLeadingIcon(item)}</div>

      <div className="relative z-10 flex-1 min-w-0">
        <div className="flex items-center gap-1.5">
          <p
            className={`text-[12.5px] font-medium truncate transition-colors ${
              isSelected
                ? "text-[var(--clippy-text)]"
                : "text-[var(--clippy-text-secondary)] group-hover:text-[var(--clippy-text)]"
            }`}
          >
            {item.preview || item.content}
          </p>
        </div>

        <div className="flex items-center gap-2 mt-0.5 text-[10.5px] text-[var(--clippy-text-muted)]">
          <span className="capitalize">{item.kind}</span>
          <span>•</span>
          <span>{formatRelativeTime(item.updated_at)}</span>
        </div>
      </div>

      <div className="relative z-10 flex items-center gap-1.5 shrink-0">
        <AnimatePresence initial={false}>
          {item.pinned && (
            <motion.span
              key="star"
              initial={{ scale: 0.6, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.6, opacity: 0, transition: { duration: 0.12 } }}
              transition={popSpring}
              className="flex items-center justify-center w-5 h-5 rounded-md bg-amber-500/15 text-amber-400"
              title="Starred"
            >
              <Star className="w-3 h-3 fill-amber-400" />
            </motion.span>
          )}
        </AnimatePresence>

        <div className="relative flex items-center justify-center w-6 h-5 shrink-0">
          <AnimatePresence mode="popLayout" initial={false}>
            {isJustCopied ? (
              <motion.span
                key="copied"
                initial={{ scale: 0.5, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.6, opacity: 0, transition: { duration: 0.1 } }}
                transition={popSpring}
                className="flex items-center justify-center w-5 h-5 rounded-md bg-emerald-500/25 border border-emerald-400/40 text-emerald-400"
              >
                <Check className="w-3 h-3" />
              </motion.span>
            ) : isSelected ? (
              <motion.span
                key="enter"
                initial={{ opacity: 0, scale: 0.85 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.85 }}
                transition={{ duration: 0.12, ease: "easeOut" }}
                className="flex items-center justify-center w-5 h-5 rounded bg-[var(--clippy-kbd-bg)] text-[10px] text-[var(--clippy-text-muted)] font-mono"
              >
                ↵
              </motion.span>
            ) : (
              quickIndex !== undefined && (
                <motion.span
                  key={`quick-${quickIndex}`}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 0.6 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.1 }}
                  className="text-[9.5px] font-mono tabular-nums text-[var(--clippy-text-muted)]"
                >
                  ⌘{quickIndex}
                </motion.span>
              )
            )}
          </AnimatePresence>
        </div>
      </div>
    </motion.button>
  );
}

function renderLeadingIcon(item: ClipItem) {
  if (item.kind === "color") {
    const color = item.color_hex ?? item.content;
    return (
      <div
        className="w-8 h-8 rounded-lg border border-white/25 shadow-inner"
        style={{
          backgroundColor: color,
          boxShadow: `0 0 14px ${color}40, inset 0 1px 1px rgba(255,255,255,0.35)`,
        }}
      />
    );
  }

  if (item.kind === "image" && item.image_data_url) {
    return (
      <img
        src={item.image_data_url}
        alt={item.preview}
        className="w-8 h-8 rounded-lg object-cover border border-white/15 bg-black/40"
      />
    );
  }

  if (item.kind === "code") {
    return (
      <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-violet-500/15 border border-violet-400/25 text-violet-400">
        <Code2 className="w-4 h-4" />
      </div>
    );
  }

  if (item.kind === "link") {
    return (
      <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-sky-500/15 border border-sky-400/25 text-sky-400">
        <Link2 className="w-4 h-4" />
      </div>
    );
  }

  return (
    <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-[var(--clippy-surface)] border border-[var(--clippy-border)] text-[var(--clippy-text-secondary)]">
      <AlignLeft className="w-4 h-4" />
    </div>
  );
}
