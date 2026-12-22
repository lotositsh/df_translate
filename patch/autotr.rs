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
// the English part of a text (without tags and Russian pieces) longer than this is not sent (bytes)
const MAX_TEXT: usize = 1500;
// a whole key (English + Russian + tags) longer than this is not even looked at (bytes)
const MAX_RAW: usize = 20_000;
const MAX_QUEUE: usize = 300;
const MAX_SEEN: usize = 50_000;
// pause between two requests, so that Google does not block us (a LibreTranslate server of your own needs less)
const PAUSE: Duration = Duration::from_millis(500);
const PAUSE_LOCAL: Duration = Duration::from_millis(100);

struct Job {
  key: Vec<u8>,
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
static SLOTS: OnceLock<Regex> = OnceLock::new();
static PROTECTED: OnceLock<Regex> = OnceLock::new();

fn shared() -> &'static Shared {
  SHARED.get_or_init(|| {
    let _ = std::thread::Builder::new().name("dfint-autotr".into()).spawn(worker);
    Shared {
      state: Mutex::new(State { queue: VecDeque::new(), seen: HashSet::new() }),
      wake: Condvar::new(),
    }
  })
}

/// Pieces that are NOT sent to the translator (it destroys them: "сделан из кожа. The sewat" -> ", , , . Севат"):
/// markup tags [C:7:0:0], Russian text (it is already translated), quality marks and other symbols of the game font,
/// (numbers are NOT protected: the translator inflects the words after them, "9 лет", "1 год").
/// They are replaced with {0}, {1}... and put back afterwards.
fn protected() -> &'static Regex {
  PROTECTED.get_or_init(|| {
    Regex::new(r"\[[A-Za-z]+(?::\d+)*\]|[\x{0400}-\x{04FF}](?:[\x{0400}-\x{04FF} .,;:!?\-]*[\x{0400}-\x{04FF}])?|[\x{E000}-\x{E0FF}]").unwrap()
  })
}

/// The bytes of a protected piece in the game encoding (a tag and a number are ASCII, Russian text comes from
/// encoding.toml, a symbol is its own byte).
fn protected_bytes(piece: &str) -> Vec<u8> {
  let mut out = Vec::with_capacity(piece.len());
  for c in piece.chars() {
    let code = c as u32;
    if (0xE000..=0xE0FF).contains(&code) {
      out.push((code - 0xE000) as u8);
    } else {
      match crate::dictionary::to_game(c.encode_utf8(&mut [0u8; 4])) {
        Ok(bytes) => out.extend_from_slice(&bytes),
        Err(_) => out.extend_from_slice(c.to_string().as_bytes()),
      }
    }
  }
  out
}

/// End of a markup tag [C:7:0:0] that starts at `i` (None - there is no tag there).
fn tag_end(key: &[u8], i: usize) -> Option<usize> {
  if key.get(i) != Some(&b'[') {
    return None;
  }
  let mut j = i + 1;
  let start = j;
  while j < key.len() && key[j].is_ascii_alphabetic() {
    j += 1;
  }
  if j == start {
    return None;
  }
  loop {
    if j < key.len() && key[j] == b':' {
      let mut m = j + 1;
      while m < key.len() && key[m].is_ascii_digit() {
        m += 1;
      }
      if m > j + 1 {
        j = m;
        continue;
      }
    }
    break;
  }
  if j < key.len() && key[j] == b']' {
    Some(j + 1)
  } else {
    None
  }
}

/// Where the numbers are in the text (9, 3.5, 1,000). These are not numbers: digits inside a tag [C:7:0:0]
/// and numbers with letters after them (21st, 3D).
fn number_ranges(key: &[u8]) -> Vec<(usize, usize)> {
  let mut out = Vec::new();
  let mut i = 0;
  while i < key.len() {
    if let Some(end) = tag_end(key, i) {
      i = end;
      continue;
    }
    if key[i].is_ascii_digit() {
      let mut j = i;
      while j < key.len() && key[j].is_ascii_digit() {
        j += 1;
      }
      while j + 1 < key.len() && matches!(key[j], b'.' | b',') && key[j + 1].is_ascii_digit() {
        j += 1;
        while j < key.len() && key[j].is_ascii_digit() {
          j += 1;
        }
      }
      if j < key.len() && key[j].is_ascii_alphabetic() {
        while j < key.len() && key[j].is_ascii_alphanumeric() {
          j += 1;
        }
      } else {
        out.push((i, j));
      }
      i = j;
      continue;
    }
    i += 1;
  }
  out
}

