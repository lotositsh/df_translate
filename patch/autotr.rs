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
// pause between two requests, so that Google does not block us (a LibreTranslate server of your own needs less)
const PAUSE: Duration = Duration::from_millis(500);
const PAUSE_LOCAL: Duration = Duration::from_millis(100);

/// A part of a text for the translator.
pub enum Part {
  /// English text, goes to Google
  Lit(Vec<u8>),
  /// already translated (a piece from the dictionary) or markup: goes as {N}, comes back unchanged
  Fixed(Vec<u8>),
}

struct Job {
  key: Vec<u8>,
  parts: Vec<Part>,
}

struct State {
  queue: VecDeque<Job>,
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
  enqueue(Job { key: key.to_vec(), parts: vec![Part::Lit(key.to_vec())] }, Some(worth));
}

/// The same for the name of an item ("iron helm", "pig tail hood").
pub fn request_item(key: &[u8]) {
  enqueue(Job { key: key.to_vec(), parts: vec![Part::Lit(key.to_vec())] }, Some(gap_ok));
}

/// A text that is split by the dictionary: the pieces from the dictionary (Part::Fixed) are protected,
/// so the terms of the dictionary ("pig tail" = "свинохвост") are kept; Google translates the rest.
pub fn request_parts(key: &[u8], parts: Vec<Part>) {
  enqueue(Job { key: key.to_vec(), parts }, None);
}

/// Was the text already sent (or rejected)? Cheap check before building the parts.
pub fn seen(key: &[u8]) -> bool {
  if !CONFIG.settings.auto_translate {
    return true;
  }
  shared().state.lock().map_or(true, |state| state.seen.contains(key))
}

fn enqueue(job: Job, accept: Option<fn(&[u8]) -> bool>) {
  if !CONFIG.settings.auto_translate {
    return;
  }
  let shared = shared();
  let mut state = match shared.state.lock() {
    Ok(state) => state,
    Err(_) => return,
  };
  if state.seen.contains(&job.key) {
    return;
  }
  if state.seen.len() >= MAX_SEEN {
    state.seen.clear();
  }
  state.seen.insert(job.key.clone());
  if state.queue.len() >= MAX_QUEUE || job.key.len() > MAX_TEXT || accept.map_or(false, |ok| !ok(&job.key)) {
    return;
  }
  state.queue.push_back(job);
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
    let job = {
      let mut state = match shared.state.lock() {
        Ok(state) => state,
        Err(_) => return,
      };
      loop {
        if let Some(job) = state.queue.pop_front() {
          break job;
        }
        state = match shared.wake.wait(state) {
          Ok(state) => state,
          Err(_) => return,
        };
      }
    };
    match translate(&job) {
      Ok((value, csv)) => {
        fails = 0;
        log::debug!("autotr: {:?} -> {:?}", String::from_utf8_lossy(&job.key), csv);
        crate::dictionary::auto_put(&job.key, value, &csv);
      }
      Err(Failure::Bad(err)) => {
        log::debug!("autotr: skipped {:?}: {}", String::from_utf8_lossy(&job.key), err);
      }
      Err(Failure::Network(err)) => {
        fails += 1;
        log::warn!("autotr: request failed ({fails} in a row): {err}");
        // let the text be requested again later
        forget(&job.key);
      }
    }
    let pause = if fails == 0 { if libre_url().is_some() { PAUSE_LOCAL } else { PAUSE } } else { Duration::from_secs((5u64 << fails.min(6)).min(300)) };
    std::thread::sleep(pause);
  }
}

/// A part of the answer: translated text or a protected piece (index in the list of protected pieces).
enum Seg {
  Text(String),
  Fixed(usize),
}

/// The text for Google: protected pieces and markup tags are replaced with {0}, {1}...
fn build(parts: &[Part]) -> (String, Vec<Vec<u8>>) {
  let mut text = String::new();
  let mut fixed: Vec<Vec<u8>> = Vec::new();
  for part in parts {
    match part {
      Part::Fixed(bytes) => {
        text.push_str(&format!("{{{}}}", fixed.len()));
        fixed.push(bytes.clone());
      }
      Part::Lit(bytes) => {
        let lit = String::from_utf8_lossy(bytes);
        let mut last = 0;
        for m in tags().find_iter(&lit) {
          text.push_str(&lit[last..m.start()]);
          text.push_str(&format!("{{{}}}", fixed.len()));
          fixed.push(m.as_str().as_bytes().to_vec());
          last = m.end();
        }
        text.push_str(&lit[last..]);
      }
    }
  }
  (text, fixed)
}

/// Finds {N} in the answer. None if some {N} is missing, doubled or unknown.
fn split_tokens(text: &str, count: usize) -> Option<Vec<Seg>> {
  let mut used = vec![false; count];
  let mut segs: Vec<Seg> = Vec::new();
  let mut last = 0;
  for caps in slots().captures_iter(text) {
    let whole = caps.get(0)?;
    let index: usize = caps[1].parse().ok()?;
    if index >= count || used[index] {
      return None;
    }
    used[index] = true;
    if whole.start() > last {
      segs.push(Seg::Text(text[last..whole.start()].to_string()));
    }
    segs.push(Seg::Fixed(index));
    last = whole.end();
  }
  if last < text.len() {
    segs.push(Seg::Text(text[last..].to_string()));
  }
  if used.iter().all(|u| *u) {
    Some(segs)
  } else {
    None
  }
}

