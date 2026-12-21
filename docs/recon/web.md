# Web recon: Russian localization for Dwarf Fortress 53.17 (Steam, win64)

Date of research: 2026-11-13. Target: DF 53.17, PE timestamp 0x6AEA05A1 (= 1793721761 decimal), DFHack 53.17-r1.
Labels: VERIFIED = read in a primary source linked in the bullet. UNVERIFIED = not confirmed.
Method note: GitHub pages and raw files were read through a summarizing fetch tool, so exact quotes are paraphrases of the source. Re-check anything load-bearing against the raw URL.

Key finding in one line: dfint already supports 53.17 Steam win64 (offsets file and hook manifest entry committed 2026-11-11), and its current layout is a chainloader plus `dfhooks_dfint.dll`, designed to coexist with DFHack.

---

## 1. dfint/df-steam-hook-rs

### Release, version, license
- Latest GitHub release is tag 0.2.1, published 2025-01-23 (assets `hook_0.2.1.dll`, `hook_0.2.1.so`). Source: https://api.github.com/repos/dfint/df-steam-hook-rs/releases?per_page=5
- 0.2.0 (2025-01-23) says "Update for DF 51.* versions"; 0.1.2 (2024-03-09) says "DF 50.12 support". Same URL.
- The HTML repo page showed an empty Releases section when fetched; the API above is treated as authoritative. https://github.com/dfint/df-steam-hook-rs
- No newer hook binary exists. The hook manifest for every 53.x build points to `hook_0.2.1.dll` (see below). So 53.x support is done purely through data (offsets), not a new hook build. https://raw.githubusercontent.com/dfint/update-data/main/metadata/hook_v3.json
- Repo pushed_at 2026-11-01 (last code activity, probably dependency bumps; contents UNVERIFIED). https://api.github.com/orgs/dfint/repos?per_page=100&sort=pushed
- License: MIT (LICENSE file in repo; API reports MIT). https://github.com/dfint/df-steam-hook-rs and https://api.github.com/orgs/dfint/repos?per_page=100&sort=pushed
- README says it supports Windows and Linux builds of classic, Steam and itch.io. https://github.com/dfint/df-steam-hook-rs

### Is 53.17 Steam win64 supported? YES (data side)
- Offsets file exists: `store/offsets/53.17_steam_win64.toml`, `[metadata] version = "53.17 steam win64"`, `checksum = 0x6AEA05A1`. That equals your PE timestamp. https://raw.githubusercontent.com/dfint/update-data/main/store/offsets/53.17_steam_win64.toml
- Hook manifest entry: `53.17_steam_win64` has `df` = 1793721761 (= 0x6AEA05A1), dfhooks path `2026-11-10/dfhooks.dll`. https://raw.githubusercontent.com/dfint/update-data/main/metadata/hook_v3.json
- Offsets for 53.01 to 53.17 exist for steam/other and linux/win (68 files). Tree: https://api.github.com/repos/dfint/update-data/git/trees/main?recursive=1
- Early 53.17 breakage: users got "unable to attach hooks, Queried memory is unmapped" on 53.17 Steam win64. Cause: the offset search tool wrote addresses in a wrong format and the Windows offsets were wrong. Fixed 2026-11-11 (update-data commit "Fix 53.17 configs for windows"; search_offsets fix). So anything fetched before 2026-11-11 13:00 UTC is bad. https://github.com/dfint/installer/issues/278 , comments: https://api.github.com/repos/dfint/installer/issues/278/comments , commits: https://api.github.com/repos/dfint/update-data/commits?per_page=12
- Whether the current 53.17 offsets are correct on your exact exe: UNVERIFIED (must be tested on the PC).