/// The Russian form of the word after a number: b'1' (1 год, 21 год), b'2' (2 года, 34 года), b'5' (5 лет, 11 лет, 3.5).
fn number_class(num: &[u8]) -> u8 {
  if num.iter().any(|b| !b.is_ascii_digit()) {
    return b'5';
  }
  let tail = if num.len() > 2 { &num[num.len() - 2..] } else { num };
  let n: u32 = std::str::from_utf8(tail).ok().and_then(|t| t.parse().ok()).unwrap_or(5);
  match (n % 100, n % 10) {
    (11..=14, _) => b'5',
    (_, 1) => b'1',
    (_, 2..=4) => b'2',
    _ => b'5',
  }
}

/// "9 Years Old, " -> ("{#5} Years Old, ", ["9"]). The numbers are replaced with {#class}, so one translation serves
/// every number of the same class ({#1}: 1, 21, 101; {#2}: 2-4, 22-24; {#5}: all the others). None - there are no numbers.
pub fn split_numbers(key: &[u8]) -> Option<(Vec<u8>, Vec<Vec<u8>>)> {
  let ranges = number_ranges(key);
  if ranges.is_empty() || ranges.len() > 9 {
    return None;
  }
  let mut template = Vec::with_capacity(key.len() + 8);
  let mut numbers = Vec::new();
  let mut last = 0;
  for (a, b) in ranges {
    template.extend_from_slice(&key[last..a]);
    template.extend_from_slice(b"{#");
    template.push(number_class(&key[a..b]));
    template.push(b'}');
    numbers.push(key[a..b].to_vec());
    last = b;
  }
  template.extend_from_slice(&key[last..]);
  Some((template, numbers))
}

/// The translation of "9 Years Old, " ("9 лет, ") -> the translation of the template ("{#0} лет, ").
/// None if some number cannot be found in the translation (the translator wrote it in words, changed 3.5 to 3,5).
pub fn template_value(value: &[u8], numbers: &[Vec<u8>]) -> Option<Vec<u8>> {
  let found = number_ranges(value);
  if found.len() != numbers.len() {
    return None;
  }
  let mut slot: Vec<Option<usize>> = vec![None; found.len()];
  for (index, number) in numbers.iter().enumerate() {
    let at = (0..found.len()).find(|&c| slot[c].is_none() && &value[found[c].0..found[c].1] == number.as_slice())?;
    slot[at] = Some(index);
  }
  let mut out = Vec::with_capacity(value.len() + 8);
  let mut last = 0;
  for (c, &(a, b)) in found.iter().enumerate() {
    out.extend_from_slice(&value[last..a]);
    out.extend_from_slice(format!("{{#{}}}", slot[c]?).as_bytes());
    last = b;
  }
  out.extend_from_slice(&value[last..]);
  Some(out)
}

/// The template of the translation ("{#0} лет, ") + the numbers of the text -> the translation ("4 лет, ").
pub fn fill_template(value: &[u8], numbers: &[Vec<u8>]) -> Option<Vec<u8>> {
  let mut out = Vec::with_capacity(value.len() + 8);
  let mut i = 0;
  while i < value.len() {
    if value[i..].starts_with(b"{#") && i + 3 < value.len() && value[i + 2].is_ascii_digit() && value[i + 3] == b'}' {
      out.extend_from_slice(numbers.get((value[i + 2] - b'0') as usize)?);
      i += 4;
    } else {
      out.push(value[i]);
      i += 1;
    }
  }
  Some(out)
}

