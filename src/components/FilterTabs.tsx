import type { ComponentType } from "react";
import { motion } from "motion/react";
import {
  AlignLeft,
  Code2,
  Image as ImageIcon,
  Layers,
  Link2,
  Palette,
  Pin,
} from "lucide-react";
import { pillSpring } from "../lib/springs";
import type { FilterTab } from "../types";

export const FILTER_TABS: Array<{
  id: FilterTab;
  label: string;
  icon: ComponentType<{ className?: string }>;
}> = [
  { id: "all", label: "All", icon: Layers },
  { id: "pinned", label: "Pinned", icon: Pin },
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
  return (
    <div className="flex items-center gap-1 px-3 py-2 border-b border-white/[0.07] bg-white/[0.015] overflow-x-auto">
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
              isActive ? "text-white" : "text-white/50 hover:text-white/80"
            }`}
          >
            {isActive && (
              <motion.div
                layoutId="filter-active-pill"
                transition={pillSpring}
                className="absolute inset-0 rounded-lg bg-white/[0.12] border border-white/[0.15] shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]"
              />
            )}
            <Icon className="relative z-10 w-3.5 h-3.5" />
            <span className="relative z-10">{tab.label}</span>
            {count > 0 && (
              <span
                className={`relative z-10 text-[10px] tabular-nums px-1.5 py-0.2 rounded-full ${
                  isActive
                    ? "bg-white/15 text-white/90"
                    : "bg-white/[0.06] text-white/40"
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
