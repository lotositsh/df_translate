//! Background machine translation of the texts that were not found in any dictionary.
//!
//! How it works:
//!   1. `request(text)` is called from `Dictionary::lookup` when a text on the screen has no translation.
//!      It only puts the text into a queue and returns at once: the game never waits for the network.
//!   2. A worker thread takes the texts one by one and asks Google (free, unofficial endpoint).
//!      Color tags like [C:7:0:0], [P], [B] are replaced with {0}, {1}... before sending and put back afterwards.
//!   3. The result is stored in memory (the text is translated the next time it is drawn)
//!      and appended to dfint-data/extra/99-auto.csv, so the next game start already has it.
//!
//! Enable it with `auto_translate = true` in dfint-data/config.toml.
//! Check the translations in 99-auto.csv from time to time: machine translation can be wrong.

use std::collections::{HashSet, VecDeque};
use std::sync::{Condvar, Mutex, OnceLock};
use std::time::Duration;

use regex::Regex;

use crate::config::CONFIG;

const OUT_FILE: &str = "./dfint-data/extra/99-auto.csv";
// texts longer than this are not sent (bytes)
const MAX_TEXT: usize = 1500;
const MAX_QUEUE: usize = 300;
const MAX_SEEN: usize = 50_000;
// pause between two requests, so that Google does not block us
const PAUSE: Duration = Duration::from_millis(500);

struct State {
  queue: VecDeque<Vec<u8>>,
  seen: HashSet<Vec<u8>>,
}

struct Shared {
  state: Mutex<State>,
  wake: Condvar,
}

enum Failure {
  // no network, Google refused or answered with something strange: wait and try again later
  Network(String),
  // this very text cannot be translated (do not try again)
  Bad(String),
}

static SHARED: OnceLock<Shared> = OnceLock::new();
static TAGS: OnceLock<Regex> = OnceLock::new();
static SLOTS: OnceLock<Regex> = OnceLock::new();

fn shared() -> &'static Shared {
  SHARED.get_or_init(|| {
    let _ = std::thread::Builder::new().name("dfint-autotr".into()).spawn(worker);
    Shared {
      state: Mutex::new(State { queue: VecDeque::new(), seen: HashSet::new() }),
      wake: Condvar::new(),
    }
  })
}

fn tags() -> &'static Regex {
  TAGS.get_or_init(|| Regex::new(r"\[[A-Za-z]+(?::\d+)*\]").unwrap())
}

fn slots() -> &'static Regex {
  SLOTS.get_or_init(|| Regex::new(r"\{\s*(\d+)\s*\}").unwrap())
}

/// Is the text worth sending? Skips names, numbers, short words: only sentence-like English text.
fn worth(key: &[u8]) -> bool {
  if key.len() < 8 || key.len() > MAX_TEXT || !key.is_ascii() {
    return false;
  }
  if key.iter().any(|b| matches!(b, b'\n' | b'\r' | b'{' | b'}' | b'"')) {
    return false;
  }
  let text = match std::str::from_utf8(key) {
    Ok(text) => text,
    Err(_) => return false,
  };
  let plain = tags().replace_all(text, " ");
  let words: Vec<&str> = plain.split(|c: char| !c.is_ascii_alphabetic() && c != '\'').filter(|w| w.len() >= 2).collect();
  // at least two words and one ordinary lowercase word (so "Urist McBeard" and "Proficient Carpenter" are skipped)
  words.len() >= 2 && words.iter().any(|w| w.len() >= 3 && w.chars().next().map_or(false, |c| c.is_ascii_lowercase()))
}

/// Words that may start with a capital letter inside a piece of a sentence (everything else with a capital is a name).
const COMMON: &[&str] = &[
  "he", "she", "it", "they", "the", "a", "an", "there", "this", "that", "his", "her", "its", "their", "i", "you", "we", "who",
  "what", "when", "if", "and", "but", "as", "after", "before", "with", "without", "for", "from", "of", "to", "in", "on", "at",
  "is", "are", "was", "has", "have", "not",
];

