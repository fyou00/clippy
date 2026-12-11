import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotionConfig } from "motion/react";
import {
  ArrowDownToLine,
  Check,
  ChevronDown,
  ClipboardPaste,
  History,
  Keyboard,
  Pin,
  Power,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Trash2,
  X,
  Zap,
} from "lucide-react";
import {
  DEFAULT_SHORTCUT,
  formatShortcutDisplay,
  keyboardEventToShortcutSpec,
} from "../lib/shortcuts";
import { pillSpring, popSpring, windowSpring } from "../lib/springs";
import {
  checkAccessibilityPermission,
  fetchAutostart,
  openAccessibilitySettings,
  setAutostartEnabled,
  setShortcutRecording,
} from "../lib/tauri";
import type { AvailableUpdate, UpdateStatus } from "../lib/updater";
import type { AccentId, AppSettings, ThemeId } from "../types";

interface SettingsModalProps {
  open: boolean;
  settings: AppSettings;
  keepOpen: boolean;
  appVersion: string;
  availableUpdate: AvailableUpdate | null;
  updateStatus: UpdateStatus;
  downloadProgress: number | null;
  onClose: () => void;
  onChangeSettings: (next: AppSettings) => void;
  onUpdateShortcut: (shortcut: string) => Promise<void>;
  onToggleKeepOpen: () => void;
  onCheckUpdate: () => void;
  onInstallUpdate: () => void;
  onReplayOnboarding: () => void;
  onClearUnpinned: () => void;
}

type SettingsTab = "general" | "appearance";

const THEME_OPTIONS: Array<{
  id: ThemeId;
  name: string;
  desc: string;
  swatchBg: string;
  swatchBar: string;
}> = [
  {
    id: "obsidian",
    name: "Obsidian Glass",
    desc: "Dark translucent blur",
    swatchBg: "bg-[#11121a]",
    swatchBar: "bg-white/15",
  },
  {
    id: "frost",
    name: "Frost Light",
    desc: "Luminous frosted glass",
    swatchBg: "bg-[#f1f5f9]",
    swatchBar: "bg-slate-900/15",
  },
  {
    id: "midnight",
    name: "Midnight OLED",
    desc: "Deep pure black contrast",
    swatchBg: "bg-[#030306]",
    swatchBar: "bg-white/12",
  },
];

const ACCENT_OPTIONS: Array<{ id: AccentId; name: string; swatch: string }> = [
  { id: "indigo", name: "Indigo", swatch: "#6366f1" },
  { id: "emerald", name: "Emerald", swatch: "#10b981" },
  { id: "rose", name: "Rose", swatch: "#f43f5e" },
  { id: "amber", name: "Amber", swatch: "#f59e0b" },
  { id: "sky", name: "Sky", swatch: "#0ea5e9" },
];

const HISTORY_LIMITS = [20, 50, 100, 200];

