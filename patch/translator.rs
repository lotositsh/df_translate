//! translate_internal = false: the translation engine of 2 (screen_text.rs, screen_names.rs)
//! with the data from dfint-data/screen. Input and output are in the game encoding.
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};

#[path = "screen_names.rs"]
mod names;
#[path = "screen_text.rs"]
mod text;

const PATH_SCREEN: &str = "./dfint-data/screen";
// the game asks for the same lines every frame: results are kept, "not translated" too
const MAX_CACHE: usize = 50_000;
// a line with English left is read again after new internet translations, but not more often than this
const RETRY: Duration = Duration::from_secs(3);
// parsing longer than this is written to the log
const SLOW_MS: u128 = 100;
/// Grows with every new internet translation (dictionary.rs, auto_put)
pub static NEWS: AtomicU64 = AtomicU64::new(0);

type Entry = (Option<Vec<u8>>, u64, Instant);

pub struct Translator {
  inner: Mutex<(text::Translator, HashMap<Vec<u8>, Entry>)>,
}

/// All *.tsv of one subfolder in the order of their names, as one text
fn read_dir(sub: &str) -> String {
  let path = format!("{PATH_SCREEN}/{sub}");
  let mut files: Vec<std::path::PathBuf> = match std::fs::read_dir(&path) {
    Ok(dir) => dir
      .filter_map(|e| e.ok())
      .map(|e| e.path())
      .filter(|p| p.extension().map_or(false, |x| x.eq_ignore_ascii_case("tsv")))
      .collect(),
    Err(err) => {
      log::error!("unable to read {path}: {err}");
      return String::new();
    }
  };
  files.sort();
  let mut out = String::new();
  for file in files {
    match std::fs::read_to_string(&file) {
      Ok(text) => {
        out.push_str(text.trim_start_matches('\u{feff}'));
        out.push('\n');
      }
      Err(err) => log::warn!("{}: {err}", file.display()),
    }
  }
  out
}

impl Translator {
  pub fn load() -> Self {
    let mut tr = text::Translator::default();
    let mut errors = tr.load_dict(&read_dir("dict"));
    errors.extend(tr.load_lexicon(&read_dir("lexicon")));
    errors.extend(tr.load_patterns(&read_dir("patterns")));
    errors.extend(tr.names.load(&read_dir("names")));
    for error in errors.iter().take(50) {
      log::warn!("screen: {error}");
    }
    Self { inner: Mutex::new((tr, HashMap::new())) }
  }

  /// Returns the translation without the trailing 0
  pub fn translate(&self, key: &[u8]) -> Option<Vec<u8>> {
    let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
    let (tr, cache) = &mut *guard;
    let news = NEWS.load(Ordering::Relaxed);
    if let Some((found, seen, at)) = cache.get(key) {
      let complete = found.as_ref().map_or(false, |line| crate::dictionary::english_words(line).is_empty());
      if complete || *seen == news || at.elapsed() < RETRY {
        return found.clone();
      }
    }
    let started = Instant::now();
    let result = tr.translate(key).map(|t| {
      let mut bytes = t.bytes;
      if bytes.last() == Some(&0) {
        bytes.pop();
      }
      bytes
    });
    let ms = started.elapsed().as_millis();
    if ms >= SLOW_MS {
      let head = crate::dictionary::game_to_utf8(&key[..key.len().min(80)]);
      log::warn!("SLOW {ms} ms len={} translated={} {head:?}", key.len(), result.is_some());
    }
    if cache.len() >= MAX_CACHE {
      cache.clear();
    }
    cache.insert(key.to_vec(), (result.clone(), news, Instant::now()));
    result
  }
}