### Offsets: keying and location
- Keyed by PE header TimeDateStamp on Windows (`time_date_stamp` of NT headers via the `exe` crate), CRC32 of the whole file on Linux. Compared with `[metadata] checksum` (u32) in offsets.toml. On mismatch the hook shows a message box about an unsupported version and attaches nothing. Source: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/config.rs
- Installer uses the same rule (Windows PE timestamp, Linux CRC32). https://raw.githubusercontent.com/dfint/installer/main/src/df_binary.rs
- Offsets files live in `dfint/update-data`, folder `store/offsets/`, name pattern `<ver>_<steam|classic|itchio>_<win64|linux64>.toml`.
  - Newest, 53.17 Steam win64 raw URL: https://raw.githubusercontent.com/dfint/update-data/main/store/offsets/53.17_steam_win64.toml
  - Directory listing: https://github.com/dfint/update-data/tree/main/store/offsets
  - Mirror used by the installer: base `https://dfint.github.io` with path `/update-data/...`, second mirror `https://gitverse.ru/api/repos/dfint/data-mirror/raw/branch/master`. https://raw.githubusercontent.com/dfint/installer/main/src/constants.rs
- Offsets file contents for 53.17 steam win64 (RVA-style numbers): `string_copy_n=0x70F00, string_append_n=0x71040, std_string_ctor=0x69820, addst=0xAF3400, addst_top=0xAF34E0, addst_flag=0xAF3310, standardstringentry=0xC513F0, simplify_string=0x5463C0, upper_case_string=0x546700, lower_case_string=0x546560, capitalize_string_words=0x5468A0, capitalize_string_first_word=0x546B30`. Same URL as above.
- Optional keys in the Rust parser: `utf_input`, and a `[symbols]` table used on Linux. https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/config.rs

### How it works: hooked functions
Source: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/hooks.rs
- Hooks (Windows: by offset; a few use "bypass"): `string_copy_n`, `string_append_n`, `std_string_ctor`, `std_string_append`, `std_string_assign`, `addst`, `addst_top`, `addst_flag`, `standardstringentry`, `simplify_string`, `upper_case_string`, `lower_case_string`, `capitalize_string_words`, `capitalize_string_first_word`.
- Translation: for the string functions and the `addst*` family, the source bytes are looked up in an in-memory `HashMap<bytes, bytes>` (the dictionary); on a hit the translated pointer is passed to the original function, else the original arguments pass through. Lookups on copy/append/ctor only happen when size > 1.
- Search/text entry: `standardstringentry` maps incoming UTF-32 key values above 122 through `encoding.toml [maps.utf]` to single bytes and pushes them into the entry string. `simplify_string` / case functions are hooked so Cyrillic casing follows the encoding maps.
- Hook groups can be toggled (`enable_translation`, `enable_search`, `enable_all`, `disable_*`); `attach_all()` honours `settings.enable_translation` and `settings.enable_search`.
- It does NOT render Unicode or TTF: strings are translated to single-byte codepage text (cp866 for Russian) and drawn by the stock tileset font.

### Entry points and loading
Source: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/lib.rs
- The DLL exports `attach`/`detach` as static-init constructor/destructor (run at library load/unload) and `super_secret_dfint_sign` (returns 69). It exports NO `dfhooks_*` functions and no `dfhooks_priority`, so it works only through being loaded (constructor), not through the dfhooks callback API.
- On attach: sets `RUST_BACKTRACE=1`, deletes the old log file, starts file logging, checks that config `metadata.name == "dfint localization hook"` (else message box "Unable to find config file..."), logs checksum / offsets version / hook version / dictionary size, calls `hooks::attach_all()`, then `watchdog::install()` if `settings.watchdog`.

