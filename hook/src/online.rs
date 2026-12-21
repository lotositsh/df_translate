//! Online translation (Google or LibreTranslate) of texts the dictionaries lack; kept in dfrus/99-auto.csv.
use std::collections::{HashMap, HashSet};
use std::io::Write;
use std::path::PathBuf;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::mpsc::{sync_channel, SyncSender};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};

enum Failure {
    Network(String),
    Bad(String),
}

static URL: OnceLock<String> = OnceLock::new();
static TX: OnceLock<SyncSender<String>> = OnceLock::new();
static DONE: OnceLock<Mutex<HashMap<String, String>>> = OnceLock::new();
static SEEN: OnceLock<Mutex<HashSet<String>>> = OnceLock::new();
/// time of the first translation not yet shown on screen
static DIRTY_SINCE: Mutex<Option<Instant>> = Mutex::new(None);
/// texts queued or being translated
static PENDING: AtomicUsize = AtomicUsize::new(0);
/// (batch update, max wait)
static BATCH: OnceLock<(bool, Duration)> = OnceLock::new();

/// true when the hook has to drop its cache and refill the boxes
pub fn take_refresh() -> bool {
    let Ok(mut since) = DIRTY_SINCE.lock() else { return false };
    let Some(t) = *since else { return false };
    let (batch, wait) = BATCH.get().copied().unwrap_or((false, Duration::ZERO));
    if batch && PENDING.load(Relaxed) > 0 && t.elapsed() < wait {
        return false;
    }
    *since = None;
    true
}

fn done() -> &'static Mutex<HashMap<String, String>> {
    DONE.get_or_init(Default::default)
}

/// Digit runs and [tags] become {0}, {1}...: one request serves every number, tags come back untouched.
fn mask(text: &[u8]) -> Option<(String, Vec<String>)> {
    let limit = if libre_url().is_some() { 10_000 } else { 1500 };
    if text.len() > limit || !text.iter().any(u8::is_ascii_alphabetic) {
        return None;
    }
    // a word with a byte outside ASCII (diacritics, already Russian) goes to the translator as a mark;
    // its bytes are kept as U+E000+byte, which text::encode_char turns back into the same byte
    let word = |c: u8| c.is_ascii_alphanumeric() || c >= 0x80;
    let keep = |b: &[u8]| -> String { b.iter().map(|&c| if c < 0x80 { c as char } else { char::from_u32(0xE000 + c as u32).unwrap() }).collect() };
    let (mut out, mut parts, mut i) = (String::new(), Vec::new(), 0);
    while i < text.len() {
        let end = match text[i] {
            b'[' => text[i..].iter().position(|&c| c == b']').map(|p| i + p + 1),
            c if word(c) => {
                let e = i + text[i..].iter().take_while(|&&c| word(c)).count();
                if text[i..e].iter().any(|&c| c >= 0x80) {
                    Some(e)
                } else if c.is_ascii_digit() {
                    Some(i + text[i..].iter().take_while(|c| c.is_ascii_digit()).count())
                } else {
                    None
                }
            }
            _ => None,
        };
        match end {
            Some(e) => {
                out += &format!("{{{}}}", parts.len());
                parts.push(keep(&text[i..e]));
                i = e;
            }
            None => {
                out.push(text[i] as char);
                i += 1;
            }
        }
    }
    Some((out, parts))
}

/// A ready translation (UTF-8), never a request.
pub fn get(text: &[u8]) -> Option<String> {
    TX.get()?;
    let (key, parts) = mask(text.trim_ascii())?;
    let mut ru = done().lock().ok()?.get(&key)?.clone();
    for (i, p) in parts.iter().enumerate() {
        ru = ru.replace(&format!("{{{i}}}"), p);
    }
    Some(ru)
}

/// Queues a whole text (not a fragment of a sentence); returns at once.
pub fn ask(text: &[u8]) {
    let Some(tx) = TX.get() else { return };
    let Some((key, _)) = mask(text.trim_ascii()) else { return };
    if done().lock().map_or(true, |d| d.contains_key(&key)) {
        return;
    }
    let Ok(mut seen) = SEEN.get_or_init(Default::default).lock() else { return };
    if !seen.contains(&key) {
        PENDING.fetch_add(1, Relaxed);
        if tx.try_send(key.clone()).is_ok() {
            seen.insert(key);
        } else {
            PENDING.fetch_sub(1, Relaxed);
        }
    }
}