/// The text without the protected pieces: what really goes to the translator.
fn strip_protected(text: &str) -> String {
  let mut out = String::with_capacity(text.len());
  let mut last = 0;
  for m in protected().find_iter(text) {
    out.push_str(&text[last..m.start()]);
    out.push(' ');
    last = m.end();
  }
  out.push_str(&text[last..]);
  out
}

/// Marks and brackets around the name at the beginning and at the end of the text: "( -", "(+ +", "-name-", "*name*",
/// "(name)", the quality marks of the game font. They are not sent to the translator (it turns "( -The Hidden..."
/// into "Redirected from...") and are put back afterwards. Returns (before, the text itself, after).
fn split_affixes(core: &str) -> (&str, &str, &str) {
  let is_symbol = |c: char| (0xE000..=0xE0FF).contains(&(c as u32));
  let left = |c: char| c == ' ' || is_symbol(c) || "(<>-+*=/\\|~_#@^&".contains(c);
  let start = core.char_indices().find(|&(_, c)| !left(c)).map_or(core.len(), |(i, _)| i);
  let prefix = &core[..start];
  let rest = &core[start..];
  // a bracket at the end only together with its bracket at the beginning
  let right = |c: char| c == ' ' || is_symbol(c) || ">-+*=/\\|~_#@^&".contains(c) || (c == ')' && prefix.contains('('));
  let end = rest.char_indices().rev().find(|&(_, c)| !right(c)).map_or(0, |(i, c)| i + c.len_utf8());
  let inner = &rest[..end];
  if inner.is_empty() || !inner.chars().any(|c| c.is_ascii_alphanumeric()) {
    return ("", core, "");
  }
  (prefix, inner, &rest[end..])
}

fn slots() -> &'static Regex {
  SLOTS.get_or_init(|| Regex::new(r"\{\s*(\d+)\s*\}").unwrap())
}

/// Latin letters with marks in the game font (CP437, bytes 128..=175) -> plain ASCII, for the translator.
/// (The game font has them, but the encoding map of encoding.toml knows only Cyrillic.)
const CP437_HIGH: [&str; 48] = [
  "C", "u", "e", "a", "a", "a", "a", "c", "e", "e", "e", "i", "i", "i", "A", "A", // 128-143
  "E", "ae", "AE", "o", "o", "o", "u", "u", "y", "O", "U", " ", " ", " ", " ", " ", // 144-159
  "a", "i", "o", "u", "n", "N", "a", "o", "?", " ", " ", " ", " ", "!", " ", " ", // 160-175
];

/// A byte of the game that is not a letter (a quality mark, a control byte) is carried to the translator and back
/// as a private-use character U+E000 + byte. It is protected like a tag, so the translator never sees it.
fn symbol_char(b: u8) -> char {
  char::from_u32(0xE000 + b as u32).unwrap_or(' ')
}

/// For the log: the text of the game with the symbols that the font draws but the log cannot show as <F0>, <0F>.
fn show(bytes: &[u8]) -> String {
  key_to_utf8(bytes)
    .chars()
    .map(|c| {
      let code = c as u32;
      if (0xE000..=0xE0FF).contains(&code) {
        format!("<{:02X}>", code - 0xE000)
      } else {
        c.to_string()
      }
    })
    .collect()
}

/// The text of the game (game encoding) -> UTF-8 for the translator.
/// ASCII stays, Cyrillic comes from encoding.toml, Latin letters with marks (Bax from "B\x83x") lose the marks.
pub fn key_to_utf8(key: &[u8]) -> String {
  let mut out = String::with_capacity(key.len());
  for &b in key {
    if b < 0x80 {
      if b < 0x20 && !matches!(b, b'\t' | b'\n' | b'\r') {
        out.push(symbol_char(b)); // control byte: for example 0x0F, the masterwork mark
      } else {
        out.push(b as char);
      }
      continue;
    }
    let known = crate::dictionary::game_to_utf8(&[b]);
    if known != "?" {
      out.push_str(&known);
    } else if (128..=175).contains(&b) {
      out.push_str(CP437_HIGH[(b - 128) as usize]);
    } else {
      out.push(symbol_char(b)); // for example 240, the mark of an exceptional item
    }
  }
  out
}

