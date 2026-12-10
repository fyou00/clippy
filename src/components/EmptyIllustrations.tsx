import { motion, useReducedMotionConfig } from "motion/react";

export type EmptyVariant = "clipboard" | "search" | "starred" | "images";

interface EmptyStateCardProps {
  variant: EmptyVariant;
  title: string;
  subtitle: string;
  compact?: boolean;
}

export function EmptyStateCard({
  variant,
  title,
  subtitle,
  compact = false,
}: EmptyStateCardProps) {
  return (
    <div className="flex flex-col items-center justify-center text-center px-5">
      <div className={compact ? "w-28 h-24 mb-2" : "w-36 h-32 mb-3"}>
        {variant === "clipboard" && <EmptyClipboardArt />}
        {variant === "search" && <EmptySearchArt />}
        {variant === "starred" && <EmptyStarredArt />}
        {variant === "images" && <EmptyImagesArt />}
      </div>
      <p className="text-[13px] font-medium text-[var(--clippy-text-secondary)]">{title}</p>
      <p className="text-[11.5px] text-[var(--clippy-text-muted)] mt-1 max-w-[230px] leading-relaxed">
        {subtitle}
      </p>
    </div>
  );
}

function EmptyClipboardArt() {
  const reduceMotion = Boolean(useReducedMotionConfig());
  return (
    <svg viewBox="0 0 160 140" className="w-full h-full overflow-visible">
      <defs>
        <radialGradient id="clip-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="var(--clippy-accent, #6366F1)" stopOpacity="0.28" />
          <stop offset="100%" stopColor="var(--clippy-accent, #6366F1)" stopOpacity="0" />
        </radialGradient>
      </defs>

      <circle cx="80" cy="72" r="56" fill="url(#clip-glow)" />

      {/* Back tilted card */}
      <motion.g
        animate={reduceMotion ? undefined : { rotate: [-6, -4, -6], y: [0, 2, 0] }}
        transition={{ duration: 4.5, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "80px", originY: "78px" }}
      >
        <rect
          x="45"
          y="34"
          width="68"
          height="84"
          rx="13"
          fill="rgba(255,255,255,0.04)"
          stroke="rgba(255,255,255,0.1)"
          strokeWidth="1.2"
        />
      </motion.g>

      {/* Front floating clipboard */}
      <motion.g
        animate={reduceMotion ? undefined : { y: [0, -4, 0] }}
        transition={{ duration: 3.4, repeat: Infinity, ease: "easeInOut" }}
      >
        <rect
          x="44"
          y="34"
          width="72"
          height="86"
          rx="14"
          fill="rgba(24,25,36,0.94)"
          stroke="rgba(255,255,255,0.2)"
          strokeWidth="1.3"
        />
        <rect
          x="64"
          y="28"
          width="32"
          height="11"
          rx="5.5"
          fill="var(--clippy-accent, #6366F1)"
        />
        <rect
          x="57"
          y="56"
          width="46"
          height="6"
          rx="3"
          fill="rgba(255,255,255,0.25)"
        />
        <rect
          x="57"
          y="70"
          width="32"
          height="6"
          rx="3"
          fill="rgba(255,255,255,0.14)"
        />
        <rect
          x="57"
          y="84"
          width="39"
          height="6"
          rx="3"
          fill="var(--clippy-accent, #6366F1)"
          fillOpacity="0.55"
        />
      </motion.g>

      {/* Twinkling stars */}
      <motion.path
        d="M128 24 L130.5 31.5 L138 34 L130.5 36.5 L128 44 L125.5 36.5 L118 34 L125.5 31.5 Z"
        fill="#34D399"
        animate={reduceMotion ? undefined : { scale: [0.85, 1.15, 0.85], opacity: [0.65, 1, 0.65] }}
        transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "128px", originY: "34px" }}
      />
      <motion.path
        d="M30 96 L31.8 101.2 L37 103 L31.8 104.8 L30 110 L28.2 104.8 L23 103 L28.2 101.2 Z"
        fill="var(--clippy-accent-text, #A5B4FC)"
        animate={reduceMotion ? undefined : { scale: [1.1, 0.8, 1.1], opacity: [0.5, 0.95, 0.5] }}
        transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut", delay: 0.6 }}
        style={{ originX: "30px", originY: "103px" }}
      />
    </svg>
  );
}

function EmptySearchArt() {
  const reduceMotion = Boolean(useReducedMotionConfig());
  return (
    <svg viewBox="0 0 160 140" className="w-full h-full overflow-visible">
      <defs>
        <radialGradient id="search-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.24" />
          <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
        </radialGradient>
      </defs>

      <circle cx="82" cy="70" r="56" fill="url(#search-glow)" />

      {/* Document card */}
      <g transform="rotate(-4 72 74)">
        <rect
          x="38"
          y="32"
          width="68"
          height="84"
          rx="13"
          fill="rgba(24,25,36,0.92)"
          stroke="rgba(255,255,255,0.16)"
          strokeWidth="1.2"
        />
        <motion.rect
          x="50"
          y="50"
          width="42"
          height="5.5"
          rx="2.75"
          fill="rgba(255,255,255,0.22)"
          animate={reduceMotion ? undefined : { opacity: [0.22, 0.4, 0.22] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
        />
        <rect x="50" y="64" width="32" height="5.5" rx="2.75" fill="rgba(255,255,255,0.13)" />
        <rect x="50" y="78" width="36" height="5.5" rx="2.75" fill="rgba(255,255,255,0.13)" />
      </g>

      {/* Orbiting frosted magnifier */}
      <motion.g
        animate={reduceMotion ? undefined : { x: [-2, 3, -2], y: [-3, 2, -3] }}
        transition={{ duration: 3.6, repeat: Infinity, ease: "easeInOut" }}
      >
        <circle
          cx="98"
          cy="72"
          r="25"
          fill="rgba(56,189,248,0.16)"
          stroke="#38BDF8"
          strokeWidth="3"
        />
        <path
          d="M84 62 A16 16 0 0 1 102 54"
          fill="none"
          stroke="rgba(255,255,255,0.45)"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <line
          x1="116"
          y1="90"
          x2="132"
          y2="106"
          stroke="#38BDF8"
          strokeWidth="5"
          strokeLinecap="round"
        />
      </motion.g>

      <motion.path
        d="M32 30 L33.8 35.2 L39 37 L33.8 38.8 L32 44 L30.2 38.8 L25 37 L30.2 35.2 Z"
        fill="#38BDF8"
        animate={reduceMotion ? undefined : { scale: [0.85, 1.15, 0.85], opacity: [0.55, 1, 0.55] }}
        transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "32px", originY: "37px" }}
      />
    </svg>
  );
}

