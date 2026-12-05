import type { FilterTab } from "../types";

interface CategoryMicroIconProps {
  kind: FilterTab;
  active?: boolean;
  className?: string;
}

const ACCENT_MAP: Record<FilterTab, string> = {
  all: "#818CF8",
  pinned: "#FBBF24",
  text: "#CBD5E1",
  code: "#C084FC",
  link: "#38BDF8",
  color: "#FB7185",
  image: "#34D399",
};

export function CategoryMicroIcon({
  kind,
  active = false,
  className = "w-3.5 h-3.5",
}: CategoryMicroIconProps) {
  const accent = ACCENT_MAP[kind];
  const fillOpacity = active ? 0.34 : 0.16;
  const strokeColor = active ? accent : "currentColor";

  switch (kind) {
    case "all":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <rect
            x="2.2"
            y="2.2"
            width="11.6"
            height="7.6"
            rx="2.3"
            fill={accent}
            fillOpacity={fillOpacity}
            stroke={strokeColor}
            strokeWidth="1.35"
          />
          <path
            d="M3.4 11.8H12.6M5 14H11"
            stroke={strokeColor}
            strokeWidth="1.35"
            strokeLinecap="round"
            opacity={active ? 0.95 : 0.7}
          />
        </svg>
      );

    case "pinned":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <path
            d="M5.5 2.5H10.5L9.8 6.2L12 8.5V9.8H4V8.5L6.2 6.2L5.5 2.5Z"
            fill={accent}
            fillOpacity={fillOpacity}
            stroke={strokeColor}
            strokeWidth="1.35"
            strokeLinejoin="round"
          />
          <path
            d="M8 9.8V14"
            stroke={strokeColor}
            strokeWidth="1.4"
            strokeLinecap="round"
          />
        </svg>
      );

    case "text":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <rect
            x="2"
            y="2.4"
            width="12"
            height="11.2"
            rx="2.6"
            fill={accent}
            fillOpacity={fillOpacity * 0.75}
          />
          <path
            d="M4.2 5.4H11.8M4.2 8.1H10.2M4.2 10.8H8.4"
            stroke={strokeColor}
            strokeWidth="1.45"
            strokeLinecap="round"
          />
        </svg>
      );

    case "code":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <rect
            x="1.8"
            y="2.5"
            width="12.4"
            height="11"
            rx="2.6"
            fill={accent}
            fillOpacity={fillOpacity}
          />
          <path
            d="M6.2 5.5L3.6 8L6.2 10.5M9.8 5.5L12.4 8L9.8 10.5"
            stroke={strokeColor}
            strokeWidth="1.45"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case "link":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <circle
            cx="8"
            cy="8"
            r="6.2"
            fill={accent}
            fillOpacity={fillOpacity * 0.85}
          />
          <path
            d="M6.8 9.2L9.2 6.8M5.4 7.7L4.4 8.7A2.4 2.4 0 0 0 7.8 12.1L8.8 11.1M10.6 8.3L11.6 7.3A2.4 2.4 0 0 0 8.2 3.9L7.2 4.9"
            stroke={strokeColor}
            strokeWidth="1.4"
            strokeLinecap="round"
          />
        </svg>
      );

    case "color":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <path
            d="M8 2.1C8 2.1 12.6 6.8 12.6 9.8A4.6 4.6 0 1 1 3.4 9.8C3.4 6.8 8 2.1 8 2.1Z"
            fill={accent}
            fillOpacity={fillOpacity}
            stroke={strokeColor}
            strokeWidth="1.35"
            strokeLinejoin="round"
          />
          <circle
            cx="6.8"
            cy="10.2"
            r="1.3"
            fill={strokeColor}
            opacity={active ? 0.95 : 0.7}
          />
        </svg>
      );

    case "image":
      return (
        <svg viewBox="0 0 16 16" fill="none" className={className}>
          <rect
            x="2"
            y="2.6"
            width="12"
            height="10.8"
            rx="2.5"
            fill={accent}
            fillOpacity={fillOpacity}
            stroke={strokeColor}
            strokeWidth="1.35"
          />
          <circle cx="5.6" cy="6" r="1.15" fill={strokeColor} />
          <path
            d="M3.4 11.6L6.6 8.4L8.8 10.4L10.7 8.1L12.8 11.6"
            stroke={strokeColor}
            strokeWidth="1.35"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
  }
}

const BADGE_THEMES: Record<
  FilterTab,
  { bg: string; border: string; glow: string; text: string }
> = {
  all: {
    bg: "from-indigo-500/25 to-indigo-500/5",
    border: "border-indigo-400/30",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22),0_4px_12px_rgba(99,102,241,0.18)]",
    text: "text-indigo-200",
  },
  pinned: {
    bg: "from-amber-500/25 to-amber-500/5",
    border: "border-amber-400/30",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22),0_4px_12px_rgba(245,158,11,0.18)]",
    text: "text-amber-200",
  },
  text: {
    bg: "from-slate-400/20 to-slate-400/5",
    border: "border-[var(--clippy-border-strong)]",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.18)]",
    text: "text-[var(--clippy-text-secondary)]",
  },
  code: {
    bg: "from-violet-500/28 to-purple-500/5",
    border: "border-violet-400/35",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22),0_4px_12px_rgba(168,85,247,0.2)]",
    text: "text-violet-200",
  },
  link: {
    bg: "from-sky-500/28 to-sky-500/5",
    border: "border-sky-400/35",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22),0_4px_12px_rgba(56,189,248,0.2)]",
    text: "text-sky-200",
  },
  color: {
    bg: "from-rose-500/25 to-rose-500/5",
    border: "border-rose-400/30",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22)]",
    text: "text-rose-200",
  },
  image: {
    bg: "from-emerald-500/25 to-emerald-500/5",
    border: "border-emerald-400/30",
    glow: "shadow-[inset_0_1px_0_rgba(255,255,255,0.22),0_4px_12px_rgba(16,185,129,0.2)]",
    text: "text-emerald-200",
  },
};

export function CategoryGlassBadge({ kind }: { kind: FilterTab }) {
  const theme = BADGE_THEMES[kind];
  return (
    <div
      className={`w-8 h-8 rounded-[10px] flex items-center justify-center bg-gradient-to-b ${theme.bg} border ${theme.border} ${theme.glow} ${theme.text}`}
    >
      <CategoryMicroIcon kind={kind} active className="w-4 h-4" />
    </div>
  );
}
