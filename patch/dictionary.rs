use anyhow::Result;
use std::collections::{BTreeSet, HashMap};
use std::io::prelude::*;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, OnceLock};

use crate::config::CONFIG;
use crate::constants::PATH_DICTIONARY;
use crate::encoding::Encoding;
use crate::template::Templates;
use crate::translator::Translator;
use crate::utils;

/// Дополнительные словари. Все *.csv из этой папки читаются по алфавиту (01-..., 02-...).
/// Ваш dictionary.csv главнее всех, дальше по порядку файлов: первый найденный перевод побеждает.
const PATH_EXTRA_DIR: &str = "./dfint-data/extra";

#[static_init::dynamic]
pub static DICTIONARY: Dictionary = Dictionary::new(PATH_DICTIONARY);

#[allow(dead_code)]
pub struct Dictionary {
  // dictionary.csv: works in all hooks (as before)
  map: HashMap<Vec<u8>, Vec<u8>>,
  // both sets are loaded at start, so the mode can be switched in the game (Ctrl+F3, watchdog.rs)
  // translate_internal = true: extra/*.csv and templates.csv
  full: Mode,
  // translate_internal = false: dfint-data/screen (translator.rs) and 99-auto.csv
  safe: Mode,
  path: &'static str,
}

// the current mode: the start value is translate_internal from config.toml
static INTERNAL: AtomicBool = AtomicBool::new(false);

pub fn translate_internal() -> bool {
  INTERNAL.load(Ordering::Relaxed)
}

/// Switches the mode and returns the new value
pub fn toggle_internal() -> bool {
  !INTERNAL.fetch_xor(true, Ordering::Relaxed)
}

struct Mode {
  // dfint-data/extra/*.csv: only for the hooks that draw text on the screen (see `lookup`)
  extra: HashMap<Vec<u8>, Vec<u8>>,
  templates: Templates,
  screen: Option<Translator>,
}

// translations received from the internet (see autotr.rs): text -> translation with the trailing 0
static AUTO: Mutex<Option<HashMap<Vec<u8>, Vec<u8>>>> = Mutex::new(None);

/// Runs of 2 and more Latin letters outside the markup tags ([C:7:0:0])
pub(crate) fn english_words(line: &[u8]) -> Vec<Vec<u8>> {
  let mut words = Vec::new();
  let mut word = Vec::new();
  let mut in_tag = false;
  for &b in line.iter().chain(std::iter::once(&0)) {
    if !in_tag && b.is_ascii_alphabetic() {
      word.push(b);
      continue;
    }
    if word.len() > 1 {
      words.push(word.clone());
    }
    word.clear();
    match b {
      b'[' => in_tag = true,
      b']' => in_tag = false,
      _ => {}
    }
  }
  words
}

fn auto_get(key: &[u8]) -> Option<Vec<u8>> {
  let guard = AUTO.lock().ok()?;
  (*guard).as_ref()?.get(key).cloned()
}

/// A saved internet translation of one sentence, without the trailing 0 (for screen_text.rs)
pub(crate) fn auto_text(key: &[u8]) -> Option<Vec<u8>> {
  auto_get(key).map(strip_nul)
}

/// Called by the worker thread of autotr.rs: remembers the translation (`value` is in the game encoding,
/// `csv` is the same text in UTF-8) and saves it to extra/99-auto.csv
pub fn auto_put(key: &[u8], mut value: Vec<u8>, csv: &str) {
  value.push(0);
  // a key with a letter that has no UTF-8 form in encoding.toml cannot be read back from the csv: it stays in memory only
  if crate::autotr::key_roundtrips(key) {
    crate::autotr::save_line(&game_to_utf8(key), csv);
  }
  if let Ok(mut guard) = AUTO.lock() {
    guard.get_or_insert_with(HashMap::new).insert(key.to_vec(), value);
    // lines cached by translator.rs as not (fully) translated are read again
    crate::translator::NEWS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
  }
}

/// UTF-8 text -> game encoding (Err with the first character that the encoding does not have)
pub(crate) fn to_game(text: &str) -> std::result::Result<Vec<u8>, char> {
  Dictionary::line_to_game(text, &CONFIG.encoding)
}

