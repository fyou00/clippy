use std::borrow::Cow;
use std::sync::atomic::Ordering;

use arboard::{Clipboard, ImageData};
use base64::engine::general_purpose::STANDARD;
use base64::Engine;
use tauri::{AppHandle, Manager, State, Window};
use tauri_plugin_global_shortcut::GlobalShortcutExt;

use crate::autostart;
use crate::classifier::hash_bytes;
use crate::models::ClipItem;
use crate::paste;
use crate::settings::AppSettings;
use crate::shortcut::{format_shortcut_display, parse_shortcut};
use crate::tray::{set_tray_state, TrayVisualState};
use crate::watcher::AppState;

#[tauri::command]
pub fn get_clips(
    state: State<'_, AppState>,
    query: Option<String>,
    kind: Option<String>,
) -> Result<Vec<ClipItem>, String> {
    state.db.list_clips(query.as_deref(), kind.as_deref())
}

#[tauri::command]
pub fn copy_clip(state: State<'_, AppState>, id: i64) -> Result<ClipItem, String> {
    let clip = state
        .db
        .get_clip(id)?
        .ok_or_else(|| format!("Clip {id} not found"))?;

    let mut clipboard = Clipboard::new().map_err(|e| format!("clipboard unavailable: {e}"))?;

    if clip.kind == "image" {
        if let Some(data_url) = &clip.image_data_url {
            let b64 = data_url
                .strip_prefix("data:image/png;base64,")
                .unwrap_or(data_url);
            let png_bytes = STANDARD
                .decode(b64)
                .map_err(|e| format!("decode image base64: {e}"))?;
            let decoded = image::load_from_memory(&png_bytes)
                .map_err(|e| format!("decode png: {e}"))?
                .to_rgba8();
            let (width, height) = decoded.dimensions();
            let raw = decoded.into_raw();
            let raw_hash = hash_bytes(&raw);

            {
                let mut guard = state.last_hash.lock().unwrap_or_else(|e| e.into_inner());
                *guard = Some(raw_hash);
            }

            clipboard
                .set_image(ImageData {
                    width: width as usize,
                    height: height as usize,
                    bytes: Cow::Owned(raw),
                })
                .map_err(|e| format!("write image clipboard: {e}"))?;
        }
    } else {
        {
            let mut guard = state.last_hash.lock().unwrap_or_else(|e| e.into_inner());
            *guard = Some(clip.content_hash.clone());
        }
        clipboard
            .set_text(clip.content.clone())
            .map_err(|e| format!("write text clipboard: {e}"))?;
    }

    state.db.touch_clip(id)
}

#[tauri::command]
pub fn toggle_pin(state: State<'_, AppState>, id: i64) -> Result<ClipItem, String> {
    state.db.toggle_pin(id)
}

#[tauri::command]
pub fn delete_clip(state: State<'_, AppState>, id: i64) -> Result<(), String> {
    state.db.delete_clip(id)
}

#[tauri::command]
pub fn clear_unpinned(state: State<'_, AppState>) -> Result<usize, String> {
    state.db.clear_unpinned()
}

#[tauri::command]
pub fn hide_window(app: AppHandle, window: Window) -> Result<(), String> {
    #[cfg(target_os = "macos")]
    let _ = app.hide();
    #[cfg(not(target_os = "macos"))]
    let _ = app;
    window.hide().map_err(|e| format!("hide window: {e}"))
}

#[tauri::command]
pub fn set_keep_open(app: AppHandle, state: State<'_, AppState>, keep_open: bool) {
    state.keep_open.store(keep_open, Ordering::Relaxed);
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.set_always_on_top(keep_open);
    }
    set_tray_state(
        &app,
        if keep_open {
            TrayVisualState::Pinned
        } else {
            TrayVisualState::Idle
        },
    );
}

#[tauri::command]
pub fn get_keep_open(state: State<'_, AppState>) -> bool {
    state.keep_open.load(Ordering::Relaxed)
}

#[tauri::command]
pub fn get_settings(state: State<'_, AppState>) -> AppSettings {
    state.settings.get()
}

#[tauri::command]
pub fn update_settings(
    state: State<'_, AppState>,
    settings: AppSettings,
) -> Result<AppSettings, String> {
    let saved = state.settings.update(settings)?;
    state.db.prune_unpinned(saved.max_history)?;
    Ok(saved)
}

#[tauri::command]
pub fn set_shortcut_recording(
    app: AppHandle,
    state: State<'_, AppState>,
    recording: bool,
) -> Result<(), String> {
    let gs = app.global_shortcut();
    if recording {
        let _ = gs.unregister_all();
    } else {
        let current = state.settings.get().shortcut;
        let _ = gs.unregister_all();
        if let Ok(parsed) = parse_shortcut(&current) {
            gs.register(parsed)
                .map_err(|e| format!("restore shortcut: {e}"))?;
        }
    }
    Ok(())
}

#[tauri::command]
pub fn update_shortcut(
    app: AppHandle,
    state: State<'_, AppState>,
    shortcut: String,
) -> Result<AppSettings, String> {
    let parsed = parse_shortcut(&shortcut)?;
    let prev = state.settings.get();
    let gs = app.global_shortcut();

    let _ = gs.unregister_all();
    if let Err(err) = gs.register(parsed) {
        if let Ok(prev_parsed) = parse_shortcut(&prev.shortcut) {
            let _ = gs.register(prev_parsed);
        }
        return Err(format!("Could not register shortcut: {err}"));
    }

    let mut next = prev;
    next.shortcut = shortcut.trim().to_string();
    let saved = state.settings.update(next)?;

    if let Some(item) = state
        .toggle_menu_item
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .as_ref()
    {
        let _ = item.set_text(format!(
            "Toggle Clippy ({})",
            format_shortcut_display(&saved.shortcut)
        ));
    }

    Ok(saved)
}

#[tauri::command]
pub fn get_autostart() -> bool {
    autostart::is_enabled()
}

#[tauri::command]
pub fn set_autostart(enabled: bool) -> Result<bool, String> {
    autostart::set_enabled(enabled)
}

#[tauri::command]
pub fn check_accessibility() -> bool {
    paste::is_accessibility_trusted()
}

#[tauri::command]
pub fn open_accessibility_settings() -> Result<(), String> {
    paste::open_accessibility_settings()
}

#[tauri::command]
pub fn trigger_paste(app: AppHandle) -> Result<(), String> {
    if !paste::is_accessibility_trusted() {
        return Err("accessibility_required".to_string());
    }
    #[cfg(target_os = "macos")]
    let _ = app.hide();
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.hide();
    }
    std::thread::spawn(|| {
        std::thread::sleep(std::time::Duration::from_millis(150));
        let _ = paste::simulate_cmd_v();
    });
    Ok(())
}
