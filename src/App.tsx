import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, LayoutGroup, MotionConfig, motion } from "motion/react";
import { ClipListItem } from "./components/ClipListItem";
import { EmptyStateCard, type EmptyVariant } from "./components/EmptyIllustrations";
import { FILTER_TABS, FilterTabs } from "./components/FilterTabs";
import { FooterBar } from "./components/FooterBar";
import { OnboardingModal } from "./components/OnboardingModal";
import { PreviewPane } from "./components/PreviewPane";
import { SearchBar } from "./components/SearchBar";
import { SettingsModal } from "./components/SettingsModal";
import { formatShortcutDisplay } from "./lib/shortcuts";
import { windowSpring } from "./lib/springs";
import {
  clearUnpinnedClips,
  copyClipById,
  DEFAULT_SETTINGS,
  deleteClipById,
  fetchClips,
  fetchSettings,
  getKeepOpenState,
  hideAppWindow,
  saveSettings,
  setKeepOpenState,
  subscribeEvent,
  togglePinById,
  triggerDirectPaste,
  updateGlobalShortcut,
} from "./lib/tauri";
import {
  checkForAppUpdate,
  getAppVersion,
  type AvailableUpdate,
  type UpdateStatus,
} from "./lib/updater";
import type { AppSettings, ClipItem, FilterTab } from "./types";

