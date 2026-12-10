import type { ComponentType } from "react";
import { motion, useReducedMotionConfig } from "motion/react";
import {
  AlignLeft,
  Code2,
  Image as ImageIcon,
  Layers,
  Link2,
  Palette,
  Star,
} from "lucide-react";
import { pillSpring } from "../lib/springs";
import type { FilterTab } from "../types";

export const FILTER_TABS: Array<{
  id: FilterTab;
  label: string;
  icon: ComponentType<{ className?: string }>;
}> = [
  { id: "all", label: "All", icon: Layers },
  { id: "starred", label: "Starred", icon: Star },
  { id: "text", label: "Text", icon: AlignLeft },
  { id: "code", label: "Code", icon: Code2 },
  { id: "link", label: "Link", icon: Link2 },
  { id: "color", label: "Color", icon: Palette },
  { id: "image", label: "Image", icon: ImageIcon },
];

interface FilterTabsProps {
  activeTab: FilterTab;
  onSelectTab: (tab: FilterTab) => void;
  counts: Record<FilterTab, number>;
}

export function FilterTabs({ activeTab, onSelectTab, counts }: FilterTabsProps) {
  const reduceMotion = Boolean(useReducedMotionConfig());

  return (
    <div className="flex items-center gap-1 px-3 py-2 border-b border-[var(--clippy-border)] bg-[var(--clippy-surface)] overflow-x-auto">
      {FILTER_TABS.map((tab) => {
        const Icon = tab.icon;
        const isActive = activeTab === tab.id;
        const count = counts[tab.id] ?? 0;

        return (
          <motion.button
            key={tab.id}
            type="button"
            onClick={() => onSelectTab(tab.id)}
            whileTap={{ scale: 0.95 }}
            className={`relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11.5px] font-medium transition-colors cursor-pointer shrink-0 ${
              isActive
                ? "text-[var(--clippy-text)]"
                : "text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text-secondary)]"
            }`}
          >
            {isActive && (
              <motion.div
                layoutId={reduceMotion ? undefined : "filter-active-pill"}
                transition={pillSpring}
                className="absolute inset-0 rounded-lg bg-[var(--clippy-pill-active)] border border-[var(--clippy-border-strong)] shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]"
              />
            )}
            <Icon className="relative z-10 w-3.5 h-3.5" />
            <span className="relative z-10">{tab.label}</span>
            {count > 0 && (
              <span
                className={`relative z-10 text-[10px] tabular-nums px-1.5 py-0.2 rounded-full ${
                  isActive
                    ? "bg-[var(--clippy-pill-active)] text-[var(--clippy-text)]"
                    : "bg-[var(--clippy-surface)] text-[var(--clippy-text-muted)]"
                }`}
              >
                {count}
              </span>
            )}
          </motion.button>
        );
      })}
    </div>
  );
}
