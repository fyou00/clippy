mod autostart;
mod classifier;
mod commands;
mod db;
mod models;
mod paste;
mod settings;
mod shortcut;
mod tray;
mod watcher;

use std::sync::atomic::{AtomicBool, AtomicI64, Ordering};
use std::sync::{Arc, Mutex};

use chrono::Utc;
use tauri::menu::{Menu, MenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, WindowEvent};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

use crate::db::ClipDb;
use crate::settings::SettingsStore;
use crate::watcher::{spawn_clipboard_watcher, AppState};

fn toggle_main_window(app: &AppHandle) {
    let Some(window) = app.get_webview_window("main") else {
        return;
    };

    let visible = window.is_visible().unwrap_or(false);
    let focused = window.is_focused().unwrap_or(false);

    if visible && focused {
        #[cfg(target_os = "macos")]
        let _ = app.hide();
        let _ = window.hide();
    } else {
        let state = app.state::<AppState>();
        state
            .last_toggle_ms
            .store(Utc::now().timestamp_millis(), Ordering::Relaxed);
        #[cfg(target_os = "macos")]
        let _ = app.show();
        let _ = window.center();
        let _ = window.show();
        let _ = window.set_focus();
        let _ = app.emit("clippy://opened", ());
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _shortcut, event| {
                    if event.state() == ShortcutState::Pressed {
                        toggle_main_window(app);
                    }
                })
                .build(),
        )
        .setup(|app| {
            #[cfg(target_os = "macos")]
            app.set_activation_policy(tauri::ActivationPolicy::Accessory);

            autostart::repair_if_stale();

            let app_data_dir = app
                .path()
                .app_data_dir()
                .map_err(|e| format!("resolve app_data_dir: {e}"))?;
            let db_path = app_data_dir.join("clippy.db");
            let db = Arc::new(ClipDb::open(&db_path)?);
            db.seed_if_empty()?;

            let settings_path = app_data_dir.join("settings.json");
            let settings = Arc::new(SettingsStore::load(settings_path));

            let last_hash = Arc::new(Mutex::new(None));
            let keep_open = Arc::new(AtomicBool::new(false));
            let last_toggle_ms = Arc::new(AtomicI64::new(Utc::now().timestamp_millis()));
            let toggle_menu_item = Arc::new(Mutex::new(None));

            app.manage(AppState {
                db: Arc::clone(&db),
                settings: Arc::clone(&settings),
                last_hash: Arc::clone(&last_hash),
                keep_open: Arc::clone(&keep_open),
                last_toggle_ms: Arc::clone(&last_toggle_ms),
                toggle_menu_item: Arc::clone(&toggle_menu_item),
            });

            if let Some(window) = app.get_webview_window("main") {
                #[cfg(target_os = "macos")]
                {
                    use window_vibrancy::{
                        apply_vibrancy, NSVisualEffectMaterial, NSVisualEffectState,
                    };
                    let _ = apply_vibrancy(
                        &window,
                        NSVisualEffectMaterial::HudWindow,
                        Some(NSVisualEffectState::Active),
                        Some(16.0),
                    );
                }

                let app_handle = app.handle().clone();
                window.on_window_event(move |event| {
                    if let WindowEvent::Focused(false) = event {
                        let state = app_handle.state::<AppState>();
                        let elapsed = Utc::now().timestamp_millis()
                            - state.last_toggle_ms.load(Ordering::Relaxed);
                        if !state.keep_open.load(Ordering::Relaxed) && elapsed > 250 {
                            if let Some(win) = app_handle.get_webview_window("main") {
                                let _ = win.hide();
                            }
                        }
                    }
                });
            }

            let initial_shortcut_spec = settings.get().shortcut;
            let initial_shortcut = shortcut::parse_shortcut(&initial_shortcut_spec)
                .or_else(|_| shortcut::parse_shortcut(&shortcut::default_shortcut()));

            if let Ok(sc) = initial_shortcut {
                if let Err(err) = app.global_shortcut().register(sc) {
                    eprintln!("clippy: failed to register global shortcut: {err}");
                }
            }

            let toggle_label = format!(
                "Toggle Clippy ({})",
                shortcut::format_shortcut_display(&initial_shortcut_spec)
            );
            let toggle_item = MenuItem::with_id(app, "toggle", toggle_label, true, None::<&str>)?;
            *toggle_menu_item.lock().unwrap_or_else(|e| e.into_inner()) = Some(toggle_item.clone());
            let clear_item = MenuItem::with_id(app, "clear", "Clear Unstarred", true, None::<&str>)?;
            let quit_item = MenuItem::with_id(app, "quit", "Quit Clippy", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&toggle_item, &clear_item, &quit_item])?;

            let mut tray_builder = TrayIconBuilder::with_id(tray::TRAY_ID)
                .tooltip("Clippy — Clipboard Manager")
                .menu(&menu)
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "toggle" => toggle_main_window(app),
                    "clear" => {
                        let state = app.state::<AppState>();
                        if state.db.clear_unpinned().is_ok() {
                            let _ = app.emit("clippy://cleared", ());
                        }
                    }
                    "quit" => app.exit(0),
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        toggle_main_window(tray.app_handle());
                    }
                });

            if let Some(icon) = tray::load_tray_icon(tray::TrayVisualState::Idle)
                .or_else(|| app.default_window_icon().cloned())
            {
                #[cfg(target_os = "macos")]
                {
                    tray_builder = tray_builder.icon_templated(icon);
                }
                #[cfg(not(target_os = "macos"))]
                {
                    tray_builder = tray_builder.icon(icon);
                }
            }
            let _ = tray_builder.build(app)?;

            spawn_clipboard_watcher(
                app.handle().clone(),
                db,
                settings,
                last_hash,
                Arc::clone(&keep_open),
            );

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::get_clips,
            commands::copy_clip,
            commands::toggle_pin,
            commands::delete_clip,
            commands::clear_unpinned,
            commands::hide_window,
            commands::set_keep_open,
            commands::get_keep_open,
            commands::get_settings,
            commands::update_settings,
            commands::set_shortcut_recording,
            commands::update_shortcut,
            commands::get_autostart,
            commands::set_autostart,
            commands::check_accessibility,
            commands::open_accessibility_settings,
            commands::trigger_paste,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