/// Can the key be written to 99-auto.csv and read back (no bytes that have no UTF-8 letter in encoding.toml)?
pub fn key_roundtrips(key: &[u8]) -> bool {
  key.iter().all(|&b| b < 0x80 || crate::dictionary::game_to_utf8(&[b]) != "?")
}

/// Why the text is NOT sent to the translator (None - it is sent).
/// Everything is sent except: texts whose ENGLISH part is too long (the Russian pieces and the tags are not sent
/// to the translator, so they do not count), texts with braces (they clash with the {0} {1} placeholders)
/// and texts without an English word (2+ Latin letters in a row): numbers, one letters, Russian-only texts.
fn accept_reason(key: &[u8]) -> Option<&'static str> {
  if key.len() > MAX_RAW {
    return Some("too long (whole text)");
  }
  let text = key_to_utf8(key);
  if text.contains('{') || text.contains('}') {
    return Some("has a brace { } (clashes with the placeholders)");
  }
  // only what really goes to the translator: without the tags and the Russian pieces
  let english = strip_protected(&text);
  if english.len() > MAX_TEXT {
    return Some("too long (English part)");
  }
  let has_word = english.as_bytes().windows(2).any(|w| w[0].is_ascii_alphabetic() && w[1].is_ascii_alphabetic());
  if !has_word {
    return Some("no English word (2+ Latin letters in a row)");
  }
  None
}

/// Puts a whole text (a sentence, a paragraph) into the queue. Never blocks, can be called every frame.
pub fn request(key: &[u8]) {
  enqueue(key, Some(accept_reason));
}

/// The same for the name of an item ("iron helm", "pig tail hood").
pub fn request_item(key: &[u8]) {
  enqueue(key, Some(accept_reason));
}

/// The same for a short label (a window title, a button): the caller has already decided that it is worth sending.
pub fn request_label(key: &[u8]) {
  enqueue(key, Some(accept_reason));
}