/// Game encoding -> UTF-8 (the opposite of `to_game`; an unknown byte becomes '?')
pub(crate) fn game_to_utf8(bytes: &[u8]) -> String {
  static REVERSE: OnceLock<HashMap<u8, char>> = OnceLock::new();
  let reverse = REVERSE.get_or_init(|| {
    let mut map = HashMap::new();
    for (key, byte) in CONFIG.encoding.utf.iter() {
      let raw = key.to_le_bytes();
      let len = raw.iter().rposition(|b| *b != 0).map_or(0, |p| p + 1);
      if let Some(ch) = std::str::from_utf8(&raw[..len]).ok().and_then(|s| s.chars().next()) {
        map.insert(*byte, ch);
      }
    }
    map
  });
  bytes
    .iter()
    .map(|b| if *b < 0x80 { *b as char } else { reverse.get(b).copied().unwrap_or('?') })
    .collect()
}

fn strip_nul(mut value: Vec<u8>) -> Vec<u8> {
  if value.last() == Some(&0) {
    value.pop();
  }
  value
}

/// Хуки, которые выводят текст на экран: addst*, а также текстовые блоки (text_box_set, markup_box_set).
fn is_screen(func: &str) -> bool {
  func.starts_with("addst") || func.ends_with("_box_set")
}

impl Dictionary {
  pub fn new(path: &'static str) -> Self {
    let map = match Dictionary::load(path) {
      Ok(value) => value,
      Err(_) => {
        log::error!("unable to load dictionary {path}");
        utils::message_box(
          "dfint hook error",
          format!("Unable to load dictionary {path}").as_str(),
          utils::MessageIconType::Warning,
        );
        HashMap::<Vec<u8>, Vec<u8>>::new()
      }
    };
    INTERNAL.store(CONFIG.settings.translate_internal, Ordering::Relaxed);
    let (full, safe) = Self::load_modes(&map);
    Self { map, full, safe, path }
  }

  /// Returns (full, safe), see the fields of `Dictionary`
  fn load_modes(map: &HashMap<Vec<u8>, Vec<u8>>) -> (Mode, Mode) {
    let mut extra = HashMap::<Vec<u8>, Vec<u8>>::new();
    Self::load_extra(map, &mut extra, None);
    let full = Mode { extra, templates: Templates::load(), screen: None };

    let mut extra = HashMap::<Vec<u8>, Vec<u8>>::new();
    Self::load_extra(map, &mut extra, Some("99-auto.csv"));
    // the sentences of long descriptions are looked up with auto_text: give it the saved translations
    if let Ok(mut guard) = AUTO.lock() {
      let auto = guard.get_or_insert_with(HashMap::new);
      auto.extend(extra.iter().map(|(key, value)| (key.clone(), value.clone())));
    }
    let safe = Mode { extra, templates: Templates::from_pairs(Vec::new()), screen: Some(Translator::load()) };
    (full, safe)
  }

  fn mode(&self) -> &Mode {
    if translate_internal() {
      &self.full
    } else {
      &self.safe
    }
  }

  pub fn get(&self, key: &[u8]) -> Option<&Vec<u8>> {
    self.map.get(key)
  }

  /// dictionary.csv works in every hook, like before.
  /// extra/*.csv and the templates with {1} {2} (template.rs) work ONLY in the hooks that draw text
  /// on the screen (addst, addst_top, addst_flag). The other hooks (string_copy_n, std_string_ctor...)
  /// also see internal strings of the game (raws, names of professions and materials, DFHack tokens);
  /// translating them breaks the game (crashes in the professions menu, the world does not load).
  /// Strings that are not found anywhere are written to the log (see misslog.rs).
  /// Returns the translation with the trailing 0, like the values of the map.
  pub fn lookup(&self, func: &'static str, key: &[u8]) -> Option<Vec<u8>> {
    // translate_internal = false: strings that the game builds inside (they can end up in the save) stay English
    if !translate_internal() && !is_screen(func) {
      return None;
    }
    if let Some(found) = self.map.get(key) {
      return Some(found.clone());
    }
    if is_screen(func) {
      // translate_internal = false: the translation from 2 goes before the saved internet translations
      if let Some(translated) = self.mode().screen.as_ref().and_then(|screen| screen.translate(key)) {
        return Some(self.finish_english(func, translated));
      }
      if let Some(found) = self.mode().extra.get(key) {
        return Some(found.clone());
      }
      if let Some(mut translated) = self.mode().templates.translate_cached(key, &|slot| self.resolve(slot, 1)) {
        translated.push(0);
        return Some(translated);
      }
      if let Some(mut translated) = self.translate_screen(key) {
        translated.push(0);
        return Some(translated);
      }
    }
    crate::misslog::miss(func, key);
    None
  }