/// Is the unknown piece between the dictionary pieces worth sending? Names (Capitalized words) are skipped.
pub fn gap_ok(core: &[u8]) -> bool {
  if core.len() < 2 || core.len() > 160 || !core.is_ascii() {
    return false;
  }
  if core.iter().any(|b| matches!(b, b'\n' | b'\r' | b'{' | b'}' | b'"' | b'[' | b']')) {
    return false;
  }
  let text = match std::str::from_utf8(core) {
    Ok(text) => text,
    Err(_) => return false,
  };
  let words: Vec<&str> = text.split(|c: char| !c.is_ascii_alphabetic() && c != '\'').filter(|w| w.len() >= 2).collect();
  if words.is_empty() {
    return false;
  }
  words.iter().all(|w| {
    let first_upper = w.chars().next().map_or(false, |c| c.is_ascii_uppercase());
    !first_upper || COMMON.contains(&w.to_ascii_lowercase().as_str())
  })
}

/// Puts a whole text into the queue. Never blocks, can be called every frame.
pub fn request(key: &[u8]) {
  enqueue(key, worth);
}

/// Puts a piece of a text (a gap between the pieces found in the dictionary) into the queue.
pub fn request_piece(key: &[u8]) {
  enqueue(key, gap_ok);
}

fn enqueue(key: &[u8], accept: fn(&[u8]) -> bool) {
  if !CONFIG.settings.auto_translate {
    return;
  }
  let shared = shared();
  let mut state = match shared.state.lock() {
    Ok(state) => state,
    Err(_) => return,
  };
  if state.seen.contains(key) {
    return;
  }
  if state.seen.len() >= MAX_SEEN {
    state.seen.clear();
  }
  state.seen.insert(key.to_vec());
  if state.queue.len() >= MAX_QUEUE || !accept(key) {
    return;
  }
  state.queue.push_back(key.to_vec());
  drop(state);
  shared.wake.notify_one();
}

fn forget(key: &[u8]) {
  if let Ok(mut state) = shared().state.lock() {
    state.seen.remove(key);
  }
}

fn worker() {
  let shared = shared();
  let mut fails: u32 = 0;
  loop {
    let key = {
      let mut state = match shared.state.lock() {
        Ok(state) => state,
        Err(_) => return,
      };
      loop {
        if let Some(key) = state.queue.pop_front() {
          break key;
        }
        state = match shared.wake.wait(state) {
          Ok(state) => state,
          Err(_) => return,
        };
      }
    };
    match translate(&key) {
      Ok(text) => {
        fails = 0;
        log::debug!("autotr: {:?} -> {:?}", String::from_utf8_lossy(&key), text);
        crate::dictionary::auto_put(&key, &text);
      }
      Err(Failure::Bad(err)) => {
        log::debug!("autotr: skipped {:?}: {}", String::from_utf8_lossy(&key), err);
      }
      Err(Failure::Network(err)) => {
        fails += 1;
        log::warn!("autotr: request failed ({fails} in a row): {err}");
        // let the text be requested again later
        forget(&key);
      }
    }
    let pause = if fails == 0 { PAUSE } else { Duration::from_secs((5u64 << fails.min(6)).min(300)) };
    std::thread::sleep(pause);
  }
}

fn translate(key: &[u8]) -> Result<String, Failure> {
  let text = std::str::from_utf8(key).map_err(|e| Failure::Bad(e.to_string()))?;
  let core = text.trim();
  if core.is_empty() {
    return Err(Failure::Bad("empty".into()));
  }
  let lead = &text[..text.len() - text.trim_start().len()];
  let trail = &text[text.trim_end().len()..];

  // 1) the whole text at once, tags are replaced with {0}, {1}...
  let (protected, found_tags) = protect(core);
  let translated = google(&protected)?;
  let result = match restore(&translated, &found_tags) {
    Some(done) => done,
    // 2) Google lost or changed a placeholder: translate the pieces between the tags separately
    None => translate_pieces(core)?,
  };
  let result = normalize(&result);
  if result.trim().is_empty() {
    return Err(Failure::Bad("empty translation".into()));
  }
  Ok(format!("{lead}{result}{trail}"))
}

