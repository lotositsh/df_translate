use anyhow::Result;
use std::collections::{BTreeSet, HashMap};
use std::io::prelude::*;
use std::cell::Cell;
use std::sync::{Mutex, OnceLock};

use crate::config::CONFIG;
use crate::constants::PATH_DICTIONARY;
use crate::encoding::Encoding;
use crate::template::Templates;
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
  // dfint-data/extra/*.csv: only for the hooks that draw text on the screen (see `lookup`)
  extra: HashMap<Vec<u8>, Vec<u8>>,
  // normalize_text: "clean" text (without spaces and punctuation at the ends, in lower case) -> the key of
  // dictionary.csv or extra/*.csv that looks like this, so that "Iron helm." finds "Iron Helm"
  norm: HashMap<Vec<u8>, Vec<u8>>,
  templates: Templates,
  path: &'static str,
}

thread_local! {
  // how long a text box may wait for the translation of the text that is being looked up (see `lookup`)
  static BOX_WAIT: Cell<u64> = Cell::new(0);
}

fn is_edge_byte(b: u8) -> bool {
  matches!(b, b' ' | b'\t' | b'\r' | b'\n' | b'.' | b',' | b';' | b':' | b'!' | b'?')
}

/// (before, the text itself, after): spaces, commas, periods and ! ? : ; at the beginning and at the end of the text
/// are split off. "  Iron helm. " -> ("  ", "Iron helm", ". "). A text that has nothing else gives an empty middle.
pub(crate) fn edges(key: &[u8]) -> (&[u8], &[u8], &[u8]) {
  let start = key.iter().position(|b| !is_edge_byte(*b)).unwrap_or(key.len());
  if start == key.len() {
    return (key, &key[key.len()..], &key[key.len()..]);
  }
  let end = key.iter().rposition(|b| !is_edge_byte(*b)).map_or(start, |i| i + 1);
  (&key[..start], &key[start..end], &key[end..])
}

/// The text without the ends and in lower case: texts that differ only in the case, in the spaces and in the
/// punctuation at the ends have the same one. Empty if there is nothing but punctuation.
pub(crate) fn fold_key(key: &[u8]) -> Vec<u8> {
  edges(key).1.to_ascii_lowercase()
}

/// The translation (without the trailing 0) with the ends of the original text put back. If the original ends with
/// punctuation, it replaces the punctuation of the translation ("Hello!" + "Привет." -> "Привет!").
fn wrap_edges(before: &[u8], mut value: Vec<u8>, after: &[u8]) -> Vec<u8> {
  if before.is_empty() && after.is_empty() {
    return value;
  }
  if after.iter().any(|b| matches!(b, b'.' | b',' | b';' | b':' | b'!' | b'?')) {
    while value.last().map_or(false, |b| matches!(b, b'.' | b',' | b';' | b':' | b'!' | b'?')) {
      value.pop();
    }
  }
  let mut out = Vec::with_capacity(before.len() + value.len() + after.len());
  out.extend_from_slice(before);
  out.extend_from_slice(&value);
  out.extend_from_slice(after);
  out
}

// translations received from the internet (see autotr.rs): text -> translation with the trailing 0
static AUTO: Mutex<Option<HashMap<Vec<u8>, Vec<u8>>>> = Mutex::new(None);

/// The name of a text in the list of translations: with normalize_text the case and the ends do not matter.
fn auto_id(key: &[u8]) -> Vec<u8> {
  if CONFIG.settings.normalize_text {
    fold_key(key)
  } else {
    key.to_vec()
  }
}