pub fn init(file: PathBuf, url: String, batch: bool, wait_sec: u64, threads: usize, log: fn(&str)) {
    // Google may block parallel requests: one thread only
    let threads = if url.is_empty() { 1 } else { threads.clamp(1, 8) };
    let _ = URL.set(url);
    let _ = BATCH.set((batch, Duration::from_secs(wait_sec)));
    if let (Ok(s), Ok(mut d)) = (std::fs::read_to_string(&file), done().lock()) {
        d.extend(s.lines().filter_map(|l| l.split_once('\t')).map(|(a, b)| (a.to_string(), b.to_string())));
    }
    let (tx, rx) = sync_channel::<String>(300);
    if TX.set(tx).is_err() {
        return;
    }
    let rx = Arc::new(Mutex::new(rx));
    for _ in 0..threads {
        let (rx, file) = (rx.clone(), file.clone());
        std::thread::spawn(move || {
            let mut fails = 0u32;
            loop {
                let next = {
                    let Ok(queue) = rx.lock() else { break };
                    queue.recv()
                };
                let Ok(key) = next else { break };
                let whole = remote(&key).and_then(|ru| {
                    let ru = ru.replace(['\t', '\r', '\n'], " ").replace(['\u{2014}', '\u{2013}'], "-").replace('\u{2019}', "'");
                    let kept = (0..).map(|i| format!("{{{i}}}")).take_while(|t| key.contains(t.as_str())).all(|t| ru.contains(&t));
                    if kept { Ok(ru) } else { Err(Failure::Bad("placeholder lost".into())) }
                });
                // the translator spoiled a {n} mark: translate the text between the marks and put the marks back
                let answer = match whole {
                    Err(Failure::Bad(_)) => by_pieces(&key),
                    other => other,
                };
                match answer {
                    Ok(ru) => {
                        fails = 0;
                        if let Ok(mut d) = done().lock() {
                            // written under the lock so that lines of different threads do not mix
                            if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(&file) {
                                let _ = f.write_all(format!("{key}\t{ru}\n").as_bytes());
                            }
                            d.insert(key, ru);
                        }
                        if let Ok(mut since) = DIRTY_SINCE.lock() {
                            since.get_or_insert_with(Instant::now);
                        }
                    }
                    Err(Failure::Bad(e)) => log(&format!("online: skipped [{key}]: {e}")),
                    Err(Failure::Network(e)) => {
                        fails += 1;
                        log(&format!("online: request failed: {e}"));
                        if let Ok(mut s) = SEEN.get_or_init(Default::default).lock() {
                            s.remove(&key);
                        }
                    }
                }
                PENDING.fetch_sub(1, Relaxed);
                let pause = if fails > 0 { 5000u64 << fails.min(6) } else if libre_url().is_some() { 100 } else { 500 };
                std::thread::sleep(Duration::from_millis(pause));
            }
        });
    }
}

fn by_pieces(key: &str) -> Result<String, Failure> {
    let one = |part: &str| -> Result<String, Failure> {
        if !part.bytes().any(|b| b.is_ascii_alphabetic()) {
            return Ok(part.to_string());
        }
        let ru = remote(part.trim())?.replace(['\t', '\r', '\n'], " ").replace(['\u{2014}', '\u{2013}'], "-").replace('\u{2019}', "'");
        let lead = if part.starts_with(' ') { " " } else { "" };
        let trail = if part.ends_with(' ') { " " } else { "" };
        Ok(format!("{lead}{ru}{trail}"))
    };
    let (mut out, mut rest) = (String::new(), key);
    for i in 0.. {
        let mark = format!("{{{i}}}");
        let Some(at) = rest.find(&mark) else { break };
        out += &one(&rest[..at])?;
        out += &mark;
        rest = &rest[at + mark.len()..];
    }
    out += &one(rest)?;
    Ok(out)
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

/// The address of the LibreTranslate server from config.toml (translate_url), if it is set.
fn libre_url() -> Option<&'static str> {
  URL.get().map(String::as_str).filter(|u| !u.is_empty())
}