  /// A text on the screen that has no exact translation: the name of an item in marks (-iron helm-, xiron helmx,
  /// (pig tail sock)) is translated without the marks; everything else goes to the translator.
  /// Returns the text without the trailing 0.
  /// A line that 2 translated only in part: the English words go to the log and the whole line to the
  /// internet translator (it keeps the Russian pieces and the tags). Returns the line with the trailing 0.
  fn finish_english(&self, func: &'static str, mut line: Vec<u8>) -> Vec<u8> {
    let words = english_words(&line);
    if !words.is_empty() {
      if let Some(found) = auto_get(&line).or_else(|| self.mode().extra.get(&line).cloned()) {
        return found;
      }
      for word in words {
        crate::misslog::miss(func, &word);
      }
      crate::autotr::request(&line);
    }
    line.push(0);
    line
  }

  fn translate_screen(&self, key: &[u8]) -> Option<Vec<u8>> {
    if let Some((before, name, after)) = crate::autotr::peel(key, |name| {
      self.find(name).is_some() || self.mode().screen.as_ref().map_or(false, |screen| screen.translate(name).is_some())
    }) {
      let mut out = before.to_vec();
      out.extend_from_slice(&self.translate_text(name, true)?);
      out.extend_from_slice(after);
      return Some(out);
    }
    self.translate_text(key, false)
  }

  fn translate_text(&self, text: &[u8], item: bool) -> Option<Vec<u8>> {
    if item {
      // the name without the marks: it was not looked up yet
      if let Some(translated) = self.mode().screen.as_ref().and_then(|screen| screen.translate(text)) {
        return Some(translated);
      }
      if let Some(found) = self.find(text) {
        return Some(strip_nul(found.clone()));
      }
      if let Some(translated) = self.mode().templates.translate_cached(text, &|slot| self.resolve(slot, 1)) {
        return Some(translated);
      }
    }
    if !CONFIG.settings.auto_translate {
      return None;
    }
    if let Some(found) = auto_get(text) {
      return Some(strip_nul(found));
    }
    // the same text with other numbers: "9 Years Old, " is found as "{#5} Years Old, " (see autotr.rs)
    if let Some((template, numbers)) = crate::autotr::split_numbers(text) {
      let found = self.find(&template).cloned().or_else(|| auto_get(&template));
      if let Some(filled) = found.and_then(|value| crate::autotr::fill_template(&strip_nul(value), &numbers)) {
        return Some(filled);
      }
    }
    // nothing was found: the whole text goes to the queue of the translator (it never waits),
    // and is translated when it is drawn the next time
    if item {
      crate::autotr::request_item(text);
    } else if self.looks_like_label(text) {
      crate::autotr::request_label(text);
    } else {
      crate::autotr::request(text);
    }
    None
  }

  /// "Perspective Walls", "Spider Brute": two or more English words, one of them is in the dictionary
  /// (so it is not a name of a dwarf).
  fn looks_like_label(&self, text: &[u8]) -> bool {
    if !text.is_ascii() || text.len() > 200 || text.iter().any(|b| matches!(b, b'"' | b'\n' | b'\r' | b'{' | b'}')) {
      return false;
    }
    let text = match std::str::from_utf8(text) {
      Ok(text) => text,
      Err(_) => return false,
    };
    let words: Vec<&str> = text.split(|c: char| !c.is_ascii_alphabetic()).filter(|w| w.len() >= 3).collect();
    words.len() >= 2 && words.iter().any(|w| self.map.contains_key(w.to_ascii_lowercase().as_bytes()))
  }

