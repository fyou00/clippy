use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;

use serde::{Deserialize, Serialize};

use crate::shortcut::{default_shortcut, parse_shortcut};

fn default_accent() -> String {
    "indigo".to_string()
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct AppSettings {
    pub theme: String,
    #[serde(default = "default_accent")]
    pub accent: String,
    #[serde(default = "default_shortcut")]
    pub shortcut: String,
    #[serde(default)]
    pub direct_paste: bool,
    #[serde(default)]
    pub performance_mode: bool,
    pub max_history: usize,
    pub ignore_sensitive: bool,
    pub has_seen_onboarding: bool,
}

impl Default for AppSettings {
    fn default() -> Self {
        Self {
            theme: "obsidian".to_string(),
            accent: default_accent(),
            shortcut: default_shortcut(),
            direct_paste: false,
            performance_mode: false,
            max_history: 200,
            ignore_sensitive: true,
            has_seen_onboarding: false,
        }
    }
}

impl AppSettings {
    pub fn sanitized(mut self) -> Self {
        match self.theme.as_str() {
            "obsidian" | "frost" | "midnight" => {}
            _ => self.theme = "obsidian".to_string(),
        }
        match self.accent.as_str() {
            "indigo" | "emerald" | "rose" | "amber" | "sky" => {}
            _ => self.accent = default_accent(),
        }
        if parse_shortcut(&self.shortcut).is_err() {
            self.shortcut = default_shortcut();
        }
        self.max_history = self.max_history.clamp(20, 1000);
        self
    }
}

pub struct SettingsStore {
    path: PathBuf,
    inner: Mutex<AppSettings>,
}

impl SettingsStore {
    pub fn load(path: PathBuf) -> Self {
        let initial = fs::read_to_string(&path)
            .ok()
            .and_then(|raw| serde_json::from_str::<AppSettings>(&raw).ok())
            .map(AppSettings::sanitized)
            .unwrap_or_default();

        Self {
            path,
            inner: Mutex::new(initial),
        }
    }

    pub fn get(&self) -> AppSettings {
        self.inner
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clone()
    }

    pub fn update(&self, next: AppSettings) -> Result<AppSettings, String> {
        let clean = next.sanitized();
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("create settings dir: {e}"))?;
        }
        let json = serde_json::to_string_pretty(&clean)
            .map_err(|e| format!("serialize settings: {e}"))?;
        fs::write(&self.path, json).map_err(|e| format!("write settings: {e}"))?;

        let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
        *guard = clean.clone();
        Ok(clean)
    }
}

/// Heuristic filter to avoid storing API keys, tokens, JWTs, and PEM private keys.
pub fn looks_sensitive(text: &str) -> bool {
    let trimmed = text.trim();
    if trimmed.is_empty() {
        return false;
    }

    if trimmed.contains("-----BEGIN ") && trimmed.contains("PRIVATE KEY-----") {
        return true;
    }

    const TOKEN_PREFIXES: &[&str] = &[
        "ghp_",
        "gho_",
        "github_pat_",
        "sk-",
        "sk_live_",
        "sk_test_",
        "AKIA",
        "xoxb-",
        "xoxp-",
    ];

    if TOKEN_PREFIXES.iter().any(|p| trimmed.starts_with(p))
        && !trimmed.chars().any(char::is_whitespace)
        && trimmed.len() >= 16
    {
        return true;
    }

    if trimmed.starts_with("eyJ")
        && !trimmed.chars().any(char::is_whitespace)
        && trimmed.len() >= 60
        && trimmed.matches('.').count() == 2
    {
        return true;
    }

    false
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sanitizes_theme_and_clamps_history() {
        let s = AppSettings {
            theme: "unknown".into(),
            accent: "unknown".into(),
            shortcut: "InvalidKey".into(),
            direct_paste: true,
            performance_mode: true,
            max_history: 9999,
            ignore_sensitive: false,
            has_seen_onboarding: true,
        }
        .sanitized();

        assert_eq!(s.theme, "obsidian");
        assert_eq!(s.accent, "indigo");
        assert_eq!(s.shortcut, default_shortcut());
        assert!(s.direct_paste);
        assert!(s.performance_mode);
        assert_eq!(s.max_history, 1000);
        assert!(!s.ignore_sensitive);
        assert!(s.has_seen_onboarding);

        let low = AppSettings {
            max_history: 5,
            ..AppSettings::default()
        }
        .sanitized();
        assert_eq!(low.max_history, 20);

        let exact = AppSettings {
            max_history: 20,
            ..AppSettings::default()
        }
        .sanitized();
        assert_eq!(exact.max_history, 20);
    }

    #[test]
    fn persists_and_reloads_from_disk() {
        let mut path = std::env::temp_dir();
        path.push(format!("clippy_settings_test_{}.json", std::process::id()));
        let _ = fs::remove_file(&path);

        let store = SettingsStore::load(path.clone());
        assert_eq!(store.get(), AppSettings::default());

        let updated = store
            .update(AppSettings {
                theme: "frost".into(),
                accent: "rose".into(),
                shortcut: "Alt+Space".into(),
                direct_paste: true,
                performance_mode: true,
                max_history: 100,
                ignore_sensitive: true,
                has_seen_onboarding: true,
            })
            .unwrap();
        assert_eq!(updated.theme, "frost");
        assert_eq!(updated.accent, "rose");
        assert_eq!(updated.shortcut, "Alt+Space");
        assert!(updated.direct_paste);
        assert!(updated.performance_mode);

        let reloaded = SettingsStore::load(path.clone());
        assert_eq!(reloaded.get(), updated);

        let _ = fs::remove_file(&path);
    }

    #[test]
    fn deserializes_legacy_settings_without_accent() {
        let raw = r#"{
            "theme": "midnight",
            "max_history": 100,
            "ignore_sensitive": false,
            "has_seen_onboarding": true
        }"#;
        let parsed: AppSettings = serde_json::from_str(raw).unwrap();
        let clean = parsed.sanitized();
        assert_eq!(clean.theme, "midnight");
        assert_eq!(clean.accent, "indigo");
        assert_eq!(clean.shortcut, default_shortcut());
        assert!(!clean.direct_paste);
        assert!(!clean.performance_mode);
        assert_eq!(clean.max_history, 100);
        assert!(!clean.ignore_sensitive);
        assert!(clean.has_seen_onboarding);
    }

    #[test]
    fn detects_sensitive_tokens_without_false_positives() {
        assert!(looks_sensitive("ghp_1234567890abcdef123456"));
        assert!(looks_sensitive("sk_live_51Habc1234567890xyz"));
        assert!(looks_sensitive(
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA\n-----END RSA PRIVATE KEY-----"
        ));
        assert!(looks_sensitive(
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
        ));

        assert!(!looks_sensitive("https://v2.tauri.app"));
        assert!(!looks_sensitive("#6366F1"));
        assert!(!looks_sensitive("sk- short text with spaces"));
    }
}
