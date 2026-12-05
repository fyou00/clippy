use std::fs;
use std::path::{Path, PathBuf};

const LABEL: &str = "com.kindtomato.clippy";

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
        let exe_path =
            std::env::current_exe().map_err(|e| format!("resolve executable path: {e}"))?;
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
}
