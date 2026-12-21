# Key chord survey: Dwarf Fortress 53.17 + DFHack 53.17-r1

Sources: `D:\SteamLibrary\steamapps\common\Dwarf Fortress\data\init\interface.txt` (G), `D:\SteamLibrary\steamapps\common\DFHack\hack\init\dfhack.keybindings.init` (H). `dfhack-config\init\*.init` contain no `keybinding` lines (only `script hack/init/*.default.init` includes).

## 1. Syntax notes

**Game (interface.txt)**: `[BIND:NAME:REPEAT_x]` opens a binding; following lines list inputs for it: `[KEY:c]` = plain character (667 lines), `[SYM:mod:KeyName]` = special/modified key (365 lines), `[MOUSEWHEEL:mod:UP|DOWN]`. File has a BOM and CRLF.
Modifier field of `[SYM:...]` is a bitmask: bit0 (1) = Shift, bit1 (2) = Ctrl, bit2 (4) = Alt. Observed: 0 plain, 1 Shift (SEC_SELECT = Shift+Enter), 2 Ctrl (FILTER = Ctrl+f), 3 Ctrl+Shift (CUSTOM_CTRL_SHIFT_UP), 4 Alt (CUSTOM_ALT_A). Values 5, 6, 7 (Alt+Shift, Ctrl+Alt, all three) never occur: the game uses none of them. No `[SYM:*:F*]` exists with modifier 2 or 4. `[BUTTON:...]` does not occur in this file. Matching is by exact modifier set (inferred, not tested in-game).

**DFHack**: `keybinding add [Ctrl-][Alt-][Super-][Shift-]KEY[@ctx[|ctx...]] "cmd"`. Context is a prefix match on focus strings at `/` boundaries (`dwarfmode` covers `dwarfmode/Default`); no `@` = global. Many scripts additionally use in-screen `CUSTOM_*` interface keys while their own window has focus; those are not global (see section 2 notes).

## 2. Taken chords (Ctrl/Alt/Shift + F1-F12, all Ctrl+Alt+key, all Ctrl+Shift+key)

| Chord | Owner | What it does | Context | Source:line |
|---|---|---|---|---|
| Ctrl+Shift+down | game | CUSTOM_CTRL_SHIFT_DOWN | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:533 |
| Ctrl+Shift+left | game | CUSTOM_CTRL_SHIFT_LEFT | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:535 |
| Ctrl+Shift+right | game | CUSTOM_CTRL_SHIFT_RIGHT | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:537 |
| Ctrl+Shift+up | game | CUSTOM_CTRL_SHIFT_UP | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:531 |
| Shift+F1 | game | D_HOTKEY9 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:782 |
| Shift+F2 | game | D_HOTKEY10 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:784 |
| Shift+F3 | game | D_HOTKEY11 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:786 |
| Shift+F4 | game | D_HOTKEY12 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:788 |
| Shift+F5 | game | D_HOTKEY13 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:790 |
| Shift+F6 | game | D_HOTKEY14 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:792 |
| Shift+F7 | game | D_HOTKEY15 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:794 |
| Shift+F8 | game | D_HOTKEY16 | global/any screen where bind is read (D_HOTKEY = zoom to saved hotkey location; CUSTOM_CTRL_SHIFT_* = scroll/custom) | G:796 |
| Ctrl+Alt+S | DFHack | quicksave | dwarfmode | H:59 |
| Ctrl+Shift+A | DFHack | gui/quickcmd | global | H:26 |
| Ctrl+Shift+C | DFHack | hotkeys | global | H:17 |
| Ctrl+Shift+D | DFHack | gui/launcher | global | H:13 |
| Ctrl+Shift+E | DFHack | gui/control-panel | global | H:20 |
| Ctrl+Shift+K | DFHack | gui/cp437-table | global | H:23 |
| Ctrl+Shift+P | DFHack | gui/launcher --minimal | global | H:14 |
| Ctrl+Shift+Q | DFHack | gui/quickfort | dwarfmode | H:81 |
| Ctrl+Shift+S | DFHack | spectate toggle | dwarfmode/Default | H:62 |
| Ctrl+Shift+T | DFHack | gui/teleport | dwarfmode | H:78 |
| Ctrl+Shift+V | DFHack | digv x | dwarfmode | H:66 |

