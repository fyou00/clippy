#[cfg(target_os = "macos")]
mod mac {
    use std::ffi::c_void;
    use std::process::Command;
    use std::time::Duration;

    type CGEventRef = *mut c_void;
    type CGEventSourceRef = *const c_void;
    type CGKeyCode = u16;
    type CGEventFlags = u64;
    type CGEventTapLocation = u32;

    const K_CG_HID_EVENT_TAP: CGEventTapLocation = 0;
    const K_CG_EVENT_SOURCE_STATE_COMBINED_SESSION_STATE: i32 = 0;
    const K_CG_EVENT_FLAG_MASK_COMMAND: CGEventFlags = 0x0010_0000;
    const K_VK_ANSI_V: CGKeyCode = 9;

    #[link(name = "ApplicationServices", kind = "framework")]
    unsafe extern "C" {
        static kAXTrustedCheckOptionPrompt: *const c_void;
        fn AXIsProcessTrusted() -> u8;
        fn AXIsProcessTrustedWithOptions(options: *const c_void) -> u8;
        fn CGEventSourceCreate(state_id: i32) -> *mut c_void;
        fn CGEventCreateKeyboardEvent(
            source: CGEventSourceRef,
            virtual_key: CGKeyCode,
            key_down: bool,
        ) -> CGEventRef;
        fn CGEventSetFlags(event: CGEventRef, flags: CGEventFlags);
        fn CGEventPost(tap: CGEventTapLocation, event: CGEventRef);
    }

    #[link(name = "CoreFoundation", kind = "framework")]
    unsafe extern "C" {
        static kCFBooleanTrue: *const c_void;
        static kCFBooleanFalse: *const c_void;
        static kCFTypeDictionaryKeyCallBacks: u8;
        static kCFTypeDictionaryValueCallBacks: u8;
        fn CFDictionaryCreate(
            allocator: *const c_void,
            keys: *const *const c_void,
            values: *const *const c_void,
            num_values: isize,
            key_callbacks: *const c_void,
            value_callbacks: *const c_void,
        ) -> *const c_void;
        fn CFRelease(cf: *const c_void);
    }

    pub fn check_accessibility_with_prompt(prompt: bool) -> bool {
        unsafe {
            let keys = [kAXTrustedCheckOptionPrompt];
            let values = [if prompt {
                kCFBooleanTrue
            } else {
                kCFBooleanFalse
            }];
            let dict = CFDictionaryCreate(
                std::ptr::null(),
                keys.as_ptr(),
                values.as_ptr(),
                1,
                &raw const kCFTypeDictionaryKeyCallBacks as *const c_void,
                &raw const kCFTypeDictionaryValueCallBacks as *const c_void,
            );
            if dict.is_null() {
                return AXIsProcessTrusted() != 0;
            }
            let trusted = AXIsProcessTrustedWithOptions(dict) != 0;
            CFRelease(dict);
            trusted
        }
    }

    pub fn is_accessibility_trusted() -> bool {
        unsafe { AXIsProcessTrusted() != 0 }
    }

    pub fn open_accessibility_settings() -> Result<(), String> {
        Command::new("open")
            .arg("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")
            .spawn()
            .map_err(|e| format!("open Accessibility settings: {e}"))?;
        Ok(())
    }

    pub fn simulate_cmd_v() -> Result<(), String> {
        if !is_accessibility_trusted() {
            return Err("accessibility_required".to_string());
        }

        unsafe {
            let source = CGEventSourceCreate(K_CG_EVENT_SOURCE_STATE_COMBINED_SESSION_STATE);
            let source_ref: CGEventSourceRef = source as CGEventSourceRef;
            let down = CGEventCreateKeyboardEvent(source_ref, K_VK_ANSI_V, true);
            let up = CGEventCreateKeyboardEvent(source_ref, K_VK_ANSI_V, false);
            if down.is_null() || up.is_null() {
                if !down.is_null() {
                    CFRelease(down);
                }
                if !up.is_null() {
                    CFRelease(up);
                }
                if !source.is_null() {
                    CFRelease(source);
                }
                return Err("Failed to allocate synthetic paste event".to_string());
            }

            CGEventSetFlags(down, K_CG_EVENT_FLAG_MASK_COMMAND);
            CGEventSetFlags(up, K_CG_EVENT_FLAG_MASK_COMMAND);
            CGEventPost(K_CG_HID_EVENT_TAP, down);
            std::thread::sleep(Duration::from_millis(15));
            CGEventPost(K_CG_HID_EVENT_TAP, up);
            CFRelease(down);
            CFRelease(up);
            if !source.is_null() {
                CFRelease(source);
            }
        }

        Ok(())
    }
}

#[cfg(not(target_os = "macos"))]
mod fallback {
    pub fn check_accessibility_with_prompt(_prompt: bool) -> bool {
        false
    }

    pub fn is_accessibility_trusted() -> bool {
        false
    }

    pub fn open_accessibility_settings() -> Result<(), String> {
        Err("Accessibility settings are macOS-only".to_string())
    }

    pub fn simulate_cmd_v() -> Result<(), String> {
        Err("Direct Paste is currently supported on macOS only".to_string())
    }
}

pub fn check_accessibility_with_prompt(prompt: bool) -> bool {
    #[cfg(target_os = "macos")]
    {
        mac::check_accessibility_with_prompt(prompt)
    }
    #[cfg(not(target_os = "macos"))]
    {
        fallback::check_accessibility_with_prompt(prompt)
    }
}

pub fn is_accessibility_trusted() -> bool {
    #[cfg(target_os = "macos")]
    {
        mac::is_accessibility_trusted()
    }
    #[cfg(not(target_os = "macos"))]
    {
        fallback::is_accessibility_trusted()
    }
}

pub fn open_accessibility_settings() -> Result<(), String> {
    let _ = check_accessibility_with_prompt(true);
    #[cfg(target_os = "macos")]
    {
        mac::open_accessibility_settings()
    }
    #[cfg(not(target_os = "macos"))]
    {
        fallback::open_accessibility_settings()
    }
}

pub fn simulate_cmd_v() -> Result<(), String> {
    #[cfg(target_os = "macos")]
    {
        mac::simulate_cmd_v()
    }
    #[cfg(not(target_os = "macos"))]
    {
        fallback::simulate_cmd_v()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accessibility_options_ffi_does_not_crash() {
        let _ = check_accessibility_with_prompt(false);
    }
}
