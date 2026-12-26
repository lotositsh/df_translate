extern crate device_query;
use device_query::{DeviceState, Keycode};
use std::time::{Duration, Instant};

use crate::dictionary;
use crate::hooks;

// how long a notification stays in the window title
const NOTICE: Duration = Duration::from_secs(3);

#[static_init::dynamic]
static mut KILL: bool = false;

pub fn install() {
  std::thread::spawn(move || {
    let state = DeviceState::new();
    let mut hook_enabled: bool = true;
    // the keys react once per press, not all the time while they are held
    let mut f2_was_down = false;
    let mut f3_was_down = false;
    let mut notice: Option<(String, Instant)> = None;
    // true after translate_internal was active: Russian strings can stay in memory until the game is restarted
    let mut dirty = false;

    while !*KILL.read() {
      let keys = state.query_keymap();
      let ctrl = keys.contains(&Keycode::LControl);
      let f2_down = ctrl && keys.contains(&Keycode::F2);
      let f3_down = ctrl && keys.contains(&Keycode::F3);

      if f2_down && !f2_was_down {
        if hook_enabled {
          hook_enabled = false;
          log::info!("hooks disabled");
          let _ = unsafe { hooks::disable_all() };
        } else {
          hook_enabled = true;
          log::info!("hooks enabled");
          let _ = unsafe { hooks::enable_all() };
        }
        // en = true: the game is in English, the translation is off
        notice = Some((format!("en = {}", !hook_enabled), Instant::now()));
      }
      if f3_down && !f3_was_down {
        let internal = dictionary::toggle_internal();
        log::info!("translate_internal = {internal}");
        notice = Some((format!("translate_internal = {internal}"), Instant::now()));
      }
      f2_was_down = f2_down;
      f3_was_down = f3_down;

      dirty |= hook_enabled && dictionary::translate_internal();
      if notice.as_ref().map_or(false, |(_, at)| at.elapsed() >= NOTICE) {
        notice = None;
      }
      let mut parts: Vec<&str> = Vec::new();
      if let Some((text, _)) = notice.as_ref() {
        parts.push(text);
      }
      if dirty {
        parts.push("НЕ СОХРАНЯТЬСЯ до перезапуска");
      }
      title::show(&parts.join(" | "));

      std::thread::sleep(Duration::from_millis(50));
    }
  });
}

pub fn uninstall() {
  *KILL.write() = true;
}

#[cfg(target_os = "windows")]
mod title {
  use winapi::shared::minwindef::{BOOL, DWORD, FALSE, LPARAM, TRUE};
  use winapi::shared::windef::HWND;
  use winapi::um::winuser::{
    EnumWindows, GetWindow, GetWindowTextW, GetWindowThreadProcessId, IsWindowVisible, SetWindowTextW, GW_OWNER,
  };

  // separates the title of the game from our text
  const MARK: &str = " | dfint: ";

  extern "system" {
    fn GetCurrentProcessId() -> DWORD;
  }

  /// Finds the main window of the game: visible, without an owner, with a title (not the DFHack console)
  unsafe extern "system" fn find(hwnd: HWND, found: LPARAM) -> BOOL {
    let mut pid: DWORD = 0;
    GetWindowThreadProcessId(hwnd, &mut pid);
    if pid != GetCurrentProcessId() || IsWindowVisible(hwnd) == 0 || !GetWindow(hwnd, GW_OWNER).is_null() {
      return TRUE;
    }
    let mut buf = [0u16; 512];
    let len = GetWindowTextW(hwnd, buf.as_mut_ptr(), buf.len() as i32);
    if len > 0 && String::from_utf16_lossy(&buf[..len as usize]).starts_with("Dwarf Fortress") {
      *(found as *mut HWND) = hwnd;
      return FALSE;
    }
    TRUE
  }

  /// Adds `text` to the title of the game window; an empty text gives the old title back
  pub fn show(text: &str) {
    unsafe {
      let mut hwnd: HWND = std::ptr::null_mut();
      EnumWindows(Some(find), &mut hwnd as *mut HWND as LPARAM);
      if hwnd.is_null() {
        return;
      }
      let mut buf = [0u16; 512];
      let len = GetWindowTextW(hwnd, buf.as_mut_ptr(), buf.len() as i32);
      let current = String::from_utf16_lossy(&buf[..len.max(0) as usize]);
      let base = current.split(MARK).next().unwrap_or_default();
      let wanted = if text.is_empty() { base.to_string() } else { format!("{base}{MARK}{text}") };
      if wanted != current {
        let wide: Vec<u16> = wanted.encode_utf16().chain(std::iter::once(0)).collect();
        SetWindowTextW(hwnd, wide.as_ptr());
      }
    }
  }
}

#[cfg(not(target_os = "windows"))]
mod title {
  pub fn show(_text: &str) {}
}