  /// dictionary.csv first, then extra/*.csv
  fn find(&self, key: &[u8]) -> Option<&Vec<u8>> {
    self.map.get(key).or_else(|| self.mode().extra.get(key))
  }

  /// Translation of a piece that the game put into {N}: exact match (also without "the"/"a"/"an"),
  /// then a template. Returns the text without the trailing 0.
  fn resolve(&self, slot: &[u8], depth: u8) -> Option<Vec<u8>> {
    const MAX_DEPTH: u8 = 3;
    let strip_nul = |v: &Vec<u8>| -> Vec<u8> {
      let mut v = v.clone();
      if v.last() == Some(&0) {
        v.pop();
      }
      v
    };
    if let Some(found) = self.find(slot) {
      return Some(strip_nul(found));
    }
    for article in [&b"the "[..], &b"The "[..], &b"a "[..], &b"A "[..], &b"an "[..], &b"An "[..]] {
      if let Some(rest) = slot.strip_prefix(article) {
        if let Some(found) = self.find(rest) {
          return Some(strip_nul(found));
        }
      }
    }
    if depth < MAX_DEPTH {
      return self.mode().templates.translate(slot, &|inner| self.resolve(inner, depth + 1));
    }
    None
  }

  pub fn size(&self) -> usize {
    self.map.len() + self.mode().extra.len()
  }

  pub fn templates_size(&self) -> usize {
    self.full.templates.len()
  }

  pub fn _data(&self) -> &HashMap<Vec<u8>, Vec<u8>> {
    &self.map
  }

  pub fn _reload(&mut self) -> Result<()> {
    let map = Self::load(self.path)?;
    let (full, safe) = Self::load_modes(&map);
    self.map = map;
    self.full = full;
    self.safe = safe;
    Ok(())
  }

  /// Converts UTF-8 text to the one-byte encoding of the game font.
  /// ASCII stays as is, other characters are looked up in `[maps.utf]` of dfint-data/encoding.toml
  /// (the same table that is used for keyboard input). Unknown characters become '?'.
  fn utf8_to_game(text: &str) -> Vec<u8> {
    let encoding = Encoding::new();
    let mut out: Vec<u8> = Vec::with_capacity(text.len());
    let mut unknown: usize = 0;
    for ch in text.chars() {
      if ch.is_ascii() {
        out.push(ch as u8);
        continue;
      }
      match Self::char_to_game(ch, &encoding) {
        Some(b) => out.push(b),
        None => {
          unknown += 1;
          if unknown <= 20 {
            log::warn!("dictionary: character {:?} (U+{:04X}) is not in [maps.utf] of encoding.toml", ch, ch as u32);
          }
          out.push(b'?');
        }
      }
    }
    if unknown > 0 {
      log::warn!("dictionary: {} characters were replaced with '?'", unknown);
    }
    out
  }

  fn char_to_game(ch: char, encoding: &Encoding) -> Option<u8> {
    let mut buf = [0u8; 4];
    let bytes = ch.encode_utf8(&mut buf).as_bytes();
    let mut key: u32 = 0;
    for (i, b) in bytes.iter().enumerate() {
      key |= (*b as u32) << (8 * i);
    }
    encoding.utf.get(&key).copied()
  }

  /// Like `utf8_to_game`, but for extra dictionaries: a line with a character that is not in the
  /// encoding is dropped instead of getting '?' (the missing character is returned in Err).
  pub(crate) fn line_to_game(text: &str, encoding: &Encoding) -> std::result::Result<Vec<u8>, char> {
    let mut out: Vec<u8> = Vec::with_capacity(text.len());
    for ch in text.chars() {
      if ch.is_ascii() {
        out.push(ch as u8);
        continue;
      }
      match Self::char_to_game(ch, encoding) {
        Some(b) => out.push(b),
        None => return Err(ch),
      }
    }
    Ok(out)
  }