/// The result in the game encoding and the same text in UTF-8 (for 99-auto.csv).
fn compose(segs: Vec<Seg>, fixed: &[Vec<u8>], lead: &str, trail: &str) -> Result<(Vec<u8>, String), Failure> {
  let mut value: Vec<u8> = lead.as_bytes().to_vec();
  let mut csv = String::from(lead);
  for seg in segs {
    match seg {
      Seg::Text(text) => {
        let text = normalize(&text);
        match crate::dictionary::to_game(&text) {
          Ok(bytes) => value.extend_from_slice(&bytes),
          Err(ch) => return Err(Failure::Bad(format!("character {ch:?} is not in [maps.utf] of encoding.toml"))),
        }
        csv.push_str(&text);
      }
      Seg::Fixed(index) => {
        value.extend_from_slice(&fixed[index]);
        csv.push_str(&crate::dictionary::game_to_utf8(&fixed[index]));
      }
    }
  }
  value.extend_from_slice(trail.as_bytes());
  csv.push_str(trail);
  if csv.trim().is_empty() {
    return Err(Failure::Bad("empty translation".into()));
  }
  Ok((value, csv))
}

fn translate(job: &Job) -> Result<(Vec<u8>, String), Failure> {
  let text = std::str::from_utf8(&job.key).map_err(|e| Failure::Bad(e.to_string()))?;
  if text.trim().is_empty() {
    return Err(Failure::Bad("empty".into()));
  }
  let lead = &text[..text.len() - text.trim_start().len()];
  let trail = &text[text.trim_end().len()..];

  // 1) the pieces of the dictionary and the tags are protected as {N}, Google translates the rest
  let (english, fixed) = build(&job.parts);
  if let Some(segs) = split_tokens(&remote(english.trim())?, fixed.len()) {
    return compose(segs, &fixed, lead, trail);
  }
  // 2) Google lost a placeholder: translate the whole text, only the tags are protected
  let has_glossary = job.parts.iter().any(|p| matches!(p, Part::Fixed(_)));
  if has_glossary {
    let (english, fixed) = build(&[Part::Lit(job.key.clone())]);
    if let Some(segs) = split_tokens(&remote(english.trim())?, fixed.len()) {
      return compose(segs, &fixed, lead, trail);
    }
  }
  // 3) the pieces of text between the tags are translated one by one
  let mut segs: Vec<Seg> = Vec::new();
  let mut fixed: Vec<Vec<u8>> = Vec::new();
  let core = text.trim();
  let mut last = 0;
  let piece = |part: &str, segs: &mut Vec<Seg>| -> Result<(), Failure> {
    let inner = part.trim();
    if inner.is_empty() || !inner.chars().any(|c| c.is_alphabetic()) {
      segs.push(Seg::Text(part.to_string()));
      return Ok(());
    }
    let lead = &part[..part.len() - part.trim_start().len()];
    let trail = &part[part.trim_end().len()..];
    segs.push(Seg::Text(format!("{lead}{}{trail}", remote(inner)?)));
    Ok(())
  };
  for m in tags().find_iter(core) {
    piece(&core[last..m.start()], &mut segs)?;
    segs.push(Seg::Fixed(fixed.len()));
    fixed.push(m.as_str().as_bytes().to_vec());
    last = m.end();
  }
  piece(&core[last..], &mut segs)?;
  compose(segs, &fixed, lead, trail)
}

/// Marks around the name of an item: quality (-name-, +name+, *name*, \u{2261}name\u{2261}, \u{263c}name\u{263c}),
/// wear (xnamex, XnameX, XXnameXX) and brackets (name).
/// Returns (marks before, name, marks after), or None if there are no marks.
pub fn peel<F: Fn(&[u8]) -> bool>(key: &[u8], known: F) -> Option<(&[u8], &[u8], &[u8])> {
  const QUALITY: [u8; 5] = [b'-', b'+', b'*', 0xF0, 0x0F];
  let (mut lo, mut hi) = (0usize, key.len());
  loop {
    let inner = &key[lo..hi];
    if inner.len() < 4 {
      break;
    }
    let mut step = 0;
    // wear marks are outside: XX, X, x
    for (wear, run) in [(b'X', 2usize), (b'X', 1), (b'x', 1)] {
      let n = inner.len();
      if n > 2 * run + 1
        && inner[..run].iter().all(|b| *b == wear)
        && inner[n - run..].iter().all(|b| *b == wear)
        && inner[run] != wear
        && inner[n - run - 1] != wear
      {
        let core = &inner[run..n - run];
        if QUALITY.contains(&core[0]) || core[0] == b'(' || core.contains(&b' ') || known(core) {
          step = run;
          break;
        }
      }
    }
    if step == 0 {
      let (first, last) = (inner[0], inner[inner.len() - 1]);
      if (QUALITY.contains(&first) && first == last) || (first == b'(' && last == b')') {
        step = 1;
      }
    }
    if step == 0 {
      break;
    }
    lo += step;
    hi -= step;
  }
  if lo == 0 && hi == key.len() {
    None
  } else {
    Some((&key[..lo], &key[lo..hi], &key[hi..]))
  }
}