fn enqueue(key: &[u8], accept: Option<fn(&[u8]) -> Option<&'static str>>) {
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
  if state.queue.len() >= MAX_QUEUE {
    log::debug!("autotr: rejected {:?}: queue is full", show(key));
    return;
  }
  if key.len() > MAX_RAW {
    log::debug!("autotr: rejected {:?}: too long (whole text)", show(key));
    return;
  }
  if let Some(reason) = accept.and_then(|check| check(key)) {
    log::debug!("autotr: rejected {:?}: {}", show(key), reason);
    return;
  }
  state.queue.push_back(Job { key: key.to_vec() });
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
        log::debug!("autotr: {:?} -> {:?}", show(&job.key), show(&value));
        // the same translation for the other numbers of the same class: "{#5} Years Old, " -> "{#0} лет, "
        if let Some((template, numbers)) = split_numbers(&job.key) {
          if let Some(template_bytes) = template_value(&value, &numbers) {
            log::debug!("autotr: template {:?} -> {:?}", show(&template), show(&template_bytes));
            let template_csv = crate::dictionary::game_to_utf8(&template_bytes);
            crate::dictionary::auto_put(&template, template_bytes, &template_csv);
          }
        }
        crate::dictionary::auto_put(&job.key, value, &csv);
      }
      Err(Failure::Bad(err)) => {
        log::debug!("autotr: skipped {:?}: {}", show(&job.key), err);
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

/// The text for the translator: markup tags and Russian pieces are replaced with {0}, {1}...
fn build(text: &str) -> (String, Vec<Vec<u8>>) {
  let mut out = String::with_capacity(text.len());
  let mut fixed: Vec<Vec<u8>> = Vec::new();
  let mut last = 0;
  for m in protected().find_iter(text) {
    out.push_str(&text[last..m.start()]);
    out.push_str(&format!("{{{}}}", fixed.len()));
    fixed.push(protected_bytes(m.as_str()));
    last = m.end();
  }
  out.push_str(&text[last..]);
  (out, fixed)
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
fn compose(segs: Vec<Seg>, fixed: &[Vec<u8>], lead: &[u8], trail: &[u8]) -> Result<(Vec<u8>, String), Failure> {
  let mut value: Vec<u8> = lead.to_vec();
  let mut csv = crate::dictionary::game_to_utf8(lead);
  for seg in segs {
    match seg {
      Seg::Text(text) => {
        let text = sanitize(&normalize(&text));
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
  value.extend_from_slice(trail);
  csv.push_str(&crate::dictionary::game_to_utf8(trail));
  if csv.trim().is_empty() {
    return Err(Failure::Bad("empty translation".into()));
  }
  Ok((value, csv))
}

fn translate(job: &Job) -> Result<(Vec<u8>, String), Failure> {
  let text_owned = key_to_utf8(&job.key);
  let text = text_owned.as_str();
  if text.trim().is_empty() {
    return Err(Failure::Bad("empty".into()));
  }
  let (space_l, space_r) = (&text[..text.len() - text.trim_start().len()], &text[text.trim_end().len()..]);
  let (before, core, after) = split_affixes(text.trim());
  let mut lead: Vec<u8> = space_l.as_bytes().to_vec();
  lead.extend_from_slice(&protected_bytes(before));
  let mut trail: Vec<u8> = protected_bytes(after);
  trail.extend_from_slice(space_r.as_bytes());
  let (lead, trail) = (lead.as_slice(), trail.as_slice());

  // 1) the whole text at once, the markup tags are replaced with {0}, {1}...
  let (english, fixed) = build(core);
  if let Some(segs) = split_tokens(&remote(&english)?, fixed.len()) {
    return compose(segs, &fixed, lead, trail);
  }
  // 2) the translator lost a placeholder: the pieces of text between the tags are translated one by one
  let mut segs: Vec<Seg> = Vec::new();
  let mut fixed: Vec<Vec<u8>> = Vec::new();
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
  for m in protected().find_iter(core) {
    piece(&core[last..m.start()], &mut segs)?;
    segs.push(Seg::Fixed(fixed.len()));
    fixed.push(protected_bytes(m.as_str()));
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

/// A character that the game encoding does not have is replaced with a similar one (or '?'),
/// so that a translation is not thrown away because of one letter.
fn sanitize(text: &str) -> String {
  let mut out = String::with_capacity(text.len());
  for c in text.chars() {
    if c.is_ascii() || crate::dictionary::to_game(c.encode_utf8(&mut [0u8; 4])).is_ok() {
      out.push(c);
    } else {
      out.push_str(substitute(c));
    }
  }
  out
}

fn substitute(c: char) -> &'static str {
  match c {
    '\u{2116}' => "N",
    '\u{456}' => "\u{438}",
    '\u{457}' => "\u{439}\u{438}",
    '\u{454}' => "\u{435}",
    '\u{491}' => "\u{433}",
    '\u{45e}' => "\u{443}",
    '\u{406}' => "\u{418}",
    '\u{407}' => "\u{419}\u{438}",
    '\u{404}' => "\u{415}",
    '\u{490}' => "\u{413}",
    '\u{40e}' => "\u{423}",
    'à' | 'á' | 'â' | 'ã' | 'ä' | 'å' => "a",
    'À' | 'Á' | 'Â' | 'Ã' | 'Ä' | 'Å' => "A",
    'ç' => "c",
    'Ç' => "C",
    'è' | 'é' | 'ê' | 'ë' => "e",
    'È' | 'É' | 'Ê' | 'Ë' => "E",
    'ì' | 'í' | 'î' | 'ï' => "i",
    'Ì' | 'Í' | 'Î' | 'Ï' => "I",
    'ñ' => "n",
    'Ñ' => "N",
    'ò' | 'ó' | 'ô' | 'õ' | 'ö' => "o",
    'Ò' | 'Ó' | 'Ô' | 'Õ' | 'Ö' => "O",
    'ù' | 'ú' | 'û' | 'ü' => "u",
    'Ù' | 'Ú' | 'Û' | 'Ü' => "U",
    'ý' | 'ÿ' => "y",
    'Ý' => "Y",
    'ß' => "ss",
    'æ' => "ae",
    'Æ' => "AE",
    _ => "?",
  }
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
