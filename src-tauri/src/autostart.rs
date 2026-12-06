use std::fs;
use std::path::{Path, PathBuf};

const LABEL: &str = "com.kindtomato.clippy";
#[cfg(target_os = "macos")]
const INSTALLED_APP_EXE: &str = "/Applications/Clippy.app/Contents/MacOS/clippy";

pub fn is_debug_binary(exe_path: &Path) -> bool {
    exe_path.to_string_lossy().contains("/target/debug/")
}

pub fn resolve_launch_exe(current_exe: PathBuf, installed_app_exe: &Path) -> PathBuf {
    if is_debug_binary(&current_exe) && installed_app_exe.exists() {
        installed_app_exe.to_path_buf()
    } else {
        current_exe
    }
}

pub fn repair_if_stale_at(plist_path: &Path, release_exe: &Path) -> bool {
    if is_debug_binary(release_exe) || !plist_path.exists() {
        return false;
    }
    let Ok(existing) = fs::read_to_string(plist_path) else {
        return false;
    };
    if !existing.contains("/target/debug/") {
        return false;
    }
    fs::write(plist_path, plist_xml(release_exe)).is_ok()
}

pub fn repair_if_stale() {
    #[cfg(target_os = "macos")]
    if let (Some(plist_path), Ok(current_exe)) = (launch_agent_path(), std::env::current_exe()) {
        let target = resolve_launch_exe(current_exe, Path::new(INSTALLED_APP_EXE));
        let _ = repair_if_stale_at(&plist_path, &target);
    }
}

fn launch_agent_path() -> Option<PathBuf> {
    std::env::var_os("HOME").map(|home| {
        PathBuf::from(home)
            .join("Library")
            .join("LaunchAgents")
            .join(format!("{LABEL}.plist"))
    })
}

fn xml_escape(input: &str) -> String {
    input
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&apos;")
}

pub fn plist_xml(exe_path: &Path) -> String {
    let escaped = xml_escape(&exe_path.to_string_lossy());
    format!(
        r#"<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>{LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>{escaped}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
</dict>
</plist>
"#
    )
}

pub fn set_enabled_at(plist_path: &Path, exe_path: &Path, enabled: bool) -> Result<bool, String> {
    if enabled {
        if let Some(parent) = plist_path.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("create LaunchAgents dir: {e}"))?;
        }
        let xml = plist_xml(exe_path);
        fs::write(plist_path, xml).map_err(|e| format!("write LaunchAgent plist: {e}"))?;
        Ok(true)
    } else {
        if plist_path.exists() {
            fs::remove_file(plist_path).map_err(|e| format!("remove LaunchAgent plist: {e}"))?;
        }
        Ok(false)
    }
}

pub fn is_enabled() -> bool {
    #[cfg(target_os = "macos")]
    {
        launch_agent_path().is_some_and(|p| p.exists())
    }
    #[cfg(not(target_os = "macos"))]
    {
        false
    }
}

pub fn set_enabled(enabled: bool) -> Result<bool, String> {
    #[cfg(target_os = "macos")]
    {
        let plist_path =
            launch_agent_path().ok_or_else(|| "Cannot resolve HOME directory".to_string())?;
        let current_exe =
            std::env::current_exe().map_err(|e| format!("resolve executable path: {e}"))?;
        let exe_path = resolve_launch_exe(current_exe, Path::new(INSTALLED_APP_EXE));
        set_enabled_at(&plist_path, &exe_path, enabled)
    }
    #[cfg(not(target_os = "macos"))]
    {
        let _ = enabled;
        Err("Launch at Login is currently supported on macOS only".to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_escaped_launch_agent_plist() {
        let xml = plist_xml(Path::new("/Applications/Clippy & Co/Clippy"));
        assert!(xml.contains("<string>com.kindtomato.clippy</string>"));
        assert!(xml.contains("<string>/Applications/Clippy &amp; Co/Clippy</string>"));
        assert!(xml.contains("<key>RunAtLoad</key>"));
        assert!(xml.contains("<true/>"));
    }

    #[test]
    fn toggles_plist_file_on_disk() {
        let mut path = std::env::temp_dir();
        path.push(format!("clippy_autostart_test_{}.plist", std::process::id()));
        let _ = fs::remove_file(&path);

        let exe = Path::new("/Applications/Clippy.app/Contents/MacOS/Clippy");
        assert!(set_enabled_at(&path, exe, true).unwrap());
        assert!(path.exists());

        assert!(!set_enabled_at(&path, exe, false).unwrap());
        assert!(!path.exists());
    }

    #[test]
    fn repairs_stale_debug_plist_and_preserves_release_plist() {
        let mut path = std::env::temp_dir();
        path.push(format!("clippy_autostart_repair_{}.plist", std::process::id()));
        let _ = fs::remove_file(&path);

        let debug_exe = Path::new("/Users/dev/clippy/src-tauri/target/debug/clippy");
        let release_exe = Path::new("/Applications/Clippy.app/Contents/MacOS/clippy");

        assert!(set_enabled_at(&path, debug_exe, true).unwrap());
        assert!(!repair_if_stale_at(&path, debug_exe));
        assert!(repair_if_stale_at(&path, release_exe));

        let updated = fs::read_to_string(&path).unwrap();
        assert!(updated.contains("/Applications/Clippy.app/Contents/MacOS/clippy"));
        assert!(!updated.contains("/target/debug/"));

        assert!(!repair_if_stale_at(&path, release_exe));
        let _ = fs::remove_file(&path);
    }
}
