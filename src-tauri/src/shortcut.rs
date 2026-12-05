use tauri_plugin_global_shortcut::{Code, Modifiers, Shortcut};

pub fn default_shortcut() -> String {
    #[cfg(target_os = "macos")]
    {
        "Super+Shift+KeyV".to_string()
    }
    #[cfg(not(target_os = "macos"))]
    {
        "Control+Shift+KeyV".to_string()
    }
}

pub fn parse_shortcut(spec: &str) -> Result<Shortcut, String> {
    let trimmed = spec.trim();
    if trimmed.is_empty() {
        return Err("Shortcut cannot be empty".to_string());
    }

    let mut mods = Modifiers::empty();
    let mut key_code: Option<Code> = None;

    for raw_part in trimmed.split('+') {
        let part = raw_part.trim();
        if part.is_empty() {
            continue;
        }
        match part.to_ascii_lowercase().as_str() {
            "super" | "meta" | "cmd" | "command" => mods |= Modifiers::SUPER,
            "control" | "ctrl" => mods |= Modifiers::CONTROL,
            "alt" | "option" | "opt" => mods |= Modifiers::ALT,
            "shift" => mods |= Modifiers::SHIFT,
            _ => {
                if key_code.is_some() {
                    return Err("Shortcut can only contain one primary key".to_string());
                }
                key_code = Some(parse_key_code(part)?);
            }
        }
    }

    if mods.is_empty() {
        return Err("Include at least one modifier key (⌘, ⇧, ⌥, or ⌃)".to_string());
    }
    let code = key_code.ok_or_else(|| "Include a letter, number, or symbol key".to_string())?;

    Ok(Shortcut::new(Some(mods), code))
}

fn parse_key_code(token: &str) -> Result<Code, String> {
    let code = match token {
        "KeyA" | "A" | "a" => Code::KeyA,
        "KeyB" | "B" | "b" => Code::KeyB,
        "KeyC" | "C" | "c" => Code::KeyC,
        "KeyD" | "D" | "d" => Code::KeyD,
        "KeyE" | "E" | "e" => Code::KeyE,
        "KeyF" | "F" | "f" => Code::KeyF,
        "KeyG" | "G" | "g" => Code::KeyG,
        "KeyH" | "H" | "h" => Code::KeyH,
        "KeyI" | "I" | "i" => Code::KeyI,
        "KeyJ" | "J" | "j" => Code::KeyJ,
        "KeyK" | "K" | "k" => Code::KeyK,
        "KeyL" | "L" | "l" => Code::KeyL,
        "KeyM" | "M" | "m" => Code::KeyM,
        "KeyN" | "N" | "n" => Code::KeyN,
        "KeyO" | "O" | "o" => Code::KeyO,
        "KeyP" | "P" | "p" => Code::KeyP,
        "KeyQ" | "Q" | "q" => Code::KeyQ,
        "KeyR" | "R" | "r" => Code::KeyR,
        "KeyS" | "S" | "s" => Code::KeyS,
        "KeyT" | "T" | "t" => Code::KeyT,
        "KeyU" | "U" | "u" => Code::KeyU,
        "KeyV" | "V" | "v" => Code::KeyV,
        "KeyW" | "W" | "w" => Code::KeyW,
        "KeyX" | "X" | "x" => Code::KeyX,
        "KeyY" | "Y" | "y" => Code::KeyY,
        "KeyZ" | "Z" | "z" => Code::KeyZ,
        "Digit0" | "0" => Code::Digit0,
        "Digit1" | "1" => Code::Digit1,
        "Digit2" | "2" => Code::Digit2,
        "Digit3" | "3" => Code::Digit3,
        "Digit4" | "4" => Code::Digit4,
        "Digit5" | "5" => Code::Digit5,
        "Digit6" | "6" => Code::Digit6,
        "Digit7" | "7" => Code::Digit7,
        "Digit8" | "8" => Code::Digit8,
        "Digit9" | "9" => Code::Digit9,
        "Space" => Code::Space,
        "Backquote" => Code::Backquote,
        "Minus" => Code::Minus,
        "Equal" => Code::Equal,
        "BracketLeft" => Code::BracketLeft,
        "BracketRight" => Code::BracketRight,
        "Semicolon" => Code::Semicolon,
        "Quote" => Code::Quote,
        "Comma" => Code::Comma,
        "Period" => Code::Period,
        "Slash" => Code::Slash,
        "F1" => Code::F1,
        "F2" => Code::F2,
        "F3" => Code::F3,
        "F4" => Code::F4,
        "F5" => Code::F5,
        "F6" => Code::F6,
        "F7" => Code::F7,
        "F8" => Code::F8,
        "F9" => Code::F9,
        "F10" => Code::F10,
        "F11" => Code::F11,
        "F12" => Code::F12,
        other => return Err(format!("Unsupported shortcut key: {other}")),
    };
    Ok(code)
}

pub fn format_shortcut_display(spec: &str) -> String {
    let mut has_ctrl = false;
    let mut has_alt = false;
    let mut has_shift = false;
    let mut has_super = false;
    let mut key_label = String::new();

    for raw_part in spec.split('+') {
        let part = raw_part.trim();
        match part.to_ascii_lowercase().as_str() {
            "control" | "ctrl" => has_ctrl = true,
            "alt" | "option" | "opt" => has_alt = true,
            "shift" => has_shift = true,
            "super" | "meta" | "cmd" | "command" => has_super = true,
            "" => {}
            _ => key_label = format_key_label(part),
        }
    }

    let mut out = String::new();
    if has_ctrl {
        out.push('⌃');
    }
    if has_alt {
        out.push('⌥');
    }
    if has_shift {
        out.push('⇧');
    }
    if has_super {
        out.push('⌘');
    }
    out.push_str(&key_label);
    out
}

fn format_key_label(token: &str) -> String {
    if let Some(letter) = token.strip_prefix("Key") {
        return letter.to_uppercase();
    }
    if let Some(digit) = token.strip_prefix("Digit") {
        return digit.to_string();
    }
    match token {
        "Space" => "Space".to_string(),
        "Backquote" => "`".to_string(),
        "Minus" => "-".to_string(),
        "Equal" => "=".to_string(),
        "BracketLeft" => "[".to_string(),
        "BracketRight" => "]".to_string(),
        "Semicolon" => ";".to_string(),
        "Quote" => "'".to_string(),
        "Comma" => ",".to_string(),
        "Period" => ".".to_string(),
        "Slash" => "/".to_string(),
        other => other.to_uppercase(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_valid_shortcuts() {
        assert!(parse_shortcut("Super+Shift+KeyV").is_ok());
        assert!(parse_shortcut("Alt+Space").is_ok());
        assert!(parse_shortcut("Control+Option+Digit1").is_ok());
        assert!(parse_shortcut("Super+Backquote").is_ok());
    }

    #[test]
    fn rejects_invalid_or_incomplete_shortcuts() {
        assert!(parse_shortcut("").is_err());
        assert!(parse_shortcut("KeyV").is_err());
        assert!(parse_shortcut("Super+Shift").is_err());
        assert!(parse_shortcut("Super+KeyA+KeyB").is_err());
        assert!(parse_shortcut("Super+UnknownKey").is_err());
    }

    #[test]
    fn formats_macos_glyph_display() {
        assert_eq!(format_shortcut_display("Super+Shift+KeyV"), "⇧⌘V");
        assert_eq!(format_shortcut_display("Alt+Space"), "⌥Space");
        assert_eq!(
            format_shortcut_display("Control+Alt+Shift+Super+Backquote"),
            "⌃⌥⇧⌘`"
        );
    }
}