Also taken but outside the requested filter: game plain F1-F8 (D_HOTKEY1-8, G:766-780), F11 (TOGGLE_FULLSCREEN, G:24), Alt+A..Z / Alt+0..9 (CUSTOM_ALT_*, G:380-558), Alt+=/Alt+- (FPS, G:26,28), Alt+Y (G:1184), Alt+K (G:1212, adventure); DFHack backtick (H:12), Alt+K@dwarfmode (toggle-kbd-cursor, H:48), many Ctrl+letter chords in dwarfmode (H:42-168).

DFHack global/always-on keys found by grep of hack\lua and hack\scripts: only the H-file bindings above (launcher: backtick, Ctrl+Shift+D, Ctrl+Shift+P minimal; Ctrl+Shift+C hotkeys menu; Ctrl+Shift+E control panel; Ctrl+Shift+K on-screen keyboard; Ctrl+Shift+A quickcmd). gui/overlay and other overlays have no global hotkeys of their own. Hardcoded `CUSTOM_CTRL_*/ALT_*/SHIFT_*` references in scripts (e.g. gui/launcher Ctrl+N/F/G/D, Alt+S/M; gui/spectate Alt+letters; caravan, workflow, siegemanager Shift+letters) are screen-local and none uses an F-key, Ctrl+Alt or Ctrl+Shift. No F-key string appears in any lua/script key handler. Not checked: key handling compiled into dfhack.dll / plugin DLLs (strings scan found no Ctrl-/Alt-/Shift- literals).

## 3. Grid F1..F12 (G = taken by game, D = taken by DFHack, free = in neither source)

| Key | plain | Shift | Ctrl | Alt | Ctrl+Shift | Ctrl+Alt | Alt+Shift |
|---|---|---|---|---|---|---|---|
| F1 | G | G | free | free | free | free | free |
| F2 | G | G | free | free | free | free | free |
| F3 | G | G | free | free | free | free | free |
| F4 | G | G | free | free | free | free | free |
| F5 | G | G | free | free | free | free | free |
| F6 | G | G | free | free | free | free | free |
| F7 | G | G | free | free | free | free | free |
| F8 | G | G | free | free | free | free | free |
| F9 | free | free | free | free | free | free | free |
| F10 | free | free | free | free | free | free | free |
| F11 | G | free | free | free | free | free | free |
| F12 | free | free | free | free | free | free | free |

Grid totals: 17 taken cells, 67 free cells of 84 (computed by parsing both files; 'free' means no match in either).

## 4. Recommended chords (all verified free in both sources)

1. **Ctrl+F9** - no modifier clash with game (F-keys used only plain/Shift) or DFHack; two keys, one hand, not an OS or Steam shortcut.
2. **Ctrl+F8** - same reasoning; adjacent key as a fallback. Differs from game Shift+F8 / plain F8 (exact modifier match).
3. **Ctrl+Shift+F9** - free; DFHack uses Ctrl+Shift only with letters. Slightly harder to press; Windows layout-switch hotkeys do not fire when a non-modifier key is pressed in between.
4. **Ctrl+Alt+F9** - free (DFHack Ctrl+Alt only on S). Some Intel/AMD graphics drivers claim Ctrl+Alt+F-keys/arrows; verify on the target machine.
5. **Ctrl+F7** - free; plain F7 and Shift+F7 are game hotkey slots, Ctrl+F7 is not.

Avoid: F12 and Ctrl+F12 variants (Steam screenshot), Shift+F10 / Ctrl+Shift+F10 (Windows context menu), Alt+F4, Alt+Enter, Shift+Tab, anything with Alt+Shift (Windows keyboard-layout switch, relevant for Russian layouts), Alt+F7..F10 (legacy window menu).
