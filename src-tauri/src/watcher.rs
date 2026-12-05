use std::sync::atomic::{AtomicBool, AtomicI64};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use arboard::Clipboard;
use base64::engine::general_purpose::STANDARD;
use base64::Engine;
use image::codecs::png::PngEncoder;
use image::imageops::{resize, FilterType};
use image::{ColorType, ImageEncoder, RgbaImage};
use tauri::menu::MenuItem;
use tauri::{AppHandle, Emitter, Wry};

use crate::classifier::{classify_text, hash_bytes, make_preview};
use crate::db::ClipDb;
use crate::models::NewClip;
use crate::settings::{looks_sensitive, SettingsStore};

pub struct AppState {
    pub db: Arc<ClipDb>,
    pub settings: Arc<SettingsStore>,
    pub last_hash: Arc<Mutex<Option<String>>>,
    pub keep_open: Arc<AtomicBool>,
    pub last_toggle_ms: Arc<AtomicI64>,
    pub toggle_menu_item: Arc<Mutex<Option<MenuItem<Wry>>>>,
}

pub fn spawn_clipboard_watcher(
    app_handle: AppHandle,
    db: Arc<ClipDb>,
    settings: Arc<SettingsStore>,
    last_hash: Arc<Mutex<Option<String>>>,
    keep_open: Arc<AtomicBool>,
) {
    std::thread::spawn(move || {
        let mut clipboard: Option<Clipboard> = None;

        loop {
            std::thread::sleep(Duration::from_millis(400));

            if clipboard.is_none() {
                clipboard = Clipboard::new().ok();
                if clipboard.is_none() {
                    continue;
                }
            }

            let cb = clipboard.as_mut().expect("checked above");

            if let Ok(text) = cb.get_text() {
                if !text.trim().is_empty() {
                    let hash = hash_bytes(text.as_bytes());
                    let is_new = {
                        let mut guard = last_hash.lock().unwrap_or_else(|e| e.into_inner());
                        if guard.as_deref() == Some(hash.as_str()) {
                            false
                        } else {
                            *guard = Some(hash.clone());
                            true
                        }
                    };

                    if is_new {
                        let cfg = settings.get();
                        if cfg.ignore_sensitive && looks_sensitive(&text) {
                            continue;
                        }
                        let (kind, color_hex) = classify_text(&text);
                        let clip = NewClip {
                            kind,
                            preview: make_preview(&text),
                            char_count: text.chars().count() as i64,
                            content: text,
                            image_data_url: None,
                            color_hex,
                            content_hash: hash,
                            pinned: false,
                        };
                        if let Ok(saved) = db.upsert_clip_with_limit(clip, cfg.max_history) {
                            let _ = app_handle.emit("clippy://new-item", &saved);
                            crate::tray::flash_captured_tray(
                                app_handle.clone(),
                                Arc::clone(&keep_open),
                            );
                        }
                    }
                    continue;
                }
            }

            if let Ok(img) = cb.get_image() {
                let raw_bytes = img.bytes.into_owned();
                let hash = hash_bytes(&raw_bytes);
                let is_new = {
                    let mut guard = last_hash.lock().unwrap_or_else(|e| e.into_inner());
                    if guard.as_deref() == Some(hash.as_str()) {
                        false
                    } else {
                        *guard = Some(hash.clone());
                        true
                    }
                };

                if is_new {
                    let orig_w = img.width as u32;
                    let orig_h = img.height as u32;
                    if let Some(rgba) = RgbaImage::from_raw(orig_w, orig_h, raw_bytes) {
                        let processed = if orig_w > 800 {
                            let new_h = ((orig_h as f64) * (800.0 / orig_w as f64))
                                .round()
                                .max(1.0) as u32;
                            resize(&rgba, 800, new_h, FilterType::Triangle)
                        } else {
                            rgba
                        };

                        let mut png_buf = Vec::new();
                        let encoder = PngEncoder::new(&mut png_buf);
                        if encoder
                            .write_image(
                                processed.as_raw(),
                                processed.width(),
                                processed.height(),
                                ColorType::Rgba8.into(),
                            )
                            .is_ok()
                        {
                            let data_url = format!(
                                "data:image/png;base64,{}",
                                STANDARD.encode(&png_buf)
                            );
                            let clip = NewClip {
                                kind: "image".to_string(),
                                content: format!("Image {}×{}", orig_w, orig_h),
                                preview: format!("PNG Image ({}×{})", orig_w, orig_h),
                                image_data_url: Some(data_url),
                                color_hex: None,
                                content_hash: hash,
                                char_count: png_buf.len() as i64,
                                pinned: false,
                            };
                            let max_history = settings.get().max_history;
                            if let Ok(saved) = db.upsert_clip_with_limit(clip, max_history) {
                                let _ = app_handle.emit("clippy://new-item", &saved);
                                crate::tray::flash_captured_tray(
                                    app_handle.clone(),
                                    Arc::clone(&keep_open),
                                );
                            }
                        }
                    }
                }
            }
        }
    });
}