/// A part of a text after the split by the dictionary.
pub enum Piece {
  /// found in the dictionary: the translation without the trailing 0
  Known(Vec<u8>),
  /// a markup tag like [C:7:0:0], copied as is
  Raw(Vec<u8>),
  /// not found: names, numbers, words that are not in the dictionary
  Gap(Vec<u8>),
}

// the longest piece of the text that is looked up in the dictionary (bytes)
const PIECE_MAX_LEN: usize = 400;

/// Splits the text by the dictionary: at every word boundary takes the longest piece that `find` knows.
/// `find` returns the translation (the trailing 0, if any, is cut here).
pub fn split_pieces<F: Fn(&[u8]) -> Option<Vec<u8>>>(key: &[u8], find: F) -> Vec<Piece> {
  fn is_word(b: u8) -> bool {
    // 0xF0 is the quality mark (\u{2261}), not a letter
    b.is_ascii_alphanumeric() || (b >= 0x80 && b != 0xF0)
  }
  let len = key.len();
  let is_boundary = |p: usize| p == 0 || p == len || is_word(key[p - 1]) != is_word(key[p]);
  let mut pieces: Vec<Piece> = Vec::new();
  let mut gap: Vec<u8> = Vec::new();
  let mut i = 0;
  while i < len {
    // markup tag: copy as is
    if key[i] == b'[' {
      if let Some(end) = key[i..].iter().take(24).position(|&b| b == b']') {
        if !gap.is_empty() {
          pieces.push(Piece::Gap(std::mem::take(&mut gap)));
        }
        pieces.push(Piece::Raw(key[i..=i + end].to_vec()));
        i += end + 1;
        continue;
      }
    }
    // the piece must not cross a markup tag
    let seg_end = key[i..].iter().position(|&b| b == b'[').map_or(len, |p| i + p).max(i + 1);
    let mut matched = false;
    if is_boundary(i) {
      let mut e = seg_end.min(i + PIECE_MAX_LEN);
      while e > i {
        if is_boundary(e) {
          let piece = &key[i..e];
          let trimmed = piece.iter().filter(|b| !b.is_ascii_whitespace()).count();
          // a short piece (in, on, he...) is taken only if the dictionary key has a space around it
          let allowed = piece.iter().any(|b| b.is_ascii_alphabetic()) && (trimmed >= 3 || trimmed < piece.len());
          if allowed {
            if let Some(mut value) = find(piece) {
              if value.last() == Some(&0) {
                value.pop();
              }
              if !gap.is_empty() {
                pieces.push(Piece::Gap(std::mem::take(&mut gap)));
              }
              pieces.push(Piece::Known(value));
              i = e;
              matched = true;
              break;
            }
          }
        }
        e -= 1;
      }
    }
    if !matched {
      // not in the dictionary: copy up to the next boundary
      let mut j = i + 1;
      while j < seg_end && !is_boundary(j) {
        j += 1;
      }
      gap.extend_from_slice(&key[i..j]);
      i = j;
    }
  }
  if !gap.is_empty() {
    pieces.push(Piece::Gap(gap));
  }
  pieces
}

/// Is a gap between the dictionary pieces a real word (not a name, not a number) that needs a translation?
pub fn gap_needs_translation(gap: &[u8]) -> bool {
  let start = match gap.iter().position(|b| b.is_ascii_alphanumeric()) {
    Some(start) => start,
    None => return false,
  };
  let end = gap.iter().rposition(|b| b.is_ascii_alphanumeric()).map_or(gap.len(), |p| p + 1);
  gap_ok(&gap[start..end])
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

/// The address of the LibreTranslate server from config.toml (translate_url), if it is set.
fn libre_url() -> Option<&'static str> {
  let url = CONFIG.settings.translate_url.trim();
  if url.is_empty() {
    None
  } else {
    Some(url)
  }
}

/// Translates one text: through the LibreTranslate server if translate_url is set, otherwise through Google.
fn remote(text: &str) -> Result<String, Failure> {
  let url = match libre_url() {
    Some(url) => url,
    None => return google(text),
  };
  let endpoint = format!("{}/translate", url.trim_end_matches('/'));
  let mut body = format!("{{\"q\":{},\"source\":\"en\",\"target\":\"ru\",\"format\":\"text\"", json_string(text));
  let key = CONFIG.settings.translate_key.trim();
  if !key.is_empty() {
    body.push_str(&format!(",\"api_key\":{}", json_string(key)));
  }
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
