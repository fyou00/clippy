import { getVersion } from "@tauri-apps/api/app";
import { relaunch } from "@tauri-apps/plugin-process";
import { check } from "@tauri-apps/plugin-updater";
import { isTauriRuntime } from "./tauri";

export type UpdateStatus =
  | "idle"
  | "checking"
  | "up-to-date"
  | "available"
  | "installing"
  | "error";

export interface AvailableUpdate {
  version: string;
  notes: string | null;
  install: (onProgress?: (percent: number | null) => void) => Promise<void>;
}

export async function getAppVersion(): Promise<string> {
  if (!isTauriRuntime()) {
    return "0.1.1";
  }
  try {
    return await getVersion();
  } catch {
    return "0.1.1";
  }
}

export async function checkForAppUpdate(): Promise<AvailableUpdate | null> {
  if (!isTauriRuntime()) {
    return null;
  }

  const update = await check();
  if (!update) {
    return null;
  }

  return {
    version: update.version,
    notes: update.body ?? null,
    install: async (onProgress) => {
      let contentLength = 0;
      let downloaded = 0;

      await update.downloadAndInstall((event) => {
        if (event.event === "Started") {
          contentLength = event.data.contentLength ?? 0;
          downloaded = 0;
          onProgress?.(contentLength > 0 ? 0 : null);
        } else if (event.event === "Progress") {
          downloaded += event.data.chunkLength;
          if (contentLength > 0) {
            const pct = Math.min(100, Math.round((downloaded / contentLength) * 100));
            onProgress?.(pct);
          }
        } else if (event.event === "Finished") {
          onProgress?.(100);
        }
      });

      await relaunch();
    },
  };
}
