export const DEFAULT_SHORTCUT = "Super+Shift+KeyV";

const MODIFIER_CODES = new Set([
  "ShiftLeft",
  "ShiftRight",
  "ControlLeft",
  "ControlRight",
  "AltLeft",
  "AltRight",
  "MetaLeft",
  "MetaRight",
]);

const SUPPORTED_KEYS = new Set([
  "Space",
  "Backquote",
  "Minus",
  "Equal",
  "BracketLeft",
  "BracketRight",
  "Semicolon",
  "Quote",
  "Comma",
  "Period",
  "Slash",
]);

function isSupportedCode(code: string): boolean {
  if (/^Key[A-Z]$/.test(code)) return true;
  if (/^Digit[0-9]$/.test(code)) return true;
  if (/^F([1-9]|1[0-2])$/.test(code)) return true;
  return SUPPORTED_KEYS.has(code);
}

export function keyboardEventToShortcutSpec(e: KeyboardEvent): string | null {
  if (MODIFIER_CODES.has(e.code)) return null;
  if (e.key === "Escape") return null;

  const mods: string[] = [];
  if (e.ctrlKey) mods.push("Control");
  if (e.altKey) mods.push("Alt");
  if (e.shiftKey) mods.push("Shift");
  if (e.metaKey) mods.push("Super");

  if (mods.length === 0) return null;
  if (!isSupportedCode(e.code)) return null;

  return [...mods, e.code].join("+");
}

function formatKeyLabel(token: string): string {
  if (token.startsWith("Key")) return token.slice(3).toUpperCase();
  if (token.startsWith("Digit")) return token.slice(5);
  switch (token) {
    case "Space":
      return "Space";
    case "Backquote":
      return "`";
    case "Minus":
      return "-";
    case "Equal":
      return "=";
    case "BracketLeft":
      return "[";
    case "BracketRight":
      return "]";
    case "Semicolon":
      return ";";
    case "Quote":
      return "'";
    case "Comma":
      return ",";
    case "Period":
      return ".";
    case "Slash":
      return "/";
    default:
      return token.toUpperCase();
  }
}

export function formatShortcutDisplay(spec: string): string {
  let hasCtrl = false;
  let hasAlt = false;
  let hasShift = false;
  let hasSuper = false;
  let keyLabel = "";

  for (const raw of spec.split("+")) {
    const part = raw.trim();
    switch (part.toLowerCase()) {
      case "control":
      case "ctrl":
        hasCtrl = true;
        break;
      case "alt":
      case "option":
      case "opt":
        hasAlt = true;
        break;
      case "shift":
        hasShift = true;
        break;
      case "super":
      case "meta":
      case "cmd":
      case "command":
        hasSuper = true;
        break;
      case "":
        break;
      default:
        keyLabel = formatKeyLabel(part);
        break;
    }
  }

  return `${hasCtrl ? "⌃" : ""}${hasAlt ? "⌥" : ""}${hasShift ? "⇧" : ""}${hasSuper ? "⌘" : ""}${keyLabel}`;
}
