import { AnimatePresence, motion } from "motion/react";
import { Command, Palette, ShieldCheck, Sparkles } from "lucide-react";
import { popSpring, windowSpring } from "../lib/springs";

interface OnboardingModalProps {
  open: boolean;
  onComplete: () => void;
}

const HIGHLIGHTS = [
  {
    icon: Command,
    color: "text-indigo-400 bg-indigo-500/15 border-indigo-400/30",
    title: "⇧⌘V Instant Summon",
    desc: "Pop Clippy open anywhere with tactile spring physics & keyboard navigation.",
  },
  {
    icon: Palette,
    color: "text-sky-400 bg-sky-500/15 border-sky-400/30",
    title: "Smart Auto-Detection",
    desc: "Rich previews for #HEX/RGB colors, code snippets, links, and screenshots.",
  },
  {
    icon: ShieldCheck,
    color: "text-emerald-400 bg-emerald-500/15 border-emerald-400/30",
    title: "Privacy Guard & Themes",
    desc: "Automatically ignores API tokens & private keys. Switch themes anytime (⌘,).",
  },
];

export function OnboardingModal({ open, onComplete }: OnboardingModalProps) {
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.16 }}
          className="absolute inset-0 z-50 flex items-center justify-center bg-black/55 backdrop-blur-md p-6"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.93, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.94, y: 8 }}
            transition={windowSpring}
            className="w-full max-w-[440px] rounded-2xl bg-[var(--clippy-modal)] border border-[var(--clippy-border-strong)] shadow-[0_28px_70px_rgba(0,0,0,0.55)] p-6 text-center"
          >
            <motion.div
              animate={{ y: [0, -4, 0] }}
              transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
              className="mx-auto w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 border border-white/25 shadow-[0_12px_30px_rgba(99,102,241,0.4)] flex items-center justify-center mb-4"
            >
              <Sparkles className="w-7 h-7 text-white" />
            </motion.div>

            <h2 className="text-[18px] font-bold text-[var(--clippy-text)]">
              Welcome to Clippy
            </h2>
            <p className="text-[12px] text-[var(--clippy-text-muted)] mt-1">
              Your tactile macOS clipboard manager built with Rust & Motion.
            </p>

            <div className="mt-5 space-y-2.5 text-left">
              {HIGHLIGHTS.map((item, idx) => {
                const Icon = item.icon;
                return (
                  <motion.div
                    key={item.title}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.08 + idx * 0.06, duration: 0.22 }}
                    className="flex items-start gap-3 p-3 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]"
                  >
                    <div
                      className={`w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 ${item.color}`}
                    >
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="text-[12px] font-semibold text-[var(--clippy-text)]">
                        {item.title}
                      </div>
                      <div className="text-[11px] text-[var(--clippy-text-muted)] leading-snug mt-0.5">
                        {item.desc}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>

            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.96 }}
              transition={popSpring}
              onClick={onComplete}
              className="mt-5 w-full py-2.5 rounded-xl bg-gradient-to-r from-indigo-500 to-violet-500 hover:from-indigo-400 hover:to-violet-400 text-white text-[13px] font-semibold shadow-[0_10px_24px_rgba(99,102,241,0.38)] cursor-pointer"
            >
              Start Using Clippy
            </motion.button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
