#[allow(unused_imports)]
use anyhow::{anyhow, Context, Result};
use std::path::Path;

use crate::{
  constants::{PATH_CONFIG, PATH_EXE, PATH_OFFSETS},
  encoding::Encoding,
  utils,
};

#[static_init::dynamic]
pub static CONFIG: Config = Config::new();

#[allow(dead_code)]
pub struct Config {
  pub metadata: ConfigMetadata,
  pub settings: Settings,
  pub offset_metadata: OffsetsMetadata,
  pub offset: Option<OffsetsValues>,
  pub symbol: Option<SymbolsValues>,
  pub hook_version: String,
  pub encoding: Encoding,
}

#[derive(Deserialize)]
pub struct MainConfig {
  pub metadata: ConfigMetadata,
  pub settings: Settings,
}

#[derive(Deserialize)]
pub struct ConfigMetadata {
  pub name: String,
}

#[derive(Deserialize)]
pub struct Settings {
  pub log_level: usize,
  pub log_file: String,
  pub enable_search: bool,
  pub enable_translation: bool,
  pub watchdog: bool,
  // true - dictionary.csv works in all hooks (also when the game builds its strings: this can put Russian text into saves);
  // false - translation only when text is drawn on the screen (addst*), saves stay English
  #[serde(default = "default_true")]
  pub translate_internal: bool,
  // true - texts without a translation are translated through the internet in the background (see autotr.rs)
  #[serde(default)]
  pub auto_translate: bool,
  // true - in long texts (text boxes) the text is also split into pieces of dictionary.csv when the whole text is not found
  #[serde(default = "default_true")]
  pub fragments_in_boxes: bool,
  // address of a LibreTranslate server, for example "http://10.8.0.1:5000"; empty - the free Google address is used
  #[serde(default)]
  pub translate_url: String,
  // api key of the LibreTranslate server (leave empty if the server does not need it)
  #[serde(default)]
  pub translate_key: String,
  // true - the text is cleaned before the search and before the translation: spaces, commas, periods, ! ? : ; at the beginning
  // and at the end are cut off (and put back afterwards), the case of letters does not matter. false - the whole text as it is
  #[serde(default = "default_true")]
  pub normalize_text: bool,
  // true - words with special characters (names with accented letters of the game font, characters of special_chars)
  // are not sent to the translator and stay as they are
  #[serde(default = "default_true")]
  pub skip_special_names: bool,
  // extra characters that make a word "special" (see skip_special_names), for example "_#@"
  #[serde(default)]
  pub special_chars: String,
  // how many texts are translated at the same time (a server of your own; for Google always 1)
  #[serde(default = "default_threads")]
  pub translate_threads: usize,
  // how many texts go to a LibreTranslate server in one request (1 - one by one)
  #[serde(default = "default_batch")]
  pub translate_batch: usize,
  // a text box that has no translation yet waits for it up to this many milliseconds (0 - do not wait)
  #[serde(default = "default_box_wait")]
  pub box_wait_ms: u64,
}

fn default_true() -> bool {
  true
}

fn default_threads() -> usize {
  3
}

fn default_batch() -> usize {
  4
}

fn default_box_wait() -> u64 {
  400
}

#[derive(Deserialize)]
pub struct Offsets {
  pub metadata: OffsetsMetadata,
  pub offsets: Option<OffsetsValues>,
  pub symbols: Option<SymbolsValues>,
}

#[derive(Deserialize)]
pub struct OffsetsMetadata {
  pub name: String,
  pub version: String,
  pub checksum: u32,
}

#[allow(dead_code)]
#[derive(Deserialize)]
pub struct OffsetsValues {
  pub string_copy_n: Option<usize>,
  pub string_append_n: Option<usize>,
  pub std_string_ctor: Option<usize>,
  pub addst: Option<usize>,
  pub addst_top: Option<usize>,
  pub addst_flag: Option<usize>,
  pub text_box_set: Option<usize>,
  pub markup_box_set: Option<usize>,
  pub standardstringentry: Option<usize>,
  pub simplify_string: Option<usize>,
  pub upper_case_string: Option<usize>,
  pub lower_case_string: Option<usize>,
  pub capitalize_string_words: Option<usize>,
  pub capitalize_string_first_word: Option<usize>,
  pub utf_input: Option<usize>,
}

#[allow(dead_code)]
#[derive(Deserialize)]
pub struct SymbolsValues {
  pub addst: Option<Vec<String>>,
  pub addst_top: Option<Vec<String>>,
  pub addst_flag: Option<Vec<String>>,
  pub standardstringentry: Option<Vec<String>>,
  pub simplify_string: Option<Vec<String>>,
  pub upper_case_string: Option<Vec<String>>,
  pub lower_case_string: Option<Vec<String>>,
  pub capitalize_string_words: Option<Vec<String>>,
  pub capitalize_string_first_word: Option<Vec<String>>,
  pub std_string_append: Option<Vec<String>>,
  pub std_string_assign: Option<Vec<String>>,
  pub enabler: Option<Vec<String>>,
}

impl Config {
  pub fn new() -> Self {
    let checksum = Self::checksum(PATH_EXE).unwrap_or(0);
    let main_config = Self::parse_toml::<MainConfig>(PATH_CONFIG).unwrap();
    let encoding = Encoding::new();
    let hook_version = match option_env!("HOOK_VERSION") {
      Some(version) => String::from(version),
      None => String::from("not-defined"),
    };

    let (offset_metadata, offset, symbol) = match Self::parse_toml::<Offsets>(PATH_OFFSETS) {
      Ok(o) if o.metadata.checksum == checksum => (o.metadata, o.offsets, o.symbols),
      _ => {
        utils::message_box(
          "dfint hook error",
          format!("This DF version is not supported.\nDF checksum: 0x{:x}", checksum).as_str(),
          utils::MessageIconType::Error,
        );
        (
          OffsetsMetadata {
            name: String::from("not found"),
            version: String::from("not found"),
            checksum,
          },
          None,
          None,
        )
      }
    };

    Self {
      metadata: main_config.metadata,
      settings: main_config.settings,
      offset_metadata,
      offset,
      symbol,
      hook_version,
      encoding,
    }
  }

  #[cfg(target_os = "windows")]
  fn checksum(path: &str) -> Result<u32> {
    use exe::{VecPE, PE};
    let pefile = VecPE::from_disk_file(Path::new(path))?;
    Ok(pefile.get_nt_headers_64()?.file_header.time_date_stamp)
  }

  #[cfg(target_os = "linux")]
  fn checksum(path: &str) -> Result<u32> {
    let mut crc = checksum::crc::Crc::new(path);
    match crc.checksum() {
      Ok(checksum) => Ok(checksum.crc32),
      Err(e) => Err(anyhow!("Checksum error {:?}", e).into()),
    }
  }

  fn parse_toml<T: for<'de> serde::Deserialize<'de>>(path: &str) -> Result<T> {
    let content = std::fs::read_to_string(Path::new(path))?;
    let data: T = toml::from_str(content.as_str())?;
    Ok(data)
  }
}