### Config files and formats (all relative to the game folder)
Source for paths: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/constants.rs
- `./dfint-data/config.toml` (TOML). Content (raw: https://raw.githubusercontent.com/dfint/update-data/main/store/config.toml):
  ```
  [metadata] name = "dfint localization hook"
  [settings] log_level = 0   # trace 0, debug 1, info 2, error 4
             log_file = "./dfint-data/dfint-log.log"
             enable_search = true
             enable_translation = true
             watchdog = true
  ```
- `./dfint-data/offsets.toml` (TOML, `[metadata] name/version/checksum`, `[offsets]` hex numbers). Example above.
- `./dfint-data/dictionary.csv`. Parsed as RAW BYTES with the regex `(?-u)"(.+)","(.+)"` per line; no CSV library, no header handling (a leading `---` line simply does not match and is skipped); doubled quotes are collapsed; a 0 byte is appended to every value; stored in a `HashMap<Vec<u8>,Vec<u8>>`. The file therefore has to be already in the target single-byte encoding (cp866 for Russian). Source: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/dictionary.rs . Real file begins with `---` then lines such as `"Throw ","<cp866 bytes>"`: https://raw.githubusercontent.com/dfint/autobuild/main/translation_build/csv/Russian/dfint_dictionary.csv
- `./dfint-data/encoding.toml` (TOML): `[metadata] encoding="cp866"` and `[maps.capitalize]`, `[maps.lowercast]`, `[maps.simplify]`, `[maps.uppercase]`, `[maps.lowercase]`, `[maps.utf]` (UTF-16 code point to byte, e.g. 37072 = 128 for the letter A). Keys accept `"a:b"`, `"a|b|c"`, `"a"`. Missing or broken file falls back to identity maps and search/entry hooks are not attached (`parsed:false`). Sources: https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/encoding.rs , https://raw.githubusercontent.com/dfint/update-data/main/store/encodings/cp866.toml
- Log: `./dfint-data/dfint-log.log`.

### Install layout
- README (manual): `dfint_hook.dll` is copied to `dfhooks.dll` in the game folder; plus `data/art/curses_640x300.png`, `dfint-data/{encoding,offsets,config}.toml`, `dfint-data/dictionary.csv`. https://github.com/dfint/df-steam-hook-rs (README section "Install layout")
- That README layout is OUTDATED relative to the installer. The current installer (0.7.0, 2026-11-01) uses a chainloader layout: https://raw.githubusercontent.com/dfint/installer/main/src/df_binary.rs
  - `<game>/dfhooks.dll` = DFHack's dfhooks chainloader (copy from update-data `store/libs/dfhooks/<date>/dfhooks.dll`; Linux `libdfhooks.so`)
  - `<game>/dfhooks_dfint.dll` = the hook (`hook_0.2.1.dll` saved under this name; Linux `libdfhooks_dfint.so`)
  - `<game>/dfint-data/{config.toml, offsets.toml, dictionary.csv, encoding.toml}`
  - `<game>/data/art/curses_640x300.png` = the font
  Constants: https://raw.githubusercontent.com/dfint/installer/main/src/constants.rs
- Installer download logic (files per manifest entry: lib, config, offsets, dfhooks; dict: csv, font, encoding): https://raw.githubusercontent.com/dfint/installer/main/src/logic.rs
- Installer README states it works with DFHack 50.13-r2 and newer since installer 0.2.0, with the warning that DFHack and mods depend on untranslated text so translated text can cause hard-to-spot problems. https://raw.githubusercontent.com/dfint/installer/main/README.md
- Manifests: https://raw.githubusercontent.com/dfint/update-data/main/metadata/hook_v3.json and https://raw.githubusercontent.com/dfint/update-data/main/metadata/dict_v3.json . The Russian dict entry: csv `/autobuild/translation_build/csv_with_objects/Russian/dfint_dictionary.csv`, font `/update-data/store/fonts/cp866r.png`, encoding `/update-data/store/encodings/cp866.toml`.
- Which exact file name DFHack's launcher expects vs dfint's `dfhooks.dll`: see question 5 (same file name, both use the same chainloader).

### Font replacement
- The hook does not change fonts at runtime. The installer overwrites `data/art/curses_640x300.png` with a bitmap font containing the target codepage glyphs (for Russian `store/fonts/cp866r.png`; uninstall writes the embedded original font back). https://raw.githubusercontent.com/dfint/installer/main/src/constants.rs , https://raw.githubusercontent.com/dfint/update-data/main/metadata/dict_v3.json . Font files: https://github.com/dfint/update-data/tree/main/store/fonts
- Exact pixel layout of the 16x16 tileset (CP437 slots reused for Cyrillic): UNVERIFIED (not read).

### Runtime toggle / hotkey in current code
- Yes, one: Left Ctrl + F2 toggles hooks off/on (`hooks::disable_all()` / `hooks::enable_all()`), polled every 150 ms in a background thread through the `device_query` crate; only `LControl` is checked. Active only if `settings.watchdog = true` (default true in config.toml). https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/watchdog.rs
- No dictionary-reload hotkey in the Rust version (the old C++ hook had Ctrl+F2 reload). Same source.
- Note: the toggle disables hooks globally (translation and search), not just the `enable_translation` flag.

---

## 2. Archived dfint/df-steam-hook (C++)

- Archived by the owner on 2024-05-20; README says development is discontinued and points to the installer for DF 50.12+. https://github.com/dfint/df-steam-hook
- License: MIT (LICENSE.md). https://github.com/dfint/df-steam-hook
- Hotkeys per README: Ctrl+F2 reload dictionary CSV, Ctrl+F3 translation off, Ctrl+F4 translation on. https://raw.githubusercontent.com/dfint/df-steam-hook/HEAD/README.md
- Implementation of the toggle: `src/hook/watchdog.hpp`. A detached `std::thread` (`WatchKeyboard()` / `Keypress`) polls Win32 `GetAsyncKeyState` for `VK_CONTROL` combined with `VK_F2` / `VK_F3` / `VK_F4` every 50 ms and yields an `Action` (a `std::experimental::generator`). F3 (`TRANSLATE_OFF`) sets `Config::Setting::enable_translation = false`, F4 (`TRANSLATE_ON`) sets it to true, F2 (`DICTIONARY_RELOAD`) calls `Dictionary::GetSingleton()->Clear()` then `LoadCsv(...)`. No edge detection, so holding repeats. The hooks stay installed; only the flag is flipped. https://raw.githubusercontent.com/dfint/df-steam-hook/HEAD/src/hook/watchdog.hpp
- What reads the `enable_translation` flag in `hooks.cpp`: UNVERIFIED (not read).
- Install layout of that version: extract `dfint-steam-hook-*.zip` into the game folder, run `dfint_launcher.exe`; data folder `dfint_data` (underscore) with an `offset` directory; font `data/art/curses_640x300.png`. https://raw.githubusercontent.com/dfint/df-steam-hook/HEAD/README.md
- Source tree (for reference): https://api.github.com/repos/dfint/df-steam-hook/git/trees/HEAD?recursive=1

---

## 3. dfint/changetext-py

- Description: "A module which enhances Russian translation of Dwarf Fortress." Python package `changetext`, version 0.1.0, requires Python >= 3.12, dependency `pymorphy3` (>=2.0.4, <3.0). https://raw.githubusercontent.com/dfint/changetext-py/HEAD/pyproject.toml
- Status: README carries a "Warning: Legacy!" badge; repo is NOT archived (org listing shows `archived:false`), recent commits are only dependabot bumps (latest 2026-11-01). License MIT. https://github.com/dfint/changetext-py , https://api.github.com/repos/dfint/changetext-py/commits?per_page=5 , https://api.github.com/orgs/dfint/repos?per_page=100&sort=pushed
- What it does for grammar: `change_text(text)` runs a pipeline: `preliminary_changes.incremental_changes`, then `corr_contextual` (contextual corrections), then `final_changes.exclusive_changes`. `outer_change_text` wraps it with a UTF-16 codec decorator and logging. Other modules: `whole_phrases`, `tag_correction`, `open_brackets`, `replaced_parts`, `corrector`. https://raw.githubusercontent.com/dfint/changetext-py/HEAD/changetext/changetext.py , tree: https://api.github.com/repos/dfint/changetext-py/git/trees/HEAD?recursive=1
- How it is plugged into the hook: NOT FOUND. The current Rust hook has no Python or changetext call (dictionary lookup is a plain byte HashMap, no external calls). https://raw.githubusercontent.com/dfint/df-steam-hook-rs/main/src/dictionary.rs . The pymorphy mention in the changetext-py page topics suggests offline/post-processing use, but how or where it is invoked: UNVERIFIED. The Rust hook only does exact-string replacement, so Russian grammar (cases, gender, plurals) is not handled at runtime by the shipped hook.
- The other Python tools that might use it, `dfint/df-translation-toolkit` (MIT) and `dfint/dfint64_patch` (MIT, "Text patcher for the x64 version of the DF game"), were NOT read. https://github.com/dfint/df-translation-toolkit , https://github.com/dfint/dfint64_patch (both UNVERIFIED as to changetext use).

---

## 4. English source strings for the Steam version

- Source of truth is Transifex, org `dwarf-fortress-translation`, project `dwarf-fortress-steam` (source language en; created 2022-12-06; Russian 100% on the page snapshot; page describes it as the DF 50.* localization). https://explore.transifex.com/dwarf-fortress-translation/dwarf-fortress-steam/
- Transifex resources (from `.tx/config`): project `dwarf-fortress-steam` has resources `hardcoded_steam`, `objects`, `text_set`, `lua`. Project `dwarf-fortress` (classic) has `hardcoded`, `raw-objects`, `speech`, `text`, `uncompressed`. https://raw.githubusercontent.com/dfint/translations-backup/main/.tx/config
- Hardcoded exe strings for Steam = resource `hardcoded_steam`, backed up twice a day on GitHub as gettext PO files: `translations/dwarf-fortress-steam/hardcoded_steam/<lang>.po` (e.g. `ru.po`). Directory: https://github.com/dfint/translations-backup/tree/main/translations/dwarf-fortress-steam/hardcoded_steam . Russian file: https://raw.githubusercontent.com/dfint/translations-backup/main/translations/dwarf-fortress-steam/hardcoded_steam/ru.po
- Format: PO with `msgid` = English source and `msgstr` = Russian, e.g. `msgid "Throw "` / `msgstr "Бросить "` (fragments with trailing spaces are intended, they are concatenated by the game). The `ru.po` file is about 1.8 MB (text of the page was 1,833,290 characters), so it includes more than hardcoded strings or is long; header lists translators 2022 onward. Same URL.
- A pure English source file `en.po` is declared in `.tx/config` as `source_file`, but the URL `.../hardcoded_steam/en.po` returned 404 when fetched. No `.pot` file was found in the tree (checked first 100000 characters of the listing; the tail was not read). So English strings must be taken as the `msgid` side of any `<lang>.po` or from the CSV key column. https://api.github.com/repos/dfint/translations-backup/git/trees/main?recursive=1
- Built dictionaries: repo `dfint/autobuild`, folder `translation_build/`:
  - `csv/<Language>/dfint_dictionary.csv` = hardcoded (exe) strings only
  - `csv_with_objects/` = hardcoded + lua + objects
  - `csv_objects/`, `csv_lua/` = single resources
  Russian: https://raw.githubusercontent.com/dfint/autobuild/main/translation_build/csv/Russian/dfint_dictionary.csv and `.../csv_with_objects/Russian/dfint_dictionary.csv` . README: https://raw.githubusercontent.com/dfint/autobuild/main/README.md
  - Format: line 1 `---`, then `"English","Translation"` per line; the translation column is in the target single-byte codepage (cp866 for Russian; my fetch showed it as garbled bytes). The English column is plain ASCII keys. The README notes some languages are set to utf-8 in `config.yaml` "for automation purposes" even though the hook does not support utf-8. Tree: https://api.github.com/repos/dfint/autobuild/git/trees/main?recursive=1
- `dfint/update-data` `store/csv/en.csv` exists but was empty. https://raw.githubusercontent.com/dfint/update-data/main/store/csv/en.csv
- License: `dfint/translations-backup`, `dfint/autobuild`, `dfint/update-data` report no license (API license null). Terms of the translated content itself: UNVERIFIED (Transifex project terms not read). https://api.github.com/orgs/dfint/repos?per_page=100&sort=pushed
- Is there a 53.x-specific list? NOT CONFIRMED. The `hardcoded_steam` resource is not versioned by game version in the repo, and the Transifex page speaks of "50.*". The CSV is a single rolling file keyed by English string. Whether it covers strings new in 53.x (for example the audio/music strings of 53.17): UNVERIFIED. Extraction tooling: https://github.com/dfint/df-translation-toolkit (MIT), https://github.com/dfint/df-translation-library (MIT, Zig reimplementation, "partial") , https://github.com/dfint/search_offsets (MIT).
- Not found: repos named `dfint/translations-backup` containing a Steam `.pot`, or `dfint/dfint-data`. `dfint-data` is only the on-disk folder name, not a repo.

---

## 5. DFHack dfhooks chainloader in 53.x

### Source files
- Chainloader repo (MIT): https://github.com/DFHack/dfhooks . Files: `ChainLoader.cpp/.h`, `LibWrapper.cpp/.h`, `dfhooks.cpp`, `CMakeLists.txt`, `README.md`. Tree: https://api.github.com/repos/DFHack/dfhooks/git/trees/main?recursive=1
  - Chainloader (discovery): https://raw.githubusercontent.com/DFHack/dfhooks/main/ChainLoader.cpp
  - Library wrapper (loading, symbols): https://raw.githubusercontent.com/DFHack/dfhooks/main/LibWrapper.cpp
  - Exported API: https://raw.githubusercontent.com/DFHack/dfhooks/main/dfhooks.cpp
  - README: https://raw.githubusercontent.com/DFHack/dfhooks/main/README.md
- Only release is `v1` (2024-05-03, `dfhooks.dll` 44,032 bytes). https://api.github.com/repos/DFHack/dfhooks/releases?per_page=5 . dfint ships newer own builds of `dfhooks.dll` (`store/libs/dfhooks/2026-05-22/`, `2026-11-10/`; commit "Update dfhooks.dll for DF 53.17 win64" on 2026-11-11). Why a 53.17-specific rebuild was needed: UNVERIFIED. https://api.github.com/repos/dfint/update-data/commits?per_page=12
- `.ini` indirection was added on 2026-03-14 ("add support for indirection via .ini files"), refined 2026-03-16 ("Further improvements on redirection loading"); last commit 2026-07-06. https://api.github.com/repos/DFHack/dfhooks/commits?per_page=10 . So the v1 release binary (2024) predates the .ini feature; the `.ini` logic needs the newer build that DFHack Steam ships.

### How "Dwarf Fortress.exe" finds dfhooks.dll
- DF itself contains a shim (from g_src) that loads a library named "dfhooks" from the root DF game directory. Seen only via a search-result quote of the DFHack hooks description, not read in the g_src source. https://awesome.ecosyste.ms/projects/github.com%2Fdfhack%2Fhooks . The exact Windows load call (import vs LoadLibrary) is UNVERIFIED. The chainloader README confirms the contract is the "defacto" API of g_src. https://raw.githubusercontent.com/DFHack/dfhooks/main/README.md
- When DFHack is a separate Steam app (own folder `steamapps/common/DFHack`), the DFHack Steam launcher (`launchdf`) injects it by writing files into the DF folder. Source: https://raw.githubusercontent.com/DFHack/dfhack/develop/package/launchdf.cpp . Behavior (only when DF folder != DFHack folder):
  - copies `dfhooks.dll` (Linux `libdfhooks.so`) from the DFHack folder into the DF game folder, only if the source is newer (`copy_options::update_existing`);
  - writes `dfhooks_dfhack.ini` into the DF folder, whose single line is the path to `<DFHack folder>/hack/dfhooks_dfhack.dll`; rewritten only if the first line differs;
  - on copy failure shows an error and exits;
  - detects old stranded manual installs in the DF folder (`hack`, `stonesense`, `dfhack-run.exe`, `lua53.dll`, ...) and asks to delete.
  - It starts DF via `steam.exe -applaunch 975370` (DF appid 975370; DFHack appid 2346660) or, outside Steam, `CreateProcessW("Dwarf Fortress.exe")` from the current directory.
- Introduced in DFHack 53.11-r3: "Steam launcher: Switch to injection strategy, allowing Dwarf Fortress and DFHack to be installed in disparate locations"; DFHack must be launched from its own Steam app at least once to install itself into the DF folder. https://github.com/DFHack/dfhack/releases/tag/53.11-r3
- Note on your file: the code reads as writing a full path, while your PC has the relative line `hack/dfhooks_dfhack.dll`. Both work: `LibWrapper` calls `std::filesystem::canonical(path)` which resolves a relative path against the process working directory (the DF game folder, if started normally). Full path vs relative and which DFHack version wrote yours: UNVERIFIED (the code I read is the `develop` branch, not necessarily tag 53.17-r1). If DF is launched with a different working directory, the relative line would fail silently.

### How dfhooks.dll discovers additional libraries
Source: https://raw.githubusercontent.com/DFHack/dfhooks/main/ChainLoader.cpp
- Scans only the current working directory (`directory_iterator{"."}`), non-recursive. In practice the game folder.
- For each entry: file stem must start with `dfhooks_` (Windows) or `libdfhooks_` (Linux); extension `.ini` is handled as indirection; otherwise extension must be `.dll` (or `.so`). Case-sensitive. (Chainloader README also lists macOS `libdfhooks_{name}.dylib`.)
- `.ini` rule: read only the FIRST line of the file; non-empty line is treated as a library path and loaded. Relative paths are passed through unresolved by the chainloader; `LibWrapper` makes them canonical (must exist; on Windows adds the parent dir with `AddDllDirectory` and loads with `LOAD_LIBRARY_SEARCH_DEFAULT_DIRS`). If both `dfhooks_x.ini` and `dfhooks_x.dll` exist, both are loaded. Empty or missing target: silently skipped; a missing file for `canonical` throws an uncaught exception per the code reading (potential crash). https://raw.githubusercontent.com/DFHack/dfhooks/main/LibWrapper.cpp
- Loaded libraries are sorted by exported `int32_t dfhooks_priority` (default 0). Highest first for init/update/prerender/sdl_loop; reverse order for shutdown. `dfhooks_sdl_event` and `dfhooks_ncurses_key` stop at the first library that returns true. DFHack exports priority 100. https://raw.githubusercontent.com/DFHack/dfhooks/main/dfhooks.cpp , https://raw.githubusercontent.com/DFHack/dfhack/develop/library/Hooks.cpp
  - Note: README text says "lower values called first" while the code comparator `lhs->priority < rhs->priority` in a max-heap pops HIGHEST first. Code and README disagree (README at https://raw.githubusercontent.com/DFHack/dfhooks/main/README.md). Treat the code reading as probable, but this is UNVERIFIED by test. It only matters for ordering vs DFHack.
- Where third-party files must go: the DF game folder (next to `Dwarf Fortress.exe` and `dfhooks.dll`), e.g. `dfhooks_<name>.dll` or `dfhooks_<name>.ini`. This is exactly what dfint does with `dfhooks_dfint.dll`. https://raw.githubusercontent.com/dfint/installer/main/src/df_binary.rs . A `.ini` alone with a path elsewhere also works.

### Exported functions a hooked library may implement
Source: https://raw.githubusercontent.com/DFHack/dfhooks/main/LibWrapper.cpp and https://raw.githubusercontent.com/DFHack/dfhooks/main/dfhooks.cpp
- All optional (missing symbols are null, no error): `dfhooks_init()`, `dfhooks_shutdown()`, `dfhooks_update()` (simulation thread), `dfhooks_prerender()` (simulation thread, before macro overlay), `dfhooks_sdl_event(SDL_Event*) -> bool` (main thread, true = consumed), `dfhooks_sdl_loop()` (main thread, after mouse state set, before screen buffer render), `dfhooks_ncurses_key(int) -> bool`.
- Data export: `dfhooks_priority` (`int32_t`).
- New in the chainloader: optional `dfhooks_preinit(std::filesystem::path)`, called with the library file path at load time (DFHack uses it to learn its base path, which is how it became relocatable). https://raw.githubusercontent.com/DFHack/dfhack/develop/library/Hooks.cpp
- A chained library whose `dfhooks_init` is the host's own is closed to prevent recursion.
- dfint's hook uses none of these; it acts in a static constructor at load (see question 1). That is sufficient because the chainloader loads it at `dfhooks_init` time, early on the main thread. The exact timing relative to `SDL.dll` load and DF's own init: UNVERIFIED.

---

## 6. Official localization / Unicode / TTF in DF 53.x

- No mention of translation, localization, TrueType or font support found in the 53.01 to 53.17 release notes. Only Unicode-adjacent item (53.11, 2026-03-04): "Changed filesystem for certain setups to support UTF-8 strings", plus "Fixed crash issue with error-logging for certain modded languages". Source: Bay12 release notes https://www.bay12games.com/dwarves/index.html (notes read for 53.17 back to 53.01; text beyond the first 100000 characters not read, which covers earlier releases, UNVERIFIED for those).
- Steam news feed for app 975370 (last 10 items 53.10 to 53.17, 2026-01-12 to 2026-11-09): same single UTF-8 hit, no localization or font announcement. 53.17 (2026-11-09) headline is audio in fortress mode. https://store.steampowered.com/feeds/news/app/975370/?count=30
- Bay12 development page ("Upcoming Development", last updated 2025-12-18) mentions no localization, translation, Unicode or TTF plans. https://www.bay12games.com/dwarves/dev.html
- Conclusion: still no official localization or TTF/Unicode text rendering in 53.17 as far as the sources above show (negative finding from release notes and news; not a statement from the developer). Hence dfint's single-byte codepage plus bitmap-font approach remains the working architecture.

---

## 7. dfint / text-hook conflicts with DFHack in 53.x

- dfint/installer issue #236, "0.6.3 destroy DF hack 53.14-r2" (opened 2026-06-15, closed 2026-06-16). Updating the hook through the installer broke DFHack 53.14-r2 so DF would not start. Cause given by the dfint maintainer: DFHack had updated the library that lets both run together (the dfhooks chainloader) and the installer overwrote it with an older version. Fix deployed 2026-06-16; reporter says the installer now updates automatically at start and both work. Matches the dated `store/libs/dfhooks/2026-05-22` folder. https://github.com/dfint/installer/issues/236 , comments: https://api.github.com/repos/dfint/installer/issues/236/comments
- Lesson for architecture: whoever writes `dfhooks.dll` in the game folder must not downgrade it (DFHack's launcher only overwrites with a newer copy via `update_existing`; dfint's installer replaces by checksum). Two writers of the same `dfhooks.dll` is the known conflict surface. launchdf: https://raw.githubusercontent.com/DFHack/dfhack/develop/package/launchdf.cpp
- dfint/installer #278 and dfint/df-steam-hook-rs #158 (53.17 Steam win64, "unable to attach hooks, Queried memory is unmapped"): reporter had tried disabling DFHack; actual cause was wrong offsets, not DFHack. Fixed 2026-11-11. https://github.com/dfint/installer/issues/278 , https://github.com/dfint/df-steam-hook-rs/issues/158
- Older compatibility statement: DFHack 50.13-r2 notes that DFHack and the translation project can run at the same time, and the installer README says it works with DFHack 50.13-r2+. https://newreleases.io/project/github/DFHack/dfhack/release/50.13-r2 (secondary mirror of the DFHack release), https://raw.githubusercontent.com/dfint/installer/main/README.md
- Functional (not crash) conflict: DFHack and its scripts compare against untranslated English text; with translation enabled they receive translated strings. https://raw.githubusercontent.com/dfint/installer/main/README.md
- No report found of dfint vs DFHack breakage specific to 53.17-r1 beyond the above. Searched GitHub issue search for `DFHack` in `dfint/installer` and `dfint/df-steam-hook-rs` (3 hits total). Steam forums, Reddit, Bay12 forums were not searched in depth: UNVERIFIED for those. Whether the 2026-11-10 `dfhooks.dll` is compatible with DFHack 53.17-r1's `.ini` indirection on a Steam-installed-separately DFHack: UNVERIFIED (needs testing on the PC).

---

## Open items for the project (all UNVERIFIED, test on the PC)
- Does the dfint 53.17 offsets set work on exe SHA256 3436F055...D7B16 (the fix landed 2026-11-11).
- Whether dfint's installer, when run on a PC where DFHack already placed `dfhooks.dll` and `dfhooks_dfhack.ini`, leaves them intact and adds only `dfhooks_dfint.dll`.
- Relative vs absolute path in `dfhooks_dfhack.ini` and whether dfint's chainloader build (2026-11-10) supports `.ini` indirection (the DFHack build clearly does, from 2026-03).
- Chainloader priority order (README vs code disagree).
- Any 53.x-specific English string list (none found; rolling `hardcoded_steam` resource only).