  fn load(path: &str) -> Result<HashMap<Vec<u8>, Vec<u8>>> {
    let mut file = std::fs::File::open(path)?;
    let mut raw: Vec<u8> = Vec::new();
    file.read_to_end(&mut raw)?;

    // skip UTF-8 BOM (LibreOffice/Excel can add it)
    let body: &[u8] = if raw.starts_with(&[0xEF, 0xBB, 0xBF]) { &raw[3..] } else { &raw[..] };

    // UTF-8 file -> convert to the game encoding; anything else is the old one-byte format, used as is
    let contents: Vec<u8> = match std::str::from_utf8(body) {
      Ok(text) => Self::utf8_to_game(text),
      Err(_) => body.to_vec(),
    };

    let mut map = HashMap::<Vec<u8>, Vec<u8>>::new();
    const QUOTE: &u8 = &b"\""[0];
    for item in regex::bytes::Regex::new(r#"(?-u)"(.+)","(.+)""#)?.captures_iter(&contents) {
      let mut k = item[1].to_vec();
      let mut v = item[2].to_vec();
      v.push(0);
      k.dedup_by(|a, b| a == QUOTE && b == QUOTE);
      v.dedup_by(|a, b| a == QUOTE && b == QUOTE);
      map.insert(k, v);
    }
    Ok(map)
  }

  /// Reads dfint-data/extra/*.csv into `extra`. Entries that are already in dictionary.csv (`main`)
  /// or in a file with a smaller number in the name are never replaced.
  fn load_extra(main: &HashMap<Vec<u8>, Vec<u8>>, extra: &mut HashMap<Vec<u8>, Vec<u8>>, only: Option<&str>) {
    let dir = match std::fs::read_dir(PATH_EXTRA_DIR) {
      Ok(dir) => dir,
      Err(_) => return, // no extra folder - nothing to do
    };
    let mut files: Vec<std::path::PathBuf> = dir
      .filter_map(|e| e.ok())
      .map(|e| e.path())
      .filter(|p| p.extension().map_or(false, |x| x.eq_ignore_ascii_case("csv")))
      .filter(|p| only.map_or(true, |name| p.file_name().map_or(false, |n| n == name)))
      .collect();
    files.sort();
    if files.is_empty() {
      return;
    }

    let encoding = Encoding::new();
    if !encoding.parsed {
      log::error!("extra dictionaries skipped: unable to read {}", crate::constants::PATH_ENCODING);
      return;
    }
    let re = match regex::bytes::Regex::new(r#"(?-u)"(.+)","(.+)""#) {
      Ok(re) => re,
      Err(_) => return,
    };
    const QUOTE: &u8 = &b"\""[0];

    for file in files {
      let name = file.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
      let raw = match std::fs::read(&file) {
        Ok(raw) => raw,
        Err(err) => {
          log::warn!("extra dictionary {name}: {err}");
          continue;
        }
      };
      let body: &[u8] = if raw.starts_with(&[0xEF, 0xBB, 0xBF]) { &raw[3..] } else { &raw[..] };
      let text = match std::str::from_utf8(body) {
        Ok(text) => text,
        Err(_) => {
          log::warn!("extra dictionary {name}: not a UTF-8 file, skipped");
          continue;
        }
      };

      let (mut added, mut existed, mut dropped) = (0usize, 0usize, 0usize);
      let mut missing: BTreeSet<char> = BTreeSet::new();
      for line in text.lines() {
        let converted = match Self::line_to_game(line, &encoding) {
          Ok(bytes) => bytes,
          Err(ch) => {
            dropped += 1;
            missing.insert(ch);
            continue;
          }
        };
        let item = match re.captures(&converted) {
          Some(item) => item,
          None => continue,
        };
        let mut k = item[1].to_vec();
        let mut v = item[2].to_vec();
        v.push(0);
        k.dedup_by(|a, b| a == QUOTE && b == QUOTE);
        v.dedup_by(|a, b| a == QUOTE && b == QUOTE);
        if main.contains_key(&k) || extra.contains_key(&k) {
          existed += 1;
        } else {
          extra.insert(k, v);
          added += 1;
        }
      }
      log::info!("extra dictionary {name}: added {added}, already had {existed}, dropped {dropped}");
      if !missing.is_empty() {
        let list: String = missing.iter().take(30).collect();
        log::warn!("extra dictionary {name}: lines with characters that are not in [maps.utf] were dropped: {list}");
      }
    }
  }
}