/// Replaces every tag with {N}. Returns the new text and the list of tags.
fn protect(text: &str) -> (String, Vec<String>) {
  let mut out = String::with_capacity(text.len());
  let mut found: Vec<String> = Vec::new();
  let mut last = 0;
  for m in tags().find_iter(text) {
    out.push_str(&text[last..m.start()]);
    out.push_str(&format!("{{{}}}", found.len()));
    found.push(m.as_str().to_string());
    last = m.end();
  }
  out.push_str(&text[last..]);
  (out, found)
}

/// Puts the tags back. None if some {N} is missing, doubled or unknown.
fn restore(text: &str, found: &[String]) -> Option<String> {
  let mut used = vec![false; found.len()];
  let mut out = String::with_capacity(text.len() + found.len() * 8);
  let mut last = 0;
  for caps in slots().captures_iter(text) {
    let whole = caps.get(0)?;
    let index: usize = caps[1].parse().ok()?;
    if index >= found.len() || used[index] {
      return None;
    }
    used[index] = true;
    out.push_str(&text[last..whole.start()]);
    out.push_str(&found[index]);
    last = whole.end();
  }
  out.push_str(&text[last..]);
  if used.iter().all(|u| *u) {
    Some(out)
  } else {
    None
  }
}

/// Fallback: every piece of text between the tags is translated on its own, the tags stay in place.
fn translate_pieces(text: &str) -> Result<String, Failure> {
  let mut out = String::new();
  let mut last = 0;
  let piece = |part: &str, out: &mut String| -> Result<(), Failure> {
    let core = part.trim();
    if core.is_empty() || !core.chars().any(|c| c.is_alphabetic()) {
      out.push_str(part);
      return Ok(());
    }
    let lead = &part[..part.len() - part.trim_start().len()];
    let trail = &part[part.trim_end().len()..];
    out.push_str(lead);
    out.push_str(&google(core)?);
    out.push_str(trail);
    Ok(())
  };
  for m in tags().find_iter(text) {
    piece(&text[last..m.start()], &mut out)?;
    out.push_str(m.as_str());
    last = m.end();
  }
  piece(&text[last..], &mut out)?;
  Ok(out)
}

/// Typographic characters that the game font may not have.
fn normalize(text: &str) -> String {
  text
    .chars()
    .map(|c| match c {
      '\u{a0}' | '\u{202f}' | '\u{2009}' | '\n' | '\r' => ' ',
      '\u{2013}' | '\u{2014}' | '\u{2212}' => '-',
      '\u{2018}' | '\u{2019}' => '\'',
      '\u{201c}' | '\u{201d}' | '\u{ab}' | '\u{bb}' | '\u{201e}' => '"',
      other => other,
    })
    .collect::<String>()
    .replace('\u{2026}', "...")
}

fn url_encode(text: &str) -> String {
  let mut out = String::with_capacity(text.len() * 3);
  for b in text.bytes() {
    if b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.' | b'~') {
      out.push(b as char);
    } else {
      out.push_str(&format!("%{:02X}", b));
    }
  }
  out
}

fn google(text: &str) -> Result<String, Failure> {
  let url = format!(
    "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=ru&dt=t&q={}",
    url_encode(text)
  );
  let body = http::get(&url).map_err(Failure::Network)?;
  let body = String::from_utf8(body).map_err(|e| Failure::Network(e.to_string()))?;
  parse_response(&body).ok_or_else(|| {
    let head: String = body.chars().take(80).collect();
    Failure::Network(format!("unexpected answer: {head}"))
  })
}