/// Translates one text: through the LibreTranslate server if translate_url is set, otherwise through Google.
fn remote(text: &str) -> Result<String, Failure> {
  let url = match libre_url() {
    Some(url) => url,
    None => return google(text),
  };
  let endpoint = format!("{}/translate", url.trim_end_matches('/'));
  let mut body = format!("{{\"q\":{},\"source\":\"en\",\"target\":\"ru\",\"format\":\"text\"", json_string(text));
  body.push('}');
  let answer = http::post_json(&endpoint, &body).map_err(Failure::Network)?;
  let answer = String::from_utf8(answer).map_err(|e| Failure::Network(e.to_string()))?;
  parse_libre(&answer).ok_or_else(|| {
    let head: String = answer.chars().take(120).collect();
    Failure::Network(format!("unexpected answer of the server: {head}"))
  })
}

/// A JSON string literal (with the quotes).
fn json_string(text: &str) -> String {
  let mut out = String::with_capacity(text.len() + 2);
  out.push('"');
  for c in text.chars() {
    match c {
      '"' => out.push_str("\\\""),
      '\\' => out.push_str("\\\\"),
      '\n' => out.push_str("\\n"),
      '\r' => out.push_str("\\r"),
      '\t' => out.push_str("\\t"),
      c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
      c => out.push(c),
    }
  }
  out.push('"');
  out
}