export function SettingsModal({
  open,
  settings,
  keepOpen,
  appVersion,
  availableUpdate,
  updateStatus,
  downloadProgress,
  onClose,
  onChangeSettings,
  onUpdateShortcut,
  onToggleKeepOpen,
  onCheckUpdate,
  onInstallUpdate,
  onReplayOnboarding,
  onClearUnpinned,
}: SettingsModalProps) {
  const [tab, setTab] = useState<SettingsTab>("general");
  const [limitMenuOpen, setLimitMenuOpen] = useState(false);
  const [recordingShortcut, setRecordingShortcut] = useState(false);
  const [savingShortcut, setSavingShortcut] = useState(false);
  const [shortcutError, setShortcutError] = useState<string | null>(null);
  const [autostart, setAutostart] = useState(false);
  const [accessibilityTrusted, setAccessibilityTrusted] = useState(true);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const reduceMotion = Boolean(useReducedMotionConfig());
  const activeAccent =
    ACCENT_OPTIONS.find((opt) => opt.id === settings.accent) ?? ACCENT_OPTIONS[0];

  useEffect(() => {
    if (!open) {
      setLimitMenuOpen(false);
      setRecordingShortcut(false);
      setShortcutError(null);
      setTab("general");
      return;
    }

    fetchAutostart().then(setAutostart).catch(() => {});
    checkAccessibilityPermission()
      .then(setAccessibilityTrusted)
      .catch(() => {});

    const onWindowFocus = () => {
      checkAccessibilityPermission()
        .then(setAccessibilityTrusted)
        .catch(() => {});
    };
    window.addEventListener("focus", onWindowFocus);
    return () => window.removeEventListener("focus", onWindowFocus);
  }, [open]);

  useEffect(() => {
    if (!open || !settings.direct_paste || accessibilityTrusted) return;
    const interval = window.setInterval(() => {
      checkAccessibilityPermission()
        .then(setAccessibilityTrusted)
        .catch(() => {});
    }, 1500);
    return () => window.clearInterval(interval);
  }, [accessibilityTrusted, open, settings.direct_paste]);

  useEffect(() => {
    if (!limitMenuOpen) return;
    const handlePointerDown = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setLimitMenuOpen(false);
      }
    };
    window.addEventListener("mousedown", handlePointerDown);
    return () => window.removeEventListener("mousedown", handlePointerDown);
  }, [limitMenuOpen]);

  useEffect(() => {
    if (!recordingShortcut) return;
    setShortcutRecording(true).catch(() => {});

    const onKeyDown = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();

      if (e.key === "Escape") {
        setRecordingShortcut(false);
        setShortcutError(null);
        return;
      }

      const spec = keyboardEventToShortcutSpec(e);
      if (!spec) {
        setShortcutError("Use ⌘, ⇧, ⌥, or ⌃ + a key");
        return;
      }

      setSavingShortcut(true);
      setShortcutError(null);
      onUpdateShortcut(spec)
        .then(() => {
          setRecordingShortcut(false);
        })
        .catch((err) => {
          setShortcutError(
            typeof err === "string"
              ? err
              : err instanceof Error
                ? err.message
                : "Could not register shortcut",
          );
        })
        .finally(() => {
          setSavingShortcut(false);
        });
    };

    window.addEventListener("keydown", onKeyDown, true);
    return () => {
      window.removeEventListener("keydown", onKeyDown, true);
      setShortcutRecording(false).catch(() => {});
    };
  }, [onUpdateShortcut, recordingShortcut]);

  const handleToggleAutostart = async () => {
    const next = !autostart;
    setAutostart(next);
    try {
      const actual = await setAutostartEnabled(next);
      setAutostart(actual);
    } catch {
      setAutostart(!next);
    }
  };

  const handleToggleDirectPaste = async () => {
    const next = !settings.direct_paste;
    onChangeSettings({ ...settings, direct_paste: next });
    if (next) {
      try {
        const trusted = await checkAccessibilityPermission();
        setAccessibilityTrusted(trusted);
        if (!trusted) {
          await openAccessibilitySettings();
        }
      } catch {
        // ignore accessibility probe errors
      }
    }
  };

  const handleResetShortcut = () => {
    setRecordingShortcut(false);
    setShortcutError(null);
    onUpdateShortcut(DEFAULT_SHORTCUT).catch((err) => {
      setShortcutError(typeof err === "string" ? err : "Failed to reset shortcut");
    });
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.14 }}
          onClick={onClose}
          className="absolute inset-0 z-40 flex items-center justify-center bg-black/45 backdrop-blur-sm p-5"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.94, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 8 }}
            transition={windowSpring}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-[540px] rounded-2xl bg-[var(--clippy-modal)] border border-[var(--clippy-border-strong)] shadow-[0_24px_60px_rgba(0,0,0,0.45)] overflow-visible"
          >
            <div className="flex items-center justify-between gap-3 px-4 py-2.5 rounded-t-2xl border-b border-[var(--clippy-border)]">
              <div className="min-w-0">
                <h2 className="text-[14px] font-semibold leading-tight text-[var(--clippy-text)]">
                  Clippy Preferences
                </h2>
                <p className="text-[11px] leading-tight text-[var(--clippy-text-muted)] mt-0.5">
                  Shortcuts, behavior & appearance
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <div className="flex items-center p-0.5 rounded-lg bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
                  {(
                    [
                      { id: "general", label: "General" },
                      { id: "appearance", label: "Appearance" },
                    ] as const
                  ).map((item) => {
                    const active = tab === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => {
                          setRecordingShortcut(false);
                          setShortcutError(null);
                          setTab(item.id);
                        }}
                        className={`relative px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors cursor-pointer ${
                          active
                            ? "text-[var(--clippy-text)]"
                            : "text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text-secondary)]"
                        }`}
                      >
                        {active && (
                          <motion.span
                            layoutId={reduceMotion ? undefined : "settings-tab-pill"}
                            transition={pillSpring}
                            className="absolute inset-0 rounded-md bg-[var(--clippy-pill-active)] border border-[var(--clippy-border-strong)]"
                          />
                        )}
                        <span className="relative z-10">{item.label}</span>
                      </button>
                    );
                  })}
                </div>

                <motion.button
                  type="button"
                  whileHover={{ scale: 1.08 }}
                  whileTap={{ scale: 0.9 }}
                  onClick={onClose}
                  aria-label="Close settings"
                  className="flex items-center justify-center w-7 h-7 rounded-lg bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text)] cursor-pointer"
                >
                  <X className="w-3.5 h-3.5" />
                </motion.button>
              </div>
            </div>

            <div className="px-4 py-3 min-h-[258px]">
              {tab === "general" ? (
                <div className="space-y-2">
                  {/* Global Shortcut Recorder */}
                  <div className="flex items-center justify-between gap-3 px-3 py-2 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-7 h-7 rounded-lg bg-[var(--clippy-surface-hover)] flex items-center justify-center shrink-0">
                        <Keyboard className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-[12px] font-semibold leading-tight text-[var(--clippy-text)]">
                          Global Shortcut
                        </div>
                        <div
                          className={`text-[10.5px] leading-tight truncate mt-0.5 ${
                            shortcutError
                              ? "text-rose-400"
                              : "text-[var(--clippy-text-muted)]"
                          }`}
                        >
                          {shortcutError ?? "Toggle Clippy anywhere"}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      {settings.shortcut !== DEFAULT_SHORTCUT && !recordingShortcut && (
                        <motion.button
                          type="button"
                          whileHover={{ scale: 1.06 }}
                          whileTap={{ scale: 0.92 }}
                          onClick={handleResetShortcut}
                          title="Reset to default (⇧⌘V)"
                          aria-label="Reset global shortcut"
                          className="flex items-center justify-center w-7 h-7 rounded-lg bg-[var(--clippy-surface-hover)] hover:bg-[var(--clippy-pill-active)] border border-[var(--clippy-border)] text-[var(--clippy-text-muted)] hover:text-[var(--clippy-text)] cursor-pointer"
                        >
                          <RotateCcw className="w-3 h-3" />
                        </motion.button>
                      )}

                      <motion.button
                        type="button"
                        whileTap={{ scale: 0.96 }}
                        disabled={savingShortcut}
                        onClick={() => {
                          setShortcutError(null);
                          setRecordingShortcut((prev) => !prev);
                        }}
                        className={`min-w-[84px] px-2.5 py-1 rounded-lg border text-[11.5px] font-mono font-semibold cursor-pointer transition-colors ${
                          recordingShortcut
                            ? "bg-[var(--clippy-accent-soft)] border-[var(--clippy-accent)] text-[var(--clippy-accent-text)] animate-pulse"
                            : "bg-[var(--clippy-surface-hover)] hover:bg-[var(--clippy-pill-active)] border-[var(--clippy-border-strong)] text-[var(--clippy-text)]"
                        }`}
                      >
                        {recordingShortcut
                          ? "Press keys..."
                          : formatShortcutDisplay(settings.shortcut)}
                      </motion.button>
                    </div>
                  </div>

                  {/* Max Unstarred History */}
                  <div className="flex items-center justify-between gap-3 px-3 py-2 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-7 h-7 rounded-lg bg-[var(--clippy-surface-hover)] flex items-center justify-center shrink-0">
                        <History className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-[12px] font-semibold leading-tight text-[var(--clippy-text)]">
                          Max Unstarred History
                        </div>
                        <div className="text-[10.5px] leading-tight text-[var(--clippy-text-muted)] truncate mt-0.5">
                          Oldest unstarred clips auto-prune past limit
                        </div>
                      </div>
                    </div>

                    <div ref={dropdownRef} className="relative shrink-0">
                      <motion.button
                        type="button"
                        whileTap={{ scale: 0.96 }}
                        onClick={() => setLimitMenuOpen((v) => !v)}
                        aria-haspopup="listbox"
                        aria-expanded={limitMenuOpen}
                        className="flex items-center justify-between gap-2 min-w-[74px] px-2.5 py-1 rounded-lg bg-[var(--clippy-surface-hover)] hover:bg-[var(--clippy-pill-active)] border border-[var(--clippy-border-strong)] text-[12px] font-semibold tabular-nums text-[var(--clippy-text)] cursor-pointer transition-colors"
                      >
                        <span>{settings.max_history}</span>
                        <motion.span
                          animate={{ rotate: limitMenuOpen ? 180 : 0 }}
                          transition={popSpring}
                          className="inline-flex text-[var(--clippy-text-muted)]"
                        >
                          <ChevronDown className="w-3.5 h-3.5" />
                        </motion.span>
                      </motion.button>

                      <AnimatePresence>
                        {limitMenuOpen && (
                          <motion.div
                            role="listbox"
                            initial={{ opacity: 0, y: -4, scale: 0.96 }}
                            animate={{ opacity: 1, y: 0, scale: 1 }}
                            exit={{ opacity: 0, y: -4, scale: 0.96 }}
                            transition={popSpring}
                            className="absolute right-0 top-full mt-1.5 z-50 w-24 rounded-xl bg-[var(--clippy-modal)] border border-[var(--clippy-border-strong)] shadow-[0_14px_34px_rgba(0,0,0,0.4)] p-1"
                          >
                            {HISTORY_LIMITS.map((limit) => {
                              const selected = settings.max_history === limit;
                              return (
                                <button
                                  key={limit}
                                  type="button"
                                  role="option"
                                  aria-selected={selected}
                                  onClick={() => {
                                    onChangeSettings({
                                      ...settings,
                                      max_history: limit,
                                    });
                                    setLimitMenuOpen(false);
                                  }}
                                  className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-[12px] tabular-nums transition-colors cursor-pointer ${
                                    selected
                                      ? "bg-[var(--clippy-accent-soft)] text-[var(--clippy-text)] font-semibold"
                                      : "text-[var(--clippy-text-secondary)] hover:bg-[var(--clippy-surface-hover)] hover:text-[var(--clippy-text)]"
                                  }`}
                                >
                                  <span>{limit}</span>
                                  {selected && (
                                    <Check className="w-3 h-3 text-[var(--clippy-accent-text)]" />
                                  )}
                                </button>
                              );
                            })}
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>
                  </div>

                  {/* 2x2 Compact Toggles */}
                  <div className="grid grid-cols-2 gap-2">
                    <CompactToggleCard
                      icon={
                        <ClipboardPaste className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      }
                      title="Direct Paste"
                      description={
                        settings.direct_paste && !accessibilityTrusted ? (
                          <button
                            type="button"
                            onClick={() => openAccessibilitySettings().catch(() => {})}
                            className="text-amber-400 hover:underline cursor-pointer"
                          >
                            Grant Accessibility →
                          </button>
                        ) : (
                          "Auto-paste on Enter"
                        )
                      }
                      checked={settings.direct_paste}
                      onToggle={handleToggleDirectPaste}
                    />

                    <CompactToggleCard
                      icon={
                        <Power className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      }
                      title="Launch at Login"
                      description="Start in Menu Bar"
                      checked={autostart}
                      onToggle={handleToggleAutostart}
                    />

                    <CompactToggleCard
                      icon={
                        <Pin className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      }
                      title="Always on Top"
                      description="Float above windows"
                      checked={keepOpen}
                      onToggle={onToggleKeepOpen}
                    />

                    <CompactToggleCard
                      icon={
                        <ShieldCheck className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      }
                      title="Privacy Guard"
                      description="Skip keys & tokens"
                      checked={settings.ignore_sensitive}
                      onToggle={() =>
                        onChangeSettings({
                          ...settings,
                          ignore_sensitive: !settings.ignore_sensitive,
                        })
                      }
                    />
                  </div>

                  {/* Performance Mode */}
                  <div className="flex items-center justify-between gap-3 px-3 py-2 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-7 h-7 rounded-lg bg-[var(--clippy-surface-hover)] flex items-center justify-center shrink-0">
                        <Zap className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-[12px] font-semibold leading-tight text-[var(--clippy-text)]">
                          Performance Mode
                        </div>
                        <div className="text-[10.5px] leading-tight text-[var(--clippy-text-muted)] truncate mt-0.5">
                          Turn off animations &amp; blur for faster, lighter response
                        </div>
                      </div>
                    </div>

                    <button
                      type="button"
                      role="switch"
                      aria-checked={settings.performance_mode}
                      onClick={() =>
                        onChangeSettings({
                          ...settings,
                          performance_mode: !settings.performance_mode,
                        })
                      }
                      className={`relative w-9 h-5 rounded-full transition-colors cursor-pointer shrink-0 p-0.5 ${
                        settings.performance_mode
                          ? "bg-[var(--clippy-accent)]"
                          : "bg-[var(--clippy-kbd-bg)]"
                      }`}
                    >
                      <motion.span
                        layout={!reduceMotion}
                        transition={popSpring}
                        className={`block w-4 h-4 rounded-full bg-white shadow-sm ${
                          settings.performance_mode ? "ml-auto" : "ml-0"
                        }`}
                      />
                    </button>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[var(--clippy-text-secondary)] mb-1.5">
                      Theme
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {THEME_OPTIONS.map((opt) => {
                        const active = settings.theme === opt.id;
                        return (
                          <motion.button
                            key={opt.id}
                            type="button"
                            whileTap={{ scale: 0.97 }}
                            onClick={() =>
                              onChangeSettings({ ...settings, theme: opt.id })
                            }
                            className="relative rounded-xl p-2.5 text-left border border-[var(--clippy-border)] bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] transition-colors cursor-pointer"
                          >
                            {active && (
                              <motion.div
                                layoutId={reduceMotion ? undefined : "active-theme-ring"}
                                transition={pillSpring}
                                className="absolute inset-0 rounded-xl border-2 border-[var(--clippy-accent)] shadow-[0_0_16px_var(--clippy-accent-glow)] pointer-events-none"
                              />
                            )}
                            <div
                              className={`h-8 rounded-md ${opt.swatchBg} border border-white/15 p-1.5 flex items-center gap-1.5 mb-2`}
                            >
                              <span className="w-2.5 h-2.5 rounded-full bg-[var(--clippy-accent)]" />
                              <span
                                className={`h-1.5 flex-1 rounded-full ${opt.swatchBar}`}
                              />
                            </div>
                            <div className="text-[11.5px] font-semibold leading-tight text-[var(--clippy-text)]">
                              {opt.name}
                            </div>
                            <div className="text-[10px] leading-tight text-[var(--clippy-text-muted)] mt-0.5">
                              {opt.desc}
                            </div>
                          </motion.button>
                        );
                      })}
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
                    <div className="flex items-center gap-1.5 min-w-0">
                      <span className="text-[12px] font-semibold leading-tight text-[var(--clippy-text)]">
                        Primary Color
                      </span>
                      <span className="text-[11px] leading-tight text-[var(--clippy-text-muted)]">
                        • {activeAccent.name}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {ACCENT_OPTIONS.map((opt) => {
                        const active = settings.accent === opt.id;
                        return (
                          <motion.button
                            key={opt.id}
                            type="button"
                            whileHover={{ scale: 1.12 }}
                            whileTap={{ scale: 0.9 }}
                            onClick={() =>
                              onChangeSettings({ ...settings, accent: opt.id })
                            }
                            aria-label={`Primary color ${opt.name}`}
                            aria-pressed={active}
                            title={opt.name}
                            className="relative flex items-center justify-center w-6 h-6 rounded-full border border-white/25 shadow-sm cursor-pointer"
                            style={{ backgroundColor: opt.swatch }}
                          >
                            {active && (
                              <motion.span
                                layoutId={reduceMotion ? undefined : "active-accent-ring"}
                                transition={pillSpring}
                                className="absolute -inset-1 rounded-full border-2 border-[var(--clippy-text)] pointer-events-none"
                              />
                            )}
                            {active && (
                              <Check className="w-3 h-3 text-white stroke-[3]" />
                            )}
                          </motion.button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}
            </div>

            <div className="px-4 py-2.5 rounded-b-2xl border-t border-[var(--clippy-border)] bg-[var(--clippy-surface)] flex items-center justify-between gap-2">
              <motion.button
                type="button"
                whileHover={{ scale: 1.03 }}
                whileTap={{ scale: 0.95 }}
                onClick={onReplayOnboarding}
                className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-[11px] font-medium text-[var(--clippy-text-secondary)] cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5 text-[var(--clippy-text-secondary)]" />
                <span>Replay Tour</span>
              </motion.button>

              <div className="flex items-center gap-2 shrink-0">
                {availableUpdate && updateStatus !== "installing" ? (
                  <motion.button
                    type="button"
                    whileHover={{ scale: 1.03 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={onInstallUpdate}
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--clippy-accent)] hover:bg-[var(--clippy-accent-hover)] border border-[var(--clippy-accent-border)] text-[11px] font-semibold text-white shadow-[0_2px_10px_var(--clippy-accent-glow)] cursor-pointer"
                  >
                    <ArrowDownToLine className="w-3.5 h-3.5" />
                    <span>Update v{availableUpdate.version}</span>
                  </motion.button>
                ) : (
                  <motion.button
                    type="button"
                    whileHover={{ scale: 1.03 }}
                    whileTap={{ scale: 0.95 }}
                    disabled={
                      updateStatus === "checking" || updateStatus === "installing"
                    }
                    onClick={onCheckUpdate}
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--clippy-surface)] hover:bg-[var(--clippy-surface-hover)] border border-[var(--clippy-border)] text-[11px] font-medium text-[var(--clippy-text-secondary)] disabled:opacity-60 cursor-pointer"
                  >
                    <RefreshCw
                      className={`w-3 h-3 text-[var(--clippy-text-secondary)] ${
                        updateStatus === "checking" ||
                        updateStatus === "installing"
                          ? "animate-spin"
                          : ""
                      }`}
                    />
                    <span>
                      {updateStatus === "installing"
                        ? downloadProgress !== null
                          ? `Updating ${downloadProgress}%`
                          : "Installing..."
                        : updateStatus === "checking"
                          ? "Checking..."
                          : updateStatus === "up-to-date"
                            ? `Up to date (v${appVersion})`
                            : updateStatus === "error"
                              ? "Retry Update"
                              : `v${appVersion} • Check Updates`}
                    </span>
                  </motion.button>
                )}

                <motion.button
                  type="button"
                  whileHover={{ scale: 1.03 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={onClearUnpinned}
                  className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-400/35 text-[11px] font-medium text-rose-400 cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Clear Unstarred</span>
                </motion.button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function CompactToggleCard({
  icon,
  title,
  description,
  checked,
  onToggle,
}: {
  icon: React.ReactNode;
  title: string;
  description: React.ReactNode;
  checked: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl bg-[var(--clippy-surface)] border border-[var(--clippy-border)]">
      <div className="flex items-center gap-2 min-w-0">
        <div className="w-7 h-7 rounded-lg bg-[var(--clippy-surface-hover)] flex items-center justify-center shrink-0">
          {icon}
        </div>
        <div className="min-w-0">
          <div className="text-[11.5px] font-semibold leading-tight text-[var(--clippy-text)] truncate">
            {title}
          </div>
          <div className="text-[10px] leading-tight text-[var(--clippy-text-muted)] truncate mt-0.5">
            {description}
          </div>
        </div>
      </div>

      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={onToggle}
        className={`relative w-9 h-5 rounded-full transition-colors cursor-pointer shrink-0 p-0.5 ${
          checked ? "bg-[var(--clippy-accent)]" : "bg-[var(--clippy-kbd-bg)]"
        }`}
      >
        <motion.span
          layout={!useReducedMotionConfig()}
          transition={popSpring}
          className={`block w-4 h-4 rounded-full bg-white shadow-sm ${
            checked ? "ml-auto" : "ml-0"
          }`}
        />
      </button>
    </div>
  );
}