// ---- a tiny JSON reader (the answer looks like [[["translation","source",...],...],null,"en",...]) ----

enum Json {
  Str(String),
  Arr(Vec<Json>),
  Other,
}

struct Reader<'a> {
  s: &'a [u8],
  i: usize,
}

impl<'a> Reader<'a> {
  fn skip_ws(&mut self) {
    while self.i < self.s.len() && self.s[self.i].is_ascii_whitespace() {
      self.i += 1;
    }
  }

  fn hex4(&mut self) -> Option<u32> {
    let part = self.s.get(self.i..self.i + 4)?;
    self.i += 4;
    u32::from_str_radix(std::str::from_utf8(part).ok()?, 16).ok()
  }

  fn string(&mut self) -> Option<String> {
    // the opening quote is already consumed
    let mut out: Vec<u8> = Vec::new();
    loop {
      let b = *self.s.get(self.i)?;
      self.i += 1;
      match b {
        b'"' => break,
        b'\\' => {
          let e = *self.s.get(self.i)?;
          self.i += 1;
          match e {
            b'n' => out.push(b'\n'),
            b't' => out.push(b'\t'),
            b'r' => out.push(b'\r'),
            b'b' => out.push(8),
            b'f' => out.push(12),
            b'u' => {
              let mut code = self.hex4()?;
              if (0xD800..0xDC00).contains(&code) && self.s.get(self.i..self.i + 2) == Some(b"\\u") {
                self.i += 2;
                let low = self.hex4()?;
                code = 0x10000 + ((code - 0xD800) << 10) + (low.wrapping_sub(0xDC00) & 0x3FF);
              }
              let ch = char::from_u32(code).unwrap_or('?');
              let mut buf = [0u8; 4];
              out.extend_from_slice(ch.encode_utf8(&mut buf).as_bytes());
            }
            other => out.push(other),
          }
        }
        other => out.push(other),
      }
    }
    String::from_utf8(out).ok()
  }

  fn value(&mut self, depth: u8) -> Option<Json> {
    if depth > 8 {
      return None;
    }
    self.skip_ws();
    match *self.s.get(self.i)? {
      b'[' => {
        self.i += 1;
        let mut items = Vec::new();
        loop {
          self.skip_ws();
          match *self.s.get(self.i)? {
            b']' => {
              self.i += 1;
              break;
            }
            b',' => self.i += 1,
            _ => items.push(self.value(depth + 1)?),
          }
        }
        Some(Json::Arr(items))
      }
      b'"' => {
        self.i += 1;
        Some(Json::Str(self.string()?))
      }
      _ => {
        // number, null, true, false
        let start = self.i;
        while self.i < self.s.len() && !matches!(self.s[self.i], b',' | b']' | b'}') {
          self.i += 1;
        }
        if self.i == start {
          return None;
        }
        Some(Json::Other)
      }
    }
  }
}

fn parse_response(body: &str) -> Option<String> {
  let mut reader = Reader { s: body.as_bytes(), i: 0 };
  let root = reader.value(0)?;
  let chunks = match root {
    Json::Arr(items) => match items.into_iter().next()? {
      Json::Arr(chunks) => chunks,
      _ => return None,
    },
    _ => return None,
  };
  let mut out = String::new();
  for chunk in chunks {
    if let Json::Arr(parts) = chunk {
      if let Some(Json::Str(text)) = parts.into_iter().next() {
        out.push_str(&text);
      }
    }
  }
  if out.is_empty() {
    None
  } else {
    Some(out)
  }
}

// ---- HTTP: WinINet is a part of Windows (system proxy and certificates are used, no extra crates) ----

#[cfg(target_os = "windows")]
mod http {
  use std::ffi::c_void;