export default function App() {
  const [allClips, setAllClips] = useState<ClipItem[]>([]);
  const [query, setQuery] = useState("");
  const [activeTab, setActiveTab] = useState<FilterTab>("all");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [justCopiedId, setJustCopiedId] = useState<number | null>(null);
  const [keepOpen, setKeepOpen] = useState(false);
  const [settings, setSettings] = useState<AppSettings>(DEFAULT_SETTINGS);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [openCounter, setOpenCounter] = useState(0);
  const [appVersion, setAppVersion] = useState("0.1.0");
  const [availableUpdate, setAvailableUpdate] = useState<AvailableUpdate | null>(null);
  const [updateStatus, setUpdateStatus] = useState<UpdateStatus>("idle");
  const [downloadProgress, setDownloadProgress] = useState<number | null>(null);

  const searchInputRef = useRef<HTMLInputElement>(null);
  const statusTimerRef = useRef<number | null>(null);
  const copyTimerRef = useRef<number | null>(null);

  const clearStatus = useCallback(() => {
    if (statusTimerRef.current !== null) {
      window.clearTimeout(statusTimerRef.current);
      statusTimerRef.current = null;
    }
    setStatusMessage(null);
  }, []);

  const flashStatus = useCallback((msg: string) => {
    setStatusMessage(msg);
    if (statusTimerRef.current !== null) {
      window.clearTimeout(statusTimerRef.current);
    }
    statusTimerRef.current = window.setTimeout(() => {
      statusTimerRef.current = null;
      setStatusMessage(null);
    }, 1800);
  }, []);

  const loadAllClips = useCallback(async () => {
    try {
      const items = await fetchClips();
      setAllClips(items);
      setSelectedId((prev) => {
        if (prev !== null && items.some((i) => i.id === prev)) return prev;
        return items[0]?.id ?? null;
      });
    } catch (err) {
      console.error("Failed to fetch clips:", err);
    }
  }, []);

  useEffect(() => {
    loadAllClips();
    getKeepOpenState().then(setKeepOpen).catch(() => {});
    getAppVersion().then(setAppVersion).catch(() => {});
    fetchSettings()
      .then((loaded) => {
        setSettings(loaded);
        if (!loaded.has_seen_onboarding) {
          setOnboardingOpen(true);
        }
      })
      .catch(() => {});
    searchInputRef.current?.focus();

    const silentUpdateTimer = window.setTimeout(() => {
      checkForAppUpdate()
        .then((upd) => {
          if (upd) {
            setAvailableUpdate(upd);
            setUpdateStatus("available");
          }
        })
        .catch(() => {});
    }, 3000);

    let unlistenNew: (() => void) | undefined;
    let unlistenOpened: (() => void) | undefined;
    let unlistenCleared: (() => void) | undefined;

    subscribeEvent<ClipItem>("clippy://new-item", (item) => {
      setAllClips((prev) => {
        const filtered = prev.filter((c) => c.id !== item.id);
        const next = [item, ...filtered].sort(
          (a, b) => Number(b.pinned) - Number(a.pinned) || b.updated_at - a.updated_at,
        );
        return next;
      });
      setSelectedId(item.id);
      flashStatus("Captured new clip");
    }).then((fn) => {
      unlistenNew = fn;
    });

    subscribeEvent<void>("clippy://opened", () => {
      clearStatus();
      setOpenCounter((c) => c + 1);
      loadAllClips();
      window.setTimeout(() => {
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
      }, 30);
    }).then((fn) => {
      unlistenOpened = fn;
    });

    subscribeEvent<void>("clippy://cleared", () => {
      loadAllClips();
      flashStatus("Cleared unstarred");
    }).then((fn) => {
      unlistenCleared = fn;
    });

    return () => {
      window.clearTimeout(silentUpdateTimer);
      unlistenNew?.();
      unlistenOpened?.();
      unlistenCleared?.();
      if (statusTimerRef.current !== null) {
        window.clearTimeout(statusTimerRef.current);
      }
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, [clearStatus, flashStatus, loadAllClips]);

  const tabCounts = useMemo<Record<FilterTab, number>>(() => {
    const counts: Record<FilterTab, number> = {
      all: allClips.length,
      starred: 0,
      text: 0,
      code: 0,
      link: 0,
      color: 0,
      image: 0,
    };
    for (const item of allClips) {
      if (item.pinned) counts.starred += 1;
      counts[item.kind] += 1;
    }
    return counts;
  }, [allClips]);

  const visibleClips = useMemo(() => {
    const q = query.trim().toLowerCase();
    return allClips.filter((item) => {
      if (activeTab === "starred" && !item.pinned) return false;
      if (activeTab !== "all" && activeTab !== "starred" && item.kind !== activeTab) {
        return false;
      }
      if (
        q &&
        !item.content.toLowerCase().includes(q) &&
        !item.preview.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [allClips, activeTab, query]);

  useEffect(() => {
    if (visibleClips.length === 0) {
      setSelectedId(null);
      return;
    }
    if (selectedId === null || !visibleClips.some((c) => c.id === selectedId)) {
      setSelectedId(visibleClips[0].id);
    }
  }, [visibleClips, selectedId]);

  const selectedItem = useMemo(
    () => visibleClips.find((c) => c.id === selectedId) ?? null,
    [visibleClips, selectedId],
  );

  const handleCopy = useCallback(
    async (item: ClipItem) => {
      try {
        const updated = await copyClipById(item.id);
        setAllClips((prev) =>
          prev
            .map((c) => (c.id === updated.id ? updated : c))
            .sort(
              (a, b) =>
                Number(b.pinned) - Number(a.pinned) || b.updated_at - a.updated_at,
            ),
        );
        setJustCopiedId(item.id);
        if (copyTimerRef.current !== null) {
          window.clearTimeout(copyTimerRef.current);
        }

        let hideDelayMs = 600;
        if (settings.direct_paste && !keepOpen) {
          try {
            await triggerDirectPaste();
            setJustCopiedId((curr) => (curr === item.id ? null : curr));
            return;
          } catch (pasteErr) {
            const msg =
              typeof pasteErr === "string"
                ? pasteErr
                : pasteErr instanceof Error
                  ? pasteErr.message
                  : "";
            if (msg.includes("accessibility_required")) {
              flashStatus("Copied — grant Accessibility for Direct Paste");
              hideDelayMs = 1400;
            } else {
              flashStatus("Copied to clipboard");
            }
          }
        } else {
          flashStatus("Copied to clipboard");
        }

        copyTimerRef.current = window.setTimeout(() => {
          copyTimerRef.current = null;
          setJustCopiedId((curr) => (curr === item.id ? null : curr));
          if (!keepOpen) {
            hideAppWindow().catch(() => {});
          }
        }, hideDelayMs);
      } catch (err) {
        console.error("Failed to copy clip:", err);
      }
    },
    [flashStatus, keepOpen, settings.direct_paste],
  );

  const handleTogglePin = useCallback(
    async (item: ClipItem) => {
      try {
        const updated = await togglePinById(item.id);
        setAllClips((prev) =>
          prev
            .map((c) => (c.id === updated.id ? updated : c))
            .sort(
              (a, b) =>
                Number(b.pinned) - Number(a.pinned) || b.updated_at - a.updated_at,
            ),
        );
        flashStatus(updated.pinned ? "Starred clip" : "Unstarred clip");
      } catch (err) {
        console.error("Failed to toggle star:", err);
      }
    },
    [flashStatus],
  );

  const handleDelete = useCallback(
    async (item: ClipItem) => {
      try {
        const currentIdx = visibleClips.findIndex((c) => c.id === item.id);
        const nextFallback =
          visibleClips[currentIdx + 1]?.id ??
          visibleClips[currentIdx - 1]?.id ??
          null;
        await deleteClipById(item.id);
        setAllClips((prev) => prev.filter((c) => c.id !== item.id));
        setSelectedId(nextFallback);
        flashStatus("Deleted clip");
      } catch (err) {
        console.error("Failed to delete clip:", err);
      }
    },
    [flashStatus, visibleClips],
  );

  const handleClearUnpinned = useCallback(async () => {
    try {
      const removed = await clearUnpinnedClips();
      await loadAllClips();
      flashStatus(
        removed > 0 ? `Cleared ${removed} items` : "No unstarred items",
      );
    } catch (err) {
      console.error("Failed to clear unstarred:", err);
    }
  }, [flashStatus, loadAllClips]);

  const handleToggleKeepOpen = useCallback(async () => {
    const next = !keepOpen;
    setKeepOpen(next);
    await setKeepOpenState(next).catch(() => {});
    flashStatus(next ? "Always on top enabled" : "Auto-hide enabled");
  }, [flashStatus, keepOpen]);

  const handleUpdateSettings = useCallback(
    async (next: AppSettings) => {
      setSettings(next);
      try {
        const saved = await saveSettings(next);
        setSettings(saved);
        await loadAllClips();
        flashStatus("Preferences saved");
      } catch (err) {
        console.error("Failed to save settings:", err);
      }
    },
    [flashStatus, loadAllClips],
  );

  const handleUpdateShortcut = useCallback(
    async (shortcut: string) => {
      const saved = await updateGlobalShortcut(shortcut);
      setSettings(saved);
      flashStatus(`Shortcut set to ${formatShortcutDisplay(saved.shortcut)}`);
    },
    [flashStatus],
  );

  const handleCheckUpdate = useCallback(async () => {
    setUpdateStatus("checking");
    try {
      const upd = await checkForAppUpdate();
      if (upd) {
        setAvailableUpdate(upd);
        setUpdateStatus("available");
        flashStatus(`Update v${upd.version} ready`);
      } else {
        setAvailableUpdate(null);
        setUpdateStatus("up-to-date");
        flashStatus(`Clippy v${appVersion} is up to date`);
        window.setTimeout(() => {
          setUpdateStatus((curr) => (curr === "up-to-date" ? "idle" : curr));
        }, 3000);
      }
    } catch {
      setUpdateStatus("error");
      flashStatus("Could not reach update server");
    }
  }, [appVersion, flashStatus]);

  const handleInstallUpdate = useCallback(async () => {
    if (!availableUpdate) return;
    setUpdateStatus("installing");
    setDownloadProgress(0);
    try {
      await availableUpdate.install((pct) => {
        setDownloadProgress(pct);
      });
    } catch (err) {
      console.error("Failed to install update:", err);
      setUpdateStatus("error");
      setDownloadProgress(null);
      flashStatus("Update install failed");
    }
  }, [availableUpdate, flashStatus]);

  const handleCompleteOnboarding = useCallback(async () => {
    setOnboardingOpen(false);
    const next = { ...settings, has_seen_onboarding: true };
    setSettings(next);
    await saveSettings(next).catch(() => {});
    window.setTimeout(() => {
      searchInputRef.current?.focus();
    }, 60);
  }, [settings]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const isMod = e.metaKey || e.ctrlKey;

      if (isMod && e.key === ",") {
        e.preventDefault();
        setOnboardingOpen(false);
        setSettingsOpen((prev) => !prev);
        return;
      }

      if (e.key === "Escape") {
        e.preventDefault();
        if (onboardingOpen) {
          handleCompleteOnboarding();
        } else if (settingsOpen) {
          setSettingsOpen(false);
        } else if (query.length > 0) {
          setQuery("");
        } else {
          hideAppWindow().catch(() => {});
        }
        return;
      }

      if (settingsOpen || onboardingOpen) {
        return;
      }

      if (isMod && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
        return;
      }

      if (isMod && !e.shiftKey && !e.altKey) {
        const digitMatch = /^Digit([1-9])$/.exec(e.code);
        const quickKey = digitMatch
          ? digitMatch[1]
          : /^[1-9]$/.test(e.key)
            ? e.key
            : null;
        if (quickKey) {
          const idx = Number.parseInt(quickKey, 10) - 1;
          const target = visibleClips[idx];
          if (target) {
            e.preventDefault();
            setSelectedId(target.id);
            handleCopy(target);
          }
          return;
        }
      }

      if (e.key === "Tab") {
        e.preventDefault();
        const idx = FILTER_TABS.findIndex((t) => t.id === activeTab);
        const delta = e.shiftKey ? -1 : 1;
        const nextIdx = (idx + delta + FILTER_TABS.length) % FILTER_TABS.length;
        setActiveTab(FILTER_TABS[nextIdx].id);
        return;
      }

      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (visibleClips.length === 0) return;
        const idx = visibleClips.findIndex((c) => c.id === selectedId);
        const next = visibleClips[(idx + 1) % visibleClips.length];
        setSelectedId(next.id);
        return;
      }

      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (visibleClips.length === 0) return;
        const idx = visibleClips.findIndex((c) => c.id === selectedId);
        const prevIdx = idx <= 0 ? visibleClips.length - 1 : idx - 1;
        setSelectedId(visibleClips[prevIdx].id);
        return;
      }

      if (e.key === "Enter" && selectedItem) {
        e.preventDefault();
        handleCopy(selectedItem);
        return;
      }

      if (isMod && e.key.toLowerCase() === "s" && selectedItem) {
        e.preventDefault();
        handleTogglePin(selectedItem);
        return;
      }

      if (isMod && e.key === "Backspace" && selectedItem) {
        e.preventDefault();
        handleDelete(selectedItem);
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    activeTab,
    handleCompleteOnboarding,
    handleCopy,
    handleDelete,
    handleTogglePin,
    onboardingOpen,
    query.length,
    selectedId,
    selectedItem,
    settingsOpen,
    visibleClips,
  ]);

  return (
    <MotionConfig
      reducedMotion={settings.performance_mode ? "always" : "user"}
      skipAnimations={settings.performance_mode}
      transition={settings.performance_mode ? { duration: 0 } : undefined}
    >
      <div
        data-theme={settings.theme}
        data-accent={settings.accent}
        data-perf={settings.performance_mode ? "true" : undefined}
        className="h-screen w-screen bg-transparent flex items-stretch justify-stretch"
      >
        <motion.div
          key={settings.performance_mode ? "static" : openCounter}
          initial={settings.performance_mode ? false : { opacity: 0, scale: 0.96, y: -8 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={windowSpring}
          className="relative flex-1 flex flex-col rounded-2xl bg-[var(--clippy-shell)] border border-[var(--clippy-border-strong)] shadow-[0_24px_60px_rgba(0,0,0,0.55),inset_0_1px_0_rgba(255,255,255,0.14)] overflow-hidden transition-colors duration-200"
        >
        <SearchBar
          query={query}
          onQueryChange={setQuery}
          inputRef={searchInputRef}
          onOpenSettings={() => setSettingsOpen(true)}
          hasUpdate={availableUpdate !== null}
        />

        <FilterTabs
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          counts={tabCounts}
        />

        <div className="flex-1 flex min-h-0">
          <div className="w-[310px] shrink-0 border-r border-[var(--clippy-border)] overflow-y-auto clippy-scroll p-2 space-y-0.5">
            <LayoutGroup id="clippy-list">
              <AnimatePresence initial={false} mode="popLayout">
                {visibleClips.length === 0 ? (
                  <motion.div
                    key="no-results"
                    initial={{ opacity: 0, scale: 0.96 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0 }}
                    className="h-full min-h-[260px] flex items-center justify-center"
                  >
                    <EmptyStateCard
                      compact
                      {...getEmptyMeta(query, activeTab)}
                    />
                  </motion.div>
                ) : (
                  visibleClips.map((item, idx) => (
                    <ClipListItem
                      key={item.id}
                      item={item}
                      isSelected={item.id === selectedId}
                      isJustCopied={item.id === justCopiedId}
                      quickIndex={idx < 9 ? idx + 1 : undefined}
                      onSelect={() => setSelectedId(item.id)}
                      onActivate={() => handleCopy(item)}
                    />
                  ))
                )}
              </AnimatePresence>
            </LayoutGroup>
          </div>

          <PreviewPane
            item={selectedItem}
            isJustCopied={selectedItem !== null && selectedItem.id === justCopiedId}
            onCopy={handleCopy}
            onDelete={handleDelete}
          />
        </div>

        <FooterBar
          totalCount={visibleClips.length}
          statusMessage={statusMessage}
          onClearUnpinned={handleClearUnpinned}
        />

        <SettingsModal
          open={settingsOpen}
          settings={settings}
          keepOpen={keepOpen}
          appVersion={appVersion}
          availableUpdate={availableUpdate}
          updateStatus={updateStatus}
          downloadProgress={downloadProgress}
          onClose={() => setSettingsOpen(false)}
          onChangeSettings={handleUpdateSettings}
          onUpdateShortcut={handleUpdateShortcut}
          onToggleKeepOpen={handleToggleKeepOpen}
          onCheckUpdate={handleCheckUpdate}
          onInstallUpdate={handleInstallUpdate}
          onReplayOnboarding={() => {
            setSettingsOpen(false);
            setOnboardingOpen(true);
          }}
          onClearUnpinned={handleClearUnpinned}
        />

        <OnboardingModal
          open={onboardingOpen}
          shortcutLabel={formatShortcutDisplay(settings.shortcut)}
          onComplete={handleCompleteOnboarding}
        />
        </motion.div>
      </div>
    </MotionConfig>
  );
}

function getEmptyMeta(
  query: string,
  activeTab: FilterTab,
): { variant: EmptyVariant; title: string; subtitle: string } {
  if (query.trim().length > 0) {
    return {
      variant: "search",
      title: "No matching clips",
      subtitle: "Try another search term or switch filter tabs.",
    };
  }
  if (activeTab === "starred") {
    return {
      variant: "starred",
      title: "No starred clips yet",
      subtitle: "Press ⌘S on important clips to keep them anchored here.",
    };
  }
  if (activeTab === "image") {
    return {
      variant: "images",
      title: "No screenshots yet",
      subtitle: "Copy an image or take a screenshot and it will appear here.",
    };
  }
  return {
    variant: "clipboard",
    title: "Clipboard is empty",
    subtitle: "Copy text, links, colors, code, or images to start collecting.",
  };
}