function EmptyStarredArt() {
  const reduceMotion = Boolean(useReducedMotionConfig());
  return (
    <svg viewBox="0 0 160 140" className="w-full h-full overflow-visible">
      <defs>
        <radialGradient id="star-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#F59E0B" stopOpacity="0.26" />
          <stop offset="100%" stopColor="#F59E0B" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="star-fill" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#FDE68A" />
          <stop offset="100%" stopColor="#F59E0B" />
        </linearGradient>
      </defs>

      <circle cx="80" cy="70" r="56" fill="url(#star-glow)" />

      {/* Warm card base */}
      <rect
        x="40"
        y="46"
        width="80"
        height="72"
        rx="15"
        fill="rgba(24,25,36,0.94)"
        stroke="rgba(245,158,11,0.35)"
        strokeWidth="1.3"
      />

      {/* Synchronized shadow pill */}
      <motion.ellipse
        cx="80"
        cy="98"
        rx="19"
        ry="4.5"
        fill="rgba(0,0,0,0.45)"
        animate={reduceMotion ? undefined : { scaleX: [1, 0.82, 1], opacity: [0.45, 0.28, 0.45] }}
        transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "80px", originY: "98px" }}
      />

      {/* Floating golden 5-point Star */}
      <motion.g
        animate={reduceMotion ? undefined : { y: [0, -5, 0], rotate: [-4, 4, -4] }}
        transition={{ duration: 3.4, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "80px", originY: "58px" }}
      >
        <path
          d="M80 31 L87.5 46.8 L104.8 49.3 L92.4 61.4 L95.3 78.6 L80 70.5 L64.7 78.6 L67.6 61.4 L55.2 49.3 L72.5 46.8 Z"
          fill="url(#star-fill)"
          stroke="rgba(255,255,255,0.45)"
          strokeWidth="1.2"
          strokeLinejoin="round"
        />
      </motion.g>

      <motion.path
        d="M126 32 L128 38 L134 40 L128 42 L126 48 L124 42 L118 40 L124 38 Z"
        fill="#FBBF24"
        animate={reduceMotion ? undefined : { scale: [0.85, 1.15, 0.85], opacity: [0.55, 1, 0.55] }}
        transition={{ duration: 2.3, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "126px", originY: "40px" }}
      />
      <motion.path
        d="M32 76 L33.5 80.5 L38 82 L33.5 83.5 L32 88 L30.5 83.5 L26 82 L30.5 80.5 Z"
        fill="#FDE68A"
        animate={reduceMotion ? undefined : { scale: [1.1, 0.8, 1.1], opacity: [0.45, 0.9, 0.45] }}
        transition={{ duration: 2.7, repeat: Infinity, ease: "easeInOut", delay: 0.5 }}
        style={{ originX: "32px", originY: "82px" }}
      />
    </svg>
  );
}

function EmptyImagesArt() {
  const reduceMotion = Boolean(useReducedMotionConfig());
  return (
    <svg viewBox="0 0 160 140" className="w-full h-full overflow-visible">
      <defs>
        <radialGradient id="img-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#10B981" stopOpacity="0.24" />
          <stop offset="100%" stopColor="#10B981" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="mountain-grad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#10B981" stopOpacity="0.82" />
          <stop offset="100%" stopColor="#065F46" stopOpacity="0.35" />
        </linearGradient>
      </defs>

      <circle cx="80" cy="70" r="56" fill="url(#img-glow)" />

      {/* Frosted photo frame */}
      <rect
        x="38"
        y="34"
        width="84"
        height="72"
        rx="13"
        fill="rgba(24,25,36,0.95)"
        stroke="rgba(255,255,255,0.18)"
        strokeWidth="1.3"
      />
      <motion.circle
        cx="96"
        cy="54"
        r="7.5"
        fill="#FBBF24"
        animate={reduceMotion ? undefined : { scale: [0.92, 1.08, 0.92] }}
        transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "96px", originY: "54px" }}
      />
      <path
        d="M46 96 L68 68 L85 84 L100 62 L114 96 Z"
        fill="url(#mountain-grad)"
      />

      {/* Breathing crop brackets */}
      <motion.g
        animate={reduceMotion ? undefined : { scale: [1, 1.05, 1], opacity: [0.75, 1, 0.75] }}
        transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
        style={{ originX: "80px", originY: "70px" }}
        stroke="#10B981"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      >
        <path d="M40 28 H30 V38" />
        <path d="M120 28 H130 V38" />
        <path d="M30 102 V112 H40" />
        <path d="M130 102 V112 H120" />
      </motion.g>
    </svg>
  );
}