fn auto_get(key: &[u8]) -> Option<Vec<u8>> {
  let id = auto_id(key);
  let guard = AUTO.lock().ok()?;
  (*guard).as_ref()?.get(&id).cloned()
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
    guard.get_or_insert_with(HashMap::new).insert(auto_id(key), value);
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
    let mut extra = HashMap::<Vec<u8>, Vec<u8>>::new();
    Self::load_extra(&map, &mut extra);
    let templates = Templates::load();
    let norm = Self::build_norm(&map, &extra);
    Self { map, extra, norm, templates, path }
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
    if !CONFIG.settings.translate_internal && !is_screen(func) {
      return None;
    }
    if let Some(found) = self.map.get(key) {
      return Some(found.clone());
    }
    if is_screen(func) {
      if let Some(found) = self.extra.get(key) {
        return Some(found.clone());
      }
      if CONFIG.settings.normalize_text {
        if let Some(found) = self.lookup_clean(key) {
          return Some(found);
        }
      }
      if let Some(mut translated) = self.templates.translate_cached(key, &|slot| self.resolve(slot, 1)) {
        translated.push(0);
        return Some(translated);
      }
      // a text box is filled once and the game does not ask for the text again: it waits for a translation that
      // is on its way (the other texts are drawn every frame and get the translation a moment later)
      BOX_WAIT.with(|c| c.set(if func.ends_with("_box_set") { CONFIG.settings.box_wait_ms } else { 0 }));
      let translated = self.translate_screen(key);
      BOX_WAIT.with(|c| c.set(0));
      if let Some(mut translated) = translated {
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
  fn translate_screen(&self, key: &[u8]) -> Option<Vec<u8>> {
    // normalize_text: the clean text is translated, the ends (spaces, punctuation) are put back
    let (before, core, after) = if CONFIG.settings.normalize_text { edges(key) } else { (&key[..0], key, &key[key.len()..]) };
    if core.is_empty() || core.len() == key.len() {
      return self.translate_screen_core(key);
    }
    self.translate_screen_core(core).map(|value| wrap_edges(before, value, after))
  }

  fn translate_screen_core(&self, key: &[u8]) -> Option<Vec<u8>> {
    if let Some((before, name, after)) = crate::autotr::peel(key, |name| self.find(name).is_some()) {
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
      if let Some(found) = self.find(text) {
        return Some(strip_nul(found.clone()));
      }
      if let Some(translated) = self.templates.translate_cached(text, &|slot| self.resolve(slot, 1)) {
        return Some(translated);
      }
    }
    if !CONFIG.settings.auto_translate {
      return None;
    }
    if let Some(found) = self.translated_before(text) {
      return Some(found);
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
    // only a text box waits (BOX_WAIT is set in `lookup`): it is filled once
    let wait = BOX_WAIT.with(|c| c.get());
    if wait > 0 {
      crate::autotr::wait_for(text, wait);
      return self.translated_before(text);
    }
    None
  }

  /// The translation that the translator has already brought (also for the same text with other numbers).
  fn translated_before(&self, text: &[u8]) -> Option<Vec<u8>> {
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
    self.map.get(key).or_else(|| self.extra.get(key)).or_else(|| {
      if CONFIG.settings.normalize_text {
        let original = self.norm.get(&fold_key(key))?;
        self.map.get(original).or_else(|| self.extra.get(original))
      } else {
        None
      }
    })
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
      return self.templates.translate(slot, &|inner| self.resolve(inner, depth + 1));
    }
    None
  }

  pub fn size(&self) -> usize {
    self.map.len() + self.extra.len()
  }

  pub fn templates_size(&self) -> usize {
    self.templates.len()
  }

  pub fn _data(&self) -> &HashMap<Vec<u8>, Vec<u8>> {
    &self.map
  }

  pub fn _reload(&mut self) -> Result<()> {
    let map = Self::load(self.path)?;
    let mut extra = HashMap::<Vec<u8>, Vec<u8>>::new();
    Self::load_extra(&map, &mut extra);
    self.norm = Self::build_norm(&map, &extra);
    self.map = map;
    self.extra = extra;
    self.templates = Templates::load();
    Ok(())
  }

  /// normalize_text: an index of the keys of both dictionaries by their "clean" form (see `fold_key`).
  /// If several keys are the same in the clean form ("Dwarf", "dwarf"), dictionary.csv wins, then the smaller key,
  /// so the choice does not depend on the order of the hash table.
  fn build_norm(main: &HashMap<Vec<u8>, Vec<u8>>, extra: &HashMap<Vec<u8>, Vec<u8>>) -> HashMap<Vec<u8>, Vec<u8>> {
    let mut norm: HashMap<Vec<u8>, Vec<u8>> = HashMap::new();
    if !CONFIG.settings.normalize_text {
      return norm;
    }
    for (keys, from_main) in [(main, true), (extra, false)] {
      for key in keys.keys() {
        let id = fold_key(key);
        if id.is_empty() {
          continue;
        }
        let better = match norm.get(&id) {
          None => true,
          Some(old) => {
            let old_main = main.contains_key(old);
            (from_main && !old_main) || (from_main == old_main && key < old)
          }
        };
        if better {
          norm.insert(id, key.clone());
        }
      }
    }
    norm
  }

  /// normalize_text: the text is not in the dictionaries as it is, but a text that differs only in the case and in
  /// the spaces and punctuation at the ends is. Returns the translation with the trailing 0.
  fn lookup_clean(&self, key: &[u8]) -> Option<Vec<u8>> {
    let (before, core, after) = edges(key);
    if core.is_empty() {
      return None;
    }
    let original = self.norm.get(&core.to_ascii_lowercase())?;
    let found = self.map.get(original).or_else(|| self.extra.get(original))?;
    let mut out = wrap_edges(before, strip_nul(found.clone()), after);
    out.push(0);
    Some(out)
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
  fn load_extra(main: &HashMap<Vec<u8>, Vec<u8>>, extra: &mut HashMap<Vec<u8>, Vec<u8>>) {
    let dir = match std::fs::read_dir(PATH_EXTRA_DIR) {
      Ok(dir) => dir,
      Err(_) => return, // no extra folder - nothing to do
    };
    let mut files: Vec<std::path::PathBuf> = dir
      .filter_map(|e| e.ok())
      .map(|e| e.path())
      .filter(|p| p.extension().map_or(false, |x| x.eq_ignore_ascii_case("csv")))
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
#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn edges_and_fold() {
    assert_eq!(edges(b"  Iron helm. "), (&b"  "[..], &b"Iron helm"[..], &b". "[..]));
    assert_eq!(edges(b"..."), (&b"..."[..], &b""[..], &b""[..]));
    assert_eq!(fold_key(b" IRON Helm,"), b"iron helm".to_vec());
    assert_eq!(fold_key(b"[C:7:0:0]Dwarf!"), b"[c:7:0:0]dwarf".to_vec());
  }

  #[test]
  fn wrap_keeps_the_punctuation_of_the_text() {
    assert_eq!(wrap_edges(b"", "Привет.".as_bytes().to_vec(), b"!"), "Привет!".as_bytes().to_vec());
    assert_eq!(wrap_edges(b" ", b"Hello.".to_vec(), b" "), b" Hello. ".to_vec());
    assert_eq!(wrap_edges(b"", b"Hi".to_vec(), b""), b"Hi".to_vec());
  }

  #[test]
  fn dictionary_ignores_case_and_ends_on_the_screen() {
    let exact = DICTIONARY.lookup("addst", b"Yes").expect("Yes is in dictionary.csv");
    let mut expected = strip_nul(exact.clone());
    expected.push(b'!');
    expected.push(0);
    // case, spaces and punctuation do not matter; the ends are put back, the punctuation of the text wins
    assert_eq!(DICTIONARY.lookup("addst", b"yes!"), Some(expected.clone()));
    assert_eq!(DICTIONARY.lookup("addst", b"YES!"), Some(expected));
    let mut spaced = b" ".to_vec();
    spaced.extend_from_slice(&strip_nul(exact));
    spaced.extend_from_slice(b" \0");
    assert_eq!(DICTIONARY.lookup("addst_flag", b" yES "), Some(spaced));
    // a place where the game builds its internal strings: only the exact text
    assert_eq!(DICTIONARY.lookup("string_copy_n", b"YES"), None);
  }
}

