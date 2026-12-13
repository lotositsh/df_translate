use anyhow::Result;
use std::collections::{BTreeSet, HashMap};
use std::io::prelude::*;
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
  templates: Templates,
  path: &'static str,
}

// translations received from the internet (see autotr.rs): text -> translation with the trailing 0
static AUTO: Mutex<Option<HashMap<Vec<u8>, Vec<u8>>>> = Mutex::new(None);

fn auto_get(key: &[u8]) -> Option<Vec<u8>> {
  let guard = AUTO.lock().ok()?;
  (*guard).as_ref()?.get(key).cloned()
}

/// Called by the worker thread of autotr.rs: remembers the translation (`value` is in the game encoding,
/// `csv` is the same text in UTF-8) and saves it to extra/99-auto.csv
pub fn auto_put(key: &[u8], mut value: Vec<u8>, csv: &str) {
  value.push(0);
  crate::autotr::save_line(&String::from_utf8_lossy(key), csv);
  if let Ok(mut guard) = AUTO.lock() {
    guard.get_or_insert_with(HashMap::new).insert(key.to_vec(), value);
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

// cache of the fragment translation (key -> translation without the trailing 0, or None)
static FRAGMENT_CACHE: Mutex<Option<HashMap<Vec<u8>, Option<Vec<u8>>>>> = Mutex::new(None);
const FRAGMENT_CACHE_MAX: usize = 30_000;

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
    Self { map, extra, templates, path }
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
      if let Some(mut translated) = self.templates.translate_cached(key, &|slot| self.resolve(slot, 1)) {
        translated.push(0);
        return Some(translated);
      }
      if let Some(mut translated) = self.translate_screen(func, key) {
        translated.push(0);
        return Some(translated);
      }
    }
    crate::misslog::miss(func, key);
    None
  }

  /// A text on the screen that has no exact translation: the name of an item in marks (-iron helm-, xiron helmx,
  /// (pig tail sock)), a text that is split by the dictionary, a translation from the internet.
  /// Returns the text without the trailing 0.
  fn translate_screen(&self, func: &str, key: &[u8]) -> Option<Vec<u8>> {
    let auto = CONFIG.settings.auto_translate;
    // translate_internal = false: the game builds many texts from pieces ("Proficient" + " " + "Carpenter"),
    // the dictionary has the pieces, but the screen hooks only see the final text
    let split = !CONFIG.settings.translate_internal && (CONFIG.settings.fragments_in_boxes || func.starts_with("addst"));
    if !auto && !split {
      return None;
    }
    if let Some((before, name, after)) = crate::autotr::peel(key, |name| self.find(name).is_some()) {
      let mut out = before.to_vec();
      out.extend_from_slice(&self.translate_text(name, true, auto, split)?);
      out.extend_from_slice(after);
      return Some(out);
    }
    self.translate_text(key, false, auto, split)
  }

  fn translate_text(&self, text: &[u8], item: bool, auto: bool, split: bool) -> Option<Vec<u8>> {
    if item {
      // the name without the marks: it was not looked up yet
      if let Some(found) = self.find(text) {
        return Some(strip_nul(found.clone()));
      }
      if let Some(translated) = self.templates.translate_cached(text, &|slot| self.resolve(slot, 1)) {
        return Some(translated);
      }
    }
    if auto {
      if let Some(found) = auto_get(text) {
        return Some(strip_nul(found));
      }
    }
    if split {
      if let Some(found) = self.translate_fragments_cached(text, auto) {
        return Some(found);
      }
    }
    // nothing was found: the text goes to the queue of the internet translator (it never waits)
    // and is translated when it is drawn the next time
    if auto {
      if item {
        crate::autotr::request_item(text);
      } else {
        crate::autotr::request(text);
      }
    }
    None
  }

  fn translate_fragments_cached(&self, key: &[u8], auto: bool) -> Option<Vec<u8>> {
    if let Ok(mut guard) = FRAGMENT_CACHE.lock() {
      let cache = guard.get_or_insert_with(HashMap::new);
      if let Some(found) = cache.get(key) {
        return found.clone();
      }
      let (result, pending) = self.translate_fragments(key, auto);
      // a result with words that wait for the internet translator is not remembered: it will be built again
      if !pending {
        if cache.len() >= FRAGMENT_CACHE_MAX {
          cache.clear();
        }
        cache.insert(key.to_vec(), result.clone());
      }
      return result;
    }
    self.translate_fragments(key, auto).0
  }

  /// Translation by the pieces of the dictionary (dictionary.csv, then extra/*.csv). The markup tags stay as is.
  /// Returns None if no piece was found. While some real word is not in the dictionary and auto_translate is on,
  /// the whole text goes to the internet translator (the pieces of the dictionary are protected there, so the terms
  /// are kept), and the second value is true: the English word stays until the answer comes.
  fn translate_fragments(&self, key: &[u8], auto: bool) -> (Option<Vec<u8>>, bool) {
    use crate::autotr::{Part, Piece};
    let pieces = crate::autotr::split_pieces(key, |piece| self.find(piece).cloned());
    if !pieces.iter().any(|p| matches!(p, Piece::Known(..))) {
      return (None, false);
    }
    let needs_net = auto && pieces.iter().any(|p| matches!(p, Piece::Gap(gap) if crate::autotr::gap_needs_translation(gap)));
    let mut out: Vec<u8> = Vec::with_capacity(key.len() + 16);
    for piece in &pieces {
      match piece {
        Piece::Known(value) => out.extend_from_slice(value),
        Piece::Raw(bytes) | Piece::Gap(bytes) => out.extend_from_slice(bytes),
      }
    }
    if needs_net && !crate::autotr::seen(key) {
      let parts: Vec<Part> = pieces
        .into_iter()
        .map(|piece| match piece {
          Piece::Known(value) => Part::Fixed(value),
          Piece::Raw(bytes) => Part::Fixed(bytes),
          Piece::Gap(bytes) => Part::Lit(bytes),
        })
        .collect();
      crate::autotr::request_parts(key, parts);
    }
    (Some(out), needs_net)
  }

  /// dictionary.csv first, then extra/*.csv
  fn find(&self, key: &[u8]) -> Option<&Vec<u8>> {
    self.map.get(key).or_else(|| self.extra.get(key))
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
    self.map = map;
    self.extra = extra;
    self.templates = Templates::load();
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