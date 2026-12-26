# Dwarf Fortress  Localization

A build based on [df-steam-hook-rs](https://github.com/dfint/df-steam-hook-rs) for **Dwarf Fortress 53.17 (Steam)**.

## What's new

- fixed Cyrillic letters;
- proper names;
- added dictionaries, including template phrases with substituted names and words (`{1}`, `{2}`);
- new font.

## Important

The new font comes at a price: **it most likely will not work in ASCII mode (without a tileset).** Please use the Steam version with the regular graphics mode.

## Installation

Copy the contents of the build into the game folder (next to `Dwarf Fortress.exe`):

```
Dwarf Fortress/
  dfhooks_dfint.dll
  data/art/curses_640x300.png     font
  dfint-data/                     dictionaries and settings
```

If you use DFHack, do not overwrite its `dfhooks.dll`.

To go back to English, delete the added files and restore the original font through Steam: Properties → Installed Files → Verify integrity of game files.

## Issues

If something is still in English, set `log_level = 1` in `dfint-data/config.toml`, run the game and send `dfint-data/dfint-log.log`. The `MISS` lines in it show untranslated phrases.

## config.toml
[metadata]
name = "dfint localization hook"

[settings]
# trace - 0, debug - 1, info - 2, error - 4
log_level = 1
log_file = "./dfint-data/dfint-log.log"
enable_search = true
enable_translation = true
watchdog = true
# true - dictionary applies everywhere (as before); false - applies only when text is displayed on screen (save files remain in English)
translate_internal = false
auto_translate = true
translate_url = "http://localhost:5000/"

## ❤️ Support the Project

If you find this project useful and would like to support its development, donations are appreciated.


### Tron (TRX)

```
TCDS3V5V7rWuxdab9SLCDRXz7LTwZKMzfB
```