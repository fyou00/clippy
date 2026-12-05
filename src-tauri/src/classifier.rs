use sha2::{Digest, Sha256};

/// Compute lowercase hex SHA-256 digest for deduplication.
pub fn hash_bytes(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let digest = hasher.finalize();
    let mut out = String::with_capacity(digest.len() * 2);
    for b in digest {
        use std::fmt::Write;
        let _ = write!(&mut out, "{:02x}", b);
    }
    out
}

/// Collapse whitespace into a crisp single-line preview up to 120 characters.
pub fn make_preview(text: &str) -> String {
    let collapsed: String = text.split_whitespace().collect::<Vec<_>>().join(" ");
    let mut chars = collapsed.chars();
    let truncated: String = chars.by_ref().take(120).collect();
    if chars.next().is_some() {
        format!("{}…", truncated.trim_end())
    } else {
        truncated
    }
}

/// Classify text into ("color" | "link" | "code" | "text", Option<normalized_hex>).
pub fn classify_text(text: &str) -> (String, Option<String>) {
    let trimmed = text.trim();

    if let Some(hex) = parse_color_hex(trimmed) {
        return ("color".to_string(), Some(hex));
    }

    if is_url(trimmed) {
        return ("link".to_string(), None);
    }

    if is_code_snippet(trimmed) {
        return ("code".to_string(), None);
    }

    ("text".to_string(), None)
}

fn parse_color_hex(s: &str) -> Option<String> {
    if let Some(hex) = s.strip_prefix('#') {
        if (hex.len() == 3 || hex.len() == 6 || hex.len() == 8)
            && hex.chars().all(|c| c.is_ascii_hexdigit())
        {
            if hex.len() == 3 {
                let mut expanded = String::with_capacity(7);
                expanded.push('#');
                for c in hex.chars() {
                    let up = c.to_ascii_uppercase();
                    expanded.push(up);
                    expanded.push(up);
                }
                return Some(expanded);
            }
            return Some(format!("#{}", hex.to_ascii_uppercase()));
        }
        return None;
    }

    let lower = s.to_ascii_lowercase();
    let inner = lower
        .strip_prefix("rgb(")
        .or_else(|| lower.strip_prefix("rgba("))?
        .strip_suffix(')')?;

    let parts: Vec<&str> = inner.split(',').map(str::trim).collect();
    if parts.len() < 3 || parts.len() > 4 {
        return None;
    }

    let r: u8 = parts[0].parse().ok()?;
    let g: u8 = parts[1].parse().ok()?;
    let b: u8 = parts[2].parse().ok()?;
    Some(format!("#{:02X}{:02X}{:02X}", r, g, b))
}

fn is_url(s: &str) -> bool {
    if s.contains('\n') || s.contains('\r') || s.chars().any(char::is_whitespace) {
        return false;
    }
    let lower = s.to_ascii_lowercase();
    let rest = lower
        .strip_prefix("https://")
        .or_else(|| lower.strip_prefix("http://"));
    match rest {
        Some(r) => !r.is_empty() && (r.contains('.') || r.starts_with("localhost")),
        None => false,
    }
}

fn is_code_snippet(s: &str) -> bool {
    const MARKERS: &[&str] = &[
        "fn ",
        "pub fn ",
        "const ",
        "let ",
        "var ",
        "import ",
        "export ",
        "function ",
        "def ",
        "class ",
        "struct ",
        "impl ",
        "match ",
        "return ",
        "SELECT ",
        "INSERT ",
        "UPDATE ",
        "DELETE ",
        "console.log",
        "println!",
        "=>",
        "::",
        "<div",
        "<span",
        "</",
        "#!/",
    ];

    if MARKERS.iter().any(|m| s.contains(m)) {
        return true;
    }

    let lines: Vec<&str> = s.lines().collect();
    if lines.len() >= 2 {
        let has_braces_or_semi = s.contains('{') && s.contains('}') || s.trim_end().ends_with(';');
        let has_indent = lines
            .iter()
            .any(|l| l.starts_with("  ") || l.starts_with('\t'));
        if has_braces_or_semi && has_indent {
            return true;
        }
    }

    false
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_colors() {
        assert_eq!(
            classify_text("#6366f1"),
            ("color".into(), Some("#6366F1".into()))
        );
        assert_eq!(
            classify_text("  #abc  "),
            ("color".into(), Some("#AABBCC".into()))
        );
        assert_eq!(
            classify_text("rgb(16, 185, 129)"),
            ("color".into(), Some("#10B981".into()))
        );
    }

    #[test]
    fn detects_links() {
        assert_eq!(
            classify_text("https://v2.tauri.app/start/"),
            ("link".into(), None)
        );
        assert_eq!(classify_text("http://localhost:1420"), ("link".into(), None));
        assert_eq!(
            classify_text("https://example.com some text"),
            ("text".into(), None)
        );
    }

    #[test]
    fn detects_code() {
        assert_eq!(
            classify_text("fn main() {\n    println!(\"hi\");\n}"),
            ("code".into(), None)
        );
        assert_eq!(
            classify_text("const sum = (a, b) => a + b;"),
            ("code".into(), None)
        );
    }

    #[test]
    fn detects_plain_text_and_preview() {
        assert_eq!(
            classify_text("Remember to buy coffee beans"),
            ("text".into(), None)
        );
        let long = "a ".repeat(100);
        let p = make_preview(&long);
        assert!(p.ends_with('…'));
        assert!(p.chars().count() <= 121);
    }
}
