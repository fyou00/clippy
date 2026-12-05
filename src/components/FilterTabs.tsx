import { motion } from "motion/react";
import { pillSpring } from "../lib/springs";
import type { FilterTab } from "../types";
import { CategoryMicroIcon } from "./CategoryIcons";

export const FILTER_TABS: Array<{
  id: FilterTab;
  label: string;
}> = [
  { id: "all", label: "All" },
  { id: "pinned", label: "Pinned" },
  { id: "text", label: "Text" },
  { id: "code", label: "Code" },
  { id: "link", label: "Link" },
  { id: "color", label: "Color" },
  { id: "image", label: "Image" },
];

interface FilterTabsProps {
  activeTab: FilterTab;
  onSelectTab: (tab: FilterTab) => void;
  counts: Record<FilterTab, number>;
}

export function FilterTabs({ activeTab, onSelectTab, counts }: FilterTabsProps) {
  return (
    <div className="flex items-center gap-1 px-3 py-2 border-b border-[var(--clippy-border)] bg-[var(--clippy-surface)] overflow-x-auto">
      {FILTER_TABS.map((tab) => {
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
                layoutId="filter-active-pill"
                transition={pillSpring}
                className="absolute inset-0 rounded-lg bg-[var(--clippy-pill-active)] border border-[var(--clippy-border-strong)] shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]"
              />
            )}
            <CategoryMicroIcon
              kind={tab.id}
              active={isActive}
              className="relative z-10 w-3.5 h-3.5"
            />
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
