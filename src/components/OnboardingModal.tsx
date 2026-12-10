import { AnimatePresence, motion, useReducedMotionConfig } from "motion/react";
import { Command, Palette, ShieldCheck, Sparkles } from "lucide-react";
import { popSpring, windowSpring } from "../lib/springs";

interface OnboardingModalProps {
  open: boolean;
  shortcutLabel?: string;
  onComplete: () => void;
}

export function OnboardingModal({
  open,
  shortcutLabel = "⇧⌘V",
  onComplete,
}: OnboardingModalProps) {
  const reduceMotion = Boolean(useReducedMotionConfig());
  const highlights = [
    {
      icon: Command,
      color:
        "text-[var(--clippy-accent-text)] bg-[var(--clippy-accent-soft)] border-[var(--clippy-accent-border)]",
      title: `${shortcutLabel} Instant Summon`,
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
              animate={reduceMotion ? undefined : { y: [0, -4, 0] }}
              transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
              className="mx-auto w-14 h-14 rounded-2xl border border-white/25 flex items-center justify-center mb-4"
              style={{
                backgroundImage:
                  "linear-gradient(135deg, var(--clippy-accent), var(--clippy-accent-end))",
                boxShadow: "0 12px 30px var(--clippy-accent-glow)",
              }}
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
              {highlights.map((item, idx) => {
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
              className="mt-5 w-full py-2.5 rounded-xl hover:brightness-110 transition-[filter] text-white text-[13px] font-semibold cursor-pointer"
              style={{
                backgroundImage:
                  "linear-gradient(90deg, var(--clippy-accent), var(--clippy-accent-end))",
                boxShadow: "0 10px 24px var(--clippy-accent-glow)",
              }}
            >
              Start Using Clippy
            </motion.button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
