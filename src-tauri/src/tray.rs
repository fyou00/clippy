use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::Duration;

use tauri::image::Image;
use tauri::AppHandle;

pub const TRAY_ID: &str = "clippy-tray";

const TRAY_IDLE_PNG: &[u8] = include_bytes!("../icons/tray-idle.png");
const TRAY_CAPTURED_PNG: &[u8] = include_bytes!("../icons/tray-captured.png");
const TRAY_PINNED_PNG: &[u8] = include_bytes!("../icons/tray-pinned.png");

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TrayVisualState {
    Idle,
    Captured,
    Pinned,
}

pub fn load_tray_icon(state: TrayVisualState) -> Option<Image<'static>> {
    let bytes: &[u8] = match state {
        TrayVisualState::Idle => TRAY_IDLE_PNG,
        TrayVisualState::Captured => TRAY_CAPTURED_PNG,
        TrayVisualState::Pinned => TRAY_PINNED_PNG,
    };

    let decoded = image::load_from_memory(bytes).ok()?.to_rgba8();
    let (width, height) = decoded.dimensions();
    Some(Image::new_owned(decoded.into_raw(), width, height))
}

pub fn set_tray_state(app: &AppHandle, state: TrayVisualState) {
    if let Some(tray) = app.tray_by_id(TRAY_ID) {
        if let Some(img) = load_tray_icon(state) {
            #[cfg(target_os = "macos")]
            let _ = tray.set_icon_templated(Some(img));
            #[cfg(not(target_os = "macos"))]
            let _ = tray.set_icon(Some(img));
        }
    }
}

pub fn flash_captured_tray(app: AppHandle, keep_open: Arc<AtomicBool>) {
    set_tray_state(&app, TrayVisualState::Captured);
    std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(1500));
        let restore = if keep_open.load(Ordering::Relaxed) {
            TrayVisualState::Pinned
        } else {
            TrayVisualState::Idle
        };
        set_tray_state(&app, restore);
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn decodes_all_tray_template_icons() {
        for state in [
            TrayVisualState::Idle,
            TrayVisualState::Captured,
            TrayVisualState::Pinned,
        ] {
            let img = load_tray_icon(state).expect("tray icon PNG should decode");
            assert_eq!(img.width(), 32);
            assert_eq!(img.height(), 32);
            assert_eq!(img.rgba().len(), 32 * 32 * 4);
        }
    }
}
