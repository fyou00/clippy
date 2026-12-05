#[cfg(target_os = "macos")]
mod mac {
    use std::ffi::c_void;
    use std::process::Command;

    type CGEventRef = *mut c_void;
    type CGEventSourceRef = *const c_void;
    type CGKeyCode = u16;
    type CGEventFlags = u64;
    type CGEventTapLocation = u32;

    const K_CG_HID_EVENT_TAP: CGEventTapLocation = 0;
    const K_CG_EVENT_FLAG_MASK_COMMAND: CGEventFlags = 0x0010_0000;
    const K_VK_ANSI_V: CGKeyCode = 9;

    #[link(name = "ApplicationServices", kind = "framework")]
    unsafe extern "C" {
        fn AXIsProcessTrusted() -> u8;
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
        fn CFRelease(cf: *const c_void);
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
            let down = CGEventCreateKeyboardEvent(std::ptr::null(), K_VK_ANSI_V, true);
            let up = CGEventCreateKeyboardEvent(std::ptr::null(), K_VK_ANSI_V, false);
            if down.is_null() || up.is_null() {
                if !down.is_null() {
                    CFRelease(down);
                }
                if !up.is_null() {
                    CFRelease(up);
                }
                return Err("Failed to allocate synthetic paste event".to_string());
            }

            CGEventSetFlags(down, K_CG_EVENT_FLAG_MASK_COMMAND);
            CGEventSetFlags(up, K_CG_EVENT_FLAG_MASK_COMMAND);
            CGEventPost(K_CG_HID_EVENT_TAP, down);
            CGEventPost(K_CG_HID_EVENT_TAP, up);
            CFRelease(down);
            CFRelease(up);
        }

        Ok(())
    }
}

#[cfg(not(target_os = "macos"))]
mod fallback {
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
