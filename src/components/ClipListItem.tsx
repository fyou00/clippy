import { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "motion/react";
import { AlignLeft, Check, Code2, Link2, Pin } from "lucide-react";
import { highlightSpring, popSpring } from "../lib/springs";
import { formatRelativeTime } from "../lib/tauri";
import type { ClipItem } from "../types";

interface ClipListItemProps {
  item: ClipItem;
  isSelected: boolean;
  isJustCopied: boolean;
  onSelect: () => void;
  onActivate: () => void;
}

export function ClipListItem({
  item,
  isSelected,
  isJustCopied,
  onSelect,
  onActivate,
}: ClipListItemProps) {
  const rowRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (isSelected && rowRef.current) {
      rowRef.current.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [isSelected]);

  return (
    <motion.button
      ref={rowRef}
      type="button"
      layout="position"
      initial={{ opacity: 0, y: 6, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, scale: 0.96, transition: { duration: 0.14 } }}
      transition={{ duration: 0.18 }}
      whileTap={{ scale: 0.985 }}
      onMouseEnter={onSelect}
      onClick={onActivate}
      className="relative w-full flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left cursor-pointer group outline-none"
    >
      {isSelected && (
        <motion.div
          layoutId="clip-selection-bg"
          transition={highlightSpring}
          className="absolute inset-0 rounded-xl bg-white/[0.11] border border-white/[0.14] shadow-[inset_0_1px_0_rgba(255,255,255,0.09),0_4px_14px_rgba(0,0,0,0.22)]"
        />
      )}

      <div className="relative z-10 shrink-0">{renderLeadingBadge(item)}</div>

      <div className="relative z-10 flex-1 min-w-0">
        <div className="flex items-center gap-1.5">
          <p
            className={`text-[12.5px] font-medium truncate transition-colors ${
              isSelected ? "text-white" : "text-white/80 group-hover:text-white"
            }`}
          >
            {item.preview || item.content}
          </p>
        </div>

        <div className="flex items-center gap-2 mt-0.5 text-[10.5px] text-white/40">
          <span className="capitalize">{item.kind}</span>
          <span>•</span>
          <span>{formatRelativeTime(item.updated_at)}</span>
        </div>
      </div>

      <div className="relative z-10 flex items-center gap-1.5 shrink-0">
        {item.pinned && (
          <motion.span
            initial={{ scale: 0.6, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={popSpring}
            className="flex items-center justify-center w-5 h-5 rounded-md bg-amber-400/15 text-amber-300"
            title="Pinned"
          >
            <Pin className="w-3 h-3 -rotate-45" />
          </motion.span>
        )}

        <AnimatePresence mode="wait">
          {isJustCopied ? (
            <motion.span
              key="copied"
              initial={{ scale: 0.5, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.6, opacity: 0 }}
              transition={popSpring}
              className="flex items-center justify-center w-5 h-5 rounded-md bg-emerald-500/25 border border-emerald-400/40 text-emerald-300"
            >
              <Check className="w-3 h-3" />
            </motion.span>
          ) : (
            isSelected && (
              <motion.span
                key="enter"
                initial={{ opacity: 0, x: -3 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0 }}
                className="text-[10px] px-1.5 py-0.5 rounded bg-white/[0.08] text-white/55 font-mono"
              >
                ↵
              </motion.span>
            )
          )}
        </AnimatePresence>
      </div>
    </motion.button>
  );
}

function renderLeadingBadge(item: ClipItem) {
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
      <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-violet-500/15 border border-violet-400/25 text-violet-300">
        <Code2 className="w-4 h-4" />
      </div>
    );
  }

  if (item.kind === "link") {
    return (
      <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-sky-500/15 border border-sky-400/25 text-sky-300">
        <Link2 className="w-4 h-4" />
      </div>
    );
  }

  return (
    <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-white/[0.07] border border-white/[0.1] text-white/65">
      <AlignLeft className="w-4 h-4" />
    </div>
  );
}