  #[link(name = "wininet")]
  extern "system" {
    fn InternetOpenA(agent: *const u8, access: u32, proxy: *const u8, bypass: *const u8, flags: u32) -> *mut c_void;
    fn InternetSetOptionA(handle: *mut c_void, option: u32, buffer: *mut c_void, length: u32) -> i32;
    fn InternetOpenUrlA(
      session: *mut c_void,
      url: *const u8,
      headers: *const u8,
      headers_len: u32,
      flags: u32,
      context: usize,
    ) -> *mut c_void;
    fn InternetReadFile(handle: *mut c_void, buffer: *mut c_void, to_read: u32, read: *mut u32) -> i32;
    fn InternetCloseHandle(handle: *mut c_void) -> i32;
  }

  const OPEN_TYPE_PRECONFIG: u32 = 0;
  const OPTION_CONNECT_TIMEOUT: u32 = 2;
  const OPTION_RECEIVE_TIMEOUT: u32 = 6;
  const OPTION_SEND_TIMEOUT: u32 = 5;
  // RELOAD | NO_CACHE_WRITE | SECURE | NO_UI
  const URL_FLAGS: u32 = 0x8000_0000 | 0x0400_0000 | 0x0080_0000 | 0x0000_0200;
  const MAX_ANSWER: usize = 256 * 1024;

  pub fn get(url: &str) -> Result<Vec<u8>, String> {
    unsafe {
      let session = InternetOpenA(b"Mozilla/5.0\0".as_ptr(), OPEN_TYPE_PRECONFIG, std::ptr::null(), std::ptr::null(), 0);
      if session.is_null() {
        return Err("InternetOpen failed".into());
      }
      let mut timeout: u32 = 10_000;
      for option in [OPTION_CONNECT_TIMEOUT, OPTION_RECEIVE_TIMEOUT, OPTION_SEND_TIMEOUT] {
        InternetSetOptionA(session, option, &mut timeout as *mut u32 as *mut c_void, 4);
      }
      let mut c_url: Vec<u8> = url.as_bytes().to_vec();
      c_url.push(0);
      let handle = InternetOpenUrlA(session, c_url.as_ptr(), std::ptr::null(), 0, URL_FLAGS, 0);
      if handle.is_null() {
        InternetCloseHandle(session);
        return Err("InternetOpenUrl failed (no network?)".into());
      }
      let mut data: Vec<u8> = Vec::new();
      let mut buffer = [0u8; 8192];
      loop {
        let mut read: u32 = 0;
        let ok = InternetReadFile(handle, buffer.as_mut_ptr() as *mut c_void, buffer.len() as u32, &mut read);
        if ok == 0 || read == 0 || data.len() > MAX_ANSWER {
          break;
        }
        data.extend_from_slice(&buffer[..read as usize]);
      }
      InternetCloseHandle(handle);
      InternetCloseHandle(session);
      if data.is_empty() {
        return Err("empty answer".into());
      }
      Ok(data)
    }
  }
}

#[cfg(not(target_os = "windows"))]
mod http {
  pub fn get(_url: &str) -> Result<Vec<u8>, String> {
    Err("automatic translation works only on Windows".into())
  }
}

/// Appends one line to dfint-data/extra/99-auto.csv (the game reads it at the next start).
pub fn save_line(key: &str, translation: &str) {
  use std::io::Write;
  let _ = std::fs::create_dir_all("./dfint-data/extra");
  let line = format!("\"{}\",\"{}\"\n", key.replace('"', "\"\""), translation.replace('"', "\"\""));
  match std::fs::OpenOptions::new().create(true).append(true).open(OUT_FILE) {
    Ok(mut file) => {
      if let Err(err) = file.write_all(line.as_bytes()) {
        log::warn!("autotr: unable to write {OUT_FILE}: {err}");
      }
    }
    Err(err) => log::warn!("autotr: unable to open {OUT_FILE}: {err}"),
  }
}