/// Splits "http://host:port/path" into (https, host, port, path).
fn split_url(url: &str) -> Option<(bool, String, u16, String)> {
  let (https, rest) = if let Some(rest) = url.strip_prefix("https://") {
    (true, rest)
  } else if let Some(rest) = url.strip_prefix("http://") {
    (false, rest)
  } else {
    return None;
  };
  let (authority, path) = match rest.find('/') {
    Some(pos) => (&rest[..pos], &rest[pos..]),
    None => (rest, "/"),
  };
  let (host, port) = match authority.rsplit_once(':') {
    Some((host, port)) => (host, port.parse::<u16>().ok()?),
    None => (authority, if https { 443 } else { 80 }),
  };
  if host.is_empty() {
    return None;
  }
  Some((https, host.to_string(), port, path.to_string()))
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
  Obj(Vec<(String, Json)>),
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
      b'{' => {
        self.i += 1;
        let mut fields = Vec::new();
        loop {
          self.skip_ws();
          match *self.s.get(self.i)? {
            b'}' => {
              self.i += 1;
              break;
            }
            b',' => self.i += 1,
            b'"' => {
              self.i += 1;
              let name = self.string()?;
              self.skip_ws();
              if *self.s.get(self.i)? != b':' {
                return None;
              }
              self.i += 1;
              fields.push((name, self.value(depth + 1)?));
            }
            _ => return None,
          }
        }
        Some(Json::Obj(fields))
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

/// LibreTranslate answers {"translatedText": "..."} (or {"error": "..."}).
fn parse_libre(body: &str) -> Option<String> {
  let mut reader = Reader { s: body.as_bytes(), i: 0 };
  match reader.value(0)? {
    Json::Obj(fields) => fields.into_iter().find_map(|(name, value)| match value {
      Json::Str(text) if name == "translatedText" && !text.is_empty() => Some(text),
      _ => None,
    }),
    _ => None,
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
    fn InternetConnectA(
      session: *mut c_void,
      server: *const u8,
      port: u16,
      user: *const u8,
      password: *const u8,
      service: u32,
      flags: u32,
      context: usize,
    ) -> *mut c_void;
    fn HttpOpenRequestA(
      connection: *mut c_void,
      verb: *const u8,
      object: *const u8,
      version: *const u8,
      referrer: *const u8,
      accept: *const *const u8,
      flags: u32,
      context: usize,
    ) -> *mut c_void;
    fn HttpSendRequestA(request: *mut c_void, headers: *const u8, headers_len: u32, body: *mut c_void, body_len: u32) -> i32;
    fn HttpQueryInfoA(request: *mut c_void, level: u32, buffer: *mut c_void, length: *mut u32, index: *mut u32) -> i32;
  }

  extern "system" {
    fn GetLastError() -> u32;
  }

  const OPEN_TYPE_PRECONFIG: u32 = 0;
  const OPTION_CONNECT_TIMEOUT: u32 = 2;
  const OPTION_RECEIVE_TIMEOUT: u32 = 6;
  const OPTION_SEND_TIMEOUT: u32 = 5;
  // RELOAD | NO_CACHE_WRITE | SECURE | NO_UI
  const URL_FLAGS: u32 = 0x8000_0000 | 0x0400_0000 | 0x0080_0000 | 0x0000_0200;
  const MAX_ANSWER: usize = 256 * 1024;

  const SERVICE_HTTP: u32 = 3;
  const FLAG_SECURE: u32 = 0x0080_0000;
  // HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER
  const QUERY_STATUS: u32 = 19 | 0x2000_0000;

  fn c_string(text: &str) -> Vec<u8> {
    let mut bytes = text.as_bytes().to_vec();
    bytes.push(0);
    bytes
  }

  fn read_all(handle: *mut c_void) -> Vec<u8> {
    let mut data: Vec<u8> = Vec::new();
    let mut buffer = [0u8; 8192];
    loop {
      let mut read: u32 = 0;
      let ok = unsafe { InternetReadFile(handle, buffer.as_mut_ptr() as *mut c_void, buffer.len() as u32, &mut read) };
      if ok == 0 || read == 0 || data.len() > MAX_ANSWER {
        break;
      }
      data.extend_from_slice(&buffer[..read as usize]);
    }
    data
  }

  /// POST with a JSON body (LibreTranslate). An answer other than 200 is an error.
  pub fn post_json(url: &str, body: &str) -> Result<Vec<u8>, String> {
    let (https, host, port, path) = super::split_url(url).ok_or_else(|| format!("bad address: {url}"))?;
    unsafe {
      let session = InternetOpenA(b"Mozilla/5.0\0".as_ptr(), OPEN_TYPE_PRECONFIG, std::ptr::null(), std::ptr::null(), 0);
      if session.is_null() {
        return Err("InternetOpen failed".into());
      }
      let mut timeout: u32 = 15_000;
      for option in [OPTION_CONNECT_TIMEOUT, OPTION_RECEIVE_TIMEOUT, OPTION_SEND_TIMEOUT] {
        InternetSetOptionA(session, option, &mut timeout as *mut u32 as *mut c_void, 4);
      }
      let c_host = c_string(&host);
      let connection = InternetConnectA(session, c_host.as_ptr(), port, std::ptr::null(), std::ptr::null(), SERVICE_HTTP, 0, 0);
      if connection.is_null() {
        let error = GetLastError();
        InternetCloseHandle(session);
        return Err(format!("unable to connect to {host}:{port} (error {error}); is the server and the VPN on?"));
      }
      let c_path = c_string(&path);
      let flags = 0x8000_0000u32 | 0x0400_0000 | 0x0000_0200 | if https { FLAG_SECURE } else { 0 };
      let request = HttpOpenRequestA(
        connection,
        b"POST\0".as_ptr(),
        c_path.as_ptr(),
        std::ptr::null(),
        std::ptr::null(),
        std::ptr::null(),
        flags,
        0,
      );
      if request.is_null() {
        InternetCloseHandle(connection);
        InternetCloseHandle(session);
        return Err("HttpOpenRequest failed".into());
      }
      let headers = b"Content-Type: application/json\r\n";
      let mut payload: Vec<u8> = body.as_bytes().to_vec();
      let sent = HttpSendRequestA(
        request,
        headers.as_ptr(),
        headers.len() as u32,
        payload.as_mut_ptr() as *mut c_void,
        payload.len() as u32,
      );
      let result = if sent == 0 {
        Err(format!("request to {host}:{port} failed (error {}); is the server and the VPN on?", GetLastError()))
      } else {
        let mut status: u32 = 0;
        let mut length: u32 = 4;
        HttpQueryInfoA(request, QUERY_STATUS, &mut status as *mut u32 as *mut c_void, &mut length, std::ptr::null_mut());
        let data = read_all(request);
        if status == 200 {
          if data.is_empty() {
            Err("empty answer".into())
          } else {
            Ok(data)
          }
        } else {
          let head: String = String::from_utf8_lossy(&data).chars().take(120).collect();
          Err(format!("HTTP {status}: {head}"))
        }
      };
      InternetCloseHandle(request);
      InternetCloseHandle(connection);
      InternetCloseHandle(session);
      result
    }
  }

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

  pub fn post_json(_url: &str, _body: &str) -> Result<Vec<u8>, String> {
    Err("automatic translation works only on Windows".into())
  }
}