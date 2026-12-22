//! dfhooks_dfrus.dll: display-time Russian localization for Dwarf Fortress. See docs/ARCHITECTURE.md.
pub mod names;
pub mod text;
mod online;
#[cfg(windows)]
mod win;
mod sigs;

/// A signature "48 8B ?? 05" as bytes, None for a wildcard.
pub fn parse_sig(s: &str) -> Vec<Option<u8>> {
    s.split_whitespace().map(|h| u8::from_str_radix(h, 16).ok()).collect()
}

/// The one place of `sig` in `hay`: Ok(offset), or Err(number of matches, 0 or 2 meaning two or more).
pub fn find_unique(hay: &[u8], sig: &[Option<u8>]) -> Result<usize, usize> {
    let Some((lead, first)) = sig.iter().enumerate().find_map(|(i, c)| c.map(|c| (i, c))) else { return Err(0) };
    let mut found = None;
    for p in 0..hay.len().saturating_sub(sig.len() - 1) {
        if hay[p + lead] == first && sig.iter().enumerate().all(|(i, c)| c.map_or(true, |c| hay[p + i] == c)) {
            if found.is_some() {
                return Err(2);
            }
            found = Some(p);
        }
    }
    found.ok_or(0)
}

/// Width available to a string drawn at the start of a row: the part of it still on screen plus the free cells
/// after it, and what ends the field. `row(i)` = (character, sprite, background sprite, anchored sprite) of the
/// i-th cell from the string's first cell; `width` = cells up to the screen edge; `len` = cells drawn (1 or
/// more); `drawn` = the bytes drawn, or empty when unknown. A cell is free when it is blank, has no sprite and
/// has the background tile found under the text (a window fills its area with one tile; buttons and borders
/// use others).
pub fn field_width(row: impl Fn(usize) -> (u8, i32, i32, i32), width: usize, len: usize, drawn: &[u8]) -> (usize, &'static str) {
    // a neighbour drawn over the string, or a sprite put on it, ends the field there
    if let Some(i) = (0..drawn.len()).find(|i| row(*i).0 != drawn[*i] || row(*i).1 != 0) {
        return (i, "overwritten");
    }
    let background = row(len - 1).2;
    for x in len..width {
        let (ch, sprite, back, anchored) = row(x);
        let stop = match () {
            _ if !matches!(ch, 0 | 32) => "text",
            _ if sprite != 0 => "sprite",
            _ if anchored != 0 => "sprite-anchored",
            _ if back != background => "background",
            _ => continue,
        };
        return (x, stop);
    }
    (width.max(len), "edge")
}

/// Cells a text of `len` cells may fill from its start, by the budget rule of the field-width capture: the field
/// runs until text, a sprite or another background; one ending at a background change, a sprite (a frame) or the
/// edge may be filled to its end, before text one cell stays free (user, 2026-12-06: a Russian word up to the frame
/// rather than the English: «Снаряжение» in its tab). The longer text fits when its length is below this.
pub fn row_budget(row: impl Fn(usize) -> (u8, i32, i32, i32), width: usize, len: usize) -> usize {
    let (x, stop) = field_width(row, width, len, &[]);
    if stop == "text" { x } else { x + 1 }
}

/// Text starts of this frame (0) and the one before (1): (x, y, layer slot). The slot is 0 for the main layer and
/// 1 for the top layer (hover boxes). Not the layer's cells pointer: the game double-buffers each layer and the
/// pointer flips every frame, so a start from the frame before (the price drawn right of an item name, V1) never
/// matched and the name ran under it.
pub type Starts = [Vec<(i32, i32, usize)>; 2];

pub fn layer_slot(which: usize) -> usize {
    (which == 1) as usize
}

/// The first text start in cells from..to of row y on this layer slot, and its frame (0 = this pass).
pub fn first_start(starts: &Starts, slot: usize, y: i32, from: i32, to: i32) -> Option<(i32, usize)> {
    starts.iter().enumerate()
        .flat_map(|(f, v)| v.iter().map(move |s| (f, s)))
        .filter(|&(_, &(x, sy, c))| c == slot && sy == y && x >= from && x < to)
        .map(|(f, &(x, _, _))| (x, f))
        .min()
}

/// Where each piece of the frame before ended: (x, y, layer slot, cursor x after it was drawn).
pub type Ends = Vec<(i32, i32, usize, i32)>;

/// W1: the text start that limits a piece drawn at (x, y) with `en` English cells, in cells from..to. The game
/// draws the next piece of a row at the cursor where this one ended ("Trees: " + "None", "Points Left: " + "384",
/// "Iron" + " " + "Gold"): a start of the frame before right at that cursor (or one cell after it) moves with the
/// translation and is no neighbour. It is proven a follower when it moved with a drawn translation; a start that
/// stayed at the English end after a translation was drawn is a fixed column (the price after a 20-cell item name,
/// V1): `fixed` says the place is known as one, and the second value is true when this call found it so.
pub fn limiting_start(starts: &Starts, ends: &[(i32, i32, usize, i32)], slot: usize, x: i32, y: i32, en: i32, from: i32, to: i32, fixed: bool) -> (Option<(i32, usize)>, bool) {
    let end = ends.iter().find(|e| e.0 == x && e.1 == y && e.2 == slot).map(|e| e.3);
    let at = |s: i32, e: i32| s == e || s == e + 1;
    // a translation was drawn last frame, and the start stayed where the English ended: a fixed column
    let stayed = end.is_some_and(|e| e != x + en) && starts[1].iter().any(|&(s, sy, c)| c == slot && sy == y && at(s, x + en));
    let fixed = fixed || stayed;
    let start = starts.iter().enumerate()
        .flat_map(|(f, v)| v.iter().map(move |s| (f, s)))
        .filter(|&(_, &(s, sy, c))| c == slot && sy == y && s >= from && s < to)
        .filter(|&(f, &(s, _, _))| fixed || f == 0 || !end.is_some_and(|e| at(s, e)))
        .map(|(f, &(s, _, _))| (s, f))
        .min();
    (start, stayed)
}

/// W1: a label of `n` cells centered where the game centered `en` English cells at `x0` keeps one free cell before
/// the next text start on its row (`start_in(from, to)`: a start in those cells)
pub fn centered_fits(x0: i32, en: i32, n: i32, start_in: impl Fn(i32, i32) -> bool) -> bool {
    let at = x0 + (en - n) / 2;
    n <= en || !start_in(x0 + en, at + n + 1)
}

/// W2: a piece with no room may wrap over the rows below only when no text starts after it on its row (this frame
/// or the one before): a whole list item, not a label with its value after it. A whole item name before a column of
/// its own (2+ cells on: the price right of an embark item, «краситель из листьев / красного шпината», 2026-12-04)
/// wraps too; a label ("Points Left: ") or a sentence piece ("To recenter, press ") never does
pub fn wraps_alone(starts: &Starts, slot: usize, end: i32, y: i32, dimx: i32, src: &[u8]) -> bool {
    match first_start(starts, slot, y, end, dimx) {
        None => true,
        Some((s, _)) => s - end >= 2 && !src.ends_with(b" ") && !src.ends_with(b":"),
    }
}

/// Room for a text drawn at `x` up to the next text start (one cell stays free before it), at least the English.
pub fn room_to_start(x: i32, en: usize, start: Option<(i32, usize)>) -> Option<usize> {
    start.map(|(s, _)| ((s - x - 1).max(en as i32)) as usize)
}

/// The number drawn right before a piece that starts with a space and a word (" pts" after "3"): `cell(d)` is the
/// character d cells left of the piece's start. None when no number ends there.
pub fn number_before(piece: &[u8], cell: impl Fn(usize) -> Option<u8>) -> Option<Vec<u8>> {
    if !(piece.len() > 1 && piece[0] == b' ' && piece[1].is_ascii_alphabetic()) {
        return None;
    }
    let digits: Vec<u8> = (1..8).map_while(|d| cell(d).filter(u8::is_ascii_digit)).collect();
    // a digit run inside a longer word ("x12") is no count
    let before = cell(digits.len() + 1);
    (!digits.is_empty() && before.map_or(true, |c| !c.is_ascii_alphanumeric())).then(|| digits.into_iter().rev().collect())
}

/// A bare number one cell after a piece, drawn by other game code: a column of its own (the price right of a
/// 20-cell item name, "hoary marmot leather" + "5" + " pts", V1), not a word of running text.
pub fn column_number(src: &[u8], gap: bool, same_caller: bool) -> bool {
    gap && !same_caller && !src.is_empty() && src.iter().all(u8::is_ascii_digit)
}

/// A text with no room on its row, in whole words over up to `rows` rows of `room` cells (V4: a list whose rows
/// leave blank rows between them, the legends right column). None when it needs one row or more than `rows`.
pub fn wrap_rows(text: &[u8], room: usize, rows: usize) -> Option<Vec<Vec<u8>>> {
    let lines = wrap(text, room);
    ((2..=rows).contains(&lines.len()) && lines.iter().all(|l| l.len() <= room)).then_some(lines)
}

/// A piece that is a short lowercase abbreviation ("d. ", "b. "): the game draws its number as the next piece.
pub fn abbrev_piece(src: &[u8]) -> bool {
    let t = src.trim_ascii();
    t.len() >= 2 && t.len() <= 4 && t.ends_with(b".") && t[..t.len() - 1].iter().all(u8::is_ascii_lowercase)
}

/// P11 (no cuts): the first of `words` (full wording, then short) that `fits` its field and is no English
/// (a `wide` row's short form is the English). Err holds the shortest Russian wording when none fits: the English
/// stays and that wording is logged as a P11 miss.
pub fn pick_wording<'a>(en: &[u8], words: &[&'a [u8]], fits: impl Fn(&[u8]) -> bool) -> Result<&'a [u8], Option<&'a [u8]>> {
    let ru = || words.iter().copied().filter(|w| *w != en);
    ru().find(|w| fits(w)).ok_or_else(|| ru().min_by_key(|w| w.len()))
}

/// A text whose last sentence is unfinished and was left English (`misses`): a wrapped row of running text
/// ("... perform.  Visit your "), translated only when joined with the rows that finish it (L9).
pub fn open_tail(text: &[u8], misses: &[Vec<u8>]) -> bool {
    let t = text.trim_ascii_end();
    !matches!(t.last(), None | Some(b'.' | b'!' | b'?' | b':')) && misses.iter().any(|m| !m.trim_ascii().is_empty() && t.ends_with(m.trim_ascii()))
}

/// A row of prose the game's wrapper ended at a sentence end: several words, ". " or more spaces after it (an item
/// description: "This is an exceptional small split rose gold skirt.  " over "It is sized for aardvarks.  ", arena
/// 2026-12-04). Its translation may need the rows below, so it may start running text; a list item has no period.
pub fn prose_row(src: &[u8]) -> bool {
    let t = src.trim_ascii_end();
    t.len() < src.len() && matches!(t.last(), Some(b'.' | b'!' | b'?')) && t.split(|c| *c == b' ').filter(|w| !w.is_empty()).count() >= 4
}

/// The dfrus keys: Ctrl+F2 switches the language (R1: it was Ctrl+F9, which now does nothing), Ctrl+F3 the
/// translation of combat text alone (R2), Ctrl+F10 asks for a bug report. Free in the game's interface.txt
/// (F2 and Shift+F2 are hotkeys there, Ctrl is not bound) and in DFHack's default keybindings.
#[derive(Debug, PartialEq)]
pub enum Hotkey {
    Language,
    Combat,
    Report,
}

pub const SDLK_F2: i32 = 0x4000_003B;
pub const SDLK_F3: i32 = 0x4000_003C;
pub const SDLK_F10: i32 = 0x4000_0043;
const KMOD_CTRL: u16 = 0x00C0;
const KMOD_SHIFT_ALT: u16 = 0x0303;

/// The dfrus key of a key press (SDL keysym, modifier state), None for every other key
pub fn hotkey(sym: i32, mods: u16) -> Option<Hotkey> {
    if mods & KMOD_CTRL == 0 || mods & KMOD_SHIFT_ALT != 0 {
        return None;
    }
    match sym {
        SDLK_F2 => Some(Hotkey::Language),
        SDLK_F3 => Some(Hotkey::Combat),
        SDLK_F10 => Some(Hotkey::Report),
        _ => None,
    }
}

/// Greedy word wrap of encoded bytes to `width` cells.
pub fn wrap(text: &[u8], width: usize) -> Vec<Vec<u8>> {
    let mut lines: Vec<Vec<u8>> = Vec::new();
    // the dots of a cut name are one word with it ("Ити ...", W12)
    let mut words: Vec<Vec<u8>> = Vec::new();
    for w in text.split(|&c| c == b' ').filter(|w| !w.is_empty()) {
        match words.last_mut() {
            Some(last) if w == b"..." => last.extend_from_slice(b" ..."),
            _ => words.push(w.to_vec()),
        }
    }
    for word in words.iter().map(|w| &w[..]) {
        match lines.last_mut() {
            Some(l) if l.len() + 1 + word.len() <= width => {
                l.push(b' ');
                l.extend_from_slice(word);
            }
            _ => lines.push(word.to_vec()),
        }
    }
    lines
}

#[cfg(test)]
mod tests {
    use super::{field_width, first_start, layer_slot, open_tail, pick_wording, prose_row, room_to_start, row_budget, wrap, Starts};

    /// V7 (report live5_legends_hf_death_column): "d. " at 130 and "2" at 133 are two pieces of one text
    #[test]
    fn abbreviation_piece_goes_on() {
        assert!(super::abbrev_piece(b"d. "));
        assert!(super::abbrev_piece(b"b."));
        assert!(!super::abbrev_piece(b"Done."));
        assert!(!super::abbrev_piece(b"the end."));
    }

    /// V4 (report live5_legends_artifact_type_column): 20 cells in the legends right column, item rows three apart
    #[test]
    fn wrap_rows_into_blank_rows() {
        use crate::text::{decode, encode};
        let w = |s: &str, n| super::wrap_rows(&encode(s), 20, n).map(|v| v.iter().map(|l| decode(l)).collect::<Vec<_>>());
        assert_eq!(w("Железный боевой молот", 3), Some(vec!["Железный боевой".into(), "молот".into()]));
        assert_eq!(w("Плита из разбавленного пьютера", 3).map(|v| v.len()), Some(3));
        assert_eq!(w("Плита из разбавленного пьютера", 2), None);
        assert_eq!(w("Короткий меч", 3), None); // fits one row: no wrap
    }

    /// V1 (report live5_prep_items_leather): "hoary marmot leather" at 119 ends at 139, its price "5" at 140 from
    /// another caller (1077ef8 / 1077f5f): no running text «кожа седого сурка 5 очков» shifting the price column
    #[test]
    fn price_after_a_full_name_is_a_column() {
        assert!(super::column_number(b"5", true, false));
        assert!(!super::column_number(b"5", true, true));
        assert!(!super::column_number(b"the", true, false));
        assert!(!super::column_number(b"5", false, false));
    }

    /// V1 (report live5_prep_items_wood): "3" at 140 and " pts" at 141 are two draw calls; the piece is
    /// translated with the number before it, so «3 очка», not « очки» for every count
    #[test]
    fn number_drawn_before_a_piece() {
        let row = b"  wood logs  13";
        let cell = |d: usize| row.len().checked_sub(d).map(|i| row[i]);
        assert_eq!(super::number_before(b" pts", cell), Some(b"13".to_vec()));
        assert_eq!(super::number_before(b"pts", cell), None);
        let row = b"x12";
        let cell = |d: usize| row.len().checked_sub(d).map(|i| row[i]);
        assert_eq!(super::number_before(b" pts", cell), None);
    }

    /// V1 (report live5_prep_items_wood): the embark item name "tower-cap logs" at (119, 15), its price "3" at 140
    /// drawn after it. The trace shows the layer pointer flip per frame (L93350, Lea9b0, L93350): the start of
    /// the price in the frame before must still limit the name, so «брёвна из гоблошляпника» (23) never runs
    /// under the price («брёвна из гоблошляпни3 очки»).
    #[test]
    fn price_column_from_the_frame_before() {
        let mut st: Starts = [Vec::new(), Vec::new()];
        // frame A: name, price number, " pts"
        for x in [119, 140, 141] {
            st[0].push((x, 15, layer_slot(0)));
        }
        st[1] = std::mem::take(&mut st[0]);
        // frame B: the name is drawn first again
        st[0].push((119, 15, layer_slot(0)));
        let (x, en, ru) = (119, "tower-cap logs".len(), "брёвна из гоблошляпника".chars().count());
        let start = first_start(&st, layer_slot(0), 15, x + en as i32, x + ru as i32 + 1);
        assert_eq!(start, Some((140, 1)));
        // room up to the price with one free cell: 20, so the 20-cell wording «брёвна гоблошляпника» fits
        assert_eq!(room_to_start(x, en, start), Some(20));
        // a hover box on the top layer is no neighbour of the map text under it
        assert_eq!(first_start(&st, layer_slot(1), 15, 130, 150), None);
    }

    /// W1 (reports live6_embark_map_panel, live6_prep_animals_points): the value the game draws at the cursor after
    /// its label is no neighbour of the label: "Trees: " (144, 7 cells, English drawn) and "None" at 151 the frame
    /// before; "Points Left: " drawn as «Осталось очков: » (70..86) and "384" at 86. The price column after a
    /// 20-cell item name (V1, live5_prep_items_leather) stays at 140 when the translation moved the cursor: fixed.
    #[test]
    fn follower_at_the_cursor_is_no_neighbour() {
        use super::limiting_start;
        let row = |xs: &[i32], y| xs.iter().map(|&x| (x, y, 0)).collect::<Vec<_>>();
        // English "Trees: " drawn last frame, "None" at its cursor: the label may take «Деревья: » (9 cells)
        let st: Starts = [Vec::new(), row(&[144, 151], 6)];
        assert_eq!(limiting_start(&st, &[(144, 6, 0, 151)], 0, 144, 6, 7, 151, 154, false), (None, false));
        // the same start with no record of where the label ended (another screen): it limits, as before
        assert_eq!(limiting_start(&st, &[], 0, 144, 6, 7, 151, 154, false), (Some((151, 1)), false));
        // the translation was drawn and the number moved with it: still a follower
        let st: Starts = [Vec::new(), row(&[70, 86], 5)];
        assert_eq!(limiting_start(&st, &[(70, 5, 0, 86)], 0, 70, 5, 13, 83, 87, false), (None, false));
        // a mineral list: "Iron" then "Gold" one cell after its cursor
        let st: Starts = [Vec::new(), row(&[144, 149], 19)];
        assert_eq!(limiting_start(&st, &[(144, 19, 0, 148)], 0, 144, 19, 4, 148, 151, false), (None, false));
        // V1: a translation was drawn (cursor 136) and the price stayed at 140: a fixed column, it limits
        let st: Starts = [Vec::new(), row(&[119, 140], 15)];
        assert_eq!(limiting_start(&st, &[(119, 15, 0, 136)], 0, 119, 15, 20, 139, 145, false), (Some((140, 1)), true));
        // known fixed: the English end next frame does not make it a follower again
        assert_eq!(limiting_start(&st, &[(119, 15, 0, 139)], 0, 119, 15, 20, 139, 145, true), (Some((140, 1)), false));
        // a start drawn earlier in this pass always limits
        let st: Starts = [row(&[151], 6), Vec::new()];
        assert_eq!(limiting_start(&st, &[(144, 6, 0, 151)], 0, 144, 6, 7, 151, 154, false), (Some((151, 0)), false));
    }

    /// W2 (reports live6_embark_hint_wrapped, live6_prep_animals_points): "To recenter, press " (48..67, row 61) was
    /// wrapped as «Чтобы вернуть / центр, нажмите» and "wasd" drawn at the first row's cursor (61): no wrap when a
    /// text starts after the piece on its row; the legends right column item (nothing after it) still wraps
    #[test]
    fn wrap_only_a_whole_item() {
        let st: Starts = [Vec::new(), vec![(48, 61, 0), (77, 61, 0), (81, 61, 0)]];
        assert!(!super::wraps_alone(&st, 0, 67, 61, 182, b"To recenter, press "));
        let st: Starts = [vec![(70, 5, 0)], vec![(86, 5, 0)]];
        assert!(!super::wraps_alone(&st, 0, 83, 5, 182, b"Points Left: "));
        let st: Starts = [vec![(130, 20, 0)], vec![(130, 23, 0)]];
        assert!(super::wraps_alone(&st, 0, 150, 20, 182, b"The Tall Wickedness"));
        // an embark item name (108..128) and its price at 138
        let st: Starts = [vec![(108, 12, 0), (138, 12, 0)], Vec::new()];
        assert!(super::wraps_alone(&st, 0, 128, 12, 182, b"red spinach leaf dye"));
    }

    /// W1 (report live6_fort_header_stocks): stocks header labels centered 7 cells apart, "Plant" asked at 109 (5
    /// cells), "Other" at 116: «Растения» (8, drawn at 108..116) touched «Иное»; a 6-cell wording keeps the gap
    #[test]
    fn centered_label_keeps_its_gap() {
        let starts = [116];
        let start_in = |a: i32, b: i32| starts.iter().any(|s| (a..b).contains(s));
        assert!(!super::centered_fits(109, 5, 8, start_in));
        assert!(super::centered_fits(109, 5, 6, start_in));
        assert!(super::centered_fits(109, 5, 5, start_in));
        assert!(super::centered_fits(109, 5, 8, |_, _| false));
    }

    /// P11: no cut, ever. The full wording where it fits, else the short one, else the English stays (logged)
    #[test]
    fn pick_wording_never_cuts() {
        let (en, full, short) = (&b"Trade Depot"[..], &b"Torgovyj post"[..], &b"Post"[..]);
        let fits = |n: usize| move |w: &[u8]| w.len() <= n;
        assert_eq!(pick_wording(en, &[full, short], fits(20)), Ok(full));
        assert_eq!(pick_wording(en, &[full, short], fits(11)), Ok(short));
        assert_eq!(pick_wording(en, &[full, short], fits(3)), Err(Some(short)));
        // a wide row: the short form is the English; the full one has no room
        assert_eq!(pick_wording(en, &[full, en], fits(11)), Err(Some(full)));
        assert_eq!(pick_wording(en, &[full, en], fits(13)), Ok(full));
    }

    /// L13 report 2026-11-21 (report_1795225558): tile hover rows "Trade Depot" / "silty clay" were redrawn by the
    /// row-by-row path cut to the English width («Торговый п.», «илистая г.») though the box is blank to the right.
    /// L9 report 2026-11-21 (report_1795225769): the row "Explore, quest, fight, and perform.  Visit your " was drawn
    /// alone, its last sentence English, so it never joined "own retired and ruined settlements." below
    #[test]
    fn prose_row_cases() {
        assert!(prose_row(b"This is an exceptional small split rose gold skirt.  "));
        assert!(!prose_row(b"This is chalk.")); // no wrapper space: the whole text, nothing below belongs to it
        assert!(!prose_row(b"granite boulder  ")); // a list item
        assert!(!prose_row(b"Done.  "));
    }

    #[test]
    fn open_tail_cases() {
        let row = b"Explore, quest, fight, and perform.  Visit your ";
        assert!(open_tail(row, &[b"Visit your".to_vec()]));
        assert!(open_tail(row, &[b"Visit your ".to_vec()]));
        // a closed last sentence left English is a miss of its own, not a row the next one continues
        assert!(!open_tail(b"Explore.  Visit your home.", &[b"Visit your home.".to_vec()]));
        // nothing left English
        assert!(!open_tail(row, &[]));
    }

    #[test]
    fn row_budget_hover_box() {
        // "Trade Depot" drawn in cells 0..11, the box interior blank up to its frame (a sprite) at 40
        let en = b"Trade Depot";
        let row = |i: usize| if i < en.len() { (en[i], 0, 7, 0) } else if i < 40 { (b' ', 0, 7, 0) } else { (0, 5, 7, 0) };
        let budget = row_budget(row, 60, en.len());
        assert!("Торговый пост".chars().count() < budget, "budget {budget}");
        // up to the frame itself: a tab label of 10 letters in 10 free cells before the tab border
        let row = |i: usize| if i < 9 { (b'E', 0, 7, 0) } else if i < 10 { (b' ', 0, 7, 0) } else { (0, 5, 7, 0) };
        assert!("Снаряжение".chars().count() < row_budget(row, 60, 9));
        // a column drawn right after the English ("10 pts" right of an item name) leaves only the English width
        let row = |i: usize| if i < en.len() { (en[i], 0, 7, 0) } else if i == en.len() + 1 { (b'1', 0, 7, 0) } else { (b' ', 0, 7, 0) };
        assert_eq!(row_budget(row, 60, en.len()), en.len() + 1);
    }

    /// R1, R2 (player requests): Ctrl+F2 the language, Ctrl+F3 combat text, Ctrl+F10 a report; Ctrl+F9 nothing
    #[test]
    fn hotkeys() {
        use super::{hotkey, Hotkey};
        let ctrl = 0x0040; // left Ctrl
        assert_eq!(hotkey(0x4000_003B, ctrl), Some(Hotkey::Language));
        assert_eq!(hotkey(0x4000_003C, ctrl), Some(Hotkey::Combat));
        assert_eq!(hotkey(0x4000_0043, 0x0080), Some(Hotkey::Report));
        assert_eq!(hotkey(0x4000_0042, ctrl), None); // Ctrl+F9
        assert_eq!(hotkey(0x4000_003B, 0), None); // F2 alone is the game's
        assert_eq!(hotkey(0x4000_003B, ctrl | 0x0001), None); // Ctrl+Shift+F2
    }

    #[test]
    fn wrap_cases() {
        assert_eq!(wrap(b"aa bb cc dd", 5), vec![b"aa bb".to_vec(), b"cc dd".to_vec()]);
        // a word longer than the width gets its own (too long) line; the caller rejects that layout
        assert_eq!(wrap(b"a verylongword b", 4), vec![b"a".to_vec(), b"verylongword".to_vec(), b"b".to_vec()]);
        assert!(wrap(b"   ", 4).is_empty());
        // W12 (live6_world_artifacts): the dots of a name the game cut stay with it, never alone on the next row
        assert_eq!(wrap(b"aa bb cc ...", 8), vec![b"aa bb".to_vec(), b"cc ...".to_vec()]);
    }

    #[test]
    fn field_width_cases() {
        // 12 cells to the screen edge: "abc" on background tile 7, then blanks on the same tile
        let mut cells = vec![(0u8, 0, 7, 0); 12];
        for (i, b) in b"abc".iter().enumerate() {
            cells[i].0 = *b;
        }
        let width = |cells: &[(u8, i32, i32, i32)], drawn: &[u8]| field_width(|i| cells[i], 12, 3, drawn);
        assert_eq!(width(&cells, b"abc"), (12, "edge"));
        cells[8].2 = 9; // a button or border tile
        assert_eq!(width(&cells, b"abc"), (8, "background"));
        cells[6].0 = b'x'; // a neighbour
        assert_eq!(width(&cells, b"abc"), (6, "text"));
        cells[5].1 = 44;
        assert_eq!(width(&cells, b"abc"), (5, "sprite"));
        cells[2].0 = b'Z'; // a neighbour drawn over our last letter
        assert_eq!(width(&cells, b"abc"), (2, "overwritten"));
        assert_eq!(width(&cells, b""), (5, "sprite"));
    }
}

#[cfg(windows)]
mod hook {
    use crate::text::{decode, encode, Translation, Translator};
    use crate::win::{self, HookSpec};
    use std::collections::HashMap;
    use std::fs::File;
    use std::io::Write;
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicBool, AtomicI32, AtomicU32, AtomicUsize, Ordering::Relaxed};
    use std::sync::{Arc, Mutex, OnceLock};
    use std::time::{Duration, Instant};

    // ---- the one supported build: DF 53.17 Steam win64 ----
    // the mismatch_test feature builds a DLL that must refuse to hook this game (tests the version check)
    /// Addresses of the game functions and globals, found at start-up by their byte signatures (sigs.rs, made by
    /// tools/make_sigs.py): any build whose code they are in works, not only the one they were taken from
    static ADDR: OnceLock<HashMap<&'static str, usize>> = OnceLock::new();

    fn rva(name: &str) -> usize {
        ADDR.get().and_then(|a| a.get(name).copied()).unwrap_or_else(|| panic!("address {name} not resolved"))
    }

    /// Finds every signature exactly once in the game's code; the names of those that are missing or ambiguous
    unsafe fn resolve_addresses() -> Result<HashMap<&'static str, usize>, String> {
        let base = win::exe_base();
        let (text_rva, text_len) = win::text_section(base).ok_or("no .text section")?;
        let text = core::slice::from_raw_parts(base.add(text_rva), text_len);
        let mut out = HashMap::new();
        let mut bad = Vec::new();
        for (name, sig, disp) in crate::sigs::SIGS {
            // the mismatch_test feature builds a DLL that must refuse to hook this game (tests the refusal)
            let sig = if cfg!(feature = "mismatch_test") && *name == "ADDST" { "F1 F2 F3 F4 F5 F6 F7 F8" } else { sig };
            match crate::find_unique(text, &crate::parse_sig(sig)) {
                Ok(at) if *disp < 0 => drop(out.insert(*name, text_rva + at)),
                Ok(at) => {
                    let field = at + *disp as usize;
                    let d = i32::from_le_bytes(text[field..field + 4].try_into().unwrap());
                    out.insert(*name, (text_rva as i64 + field as i64 + 4 + d as i64) as usize);
                }
                Err(n) => bad.push(format!("{name} ({})", if n == 0 { "not found" } else { "found more than once" })),
            }
        }
        if bad.is_empty() { Ok(out) } else { Err(bad.join(", ")) }
    }

    /// A glyph table address of the 53.17 layout, moved with the font block of this build
    fn font_rva(rva_5317: usize) -> usize {
        rva("FONT_BASE") + rva_5317 - 0x23E_FCD0
    }
    // graphicst fields (from the disassembly of addchar)
    const GPS_SCREENX: usize = 0x84; // i32 cursor x
    const GPS_SCREENY: usize = 0x88;
    const GPS_SCREEN: usize = 0x1E0; // *u8, 8 bytes per cell (char, fg rgb, bg rgb), column-major
    /// Per text buffer (main, top): offset of the cell array and of its sprite layers (texpos, lower, anchored).
    /// Field order from df-structures (graphicst). What counts as a free cell: see `field_width`.
    const LAYERS: [(usize, [usize; 3]); 2] = [(0x1E0, [0x1F0, 0x1F8, 0x200]), (0x228, [0x248, 0x238, 0x240])];
    const GPS_SCREENTEXPOS: usize = 0x1F0; // *i32 per cell; non-zero = sprite instead of the character
    const GPS_DIMX: usize = 0x710;
    const GPS_DIMY: usize = 0x714;

    // initst::begin loads three 16x16 tilesets with textures.load_multi_pdim(path, texpos, 16, 16, true, &dispx, &dispy)
    const LOAD_MULTI_PDIM_PROLOGUE: [u8; 12] = [0x48, 0x89, 0x5C, 0x24, 0x20, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55];
    /// init.txt token, rva of its int32[256] glyph texture table, rva of its cell size (dispx, dispy)
    /// init token, glyph table, cell size, then the half-glyph tables (top, bottom) that tabs draw with
    const FONTS: [(&str, usize, usize, [usize; 2]); 3] = [
        ("FONT", 0x23E_FCD0, 0x23F_2CE8, [0x23F_14D0, 0x23F_20D0]),
        ("FULLFONT", 0x23F_00D0, 0x23F_2CF0, [0x23F_18D0, 0x23F_24D0]),
        ("BASIC_FONT", 0x23F_04D0, 0x23F_2CF8, [0x23F_1CD0, 0x23F_28D0]),
    ];

    const SDL_KEYDOWN: u32 = 0x300;

    /// MSVC x64 std::string.
    #[repr(C)]
    struct MsvcString {
        buf: [u8; 16],
        len: usize,
        cap: usize,
    }

    impl MsvcString {
        unsafe fn bytes(&self) -> &[u8] {
            let p = if self.cap > 15 { *(self.buf.as_ptr() as *const *const u8) } else { self.buf.as_ptr() };
            core::slice::from_raw_parts(p, self.len)
        }
        /// View over `z` (text + trailing NUL) that the game may read but never frees.
        fn borrowed(z: &[u8]) -> Self {
            let len = z.len() - 1;
            let mut s = MsvcString { buf: [0; 16], len, cap: 15 };
            if len <= 15 {
                s.buf[..=len].copy_from_slice(z);
            } else {
                s.cap = len;
                s.buf[..8].copy_from_slice(&(z.as_ptr() as usize).to_ne_bytes());
            }
            s
        }
    }

    type Addst = unsafe extern "C" fn(*mut u8, *const MsvcString, u8, i32, u32);
    /// MSVC x64 std::wstring (the storage of std::filesystem::path), always in heap mode here.
    #[repr(C)]
    struct MsvcWString {
        ptr: *const u16,
        unused: usize,
        len: usize,
        cap: usize,
    }
    type LoadMultiPdim = unsafe extern "C" fn(*mut u8, *const MsvcWString, *mut i32, i32, i32, bool, *mut i32, *mut i32);
    type Glyphs = [i32; 256];

    struct State {
        tr: Translator,
        cache: HashMap<Box<[u8]>, Option<Arc<Translation>>>,
        capture: Option<File>,
        /// capture mode: field widths already written to budget.txt
        seen_budget: std::collections::HashSet<(usize, u16)>,
    }

    /// One drawn string that has a longer variant: where it went and how many cells it took.
    struct Drawn {
        t: Arc<Translation>,
        /// the longer variant was drawn
        full: bool,
        x: i32,
        y: i32,
        len: i32,
        /// grid size and buffers at draw time: the main cell array, then the arrays this string went into
        dims: (i32, i32),
        main: usize,
        cells: usize,
        sprites: [usize; 3],
    }
    static DRAWN: Mutex<Vec<Drawn>> = Mutex::new(Vec::new());
    /// The game draws into two alternating cell arrays: the one in use now and the one before it.
    static BUFFERS: [AtomicUsize; 2] = [AtomicUsize::new(0), AtomicUsize::new(0)];
    /// the running text the previous pass ended with (draw function, x, y, text): flushed when it is complete
    static TAIL: Mutex<Option<(usize, i32, i32, Vec<u8>)>> = Mutex::new(None);

    static STATE: Mutex<Option<State>> = Mutex::new(None);
    static LOG: Mutex<Option<File>> = Mutex::new(None);
    static DIR: OnceLock<PathBuf> = OnceLock::new();
    static RUSSIAN: AtomicBool = AtomicBool::new(false);
    static COLORS: AtomicBool = AtomicBool::new(true);
    /// R2: combat text translated (Ctrl+F3 switches it; dfrus/config.txt combat=ru|en, default ru)
    static COMBAT: AtomicBool = AtomicBool::new(true);
    /// which toggle the corner label shows: 0 language, 1 combat text
    static LABEL_KIND: std::sync::atomic::AtomicU8 = std::sync::atomic::AtomicU8::new(0);
    static DEV: AtomicBool = AtomicBool::new(false);
    static ORIG: [AtomicUsize; 5] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
    /// Per font table: (rva, vanilla glyph textures, Cyrillic glyph textures, surface behind our 'A').
    static FONT_SETS: Mutex<Vec<(usize, Glyphs, Glyphs, usize)>> = Mutex::new(Vec::new());
    static LABEL_UNTIL: Mutex<Option<Instant>> = Mutex::new(None);
    static LABEL_ON: AtomicBool = AtomicBool::new(false);
    static FRAME: AtomicU32 = AtomicU32::new(0);
    static LAST_RAWS: AtomicUsize = AtomicUsize::new(0);
    static HOVER: AtomicBool = AtomicBool::new(false);
    // dev harness: the game's import slot for SDL_GetMouseState, and a pretended pointer position
    static REAL_MOUSE_STATE: AtomicUsize = AtomicUsize::new(0);
    static FAKE_MOUSE: [AtomicI32; 2] = [AtomicI32::new(0), AtomicI32::new(0)];
    /// frames left of a dev click: 40 = move, 30 = press, 20 = release, 0 = idle
    static CLICK: AtomicU32 = AtomicU32::new(0);
    /// dev `trace N`: the next N text calls go to the log (function, position, alignment, text)
    static TRACE: AtomicU32 = AtomicU32::new(0);
    /// The row and the end of the last "Keywords: " label (adventure talk menu), as (y << 16 | x): the words after it
    /// are what the player types to find the option, so they stay English
    static KEYWORDS_AT: AtomicU32 = AtomicU32::new(u32::MAX);

    /// Ctrl+F10 asks for a bug report; the next prerender writes dfrus/report_<time>/ (screen, top, layers) and
    /// traces the draw calls of the next REPORT_FRAMES frames into its trace.txt
    static REPORT_ASK: AtomicBool = AtomicBool::new(false);
    static REPORT_FRAMES: AtomicU32 = AtomicU32::new(0);
    static REPORT: Mutex<Option<(PathBuf, std::fs::File)>> = Mutex::new(None);

    /// trace output: the open bug report, else the log (dev `trace N`)
    fn tlog(msg: &str) {
        if let Ok(mut g) = REPORT.lock() {
            if let Some((_, f)) = g.as_mut() {
                let _ = writeln!(f, "{msg}");
                return;
            }
        }
        log(msg);
    }

    /// The rows that translate a line (bug report trace), read with the cache bypassed
    fn explain(bytes: &[u8]) -> String {
        let Some(mut guard) = STATE.lock().ok() else { return String::new() };
        let Some(st) = guard.as_mut() else { return String::new() };
        *st.tr.why.borrow_mut() = Some(Vec::new());
        let _ = st.tr.translate(bytes);
        st.tr.misses.borrow_mut().clear();
        let why = st.tr.why.borrow_mut().take().unwrap_or_default();
        why.join(", ")
    }

    unsafe fn start_report(gps: *mut u8) {
        let secs = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs());
        let path = dir().join(format!("report_{secs}"));
        if let Err(e) = std::fs::create_dir_all(&path) {
            return log(&format!("report: cannot create {}: {e}", path.display()));
        }
        dump_screen(gps, LAYERS[0].0, &path.join("screen.txt"));
        dump_screen(gps, LAYERS[1].0, &path.join("top.txt"));
        dump_layers(gps, &path.join("layers.txt"));
        match std::fs::File::create(path.join("trace.txt")) {
            Ok(f) => {
                *REPORT.lock().unwrap() = Some((path.clone(), f));
                tlog("trace: <hook> x,y j<just> sp<space> f<flag> L<layer> [source] <callers>; -> what was drawn and why");
                REPORT_FRAMES.store(3, Relaxed);
                TRACE.store(1_000_000, Relaxed);
            }
            Err(e) => log(&format!("report: cannot write trace: {e}")),
        }
        log(&format!("report: {}", path.display()));
    }

    /// prerender after a traced pass: the frame is complete; after the last one the report is closed
    fn report_frame_end() {
        let left = REPORT_FRAMES.fetch_sub(1, Relaxed);
        tlog(&format!("==== end of frame {}", 4 - left));
        if left == 1 {
            TRACE.store(0, Relaxed);
            *REPORT.lock().unwrap() = None;
        }
    }

    fn log(msg: &str) {
        if let Ok(mut g) = LOG.lock() {
            if let Some(f) = g.as_mut() {
                let _ = writeln!(f, "{msg}");
            }
        }
    }

    fn dir() -> &'static PathBuf {
        DIR.get_or_init(|| win::dll_dir().join("dfrus"))
    }

    /// Running text the game draws piece by piece: lines it wrapped itself ("Create a creature to " + "place in
    /// the arena.") and words drawn one by one in their own colors ("the " + "human " + "Duto"). A piece joins
    /// when it starts where the last one ended (same row) or at the same x one row down, in the same buffer.
    struct Para {
        /// draw function the pieces came from (addst or addst_flag): the redraw uses the same one
        which: usize,
        x: i32,
        y: i32,
        cells: usize,
        text: Vec<u8>,
        widths: Vec<i32>,
        /// each row's own text, for the row-by-row fallback
        rows: Vec<Vec<u8>>,
        end_x: i32,
        pieces: usize,
        /// pieces on the last row: a wrapped line of running text has several, a column of labels has one
        row_pieces: usize,
        /// the first row starts this many cells right of the others (an indented paragraph: item descriptions)
        indent: i32,
        space: i32,
        flag: u32,
        /// the game code (return addresses) that drew the pieces
        callers: Vec<usize>,
        /// some row has several pieces (running text with names in their colors), not a column of one piece a row
        multi: bool,
    }

    impl Para {
        /// where row `i` starts
        fn row_x(&self, i: usize) -> i32 {
            self.x + if i == 0 { self.indent } else { 0 }
        }
    }
    static PARA: Mutex<Option<Para>> = Mutex::new(None);
    /// where text calls started (x, y) in this frame and in the previous one: a translation may only spread
    /// into cells no other text is drawn to, also text the game draws after it in the same frame ("10 pts"
    /// right of an item name)
    /// (x, y, layer cells): text on another layer (the map under a hover box) is no neighbour of this row
    static STARTS: Mutex<crate::Starts> = Mutex::new([Vec::new(), Vec::new()]);

    /// the first text start in cells from..to of row y on this layer slot (text of another layer, the map under a
    /// hover box, is no neighbour), and its frame
    fn next_start(from: i32, to: i32, y: i32, slot: usize) -> Option<(i32, usize)> {
        STARTS.lock().ok().and_then(|s| crate::first_start(&s, slot, y, from, to))
    }

    /// W1: where each piece ended, this frame (0) and the one before (1); places whose next start is a fixed column
    static ENDS: Mutex<[crate::Ends; 2]> = Mutex::new([Vec::new(), Vec::new()]);
    static FIXED: Mutex<Vec<(i32, i32, usize)>> = Mutex::new(Vec::new());

    /// The start that limits a piece at (x, y) of `en` English cells in cells from..to: a piece the game draws at
    /// this one's cursor moves with the translation (crate::limiting_start)
    fn limit_start(x: i32, y: i32, en: i32, from: i32, to: i32, slot: usize) -> Option<(i32, usize)> {
        let (Ok(starts), Ok(ends), Ok(mut fixed)) = (STARTS.lock(), ENDS.lock(), FIXED.lock()) else { return None };
        let known = fixed.contains(&(x, y, slot));
        let (start, stayed) = crate::limiting_start(&starts, &ends[1], slot, x, y, en, from, to, known);
        if stayed && !known {
            if fixed.len() > 4096 {
                fixed.clear();
            }
            fixed.push((x, y, slot));
        }
        start
    }

    /// after a piece was drawn: where its cursor ended (W1)
    unsafe fn record_end(which: usize, gps: *mut u8, x: i32, y: i32) {
        let (ex, ey) = (*(gps.add(GPS_SCREENX) as *const i32), *(gps.add(GPS_SCREENY) as *const i32));
        if ey == y && ex > x {
            if let Ok(mut e) = ENDS.lock() {
                if e[0].len() < 20_000 {
                    e[0].push((x, y, crate::layer_slot(which), ex));
                }
            }
        }
    }

    fn taken(from: i32, to: i32, y: i32, slot: usize) -> bool {
        next_start(from, to, y, slot).is_some()
    }

    /// The last piece drawn translated on its own. If the next piece starts right where its English ended, it
    /// was a word of running text ("Strike " + "the earth!"): it is put back in English and joins the text.
    #[derive(Clone)]
    struct Last {
        which: usize,
        cells: usize,
        x: i32,
        y: i32,
        src: Vec<u8>,
        drawn: i32,
        space: i32,
        flag: u32,
        caller: usize,
    }
    static LAST: Mutex<Option<Last>> = Mutex::new(None);
    /// The pieces translated alone in this pass: the first row of a paragraph may be one of them although other
    /// text was drawn after it ("Locations such as taverns, temples", then a button, then "and libraries ...")
    static RECENT: Mutex<Vec<Last>> = Mutex::new(Vec::new());

    /// The last string drawn, for labels the game draws in two rows under an icon ("Finished" over "Goods").
    struct Stacked {
        which: usize,
        cells: usize,
        y: i32,
        /// cells as drawn (after translation and centering)
        x: i32,
        len: i32,
        /// where the game placed the English: first cell and doubled center
        x0: i32,
        center2: i32,
        src: Vec<u8>,
        just: u8,
        space: i32,
        flag: u32,
    }
    static STACK: Mutex<Option<Stacked>> = Mutex::new(None);

    /// A short string drawn one row below the previous one with the same center: if the two read as one known
    /// label ("Finished" + "Goods" = "Finished goods"), its translation is drawn over both rows, split at the
    /// space nearest the middle, each row centered. Returns whether it drew.
    unsafe fn two_row_label(which: usize, gps: *mut u8, x0: i32, y0: i32, src: &[u8]) -> bool {
        let cells = *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize);
        let Some(p) = STACK.lock().ok().and_then(|g| g.as_ref().map(|p| (p.which, p.cells, p.y, p.x, p.len, p.x0, p.center2, p.src.clone(), p.just, p.space, p.flag))) else { return false };
        let (pw, pc, py, px, plen, px0, c_prev, psrc, pjust, pspace, pflag) = p;
        let len = src.len() as i32;
        let c_cur = x0 * 2 + len; // doubled centers
        let left = px0 == x0; // left-aligned rows, else centered under an icon
        if pw != which || pc != cells || py + 1 != y0 || (!left && (c_prev - c_cur).abs() > 2) || len > 20 || psrc.len() > 20
            || !src.first().is_some_and(u8::is_ascii_alphabetic) || psrc.is_empty()
            // the same text one row down is one label drawn twice (the legends trail, flags 8 and 10), not two halves
            || psrc == src {
            return false;
        }
        let mut second = src.to_vec();
        second[0] = second[0].to_ascii_lowercase();
        let joined = [psrc.trim_ascii_end(), b" ", &second].concat();
        // only a ready label of the dictionary reads across two rows ("Finished" + "Goods"); a phrase the parser
        // builds from any two words is two separate rows (a tile list: "Dense grama" over "Almonds" is not
        // "Миндали из густой пастбищной травы")
        if !STATE.lock().ok().is_some_and(|g| g.as_ref().is_some_and(|st| st.tr.is_dict_row(&joined))) {
            return false;
        }
        let Some(t) = lookup(&joined) else { return false };
        let ru = &t.bytes[..t.bytes.len() - 1];
        let mid = ru.len() / 2;
        let rows: Vec<&[u8]> = match ru.iter().enumerate().filter(|(_, c)| **c == b' ').min_by_key(|(i, _)| i.abs_diff(mid)) {
            Some((i, _)) => vec![&ru[..i], &ru[i + 1..]],
            // one word sits on the lower row, level with the one-row labels beside it
            None => vec![&[], ru],
        };
        let orig: Addst = core::mem::transmute(ORIG[which].load(Relaxed));
        let (sx, sy) = (gps.add(GPS_SCREENX) as *mut i32, gps.add(GPS_SCREENY) as *mut i32);
        (*sx, *sy) = (px, py);
        orig(gps, &MsvcString::borrowed(&[vec![b' '; plen.max(0) as usize], vec![0]].concat()), pjust, pspace, pflag);
        for (i, row) in rows.iter().enumerate().filter(|(_, r)| !r.is_empty()) {
            (*sx, *sy) = (if left { x0 } else { (c_prev - row.len() as i32) / 2 }, py + i as i32);
            orig(gps, &MsvcString::borrowed(&[row.to_vec(), vec![0]].concat()), pjust, pspace, pflag);
        }
        if let Ok(mut g) = STACK.lock() {
            *g = None;
        }
        true
    }

    unsafe fn remember_stack(which: usize, gps: *mut u8, x0: i32, x: i32, y: i32, src: &[u8], just: u8, space: i32, flag: u32) {
        let cells = *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize);
        let len = *(gps.add(GPS_SCREENX) as *const i32) - x;
        let center2 = x0 * 2 + src.len() as i32;
        if let Ok(mut g) = STACK.lock() {
            *g = Some(Stacked { which, cells, y, x, len, x0, center2, src: src.to_vec(), just, space, flag });
        }
    }

    /// `list_on`: the text so far and the new piece are both materials (a mineral list the game wrapped)
    fn joins(p: &Para, cells: usize, x: i32, y: i32, first: Option<&u8>, caller: usize, list_on: &dyn Fn() -> bool) -> (bool, bool) {
        let last_row = p.y + p.widths.len() as i32 - 1;
        let same_row = p.cells == cells && y == last_row && (x == p.end_x || x == p.end_x + 1);
        // an indented first row: the second row starts up to 8 cells further left, in the middle of a sentence
        let indented = p.widths.len() == 1 && p.indent == 0 && x < p.x && p.x - x <= 8 && first.is_some_and(goes_on);
        // a row starting with a capital goes on running text only after a row that ends like prose; a list item
        // ends with ")" or a number ("The Tall Wickedness (enemy)", "Stozu the goblin, b. 19 d. 33")
        let prose_end = p.text.trim_ascii_end().last().is_some_and(|c| c.is_ascii_lowercase() || b".!?,:;\"'".contains(c));
        let item_break = first.is_some_and(|c| c.is_ascii_uppercase()) && !prose_end;
        // one row down, a capital from game code that drew none of the text is a separate label (world map: soil,
        // minerals and "Flux stone layer" rows, one call site each); a wrapped row comes from the same drawing code. So
        // is a number (the date under a save's name on the load list, 2026-12-04)
        let other_label = first.is_some_and(|c| c.is_ascii_uppercase() || c.is_ascii_digit()) && caller != 0 && !p.callers.contains(&caller) && !list_on();
        let item_break = item_break || other_label;
        let next_row = p.cells == cells && (p.x == x || indented) && y == last_row + 1 && !item_break;
        (same_row, next_row)
    }

    /// A mineral list goes on onto the row the game wrapped it to: the text so far and the piece are all materials.
    /// Asked only for a capital from other game code (else the answer does not matter), so the lock is rare.
    fn list_goes_on(p: &Para, src: &[u8]) -> bool {
        src.first().is_some_and(u8::is_ascii_uppercase)
            && STATE.lock().ok().and_then(|g| g.as_ref().map(|st| st.tr.material_list(&p.text) && st.tr.material_list(src.trim_ascii()))).unwrap_or(false)
    }

    /// True when a piece at (x, y) continues collected running text: then it must not be translated alone.
    /// One row down, a piece goes on after a row of several pieces (wrapped running text), or when it starts
    /// in lowercase ("member to give orders,"): a column of labels starts each row with a capital.
    /// addst and addst_flag draw into the same layer: legends sentences mix them word by word
    fn same_layer(a: usize, b: usize) -> bool {
        (a == 1) == (b == 1)
    }

    /// The last row is a row of prose the game wrapped: it ends with the space the wrapper leaves after its last word and
    /// holds several words, and the same code draws the next row. Then a row starting with a capital goes on too (an item
    /// description: "... an image of Etur " / "Ringedoil the dwarf and ...", user report 2026-12-01); a column of
    /// labels has no trailing space or one word per row
    fn wrapped_row(p: &Para, caller: usize) -> bool {
        let row = p.rows.last().map_or(&[][..], |r| &r[..]);
        row.ends_with(b" ") && row.trim_ascii().split(|c| *c == b' ').filter(|w| !w.is_empty()).count() >= 4 && p.callers.contains(&caller)
    }

    /// A row that starts like the middle of a sentence: lowercase, or a number ("3-wide path to the depot.")
    fn goes_on(c: &u8) -> bool {
        c.is_ascii_lowercase() || c.is_ascii_digit()
    }

    /// A number alone under a one-word label is its value (the adventure speed box: "Walk" over "1.000"), not the
    /// next row of wrapped text
    fn value_under(label: &[u8], src: &[u8]) -> bool {
        !label.trim_ascii().contains(&b' ') && src.iter().all(|c| c.is_ascii_digit() || b".,%".contains(c))
    }

    fn continues(which: usize, cells: usize, x: i32, y: i32, src: &[u8], caller: usize) -> bool {
        PARA.lock().is_ok_and(|g| goes_into(&g, which, cells, x, y, src, caller))
    }

    fn goes_into(para: &Option<Para>, which: usize, cells: usize, x: i32, y: i32, src: &[u8], caller: usize) -> bool {
        para.as_ref().filter(|p| same_layer(p.which, which)).is_some_and(|p| match joins(p, cells, x, y, src.first(), caller, &|| list_goes_on(p, src)) {
            (true, _) => true,
            (_, true) => p.row_pieces >= 2 || src.first().is_some_and(goes_on) || wrapped_row(p, caller),
            _ => false,
        })
    }

    /// Appends an untranslated piece to the running text (or starts one when it ends open).
    fn paragraph(which: usize, src: &[u8], cells: usize, x: i32, y: i32, just: u8, space: i32, flag: u32, caller: usize) {
        if let Ok(mut guard) = PARA.lock() {
            add(&mut guard, which, src, cells, x, y, just, space, flag, caller);
        }
    }

    fn add(guard: &mut Option<Para>, which: usize, src: &[u8], cells: usize, x: i32, y: i32, just: u8, space: i32, flag: u32, caller: usize) {
        let (same_row, next_row) = guard.as_ref().filter(|p| same_layer(p.which, which)).map_or((false, false), |p| joins(p, cells, x, y, src.first(), caller, &|| list_goes_on(p, src)));
        if just != 0 || (!same_row && !next_row) {
            *guard = None; // centered/right-aligned pieces: the redraw assumes left alignment
            if just != 0 {
                return;
            }
        }
        // a piece without a closing mark may go on: hardcoded dialog lines have no trailing space
        // an abbreviation before its number ("d. " + "2" in the legends figure list, V7) goes on too
        // a prose row the wrapper ended at a sentence end goes on as well (the next row of the same description)
        let ends_open = src.len() > 1 && (!matches!(src.trim_ascii_end().last(), Some(b'.' | b'!' | b'?' | b':')) || crate::abbrev_piece(src)
            || crate::prose_row(src));
        // nor does a piece without letters or digits start one (", " between a name and the next label): nothing in
        // it to translate, and the label after it would be swallowed. A number does ("114" + " to " + "768")
        if guard.is_none() && (!ends_open || !src.iter().any(u8::is_ascii_alphanumeric)) {
            // a closed lone text (label, menu item): translated on its own
            if !ends_open && lookup(src.trim_ascii()).is_none() {
                crate::online::ask(src);
            }
            return;
        }
        let p = guard.get_or_insert(Para { which, x, y, cells, text: Vec::new(), widths: Vec::new(), rows: Vec::new(), end_x: x, pieces: 0, row_pieces: 0, indent: 0, space, flag, callers: Vec::new(), multi: false });
        if next_row && x < p.x {
            (p.indent, p.x) = (p.x - x, x);
        }
        let gap = (same_row && x == p.end_x + 1) || next_row;
        if gap && p.text.last().is_some_and(|c| *c != b' ') {
            p.text.push(b' ');
        }
        p.text.extend_from_slice(src);
        match p.widths.last_mut() {
            Some(w) if same_row => {
                *w = x + src.len() as i32 - p.x;
                p.row_pieces += 1;
                p.multi = true;
                let row = p.rows.last_mut().unwrap();
                row.resize((x - p.x) as usize, b' ');
                row.extend_from_slice(src);
            }
            _ => {
                p.widths.push(src.len() as i32);
                p.row_pieces = 1;
                p.rows.push(src.to_vec());
            }
        }
        p.end_x = x + src.len() as i32;
        p.pieces += 1;
        if !p.callers.contains(&caller) {
            p.callers.push(caller);
        }
    }

    /// The running text ended: draws its translation over the English, re-wrapped to the same width. Extra rows
    /// are used only if they are blank; otherwise the English stays (a cut-off translation is worse than none).
    unsafe fn flush(gps: *mut u8) {
        let Some(p) = PARA.lock().ok().and_then(|mut g| g.take()) else { return };
        if TRACE.load(Relaxed) > 0 {
            tlog(&format!("flush {} pieces at {},{} [{}]", p.pieces, p.x, p.y, decode(&p.text)));
        }
        if p.pieces < 2 {
            if lookup(p.text.trim_ascii_end()).is_none() {
                crate::online::ask(&p.text);
            }
            return;
        }
        draw_para(gps, p);
    }

    /// Rows of one piece each whose first letters differ in color are separate items (the list of what lies on a
    /// tile: "granite boulder", "dwarf blood", one color each): each run of one color is translated on its own.
    unsafe fn color_runs(gps: *mut u8, p: &Para) -> Option<Vec<Para>> {
        if p.multi || p.rows.len() < 2 {
            return None;
        }
        let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let fg = |i: usize| cell(p.cells as *const u8, dims, p.row_x(i), p.y + i as i32).map(|c| core::ptr::read(c.add(1) as *const [u8; 3]));
        let cols: Vec<_> = (0..p.rows.len()).map(fg).collect();
        let cuts: Vec<usize> = (1..cols.len()).filter(|&i| cols[i] != cols[i - 1]).collect();
        if cuts.is_empty() {
            return None;
        }
        let bounds: Vec<usize> = [vec![0], cuts, vec![p.rows.len()]].concat();
        Some(bounds.windows(2).map(|b| {
            let rows = p.rows[b[0]..b[1]].to_vec();
            Para { which: p.which, x: p.x, y: p.y + b[0] as i32, cells: p.cells, text: rows.iter().map(|r| r.trim_ascii_end()).collect::<Vec<_>>().join(&b' '),
                widths: p.widths[b[0]..b[1]].to_vec(), end_x: 0, pieces: 2, row_pieces: 1, indent: if b[0] == 0 { p.indent } else { 0 },
                space: p.space, flag: p.flag, callers: Vec::new(), multi: false, rows }
        }).collect())
    }

    /// Cells a text of `en` cells drawn at (x, y) may fill for a wording of `ru` cells: the free cells of its own
    /// layer up to text, a sprite (a frame) or another background (the box around it is often wider than the
    /// English: tile hover, L13); just the English width where a text starts in between.
    unsafe fn layer_room(gps: *mut u8, which: usize, cells: usize, x: i32, y: i32, en: usize, ru: usize) -> usize {
        let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let sprites = LAYERS[(which == 1) as usize].1.map(|o| *(gps.add(o) as *const *const i32));
        let ok = en > 0 && x >= 0 && (0..dims.1).contains(&y) && x + en as i32 <= dims.0 && dims.0 <= 1000 && dims.1 <= 1000;
        if !ok {
            return en;
        }
        // up to the next text start of this layer, this frame or the one before (V1: the price right of a name)
        let limit = crate::room_to_start(x, en, limit_start(x, y, en as i32, x + en as i32, x + ru as i32 + 1, crate::layer_slot(which))).unwrap_or(usize::MAX);
        // a layer whose cells cannot be read: only the text starts limit it (the rule before the layer was read)
        if cells == 0 || sprites.iter().any(|s| s.is_null()) {
            return ru.max(en).min(limit);
        }
        let cells = cells as *const u8;
        let row = |i: usize| {
            let c = ((x + i as i32) * dims.1 + y) as usize;
            (*cells.add(c * 8), *sprites[0].add(c), *sprites[1].add(c), *sprites[2].add(c))
        };
        crate::row_budget(row, (dims.0 - x) as usize, en).saturating_sub(1).max(en).min(limit)
    }

    unsafe fn draw_para(gps: *mut u8, p: Para) {
        if let Some(runs) = color_runs(gps, &p) {
            return runs.into_iter().for_each(|r| draw_para(gps, r));
        }
        let orig: Addst = core::mem::transmute(ORIG[p.which].load(Relaxed));
        let (sx, sy) = (gps.add(GPS_SCREENX) as *mut i32, gps.add(GPS_SCREENY) as *mut i32);
        // the whole does not translate or fit (a name above its title: "Kivish Mishimdegël" / "expedition
        // leader"): each row that translates on its own and fits its width is drawn; the others stay
        let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let room = |x: i32, y: i32, en: usize, ru: usize| layer_room(gps, p.which, p.cells, x, y, en, ru);
        let by_rows = || {
            let (end_x, end_y) = (*sx, *sy);
            for (i, row) in p.rows.iter().enumerate() {
                let en = row.trim_ascii_end();
                let Some(t) = lookup(en) else { continue };
                let w = p.widths[i] as usize;
                // the full wording first, then the short one, each in the free cells of its own layer (L13); with
                // no room for either the English stays, never a cut (P11)
                let room = |n: usize| if n <= w { w } else { room(p.row_x(i), p.y + i as i32, w, n) };
                let alt: Vec<Vec<u8>> = crate::text::compact_all(&decode(&t.bytes[..t.bytes.len() - 1])).iter().map(|c| [encode(c), vec![0]].concat()).collect();
                let words: Vec<&[u8]> = [t.full.as_deref(), Some(&t.bytes[..])].into_iter().flatten().chain(alt.iter().map(|a| &a[..])).map(|b| &b[..b.len() - 1]).collect();
                let ru = match crate::pick_wording(en, &words, |ru| ru.len() <= room(ru.len())) {
                    Ok(ru) => ru,
                    Err(miss) => {
                        if let Some(ru) = miss {
                            p11_miss(en, ru, room(ru.len()));
                        }
                        continue;
                    }
                };
                (*sx, *sy) = (p.row_x(i), p.y + i as i32);
                orig(gps, &MsvcString::borrowed(&[vec![b' '; p.widths[i] as usize], vec![0]].concat()), 0, p.space, p.flag);
                (*sx, *sy) = (p.row_x(i), p.y + i as i32);
                orig(gps, &MsvcString::borrowed(&[ru.to_vec(), vec![0]].concat()), 0, p.space, p.flag);
            }
            (*sx, *sy) = (end_x, end_y);
        };
        // a column of one piece a row where every row translates on its own is a list of separate items (what lies
        // on a tile: "pecans" over "thick meadow-grass", same color): joined, the rows would read as one phrase
        // ("Пеканы из густого луговика")
        // (rows of prose sentences are one description, not items: they re-wrap as a whole)
        let prose = p.rows[..p.rows.len() - 1].iter().all(|r| crate::prose_row(r));
        if !p.multi && p.rows.len() > 1 && !prose && p.rows.iter().all(|r| lookup(r.trim_ascii_end()).is_some()) {
            return by_rows();
        }
        let Some(t) = lookup(p.text.trim_ascii_end()) else {
            crate::online::ask(&p.text);
            return by_rows();
        };
        let cells = p.cells;
        // re-wrapped below, so the full wording is used
        let z = t.full.as_ref().unwrap_or(&t.bytes);
        let ru = &z[..z.len() - 1];
        let mut width = p.widths.iter().enumerate().map(|(i, w)| p.row_x(i) - p.x + w).max().unwrap() as usize;
        // a single joined row may grow to the right into blank cells
        // shortcut: the last 5 columns are kept free (frame and a scrollbar drawn after the text), a real
        // right edge of the text box would need the window layout
        if p.widths.len() == 1 && ru.len() > width && p.x + ru.len() as i32 + 5 < dims.0
            && blank(cells as *const u8, dims, p.x + width as i32, p.x + ru.len() as i32 + 1, p.y)
            && !taken(p.x + width as i32, p.x + ru.len() as i32 + 1, p.y, crate::layer_slot(p.which)) {
            width = ru.len();
        }
        // the indent is a placeholder word of the same width, taken off after wrapping
        let pad = [vec![1u8; p.indent.max(1) as usize - 1], vec![b' ']].concat();
        let mut lines = crate::wrap(&[if p.indent > 0 { &pad[..] } else { &[][..] }, ru].concat(), width);
        if p.indent > 0 {
            let cut = (p.indent as usize).min(lines[0].len());
            lines[0].drain(..cut);
        }
        let fits = lines.iter().all(|l| l.len() <= width)
            && (p.widths.len()..lines.len()).all(|i| blank(cells as *const u8, dims, p.x, p.x + width as i32, p.y + i as i32)
                && !taken(p.x, p.x + width as i32, p.y + i as i32, crate::layer_slot(p.which)));
        if !fits {
            return by_rows();
        }
        // before drawing over the English: the Russian stems of the words colored unlike the main text
        let stems = match piece_colors(cells as *const u8, dims, &p) {
            Some((words, base)) if COLORS.load(Relaxed) => color_stems(&words, &base),
            _ => Vec::new(),
        };
        let (end_x, end_y) = (*sx, *sy);
        // the main color is that of the English words the translation dropped (the plain text); the words it
        // kept are names, which keep their own color
        let colors = piece_colors(cells as *const u8, dims, &p).map(|(words, most)| {
            let kept = |w: &[u8]| ru.windows(w.len()).any(|s| s == w);
            let mut count: Vec<(Color, usize)> = Vec::new();
            for (w, c) in words.iter().filter(|(w, _)| !kept(w)) {
                match count.iter_mut().find(|(k, _)| k == c) {
                    Some((_, n)) => *n += w.len(),
                    None => count.push((*c, w.len())),
                }
            }
            let base = count.iter().max_by_key(|(_, n)| *n).map_or(most, |(c, _)| *c);
            (words.into_iter().filter(|(_, c)| *c != base).collect::<Vec<_>>(), base)
        });
        for (i, w) in p.widths.iter().enumerate() {
            (*sx, *sy) = (p.row_x(i), p.y + i as i32);
            orig(gps, &MsvcString::borrowed(&[vec![b' '; *w as usize], vec![0]].concat()), 0, p.space, p.flag);
        }
        for (i, l) in lines.iter().enumerate() {
            (*sx, *sy) = (p.row_x(i), p.y + i as i32);
            orig(gps, &MsvcString::borrowed(&[l.clone(), vec![0]].concat()), 0, p.space, p.flag);
            if let Some((words, base)) = &colors {
                recolor(cells as *mut u8, dims, p.row_x(i), p.y + i as i32, l, words, base);
                if COLORS.load(Relaxed) {
                    paint_stems(cells as *mut u8, dims, p.row_x(i), p.y + i as i32, l, &stems);
                }
            }
        }
        (*sx, *sy) = (end_x, end_y);
    }

    type Color = [u8; 7];

    /// The cell of (x, y) in a layer buffer: 8 bytes (character, foreground rgb, background rgb, spare).
    unsafe fn cell(cells: *const u8, (dimx, dimy): (i32, i32), x: i32, y: i32) -> Option<*const u8> {
        let ok = !cells.is_null() && (0..dimx).contains(&x) && (0..dimy).contains(&y) && dimx <= 1000 && dimy <= 1000;
        ok.then(|| cells.add(((x * dimy + y) * 8) as usize))
    }

    /// Colors of the English words as the game drew them, and the color most of the text has. Names stay
    /// English in the translation, so they get their own color back (legends: figures, sites, groups).
    unsafe fn piece_colors(cells: *const u8, dims: (i32, i32), p: &Para) -> Option<(Vec<(Vec<u8>, Color)>, Color)> {
        let mut words: Vec<(Vec<u8>, Color)> = Vec::new();
        let mut count: Vec<(Color, usize)> = Vec::new();
        for (i, w) in p.widths.iter().enumerate() {
            let mut cur: Option<(Vec<u8>, Color)> = None;
            for x in p.row_x(i)..=p.row_x(i) + w {
                let c = cell(cells, dims, x, p.y + i as i32)?;
                let ch = if x < p.row_x(i) + w { *c } else { b' ' };
                if matches!(ch, 0 | b' ') {
                    words.extend(cur.take());
                    continue;
                }
                let col: Color = core::ptr::read(c.add(1) as *const Color);
                match count.iter_mut().find(|(k, _)| *k == col) {
                    Some((_, n)) => *n += 1,
                    None => count.push((col, 1)),
                }
                cur.get_or_insert_with(|| (Vec::new(), col)).0.push(ch);
            }
        }
        let base = count.iter().max_by_key(|(_, n)| *n)?.0;
        Some((words, base))
    }

    /// Paints a drawn row in the text's main color, then every English word of another color found in it.
    unsafe fn recolor(cells: *mut u8, dims: (i32, i32), x0: i32, y: i32, row: &[u8], words: &[(Vec<u8>, Color)], base: &Color) {
        let paint = |from: usize, len: usize, col: &Color| {
            for k in from..from + len {
                if let Some(c) = cell(cells, dims, x0 + k as i32, y) {
                    core::ptr::write(c.add(1) as *mut Color, *col);
                }
            }
        };
        paint(0, row.len(), base);
        let letter = |b: u8| b.is_ascii_alphanumeric() || b >= 128;
        for (w, col) in words {
            let w = w.strip_suffix(b".").or_else(|| w.strip_suffix(b",")).unwrap_or(w);
            if w.len() < 2 {
                continue;
            }
            let mut i = 0;
            while let Some(at) = row[i..].windows(w.len()).position(|s| s == w).map(|a| a + i) {
                let before = at == 0 || !letter(row[at - 1]);
                let after = at + w.len() >= row.len() || !letter(row[at + w.len()]);
                if before && after {
                    paint(at, w.len(), col);
                }
                i = at + 1;
            }
        }
    }

    /// The translation of each specially colored word, its ending cut off so that any case form matches.
    fn color_stems(words: &[(Vec<u8>, Color)], base: &Color) -> Vec<(Vec<u8>, Color)> {
        let mut out = Vec::new();
        for (w, col) in words.iter().filter(|(_, c)| c != base) {
            let w: Vec<u8> = w.iter().copied().filter(u8::is_ascii_alphabetic).collect();
            if w.len() < 3 {
                continue;
            }
            let Some(t) = lookup(&w) else {
                crate::online::ask(&w);
                continue;
            };
            for ru in t.bytes[..t.bytes.len() - 1].split(|&b| b == b' ').filter(|r| r.len() >= 3) {
                let keep = if ru.len() > 4 { ru.len() - 2 } else { ru.len() - 1 };
                out.push((ru[..keep].to_vec(), *col));
            }
        }
        out
    }

    /// Colors every word of the row that starts with one of the stems.
    unsafe fn paint_stems(cells: *mut u8, dims: (i32, i32), x0: i32, y: i32, row: &[u8], stems: &[(Vec<u8>, Color)]) {
        let letter = |b: u8| b.is_ascii_alphanumeric() || b >= 128;
        let mut at = 0;
        for word in row.split(|&b| !letter(b)) {
            if let Some((_, col)) = stems.iter().find(|(s, _)| word.to_ascii_lowercase().starts_with(&s.to_ascii_lowercase())) {
                for k in at..at + word.len() {
                    if let Some(c) = cell(cells, dims, x0 + k as i32, y) {
                        core::ptr::write(c.add(1) as *mut Color, *col);
                    }
                }
            }
            at += word.len() + 1;
        }
    }

    /// A piece starts at (x, y): undoes a lone translated word it continues, ends running text it does not
    /// continue. Returns whether it continues running text (then it is not translated alone).
    unsafe fn running_text(gps: *mut u8, which: usize, x: i32, y: i32, src: &[u8], caller: usize) -> bool {
        let cells = *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize);
        // the same text one row down is one label in the big font, its top and bottom halves (the adventure date,
        // flags 8 and 10): no wrapped row of the text above
        let row_above = |l: &Last| same_layer(l.which, which) && l.cells == cells && l.y + 1 == y && l.x == x && src.first().is_some_and(goes_on) && l.src != src && !value_under(&l.src, src);
        let last = LAST.lock().ok().and_then(|mut g| g.take());
        let last = match last {
            Some(l) if l.y == y || row_above(&l) => Some(l),
            _ if !continues(which, cells, x, y, src, caller) => RECENT.lock().ok().and_then(|mut r| r.iter().rposition(|l| row_above(l)).map(|i| r.remove(i))),
            _ => None,
        };
        if let Some(l) = last {
            let end = l.x + l.src.len() as i32;
            // a word of running text ("Strike " + "the earth!"), or the first row of wrapped text that has a
            // translation of its own ("Select a squad or squad" + one row down "member to give orders,")
            let next_row = l.y + 1 == y && l.x == x && src.first().is_some_and(goes_on) && l.src != src && !value_under(&l.src, src);
            let column = crate::column_number(src, x == end + 1, caller == l.caller);
            if same_layer(l.which, which) && l.cells == cells && ((l.y == y && (x == end || x == end + 1) && !column) || next_row) {
                let orig: Addst = core::mem::transmute(ORIG[l.which].load(Relaxed));
                let (sx, sy) = (gps.add(GPS_SCREENX) as *mut i32, gps.add(GPS_SCREENY) as *mut i32);
                let (end_x, end_y) = (*sx, *sy);
                for text in [vec![b' '; l.drawn.max(0) as usize], l.src.clone()] {
                    (*sx, *sy) = (l.x, l.y);
                    orig(gps, &MsvcString::borrowed(&[text, vec![0]].concat()), 0, l.space, l.flag);
                }
                (*sx, *sy) = (end_x, end_y);
                flush(gps);
                paragraph(l.which, &l.src, cells, l.x, l.y, 0, l.space, l.flag, l.caller);
            }
        }
        let cont = continues(which, cells, x, y, src, caller);
        if !cont {
            flush(gps);
        }
        cont
    }

    fn config_get(text: &str, key: &str) -> Option<String> {
        text.lines().find_map(|l| l.trim().strip_prefix(key)?.strip_prefix('=').map(|v| v.trim().to_string()))
    }

    /// Sets `key=value` in dfrus/config.txt, the other lines kept (lang first, as the installer writes it)
    fn save_config(key: &str, value: &str) {
        let path = dir().join("config.txt");
        let old = std::fs::read_to_string(&path).unwrap_or_default();
        let mut lines: Vec<String> = old.lines().filter(|l| !l.trim().starts_with(&format!("{key}="))).map(String::from).collect();
        lines.insert(if key == "lang" { 0 } else { lines.len() }, format!("{key}={value}"));
        if let Err(e) = std::fs::write(&path, lines.join("\r\n") + "\r\n") {
            log(&format!("cannot save config: {e}"));
        }
    }

    // ---- text hooks ----

    fn lookup(bytes: &[u8]) -> Option<Arc<Translation>> {
        let mut guard = STATE.lock().ok()?;
        let st = guard.as_mut()?;
        for name in st.tr.note_subject(bytes) {
            // lines that name the page figure alone took her gender from the page they were first drawn on
            let word = |k: &[u8], i: usize| k.get(i).is_none_or(|c| !c.is_ascii_alphabetic());
            st.cache.retain(|k, _| !k.windows(name.len()).enumerate()
                .any(|(i, w)| w == &name[..] && (i == 0 || word(k, i - 1)) && word(k, i + name.len())));
        }
        if let Some(hit) = st.cache.get(bytes) {
            return hit.clone();
        }
        let r = st.tr.translate_with(bytes, COMBAT.load(Relaxed)).or_else(|| {
            let ru = crate::online::get(bytes)?;
            Some(Translation { bytes: [crate::text::encode(&ru), vec![0]].concat(), center: false, full: None, right: false, budget: Default::default() })
        }).map(Arc::new);
        let partial = std::mem::take(&mut *st.tr.misses.borrow_mut());
        // the row ends in a sentence the next row finishes: no translation alone, so the running text takes it
        let r = r.filter(|_| !crate::open_tail(bytes, &partial));
        if let Some(f) = st.capture.as_mut() {
            for m in &partial {
                let _ = writeln!(f, "{}", decode(m));
            }
            if r.is_none() && bytes.iter().any(u8::is_ascii_alphabetic) {
                let _ = writeln!(f, "{}", decode(bytes));
            }
        }
        if st.cache.len() > 50_000 {
            st.cache.clear();
        }
        st.cache.insert(bytes.into(), r.clone());
        r
    }

    /// The translation of `num` + `piece` without the number's own bytes: the part the piece draws.
    fn lookup_after(num: &[u8], piece: &[u8]) -> Option<Arc<Translation>> {
        let t = lookup(&[num, piece].concat())?;
        let rest = |b: &Vec<u8>| b.strip_prefix(num).map(<[u8]>::to_vec);
        Some(Arc::new(Translation { bytes: rest(&t.bytes)?, center: false, full: t.full.as_ref().and_then(rest), right: false, budget: Default::default() }))
    }

    /// P11 (no cuts): a translation with no room in its field keeps the English and, in capture mode, goes to
    /// budget.txt with stop "P11" (cells free, Russian length, P11, English, Russian), so the next capture names the
    /// field that needs a shorter full wording.
    fn p11_miss(en: &[u8], ru: &[u8], room: usize) {
        use std::hash::{Hash, Hasher};
        let Ok(mut guard) = STATE.lock() else { return };
        let Some(st) = guard.as_mut().filter(|st| st.capture.is_some()) else { return };
        let mut h = std::collections::hash_map::DefaultHasher::new();
        en.hash(&mut h);
        if st.seen_budget.insert((h.finish() as usize, room.min(u16::MAX as usize) as u16)) {
            let line = format!("{room}\t{}\tP11\t{}\t{}\n", ru.len(), decode(en), decode(ru));
            if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(dir().join("budget.txt")) {
                let _ = f.write_all(line.as_bytes());
            }
        }
    }

    /// the game passes justification in the low bits; legends text leaves garbage above them (0x30, 0x70, 0xf0).
    /// 4 is not_truncated (df-structures `justification`): left-aligned, drawn word by word in legends lists
    /// ("Dark" + "Pits"), so it joins like left text. 3 is justify_cont, also drawn at x (the world generation
    /// status "Forming lakes" j3 + " and minerals..." at its end)
    fn align_of(just: u8) -> u8 {
        match just & 0x0f { 3 | 4 => 0, a => a }
    }

    #[cfg(test)]
    mod join_tests {
        use super::*;

        /// Untranslated pieces (layer, x, y, caller, text) through the joiner: the texts it would translate as one
        fn texts(pieces: &[(usize, i32, i32, usize, &str)]) -> Vec<String> {
            let (mut para, mut out) = (None::<Para>, Vec::new());
            let take = |p: Option<Para>, out: &mut Vec<String>| out.extend(p.map(|p| String::from_utf8(p.text).unwrap()));
            for &(which, x, y, caller, s) in pieces {
                if !goes_into(&para, which, 1, x, y, s.as_bytes(), caller) {
                    take(para.take(), &mut out);
                }
                add(&mut para, which, s.as_bytes(), 1, x, y, 0, 0, 0, caller);
            }
            take(para, &mut out);
            out
        }

        #[test]
        fn a_material_list_goes_on_onto_its_next_row() {
            // world map: "Platinum" starts the wrapped row from another call site (0x1066a6d) than the row above;
            // it goes on the list only when both are materials ("Flux stone layer" below stays apart)
            let mut para = None;
            add(&mut para, 0, b"Iron", 1, 144, 17, 0, 0, 0, 0x10669a5);
            let p = para.as_ref().unwrap();
            assert_eq!(joins(p, 1, 144, 18, Some(&b'P'), 0x1066a6d, &|| true), (false, true));
            assert_eq!(joins(p, 1, 144, 18, Some(&b'F'), 0x1066b3c, &|| false), (false, false));
        }

        #[test]
        fn rows_from_other_game_code_stay_apart() {
            // world map panel: the minerals wrap over two rows from one loop, the layer row below is its own call
            let (minerals, layer) = (0xe1701f, 0xe17100);
            let got = texts(&[
                (0, 144, 20, minerals, "Iron"), (0, 149, 20, minerals, "Gold"), (0, 154, 20, minerals, "Silver"),
                (0, 144, 21, minerals, "Platinum"), (0, 153, 21, minerals, "Tin"), (0, 157, 21, minerals, "Lead"),
                (0, 144, 22, layer, "Flux stone layer"),
            ]);
            assert_eq!(got, ["Iron Gold Silver Platinum Tin Lead", "Flux stone layer"]);
        }

        #[test]
        fn an_item_description_goes_on_at_a_capital() {
            // report_1796125271: one piece per row, the game's wrapper leaves a space after each row's last word; a row
            // starting with a name or a new sentence is still the same description
            let d = 0x156deb;
            let got = texts(&[
                (0, 96, 12, d, "bands of billon.  On the item is an image of Etur "),
                (0, 96, 13, d, "Ringedoil the dwarf and Carriedlove the andesite mug "),
                (0, 96, 14, d, "in andesite.  Etur Ringedoil is raising Carriedlove.  "),
                (0, 96, 15, d, "The artwork relates to the creation of Carriedlove in "),
                (0, 101, 20, 0x158011, "In alder Chest"),
            ]);
            assert_eq!(got.len(), 2, "{got:?}");
            assert!(got[0].ends_with("Carriedlove in "), "{got:?}");
        }

        #[test]
        fn separator_starts_no_text() {
            // save list: the game draws ", " after the (translated) world name, then the mode word: no running text
            let got = texts(&[(0, 83, 36, 0x2626b7, ", "), (0, 85, 36, 0x262761, "Fortress")]);
            assert_eq!(got, ["Fortress"]);
            // a number does start one: settings draw "Range: ", "114", " to ", "768" (0x1072090)
            let got = texts(&[(0, 9, 20, 0x10720b1, "114"), (0, 12, 20, 0x1072109, " to "), (0, 16, 20, 0x1072132, "768")]);
            assert_eq!(got, ["114 to 768"]);
        }

        #[test]
        fn legends_sentence_still_joins() {
            // words from addst (text) and addst_flag (names), a wrapped row starting with a name or a lowercase word
            let (text, name) = (0x100, 0x200);
            let got = texts(&[
                (0, 1, 5, text, "the "), (2, 5, 5, name, "Dark"), (0, 9, 5, text, " "), (2, 10, 5, name, "Fortress"),
                (0, 18, 5, text, " was attacked by"),
                (2, 1, 6, name, "Urist"), (0, 6, 6, text, " in"),
                (0, 1, 7, 0x300, "the year 102."),
            ]);
            assert_eq!(got, ["the Dark Fortress was attacked by Urist in the year 102."]);
        }

        #[test]
        fn continuation_justification_is_left() {
            assert_eq!([3, 0x33, 4, 0x34, 0, 1, 0x31, 2].map(align_of), [0, 0, 0, 0, 0, 1, 1, 2]);
        }
    }

    unsafe fn display(which: usize, gps: *mut u8, s: *const MsvcString, just: u8, space: i32, flag: u32) {
        let orig: Addst = core::mem::transmute(ORIG[which].load(Relaxed));
        let mut translated = None;
        let (x0, y0) = (*(gps.add(GPS_SCREENX) as *const i32), *(gps.add(GPS_SCREENY) as *const i32));
        let head: &[u8] = if (*s).len > 0 && (*s).len < 4096 { (*s).bytes() } else { &[] };
        if head.iter().any(|c| *c != b' ') {
            if let Ok(mut st) = STARTS.lock() {
                if st[0].len() < 20_000 {
                    st[0].push((x0, y0, crate::layer_slot(which)));
                }
            }
        }
        let align = align_of(just);
        if TRACE.load(Relaxed) > 0 {
            TRACE.fetch_sub(1, Relaxed);
            let st: Vec<String> = crate::win::exe_callers(6).iter().map(|a| format!("{a:x}")).collect();
            let layer = *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize);
            tlog(&format!("trace {which} {x0},{y0} j{just} sp{space} f{flag:x} L{:x} [{}] <{}>", layer & 0xfffff, decode(head), st.join(" ")));
        }
        if head == b"Keywords: " {
            KEYWORDS_AT.store(((y0 as u32) << 16) | (x0 + head.len() as i32) as u32, Relaxed);
        } else if RUSSIAN.load(Relaxed) && !head.is_empty() && {
            let k = KEYWORDS_AT.load(Relaxed);
            k != u32::MAX && (k >> 16) as i32 == y0 && x0 >= (k & 0xffff) as i32
        } {
            orig(gps, s, just, space, flag);
            return;
        }
        // the adventure compass (flag -1) names a quarter by its Latin letters ("SSW"); the same one letter is a
        // hotkey elsewhere ("Hotkey: S"), so no dictionary row: the compass letters are mapped here
        if RUSSIAN.load(Relaxed) && flag == u32::MAX && (1..=3).contains(&head.len()) && head.iter().all(|c| b"NSEW".contains(c)) {
            let ru: Vec<u8> = head.iter().map(|c| crate::text::encode_char(match c { b'N' => 'С', b'S' => 'Ю', b'E' => 'В', _ => 'З' }).unwrap_or(*c)).chain([0]).collect();
            orig(gps, &MsvcString::borrowed(&ru), just, space, flag);
            return;
        }
        let caller = if RUSSIAN.load(Relaxed) { crate::win::exe_caller() } else { 0 };
        let inside = RUSSIAN.load(Relaxed)
            && match std::panic::catch_unwind(|| running_text(gps, which, x0, y0, head, caller)) {
                Ok(c) => c,
                Err(_) => {
                    log("internal error in running text handling");
                    false
                }
            };
        if inside && TRACE.load(Relaxed) > 0 {
            tlog("  -> running text");
        }
        if RUSSIAN.load(Relaxed) && !inside && !head.is_empty()
            && std::panic::catch_unwind(|| two_row_label(which, gps, x0, y0, head)).unwrap_or(false) {
            return;
        }
        if RUSSIAN.load(Relaxed) && !inside && (*s).len > 0 && (*s).len < 4096 {
            let src = (*s).bytes();
            // a word drawn right after the number it counts (" pts" after "3": two draw calls, V1): translated with
            // the number so the noun agrees («3 очка», not «3 очки»); the number stays as the game drew it
            let row = *(gps.add(LAYERS[(which == 1) as usize].0) as *const *const u8);
            let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
            let num = crate::number_before(src, |dx| cell(row, dims, x0 - dx as i32, y0).map(|c| *c));
            match std::panic::catch_unwind(|| match &num { Some(n) => lookup_after(n, src).or_else(|| lookup(src)), None => lookup(src) }) {
                Ok(t) => translated = t,
                Err(_) => {
                    RUSSIAN.store(false, Relaxed);
                    log("internal error while translating; localization switched off for this session");
                }
            }
        }
        match translated {
            Some(t) => {
                let sx = gps.add(GPS_SCREENX) as *mut i32;
                if t.center {
                    let (en, ru) = ((*s).len as i32, t.bytes.len() as i32 - 1);
                    // W1 (report live6_fort_header_stocks): a centered label longer than its English never runs into
                    // the next label of its row ("Plant" as «Растения» touched "Other": «РастенияИное»); a shorter
                    // full wording that fits, else the English stays (P11)
                    let slot = crate::layer_slot(which);
                    let free = |n: i32| crate::centered_fits(x0, en, n, |a, b| next_start(a, b, y0, slot).is_some());
                    if !free(ru) {
                        let alt = crate::text::compact_all(&decode(&t.bytes[..t.bytes.len() - 1])).into_iter().map(|c| encode(&c)).find(|c| free(c.len() as i32));
                        if TRACE.load(Relaxed) > 0 {
                            tlog(&format!("  -> centered, no room for [{}]: {}", decode(&t.bytes[..t.bytes.len() - 1]), alt.as_ref().map_or("english (P11 miss)".into(), |a| format!("compact [{}]", decode(a)))));
                        }
                        match alt {
                            Some(c) => {
                                *sx = x0 + (en - c.len() as i32) / 2;
                                orig(gps, &MsvcString::borrowed(&[c, vec![0]].concat()), just, space, flag);
                            }
                            None => {
                                p11_miss((*s).bytes(), &t.bytes[..t.bytes.len() - 1], en as usize);
                                orig(gps, s, just, space, flag);
                            }
                        }
                        if LABEL_ON.load(Relaxed) {
                            draw_label(gps);
                        }
                        return;
                    }
                    *sx += (en - ru) / 2;
                }
                let x = *sx;
                // The longer variant is used only where the previous frame showed that many cells free plus a gap
                // (measure_budgets); `space` is the game's own limit for this field.
                let (cells_off, sprite_offs) = LAYERS[(which == 1) as usize];
                let y = *(gps.add(GPS_SCREENY) as *const i32);
                let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
                // a right-aligned field ("Pop" before the mood icons): the longer variant grows to the left when
                // those cells are blank, so it still ends where the English ended
                if t.right && !t.center {
                    let en = (*s).len as i32;
                    let row = *(gps.add(cells_off) as *const *const u8);
                    let pick = t.full.as_ref()
                        .filter(|f| { let d = f.len() as i32 - 1 - en; d <= 0 || blank(row, dims, x - d, x, y) })
                        .unwrap_or(&t.bytes);
                    *sx = x - (pick.len() as i32 - 1 - en).max(0);
                    orig(gps, &MsvcString::borrowed(pick), just, space, flag);
                    if LABEL_ON.load(Relaxed) {
                        draw_label(gps);
                    }
                    return;
                }
                let full = t.full.as_ref().filter(|f| {
                    let (short, long) = (t.bytes.len() as i32 - 1, f.len() as i32 - 1);
                    !t.center
                        && long < t.budget.load(Relaxed) as i32
                        && (space <= 0 || long <= space)
                        // something drawn earlier in this pass may already sit where the longer variant would go
                        && blank(*(gps.add(cells_off) as *const *const u8), dims, x + short, x + long, y)
                });
                // a translation longer than the English never runs into the next text on its row (a column the game
                // draws after it, "10 pts" right of an item name): with no room the English stays, never a cut (P11)
                let mut miss = None;
                let mut alt: Option<Vec<u8>> = None;
                // bug report trace: the start that limits it and its frame (0 = this pass, 1 = the pass before)
                let mut cut_by = None;
                if full.is_none() && !t.center {
                    let (en, ru) = ((*s).len as i32, t.bytes.len() as i32 - 1);
                    if ru > en {
                        cut_by = limit_start(x, y, en, x + en.max(1), x + ru + 1, crate::layer_slot(which));
                        // the free cells of its own layer, up to a text start, a frame or another background
                        let room = layer_room(gps, which, *(gps.add(cells_off) as *const usize), x, y, en as usize, ru as usize);
                        if room < ru as usize {
                            // a shorter full wording of a thing's name (V1: «брёвна гоблошляпника» before the price)
                            alt = crate::text::compact_all(&decode(&t.bytes[..t.bytes.len() - 1])).into_iter()
                                .map(|c| [encode(&c), vec![0]].concat())
                                .find(|c| c.len() - 1 <= room)
                                // the spaces the game leaves after a sentence ("For adventure.  ", the fate screen) are
                                // no text: dropped when only they do not fit
                                .or_else(|| {
                                    let b = &t.bytes[..t.bytes.len() - 1];
                                    let tr = b.trim_ascii_end();
                                    (tr.len() < b.len() && tr.len() <= room).then(|| [tr, &[0][..]].concat())
                                });
                            if alt.is_none() {
                                miss = Some(room);
                            }
                        }
                    }
                }
                if let Some(room) = miss {
                    // V4: whole words over the blank rows below (a list whose rows leave blank rows between them:
                    // the legends right column); each row below free of text, sprites and text starts (this frame and
                    // the one before), the same check as a wrapped paragraph
                    let cells_ptr = *(gps.add(cells_off) as *const *const u8);
                    // W2: only a whole list item wraps; a piece with more text after it on its row ("To recenter,
                    // press " + "wasd", "Points Left: " + "384") would leave that text glued to its first row
                    let alone = STARTS.lock().is_ok_and(|st| crate::wraps_alone(&st, crate::layer_slot(which), x + (*s).len as i32, y, dims.0, (*s).bytes()));
                    let lines = alone.then(|| crate::wrap_rows(&t.bytes[..t.bytes.len() - 1], room.max((*s).len as usize), 3).filter(|lines| {
                        (1..lines.len()).all(|i| {
                            let (yy, n) = (y + i as i32, lines[i].len());
                            blank(cells_ptr, dims, x, x + n as i32 + 1, yy) && !taken(x, x + n as i32 + 1, yy, crate::layer_slot(which))
                                && layer_room(gps, which, *(gps.add(cells_off) as *const usize), x, yy, 1, n) >= n
                        })
                    })).flatten();
                    if let Some(lines) = lines {
                        if TRACE.load(Relaxed) > 0 {
                            tlog(&format!("  -> wrapped over {} rows at {x} room {room} [{}] rule {}", lines.len(),
                                lines.iter().map(|l| decode(l)).collect::<Vec<_>>().join(" / "), explain((*s).bytes())));
                        }
                        let sy = gps.add(GPS_SCREENY) as *mut i32;
                        for (i, l) in lines.iter().enumerate() {
                            (*sx, *sy) = (x, y + i as i32);
                            orig(gps, &MsvcString::borrowed(&[l.to_vec(), vec![0]].concat()), just, space, flag);
                        }
                        (*sx, *sy) = (x + lines[0].len() as i32, y);
                        if LABEL_ON.load(Relaxed) {
                            draw_label(gps);
                        }
                        return;
                    }
                    p11_miss((*s).bytes(), &t.bytes[..t.bytes.len() - 1], room);
                    if TRACE.load(Relaxed) > 0 {
                        tlog(&format!("  -> english (P11 miss: room {room}) at {x} en{} ru{} next-start{cut_by:?} rule {}", (*s).len,
                            t.bytes.len() - 1, explain((*s).bytes())));
                        // why the start limits it: the cursor end of this piece last frame, and whether the place is a
                        // known fixed column (crate::limiting_start)
                        let slot = crate::layer_slot(which);
                        let end = ENDS.lock().ok().and_then(|e| e[1].iter().find(|e| e.0 == x && e.1 == y && e.2 == slot).map(|e| e.3));
                        let fixed = FIXED.lock().is_ok_and(|f| f.contains(&(x, y, slot)));
                        tlog(&format!("     end last frame {end:?}, fixed {fixed}, x0 {x0}"));
                    }
                    orig(gps, s, just, space, flag);
                    // a sentence row of a description: the rows below may join it, then the whole re-wraps in the box
                    let src = (*s).bytes();
                    if crate::prose_row(src) && std::panic::catch_unwind(|| paragraph(which, src, *(gps.add(cells_off) as *const usize), x, y, align, space, flag, caller)).is_err() {
                        log("internal error in paragraph handling");
                    }
                    if LABEL_ON.load(Relaxed) {
                        draw_label(gps);
                    }
                    return;
                }
                let pick = alt.as_ref().or(full).unwrap_or(&t.bytes);
                if TRACE.load(Relaxed) > 0 {
                    let kind = if alt.is_some() { "compact" } else if full.is_some() { "full" } else { "short" };
                    tlog(&format!("  -> {kind} at {x} [{}] en{} ru{} full{} budget{} next-start{:?} rule {}", decode(&pick[..pick.len() - 1]),
                        (*s).len, t.bytes.len() - 1, t.full.as_ref().map_or(0, |f| f.len() - 1), t.budget.load(Relaxed), cut_by,
                        explain((*s).bytes())));
                }
                orig(gps, &MsvcString::borrowed(pick), just, space, flag);
                // both halves: the fill of the other half may come after this one
                if flag == 8 || flag == 10 {
                    for fy in if flag == 8 { [y, y + 1] } else { [y - 1, y] } {
                        unfill(gps, cells_off, dims, x, fy, pick.len() as i32 - 1);
                    }
                }
                // a label ending in ':' is followed by its value, not by more running text
                let src = (*s).bytes();
                remember_stack(which, gps, x0, x, y, src, just, space, flag);
                if !t.center && align == 0 && !src.trim_ascii_end().ends_with(b":") {
                    if let Ok(mut l) = LAST.lock() {
                        let cells = *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize);
                        *l = Some(Last { which, cells, x, y, src: src.to_vec(), drawn: *sx - x, space, flag, caller });
                        if let (Some(l), Ok(mut r)) = (l.as_ref(), RECENT.lock()) {
                            if r.len() < 64 {
                                r.push(l.clone());
                            }
                        }
                    }
                }
                if t.full.is_some() && !t.center && *sx > x {
                    let main = *(gps.add(GPS_SCREEN) as *const usize);
                    if BUFFERS[0].load(Relaxed) != main {
                        BUFFERS[1].store(BUFFERS[0].swap(main, Relaxed), Relaxed);
                    }
                    if let Ok(mut d) = DRAWN.lock() {
                        if d.len() < 8192 {
                            d.push(Drawn {
                                t: t.clone(),
                                full: full.is_some(),
                                x,
                                y,
                                len: *sx - x,
                                dims,
                                main,
                                cells: *(gps.add(cells_off) as *const usize),
                                sprites: sprite_offs.map(|o| *(gps.add(o) as *const usize)),
                            });
                        }
                    }
                }
            }
            None => {
                orig(gps, s, just, space, flag);
                if TRACE.load(Relaxed) > 0 && !inside {
                    tlog("  -> no row for this piece (English unless a running text joins it)");
                }
                // the justification byte is not always one (legends lists pass 1, 4, 6, 8, 14 for words drawn at
                // their x: "Dark" j4, " " j1, "Fortress" j8): text that starts where it was asked to is left text
                let at_x0 = *(gps.add(GPS_SCREENX) as *const i32) - (*s).len as i32 == x0;
                let align = if at_x0 { 0 } else { align };
                if RUSSIAN.load(Relaxed) && !head.is_empty() {
                    remember_stack(which, gps, x0, x0, y0, head, just, space, flag);
                }
                if RUSSIAN.load(Relaxed) && (*s).len > 0 && (*s).len < 4096 {
                    let (src, cells) = ((*s).bytes(), *(gps.add(LAYERS[(which == 1) as usize].0) as *const usize));
                    if std::panic::catch_unwind(|| paragraph(which, src, cells, x0, y0, align, space, flag, caller)).is_err() {
                        log("internal error in paragraph handling");
                    }
                    // the last running text of the previous pass is complete again: flush it inside this pass
                    let done = PARA.lock().is_ok_and(|p| {
                        p.as_ref().is_some_and(|p| TAIL.lock().is_ok_and(|t| t.as_ref().is_some_and(|(w, x, y, text)| {
                            *w == p.which && *x == p.x && *y == p.y && *text == p.text
                        })))
                    });
                    if done && std::panic::catch_unwind(|| flush(gps)).is_err() {
                        log("internal error in running text handling");
                    }
                }
            }
        }
        if LABEL_ON.load(Relaxed) {
            draw_label(gps);
        }
    }

    /// The big-font panel of a label drawn in halves (the adventure date, flags 8 and 10) is filled with █ (219), the
    /// glyph of our «л» in the Cyrillic font: the fill beside the translated text becomes a blank in the fill color
    unsafe fn unfill(gps: *mut u8, cells_off: usize, dims: (i32, i32), x: i32, y: i32, len: i32) {
        let cells = *(gps.add(cells_off) as *const *const u8);
        for cx in (x - 40).max(0)..(x + len + 40).min(dims.0) {
            if (x..x + len).contains(&cx) {
                continue;
            }
            if let Some(c) = cell(cells, dims, cx, y).map(|c| c as *mut u8) {
                if *c == 219 {
                    *c = b' ';
                    core::ptr::copy_nonoverlapping(c.add(1), c.add(4), 3);
                }
            }
        }
    }

    /// True when cells `from..to` of row `y` in the buffer being drawn hold no character yet.
    unsafe fn blank(cells: *const u8, (dimx, dimy): (i32, i32), from: i32, to: i32, y: i32) -> bool {
        let inside = !cells.is_null() && from >= 0 && to <= dimx && y >= 0 && y < dimy && dimx <= 1000 && dimy <= 1000;
        inside && (from..to).all(|x| matches!(*cells.add(((x * dimy + y) * 8) as usize), 0 | 32))
    }

    /// Language label in the top-left corner. Drawn after every text call while active, so it is in the
    /// buffer when the game finishes its frame (drawing it from prerender or sdl_loop gets erased).
    unsafe fn draw_label(gps: *mut u8) {
        let (ru, combat) = (RUSSIAN.load(Relaxed), COMBAT.load(Relaxed));
        let text = match (LABEL_KIND.load(Relaxed), ru, combat) {
            (0, true, _) => " Язык: русский (Ctrl+F2) ",
            (0, false, _) => " Language: English (Ctrl+F2) ",
            (_, true, true) => " Текст боя: русский (Ctrl+F3) ",
            (_, true, false) => " Текст боя: английский (Ctrl+F3) ",
            (_, false, true) => " Combat text: Russian (Ctrl+F3) ",
            (_, false, false) => " Combat text: English (Ctrl+F3) ",
        };
        let (dimx, dimy) = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let screen = *(gps.add(GPS_SCREEN) as *const *mut u8);
        let texpos = *(gps.add(GPS_SCREENTEXPOS) as *const *mut i32);
        if screen.is_null() || texpos.is_null() || !(1..=1000).contains(&dimy) {
            return;
        }
        for (x, c) in encode(text).into_iter().enumerate().take(dimx.max(0) as usize) {
            let cell = x * dimy as usize; // row 0
            screen.add(cell * 8).copy_from_nonoverlapping([c, 0, 0, 0, 255, 255, 0].as_ptr(), 7); // black on yellow
            *texpos.add(cell) = 0;
        }
    }

    /// Runs after a draw pass: for every string drawn with a longer variant, counts the free cells to its
    /// right and stores drawn + free as the string's budget (minimum over its occurrences).
    /// The game alternates between two buffers, so a record is read from the arrays it was drawn into, and only
    /// while the game still uses that pair at the same grid size (a resize frees them).
    unsafe fn measure_budgets(gps: *mut u8) {
        let drawn = match DRAWN.lock() {
            Ok(mut d) => std::mem::take(&mut *d),
            Err(_) => return,
        };
        let now = *(gps.add(GPS_SCREEN) as *const usize);
        let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        if drawn.is_empty() || !BUFFERS.iter().any(|b| b.load(Relaxed) == now) {
            return;
        }
        let mut frame: HashMap<usize, (Arc<Translation>, u16, &str)> = HashMap::new();
        // the arrays were recorded a moment ago, but a display change may have freed them: ask the OS first
        let mut readable: HashMap<usize, bool> = HashMap::new();
        for d in &drawn {
            let (dimx, dimy) = d.dims;
            let stale = d.dims != dims || d.main != BUFFERS[0].load(Relaxed) || d.cells == 0 || d.sprites.contains(&0);
            if stale || d.x < 0 || d.y < 0 || d.y >= dimy || d.len < 1 || d.x + d.len > dimx || dimx > 1000 || dimy > 1000 {
                continue;
            }
            let n = (dimx * dimy) as usize;
            let ok = *readable
                .entry(d.cells)
                .or_insert_with(|| win::readable(d.cells, n * 8) && d.sprites.iter().all(|p| win::readable(*p, n * 4)));
            if !ok {
                continue;
            }
            let (cells, sprites) = (d.cells as *const u8, d.sprites.map(|p| p as *const i32));
            let row = |i: usize| {
                let cell = ((d.x + i as i32) * dimy + d.y) as usize;
                (*cells.add(cell * 8), *sprites[0].add(cell), *sprites[1].add(cell), *sprites[2].add(cell))
            };
            let bytes = if d.full { d.t.full.as_deref().unwrap_or_default() } else { &d.t.bytes[..] };
            let bytes = &bytes[..bytes.len().saturating_sub(1)];
            // the game may clip or abbreviate what it draws; then the bytes on screen are unknown
            let known = if bytes.len() == d.len as usize { bytes } else { &[] };
            let (x, stop) = crate::field_width(row, (dimx - d.x) as usize, d.len as usize, known);
            let total = x.min(u16::MAX as usize) as u16;
            let e = frame.entry(Arc::as_ptr(&d.t) as usize).or_insert((d.t.clone(), total, stop));
            if total < e.1 {
                (e.1, e.2) = (total, stop);
            }
        }
        let mut guard = STATE.lock().ok();
        let mut st = guard.as_mut().and_then(|g| g.as_mut());
        for (key, (t, total, stop)) in frame {
            // the budget includes the one-cell gap the longer variant keeps before text; a field that ends at a
            // button's edge, a frame or the screen edge has nothing to keep apart from, so all its cells may be used
            // ("Door" -> "Дверь"; «Снаряжение» up to its tab border, user 2026-12-06; the same rule as row_budget)
            t.budget.store(if stop == "text" { total } else { total.saturating_add(1) }, Relaxed);
            // capture mode: budget.txt is the evidence for field widths (cells available, what ends the field, text)
            if let Some(st) = st.as_mut().filter(|st| st.capture.is_some()) {
                if st.seen_budget.insert((key, total)) {
                    let text = |b: &[u8]| decode(&b[..b.len().saturating_sub(1)]);
                    let full = t.full.as_deref().unwrap_or_default();
                    let line = format!("{total}\t{}\t{stop}\t{}\t{}\n", full.len().saturating_sub(1), text(&t.bytes), text(full));
                    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(dir().join("budget.txt")) {
                        let _ = f.write_all(line.as_bytes());
                    }
                }
            }
        }
    }

    type TextBoxSet = unsafe extern "C" fn(*mut u8, *const MsvcString, usize, usize) -> usize;

    /// The game's text box takes a description with markup and wraps it itself: translated here, the Russian
    /// text is wrapped by the game (found from the unit sheet: 0x1ab710 feeds each paragraph to it).
    unsafe extern "C" fn text_box_set(tb: *mut u8, s: *const MsvcString, a: usize, b: usize) -> usize {
        box_text(3, tb, s, a, b)
    }

    /// The markup text box parser (186 callers; the world generation chronicle: 0xf67700 hands it the event
    /// sentence, then wraps the box at 78 columns): same treatment as text_box_set.
    unsafe extern "C" fn markup_box_set(tb: *mut u8, s: *const MsvcString, a: usize, b: usize) -> usize {
        box_text(4, tb, s, a, b)
    }

    unsafe fn box_text(which: usize, tb: *mut u8, s: *const MsvcString, a: usize, b: usize) -> usize {
        let orig: TextBoxSet = core::mem::transmute(ORIG[which].load(Relaxed));
        if s.is_null() || (*s).len >= 16384 {
            return orig(tb, s, a, b);
        }
        if TRACE.load(Relaxed) > 0 {
            tlog(&format!("box{which} a{a:x} b{b:x} [{}] <{:x?}> rule {}", decode((*s).bytes()), crate::win::exe_callers(3), explain((*s).bytes())));
        }
        let mut src = (*s).bytes().to_vec();
        src.push(0);
        let before = pieces(tb as usize);
        let found = box_russian(&src);
        if found.is_none() && RUSSIAN.load(Relaxed) {
            crate::online::ask(&src[..src.len() - 1]);
        }
        let r = match found {
            Some(t) => orig(tb, &MsvcString::borrowed(t.full.as_ref().unwrap_or(&t.bytes)), a, b),
            None => orig(tb, s, a, b),
        };
        if let (Some(before), Some(after), Ok(mut boxes)) = (before, pieces(tb as usize), BOXES.lock()) {
            if boxes.len() > 4096 {
                boxes.retain(|&tb, rec| live(tb, rec));
            }
            note_set(&mut boxes, tb as usize, which, src, &before, after);
        }
        r
    }

    /// The Russian wording of a box text (text + NUL), when the language is Russian and one exists. The box wraps
    /// the text itself: the full wording never needs to fit a width.
    fn box_russian(src: &[u8]) -> Option<Arc<Translation>> {
        if !RUSSIAN.load(Relaxed) || src.len() < 2 {
            return None;
        }
        std::panic::catch_unwind(|| {
            let text = &src[..src.len() - 1];
            lookup(text).or_else(|| {
                let tr = |s: &[u8]| lookup(s).map(|t| { let z = t.full.as_ref().unwrap_or(&t.bytes); z[..z.len() - 1].to_vec() });
                let ru = around_keys(text, &tr).or_else(|| by_sentences(text, &tr))?;
                Some(Arc::new(Translation { bytes: [ru, vec![0]].concat(), center: false, full: None, right: false, budget: Default::default() }))
            })
        })
        .unwrap_or_else(|_| {
            log("internal error while translating a text box");
            None
        })
    }

    /// A long description whose whole text has no translation: translated sentence by sentence, the separators
    /// and the markup tags ([B], [R], [P], [C:..]) kept as they are. A sentence with no translation stays English.
    /// None when no sentence translates.
    fn by_sentences(text: &[u8], tr: &dyn Fn(&[u8]) -> Option<Vec<u8>>) -> Option<Vec<u8>> {
        let (mut out, mut piece, mut any, mut i) = (Vec::new(), Vec::new(), false, 0);
        let put = |piece: &mut Vec<u8>, out: &mut Vec<u8>, any: &mut bool| {
            let t = piece.trim_ascii();
            let (lead, tail) = (piece.len() - piece.trim_ascii_start().len(), piece.len() - piece.trim_ascii_end().len());
            match (t.iter().any(u8::is_ascii_alphabetic)).then(|| tr(t)).flatten() {
                Some(ru) => {
                    out.extend_from_slice(&piece[..lead]);
                    out.extend_from_slice(&ru);
                    out.extend_from_slice(&piece[piece.len() - tail..]);
                    *any = true;
                }
                None => out.extend_from_slice(piece),
            }
            piece.clear();
        };
        while i < text.len() {
            let tag = (text[i] == b'[' && matches!(text.get(i + 1), Some(b'B' | b'R' | b'P' | b'C')))
                .then(|| text[i..].iter().position(|c| *c == b']'))
                .flatten();
            if let Some(end) = tag {
                put(&mut piece, &mut out, &mut any);
                out.extend_from_slice(&text[i..=i + end]);
                i += end + 1;
                continue;
            }
            piece.push(text[i]);
            let ends = matches!(text[i], b'.' | b'!' | b'?') && text.get(i + 1) == Some(&b' ');
            i += 1;
            if ends {
                // the spaces after the full stop belong to the separator, not to the next sentence
                put(&mut piece, &mut out, &mut any);
                while text.get(i) == Some(&b' ') {
                    out.push(b' ');
                    i += 1;
                }
            }
        }
        put(&mut piece, &mut out, &mut any);
        any.then_some(out)
    }

    // ---- the item description at the moment the game stores it ----

    /// 53.17 Steam exe (the same build the dfint hook offsets name): the item sheet object (view_sheets) and the
    /// offset of its raw_description (std::string, the whole description before the game wraps it into rows)
    const VIEW_SHEETS_RVA: usize = 0x18C0350;
    const RAW_DESCRIPTION: usize = 0x1E10;
    /// The game's string helpers (this, chars, count) of the dfint hook offsets for 53.17
    const STRING_FNS: [(&str, usize); 3] = [("string_copy_n", 0x70E90), ("string_append_n", 0x70FD0), ("std_string_ctor", 0x697B0)];
    static EXTRA: [AtomicUsize; 3] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
    static DESC_CALLERS: Mutex<Vec<(usize, usize)>> = Mutex::new(Vec::new());
    type StrFn = unsafe extern "C" fn(*mut u8, *const u8, usize) -> usize;

    /// The first whole instructions (5 bytes or more) of a function, when they are all pushes, stack adjustments
    /// and register or stack moves (position independent, so the hook can move them). None for anything else.
    unsafe fn simple_prologue(at: usize) -> Option<&'static [u8]> {
        if !win::readable(at, 16) {
            return None;
        }
        let b = core::slice::from_raw_parts(at as *const u8, 16);
        let mut n = 0;
        while n < 5 {
            let len = match &b[n..] {
                [0x50..=0x57, ..] => 1,
                [0x40 | 0x41, 0x50..=0x57, ..] => 2,
                [0x48, 0x83, 0xEC, _, ..] => 4,
                [0x48, 0x81, 0xEC, _, _, _, _, ..] => 7,
                [0x48 | 0x4C, 0x89, 0x44 | 0x4C | 0x54 | 0x5C | 0x64 | 0x6C | 0x74 | 0x7C, 0x24, _, ..] => 5,
                [0x48 | 0x49 | 0x4C | 0x4D, 0x8B | 0x89, 0xC0..=0xFF, ..] => 3,
                [0x48, 0x8D, 0x6C, 0x24, _, ..] => 5,
                [0x48, 0x8D, 0xAC, 0x24, _, _, _, _, ..] => 8,
                _ => return None,
            };
            n += len;
        }
        Some(Box::leak(b[..n].to_vec().into_boxed_slice()))
    }

    /// A string helper called with the item sheet's raw_description as its target: the English text is replaced
    /// by the Russian one before the game stores it, so the game wraps and scrolls the Russian text itself. The
    /// first calls of each helper are logged with their callers (dfrus.log), to name the function that fills it.
    unsafe fn desc_string(i: usize, dst: *mut u8, src: *const u8, size: usize) -> usize {
        let orig: StrFn = core::mem::transmute(EXTRA[i].load(Relaxed));
        let raw = win::exe_base() as usize + VIEW_SHEETS_RVA + RAW_DESCRIPTION;
        let d = dst as usize;
        // MSVC std::string: 16 bytes of buffer or pointer, size at +0x10, capacity at +0x18
        let heap = if win::readable(raw, 0x20) && *((raw + 0x18) as *const usize) > 15 { *(raw as *const usize) } else { 0 };
        let (is_obj, is_buf) = (d == raw, heap != 0 && d == heap);
        if !is_obj && !is_buf {
            return orig(dst, src, size);
        }
        let callers = win::exe_callers(3);
        if let Ok(mut seen) = DESC_CALLERS.lock() {
            let key = (i, callers.first().copied().unwrap_or(0));
            if seen.len() < 64 && !seen.contains(&key) {
                seen.push(key);
                log(&format!("description string: {} target {} size {size} callers {callers:x?}", STRING_FNS[i].0, if is_obj { "object" } else { "buffer" }));
            }
        }
        // only a call on the std::string itself, with a text longer than its 15-byte buffer: the helper grows the string
        if is_obj && (16..16384).contains(&size) && win::readable(src as usize, size) {
            let mut text = core::slice::from_raw_parts(src, size).to_vec();
            text.push(0);
            if let Some(t) = box_russian(&text) {
                let z: &[u8] = t.full.as_ref().unwrap_or(&t.bytes);
                let ru = z.strip_suffix(&[0]).unwrap_or(z);
                if !ru.is_empty() {
                    return orig(dst, ru.as_ptr(), ru.len());
                }
            }
        }
        orig(dst, src, size)
    }

    unsafe extern "C" fn desc_copy_n(dst: *mut u8, src: *const u8, size: usize) -> usize {
        desc_string(0, dst, src, size)
    }
    unsafe extern "C" fn desc_append_n(dst: *mut u8, src: *const u8, size: usize) -> usize {
        desc_string(1, dst, src, size)
    }
    unsafe extern "C" fn desc_ctor(dst: *mut u8, src: *const u8, size: usize) -> usize {
        desc_string(2, dst, src, size)
    }

    /// Hooks the three string helpers after the main hooks. Any doubt only logs and leaves them out.
    unsafe fn install_string_hooks() {
        // the offsets are those of one exe build: the addst signature must sit where that build has it
        if rva("ADDST") != 0xAF0220 {
            return log("string helpers: not the 53.17 exe the offsets belong to, skipped");
        }
        let base = win::exe_base() as usize;
        let detours = [desc_copy_n as *const () as usize, desc_append_n as *const () as usize, desc_ctor as *const () as usize];
        let mut specs = Vec::new();
        for (i, &(name, rva)) in STRING_FNS.iter().enumerate() {
            match simple_prologue(base + rva) {
                Some(prologue) => specs.push(HookSpec { name, rva, prologue, detour: detours[i] }),
                None => return log(&format!("string helpers: code of {name} not recognised, skipped")),
            }
        }
        let publish = |t: &[usize]| t.iter().enumerate().for_each(|(i, a)| EXTRA[i].store(*a, Relaxed));
        match win::install_hooks(&specs, publish) {
            Ok(()) => log("string helpers hooked (item description)"),
            Err(e) => log(&format!("string helpers not hooked: {e}")),
        }
    }

    /// A tutorial text with hotkeys in it ("To move the camera around, press [KEY:12] or hold the middle mouse
    /// button..."): the keys stay where they are and the text between them translates piece by piece. None when
    /// there is no key or no piece translates.
    fn around_keys(text: &[u8], tr: &dyn Fn(&[u8]) -> Option<Vec<u8>>) -> Option<Vec<u8>> {
        let (mut out, mut piece, mut any, mut keys, mut i) = (Vec::new(), Vec::new(), false, false, 0);
        let put = |piece: &mut Vec<u8>, out: &mut Vec<u8>, any: &mut bool| {
            let t = piece.trim_ascii();
            let (lead, tail) = (piece.len() - piece.trim_ascii_start().len(), piece.len() - piece.trim_ascii_end().len());
            match (t.iter().any(u8::is_ascii_alphabetic)).then(|| tr(t)).flatten() {
                Some(ru) => {
                    out.extend_from_slice(&piece[..lead]);
                    out.extend_from_slice(&ru);
                    out.extend_from_slice(&piece[piece.len() - tail..]);
                    *any = true;
                }
                None => out.extend_from_slice(piece),
            }
            piece.clear();
        };
        while i < text.len() {
            let key = text[i..].starts_with(b"[KEY:").then(|| text[i..].iter().position(|c| *c == b']')).flatten();
            match key {
                Some(end) => {
                    put(&mut piece, &mut out, &mut any);
                    out.extend_from_slice(&text[i..=i + end]);
                    (keys, i) = (true, i + end + 1);
                }
                None => {
                    piece.push(text[i]);
                    i += 1;
                }
            }
        }
        put(&mut piece, &mut out, &mut any);
        (keys && any).then_some(out)
    }

    /// A text box the game filled through text_box_set or markup_box_set (`which` 3 or 4): the English texts of
    /// its sets in order (with NUL) and its piece pointers after our last set. A box keeps the bytes it was given,
    /// so after Ctrl+F2 the other font would show them as garbage: `refill_boxes` sets live boxes again.
    struct BoxRec {
        which: usize,
        sets: Vec<Vec<u8>>,
        pieces: Vec<usize>,
        /// the box held pieces we did not record (filled some other way): never refilled
        foreign: bool,
    }
    static BOXES: std::sync::LazyLock<Mutex<HashMap<usize, BoxRec>>> = std::sync::LazyLock::new(Default::default);
    /// set by Ctrl+F2 (event thread), done by the next prerender (the thread that fills and draws the boxes)
    static REFILL: AtomicBool = AtomicBool::new(false);

    /// A set continues the box's record when the box still holds exactly what our last set left (the game adds a
    /// description paragraph by paragraph); otherwise the owner cleared or replaced it and the record starts over.
    fn note_set(boxes: &mut HashMap<usize, BoxRec>, tb: usize, which: usize, src: Vec<u8>, before: &[usize], after: Vec<usize>) {
        let rec = boxes.entry(tb).or_insert_with(|| BoxRec { which, sets: Vec::new(), pieces: Vec::new(), foreign: false });
        if rec.which != which || rec.pieces != before {
            *rec = BoxRec { which, sets: Vec::new(), pieces: Vec::new(), foreign: !before.is_empty() };
        }
        rec.sets.push(src);
        rec.pieces = after;
    }

    /// The box's piece pointers (the std::vector at +0), None when that memory is not a plausible vector.
    unsafe fn pieces(tb: usize) -> Option<Vec<usize>> {
        if !win::readable(tb, 0x40) {
            return None;
        }
        let (b, e) = (*(tb as *const usize), *((tb + 8) as *const usize));
        if b > e || (e - b) % 8 != 0 || e - b > 8 << 20 || (b != e && !win::readable(b, e - b)) {
            return None;
        }
        Some((b..e).step_by(8).map(|p| *(p as *const usize)).collect())
    }

    /// The box is still the one we filled: same pieces, and its vector buffer and every piece are live heap
    /// blocks (a destroyed box has freed them).
    unsafe fn live(tb: usize, rec: &BoxRec) -> bool {
        if rec.foreign || rec.pieces.is_empty() || pieces(tb).as_deref() != Some(&rec.pieces[..]) {
            return false;
        }
        let buf = *(tb as *const usize);
        // MSVC allocates vector buffers of 4 KB and more aligned: the heap block's address sits just before
        let block = if buf % 32 == 0 && *((buf - 16) as *const u64) == 0xFAFA_FAFA_FAFA_FAFA { *((buf - 8) as *const usize) } else { buf };
        win::heap_block(block) && rec.pieces.iter().all(|&p| win::heap_block(p))
    }

    /// Sets every live box again from its English texts, in the current language (after Ctrl+F2).
    unsafe fn refill_boxes() {
        let base = win::exe_base();
        let Ok(mut boxes) = BOXES.lock() else { return };
        let total = boxes.len();
        boxes.retain(|&tb, rec| live(tb, rec));
        for (&tb, rec) in boxes.iter_mut() {
            let set: TextBoxSet = core::mem::transmute(ORIG[rec.which].load(Relaxed));
            let width = *((tb + 0x30) as *const i32);
            let clear: unsafe extern "C" fn(usize) =
                core::mem::transmute(base.add(if rec.which == 4 { rva("MARKUP_BOX_CLEAR") } else { rva("TEXT_BOX_CLEAR") }));
            clear(tb);
            for src in &rec.sets {
                match box_russian(src) {
                    Some(t) => set(tb as *mut u8, &MsvcString::borrowed(t.full.as_ref().unwrap_or(&t.bytes)), 0, 0),
                    None => set(tb as *mut u8, &MsvcString::borrowed(src), 0, 0),
                };
            }
            if rec.which == 4 && width >= 0 {
                let wrap: unsafe extern "C" fn(usize, i32) = core::mem::transmute(base.add(rva("MARKUP_BOX_WRAP")));
                wrap(tb, width);
            }
            rec.pieces = pieces(tb).unwrap_or_default();
        }
        let markup = boxes.values().filter(|r| r.which == 4).count();
        log(&format!("text boxes refilled: {} of {total} recorded ({markup} markup)", boxes.len()));
    }

    #[cfg(test)]
    mod box_tests {
        use super::{around_keys, note_set, BoxRec};

        #[test]
        fn hotkeys_stay_between_translated_pieces() {
            let tr = |s: &[u8]| match s {
                b"To move the camera around, press" => Some(b"Press".to_vec()),
                b"or hold the middle mouse button." => Some(b"or hold.".to_vec()),
                _ => None,
            };
            let got = around_keys(b"To move the camera around, press [KEY:12] or hold the middle mouse button.", &tr);
            assert_eq!(got.as_deref(), Some(&b"Press [KEY:12] or hold."[..]));
            // a piece without a translation stays as it was
            let got = around_keys(b"To move the camera around, press [KEY:3] and stuff.", &tr);
            assert_eq!(got.as_deref(), Some(&b"Press [KEY:3] and stuff."[..]));
            // no key, or nothing translated: not ours
            assert_eq!(around_keys(b"To move the camera around, press", &tr), None);
            assert_eq!(around_keys(b"Foo [KEY:1] bar", &tr), None);
        }
        use std::collections::HashMap;

        #[test]
        fn box_record_follows_the_owner() {
            let mut boxes: HashMap<usize, BoxRec> = HashMap::new();
            // paragraph by paragraph into one box: one record of two sets
            note_set(&mut boxes, 7, 3, b"A\0".to_vec(), &[], vec![1]);
            note_set(&mut boxes, 7, 3, b"B\0".to_vec(), &[1], vec![1, 2]);
            assert_eq!(boxes[&7].sets, vec![b"A\0".to_vec(), b"B\0".to_vec()]);
            // the owner cleared the box and set it anew: the old text is gone
            note_set(&mut boxes, 7, 3, b"C\0".to_vec(), &[], vec![5]);
            assert_eq!(boxes[&7].sets, vec![b"C\0".to_vec()]);
            assert!(!boxes[&7].foreign);
            // content we did not set: never refilled (a refill would drop it)
            note_set(&mut boxes, 7, 3, b"D\0".to_vec(), &[9], vec![9, 6]);
            assert!(boxes[&7].foreign);
        }
    }

    unsafe extern "C" fn addst(g: *mut u8, s: *const MsvcString, j: u8, sp: i32, f: u32) {
        let (x, y) = (*(g.add(GPS_SCREENX) as *const i32), *(g.add(GPS_SCREENY) as *const i32));
        display(0, g, s, j, sp, f);
        record_end(0, g, x, y);
    }
    unsafe extern "C" fn addst_top(g: *mut u8, s: *const MsvcString, j: u8, sp: i32, f: u32) {
        let (x, y) = (*(g.add(GPS_SCREENX) as *const i32), *(g.add(GPS_SCREENY) as *const i32));
        display(1, g, s, j, sp, f);
        record_end(1, g, x, y);
    }
    unsafe extern "C" fn addst_flag(g: *mut u8, s: *const MsvcString, j: u8, sp: i32, f: u32) {
        let (x, y) = (*(g.add(GPS_SCREENX) as *const i32), *(g.add(GPS_SCREENY) as *const i32));
        display(2, g, s, j, sp, f);
        record_end(2, g, x, y);
    }

    // ---- font ----

    /// Font file names from the player's init.txt (or the defaults), in FONTS order.
    fn font_names() -> [String; 3] {
        let game = win::dll_dir();
        let appdata = PathBuf::from(std::env::var_os("APPDATA").unwrap_or_default()).join("Bay 12 Games/Dwarf Fortress");
        let text = [appdata.join("prefs/init.txt"), game.join("prefs/init.txt"), game.join("data/init/init_default.txt")]
            .iter()
            .find_map(|p| std::fs::read(p).ok())
            .map(|b| String::from_utf8_lossy(&b).into_owned())
            .unwrap_or_default();
        FONTS.map(|(token, ..)| {
            let tag = format!("[{token}:");
            text.find(&tag)
                .and_then(|i| text[i + tag.len()..].split(']').next())
                .unwrap_or("curses_640x300.png")
                .to_string()
        })
    }

    /// Loads our Cyrillic variant of each font through the game's own loader and remembers both glyph sets.
    /// No game file is replaced; the vanilla set stays loaded for English.
    unsafe fn load_fonts() {
        let base = win::exe_base();
        let loader = base.add(rva("LOAD_MULTI_PDIM"));
        if core::slice::from_raw_parts(loader, LOAD_MULTI_PDIM_PROLOGUE.len()) != LOAD_MULTI_PDIM_PROLOGUE {
            return log("font loader not recognised: Cyrillic font not loaded");
        }
        let loader: LoadMultiPdim = core::mem::transmute(loader);
        let old = std::mem::take(&mut *FONT_SETS.lock().unwrap());
        let mut sets = Vec::new();
        for ((token, table_rva, disp_rva, half_rvas), name) in FONTS.iter().zip(font_names()) {
            let (table_rva, disp_rva, half_rvas) = (&font_rva(*table_rva), &font_rva(*disp_rva), &half_rvas.map(font_rva));
            use std::os::windows::ffi::OsStrExt;
            let file = dir().join("fonts").join(&name);
            if !file.is_file() {
                log(&format!("{token}: no Cyrillic variant of {name}; Russian text will not be readable with this font"));
                continue;
            }
            // the game keeps what it loaded and replays the loads when a world or arena rebuilds its textures:
            // the path must outlive this call, so it is leaked on purpose (three small strings per process)
            let wide: &'static [u16] = Vec::leak(file.as_os_str().encode_wide().chain([0]).collect());
            let path: &'static MsvcWString =
                Box::leak(Box::new(MsvcWString { ptr: wide.as_ptr(), unused: 0, len: wide.len() - 1, cap: wide.len() - 1 }));
            let mut cyr: Glyphs = [0; 256];
            let (mut dx, mut dy) = (0i32, 0i32);
            loader(base.add(rva("TEXTURES")), path, cyr.as_mut_ptr(), 16, 16, true, &mut dx, &mut dy);
            let game_disp = *(base.add(*disp_rva) as *const [i32; 2]);
            if [dx, dy] != game_disp || cyr[b'A' as usize] == 0 {
                log(&format!("{token}: {name} loaded as {dx}x{dy}, game uses {game_disp:?}; skipped"));
                continue;
            }
            // on a reload the table may hold our stale Cyrillic set: keep the vanilla set from the first load
            let vanilla = old.iter().find(|o| o.0 == *table_rva).map_or(*(base.add(*table_rva) as *const Glyphs), |o| o.1);
            sets.push((*table_rva, vanilla, cyr, raw_surface(cyr[b'A' as usize])));
            // tab labels: each glyph unscaled in a cell twice as tall, cut into top and bottom halves (16 x 32
            // cells), one table per half; make_font.py writes that sheet as tab_<font>
            let tab_wide: &'static [u16] =
                Vec::leak(dir().join("fonts").join(format!("tab_{name}")).as_os_str().encode_wide().chain([0]).collect());
            let tab_path: &'static MsvcWString = Box::leak(Box::new(MsvcWString {
                ptr: tab_wide.as_ptr(), unused: 0, len: tab_wide.len() - 1, cap: tab_wide.len() - 1 }));
            let mut halves = [0i32; 512];
            let (mut hx, mut hy) = (0i32, 0i32);
            loader(base.add(rva("TEXTURES")), tab_path, halves.as_mut_ptr(), 16, 32, true, &mut hx, &mut hy);
            if halves[(b'A' as usize / 16) * 32 + b'A' as usize % 16] != 0 {
                for (k, rva) in half_rvas.iter().enumerate() {
                    let mut g: Glyphs = [0; 256];
                    for (c, slot) in g.iter_mut().enumerate() {
                        *slot = halves[((c / 16) * 2 + k) * 16 + c % 16];
                    }
                    let vanilla = old.iter().find(|o| o.0 == *rva).map_or(*(base.add(*rva) as *const Glyphs), |o| o.1);
                    sets.push((*rva, vanilla, g, raw_surface(g[b'A' as usize])));
                }
            } else {
                log(&format!("{token}: half glyphs of {name} not loaded; tab labels stay unreadable in Russian"));
            }
            log(&format!("{token}: Cyrillic {name} loaded ({dx}x{dy}), raws now {}, cyr A {}", raw_count(), cyr[65]));
        }
        *FONT_SETS.lock().unwrap() = sets;
    }

    /// enabler.textures.raws[idx] (std::vector<SDL_Surface*> at the start of the textures object), or 0.
    /// FNV hash of an SDL_Surface's pixels (w @16, h @20, pitch @24, pixels @32), or 0.
    unsafe fn surface_hash(surf: usize) -> u64 {
        if surf == 0 {
            return 0;
        }
        let p = surf as *const u8;
        let (h, pitch, px) = (*(p.add(20) as *const i32), *(p.add(24) as *const i32), *(p.add(32) as *const *const u8));
        if px.is_null() || !(1..=4096).contains(&h) || !(1..=65536).contains(&pitch) {
            return 1;
        }
        core::slice::from_raw_parts(px, (h * pitch) as usize).iter().fold(0xcbf29ce484222325u64, |a, b| (a ^ *b as u64).wrapping_mul(0x100000001b3))
    }

    /// dev: are our glyph slots still our glyphs? Latin A must equal vanilla A, Cyrillic slot 0xC0 must differ.
    unsafe fn font_check() {
        for (rva, van, cyr, _) in FONT_SETS.lock().unwrap().iter() {
            let h = |i: i32| surface_hash(raw_surface(i));
            log(&format!("dev: font {rva:#x}: A same {} (cyr {} van {}), 0xC0 differs {}, raws {}",
                h(cyr[65]) == h(van[65]), cyr[65], van[65], h(cyr[0xC0]) != h(van[0xC0]), raw_count()));
        }
        // other glyph tables near ours (tabs draw with a font of their own)
        for k in -8i32..24 {
            let rva = (font_rva(0x23E_FCD0) as i64 + k as i64 * 0x400) as usize;
            let t = *(win::exe_base().add(rva) as *const [i32; 256]);
            log(&format!("dev: table {rva:#x}: A {} B {} 0xC0 {} 0xFF {}", t[65], t[66], t[0xC0], t[0xFF]));
        }
    }

    /// dev: pixels of every glyph of each loaded table (vanilla and ours) to glyphs.bin:
    /// per glyph: rva u64, set u8 (0 vanilla, 1 ours), char u8, w i32, h i32, pitch i32, then h*pitch bytes.
    unsafe fn glyph_dump() {
        let mut out = Vec::new();
        for (rva, van, cyr, _) in FONT_SETS.lock().unwrap().iter() {
            for (set, t) in [(0u8, van), (1u8, cyr)] {
                for c in 0..256usize {
                    let surf = raw_surface(t[c]);
                    if surf == 0 {
                        continue;
                    }
                    let p = surf as *const u8;
                    let (w, h, pitch) = (*(p.add(16) as *const i32), *(p.add(20) as *const i32), *(p.add(24) as *const i32));
                    let px = *(p.add(32) as *const *const u8);
                    if px.is_null() || w <= 0 || h <= 0 || pitch <= 0 || h > 256 || pitch > 4096 {
                        continue;
                    }
                    out.extend_from_slice(&(*rva as u64).to_le_bytes());
                    out.extend_from_slice(&[set, c as u8]);
                    for v in [w, h, pitch] {
                        out.extend_from_slice(&v.to_le_bytes());
                    }
                    out.extend_from_slice(std::slice::from_raw_parts(px, (h * pitch) as usize));
                }
            }
        }
        let _ = std::fs::write(dir().join("glyphs.bin"), &out);
        log(&format!("dev: glyphdump {} bytes", out.len()));
    }

    unsafe fn raw_count() -> usize {
        let v = win::exe_base().add(rva("TEXTURES")) as *const usize;
        (*v.add(1) - *v) / 8
    }

    unsafe fn raw_surface(idx: i32) -> usize {
        let v = win::exe_base().add(rva("TEXTURES")) as *const *const usize;
        let (begin, end) = (*v, *v.add(1));
        if idx < 0 || begin.is_null() || idx as usize >= (end as usize - begin as usize) / 8 {
            return 0;
        }
        *begin.add(idx as usize)
    }

    /// The game rebuilds its texture list when a world or arena loads; the slots of our glyphs then hold
    /// map sprites (text turns into pictures). Reload the Cyrillic fonts whenever that happened.
    unsafe fn keep_fonts() {
        let stale = FONT_SETS.lock().unwrap().iter().any(|s| raw_surface(s.2[b'A' as usize]) != s.3);
        // the game rebuilds on a loader thread: reload only once the texture count stopped changing
        let count = raw_count();
        let settled = LAST_RAWS.swap(count, Relaxed) == count;
        if stale && settled {
            log(&format!("font textures were replaced by the game (raws {}); reloading the Cyrillic fonts", raw_count()));
            load_fonts();
            apply_font(RUSSIAN.load(Relaxed));
        }
    }

    /// Points the game's glyph tables at the Cyrillic or the vanilla textures.
    unsafe fn apply_font(russian: bool) {
        for (rva, vanilla, cyr, _) in FONT_SETS.lock().unwrap().iter() {
            *(win::exe_base().add(*rva) as *mut Glyphs) = if russian { *cyr } else { *vanilla };
        }
    }

    // ---- init ----

    fn init() {
        let d = dir();
        *LOG.lock().unwrap() = File::create(d.join("dfrus.log")).ok();
        log(concat!("dfrus ", env!("CARGO_PKG_VERSION")));
        let stamp = unsafe { win::pe_timestamp(win::exe_base()) };
        match unsafe { resolve_addresses() } {
            Ok(a) => drop(ADDR.set(a)),
            Err(e) => {
                log(&format!(
                    "game build {stamp:#010x}: code changed, not found: {e}. Localization disabled, the game runs in English"
                ));
                return;
            }
        }
        log(&format!("game build {stamp:#010x}: all game functions found"));
        let config = std::fs::read_to_string(d.join("config.txt")).unwrap_or_default();
        DEV.store(config_get(&config, "dev").as_deref() == Some("1"), Relaxed);
        COMBAT.store(config_get(&config, "combat").as_deref() != Some("en"), Relaxed);

        let mut tr = Translator::default();
        let read = |f: &str| std::fs::read_to_string(d.join(f)).unwrap_or_else(|e| {
            log(&format!("{f}: {e}"));
            String::new()
        });
        let mut errs = tr.load_dict(&read("dict.tsv"));
        errs.extend(tr.load_lexicon(&read("lexicon.tsv")));
        errs.extend(tr.load_patterns(&read("patterns.tsv")));
        errs.extend(tr.names.load(&read("names.tsv")));
        errs.iter().for_each(|e| log(e));
        if config_get(&config, "auto_translate").as_deref() == Some("1") {
            crate::online::init(d.join("99-auto.csv"), config_get(&config, "translate_url").unwrap_or_default(), |m| log(m));
        }
        COLORS.store(config_get(&config, "color_words").as_deref() != Some("0"), Relaxed);
        let capture = (config_get(&config, "capture").as_deref() == Some("1"))
            .then(|| File::create(d.join("capture.txt")).ok())
            .flatten();
        *STATE.lock().unwrap() = Some(State { tr, cache: HashMap::new(), capture, seen_budget: Default::default() });

        // Function starts found by signature; the prologue check stays as a second guard.
        let specs = [
            HookSpec { name: "addst", rva: rva("ADDST"), prologue: &[0x40, 0x53, 0x56, 0x57, 0x48, 0x83, 0xEC, 0x50], detour: addst as *const () as usize },
            HookSpec { name: "addst_top", rva: rva("ADDST_TOP"), prologue: &[0x48, 0x89, 0x5C, 0x24, 0x18, 0x48, 0x89, 0x74, 0x24, 0x20], detour: addst_top as *const () as usize },
            HookSpec { name: "addst_flag", rva: rva("ADDST_FLAG"), prologue: &[0x48, 0x89, 0x5C, 0x24, 0x18, 0x55, 0x56, 0x57], detour: addst_flag as *const () as usize },
            // text box: gets a whole description (personality, thoughts, health...) before the game wraps it
            HookSpec { name: "text_box_set", rva: rva("TEXT_BOX_SET"), prologue: &[0x48, 0x89, 0x5C, 0x24, 0x18], detour: text_box_set as *const () as usize },
            HookSpec { name: "markup_box_set", rva: rva("MARKUP_BOX_SET"), prologue: &[0x48, 0x89, 0x5C, 0x24, 0x18], detour: markup_box_set as *const () as usize },
        ];
        let publish = |t: &[usize]| t.iter().enumerate().for_each(|(i, a)| ORIG[i].store(*a, Relaxed));
        match unsafe { win::install_hooks(&specs, publish) } {
            Ok(()) => unsafe { install_string_hooks() },
            Err(e) => {
                log(&format!("hooks not installed ({e}): localization disabled, the game runs in English"));
                return;
            }
        }
        let russian = config_get(&config, "lang").as_deref() != Some("en");
        unsafe {
            load_fonts();
            apply_font(russian);
            match prepare_tabs() {
                Ok(p) => {
                    let _ = TAB_PATCHES.set(p);
                    set_tabs(russian);
                }
                Err(e) => log(&format!("embark tabs stay English: {e}")),
            }
        }
        if DEV.load(Relaxed) {
            // dev harness only: lets a test click without focus and without moving the real pointer
            unsafe {
                let slot = win::exe_base().add(rva("IAT_GET_MOUSE_STATE")) as *mut usize;
                let real = win::proc_addr(b"SDL2.dll\0", b"SDL_GetMouseState\0") as usize;
                if real != 0 && *slot == real && win::write_ptr(slot, get_mouse_state as *const () as usize) {
                    REAL_MOUSE_STATE.store(real, Relaxed);
                } else {
                    log("dev: mouse import not recognised, click command unavailable");
                }
            }
        }
        RUSSIAN.store(russian, Relaxed);
        log(&format!("hooks installed; language: {}", if russian { "ru" } else { "en" }));
    }

    fn installed() -> bool {
        ORIG[0].load(Relaxed) != 0
    }

    // ---- X13: the embark tabs ("Dwarves/Items/Animals", "Crucial/Labor/Combat/Other") ----
    // The embark screen draws each tab label letter by letter as sprites (1x2 cells), from a std::string it fills from
    // fixed strings: no text call the hooks see. While Russian, the code is pointed at our labels: each `lea rdx,
    // [rip+label]` gets a displacement to our string, the citizens tab takes the "Citizens" branch (its race name is
    // not translatable here), and the letter loop reads its byte unsigned (movsx -> movzx), so a Cyrillic byte indexes
    // our glyph in the font table instead of memory below it. English puts the game's bytes back.
    struct CodePatch {
        at: usize,
        game: Vec<u8>,
        ours: Vec<u8>,
    }
    static TAB_PATCHES: OnceLock<Vec<CodePatch>> = OnceLock::new();

    /// (signature, [(offset in it, what goes there)]): a label lea, the citizens branch or an unsigned byte read
    enum TabSite {
        Lea(&'static str),
        Citizens,
        Movzx,
    }
    const TAB_SIGS: &[(&str, &[(usize, TabSite)])] = &[
        ("8B CF 85 FF 74 1C 83 E9 01 74 0E 83 F9 01 75 5F 48 8D 15 ?? ?? ?? ?? EB 4A 48 8D 15 ?? ?? ?? ?? EB 41 41 B9 FF FF FF FF 41 B0 01 48 8D 95 48 02 00 00 0F B7 0D ?? ?? ?? ?? E8 ?? ?? ?? ?? 48 8D 8D 48 02 00 00 E8 ?? ?? ?? ?? 48 8D 8D 48 02 00 00 E8 ?? ?? ?? ?? 48 83 F8 0D 72 13 48 8D 15 ?? ?? ?? ?? 48 8D 8D 48 02 00 00 E8",
         &[(0x10, TabSite::Lea("Животные")), (0x19, TabSite::Lea("Вещи")), (0x22, TabSite::Citizens), (0x5c, TabSite::Lea("Жители"))]),
        ("E8 ?? ?? ?? ?? 48 0F BE 08 41 8B 94 8C E0 08 00 00 EB 11 E8 ?? ?? ?? ?? 48 0F BE 08 41 8B 94 8C E0 04 00 00",
         &[(5, TabSite::Movzx), (0x18, TabSite::Movzx)]),
        ("8B CF 85 FF 74 2A 83 E9 01 74 1C 83 E9 01 74 0E 83 F9 01 75 2E 48 8D 15 ?? ?? ?? ?? EB 19 48 8D 15 ?? ?? ?? ?? EB 10 48 8D 15 ?? ?? ?? ?? EB 07 48 8D 15 ?? ?? ?? ?? 48 8D 8D 88 02 00 00 E8",
         &[(0x15, TabSite::Lea("Прочее")), (0x1e, TabSite::Lea("Бой")), (0x27, TabSite::Lea("Труд")), (0x30, TabSite::Lea("Основные"))]),
        ("E8 ?? ?? ?? ?? 48 0F BE 08 41 8B 94 8E E0 08 00 00 EB 11 E8 ?? ?? ?? ?? 48 0F BE 08 41 8B 94 8E E0 04 00 00",
         &[(5, TabSite::Movzx), (0x18, TabSite::Movzx)]),
    ];

    unsafe fn prepare_tabs() -> Result<Vec<CodePatch>, String> {
        let base = win::exe_base();
        let (text_rva, text_len) = win::text_section(base).ok_or("no .text section")?;
        let text = core::slice::from_raw_parts(base.add(text_rva), text_len);
        let page = win::alloc_near(base as usize).ok_or("no memory near the game image")?;
        let mut cursor = page;
        let mut out = Vec::new();
        for (sig, sites) in TAB_SIGS {
            let at = crate::find_unique(text, &crate::parse_sig(sig)).map_err(|n| format!("tab code found {n} times"))?;
            for (off, site) in sites.iter() {
                let addr = base as usize + text_rva + at + off;
                let (game, ours) = match site {
                    TabSite::Lea(label) => {
                        let s = crate::text::encode(label);
                        cursor.copy_from_nonoverlapping(s.as_ptr(), s.len());
                        cursor.add(s.len()).write(0);
                        let disp = (cursor as isize - (addr as isize + 7)) as i32;
                        cursor = cursor.add(s.len() + 1);
                        let game = core::slice::from_raw_parts(addr as *const u8, 7).to_vec();
                        (game, [&[0x48, 0x8D, 0x15][..], &disp.to_le_bytes()].concat())
                    }
                    // mov r9d, -1 (first 2 of 6 bytes) -> jmp +0x38: to the lea of "Citizens"
                    TabSite::Citizens => (vec![0x41, 0xB9], vec![0xEB, 0x38]),
                    // movsx rcx, byte [rax] -> movzx ecx, byte [rax]; nop
                    TabSite::Movzx => (vec![0x48, 0x0F, 0xBE, 0x08], vec![0x0F, 0xB6, 0x08, 0x90]),
                };
                out.push(CodePatch { at: addr, game, ours });
            }
        }
        Ok(out)
    }

    /// Russian labels on the embark tabs, or the game's own
    unsafe fn set_tabs(russian: bool) {
        for p in TAB_PATCHES.get().map_or(&[][..], |v| &v[..]) {
            let bytes = if russian { &p.ours } else { &p.game };
            if !win::write_code(p.at as *mut u8, bytes) {
                log("embark tabs: code not writable");
            }
        }
    }

    #[no_mangle]
    pub extern "C" fn dfhooks_init() {
        if std::panic::catch_unwind(init).is_err() {
            log("init failed; localization disabled");
        }
    }

    // ---- toggle ----

    #[no_mangle]
    pub unsafe extern "C" fn dfhooks_sdl_event(ev: *const u8) -> bool {
        // SDL_KeyboardEvent: type u32 @0, repeat u8 @13, keysym.sym i32 @20, keysym.mod u16 @24
        if !installed() || *(ev as *const u32) != SDL_KEYDOWN {
            return false;
        }
        let (sym, mods) = (*(ev.add(20) as *const i32), *(ev.add(24) as *const u16));
        let Some(key) = crate::hotkey(sym, mods) else { return false };
        if *ev.add(13) != 0 {
            return true; // a held key repeats: one toggle per press
        }
        match key {
            crate::Hotkey::Report => {
                if REPORT_FRAMES.load(Relaxed) == 0 {
                    REPORT_ASK.store(true, Relaxed);
                }
                return true;
            }
            crate::Hotkey::Language => {
                let russian = !RUSSIAN.load(Relaxed);
                RUSSIAN.store(russian, Relaxed);
                apply_font(russian);
                set_tabs(russian);
                REFILL.store(true, Relaxed);
                save_config("lang", if russian { "ru" } else { "en" });
                log(&format!("language: {}", if russian { "ru" } else { "en" }));
                LABEL_KIND.store(0, Relaxed);
            }
            crate::Hotkey::Combat => {
                let on = !COMBAT.load(Relaxed);
                COMBAT.store(on, Relaxed);
                // translations are cached per line: combat rows must be looked up again
                if let Ok(mut g) = STATE.lock() {
                    if let Some(st) = g.as_mut() {
                        st.cache.clear();
                    }
                }
                save_config("combat", if on { "ru" } else { "en" });
                log(&format!("combat text: {}", if on { "ru" } else { "en" }));
                LABEL_KIND.store(1, Relaxed);
            }
        }
        *LABEL_UNTIL.lock().unwrap() = Some(Instant::now() + Duration::from_secs(2));
        LABEL_ON.store(true, Relaxed);
        true
    }

    /// Dev: rows of the frame just shown that alternate with the frame before (A, B, A): logged once each
    /// ("flicker"), both versions. Read before this prerender draws anything (that would not be on screen).
    static FLICKER_ON: AtomicBool = AtomicBool::new(false);
    static FLICKER: Mutex<Vec<(usize, Vec<Vec<u8>>, Vec<Vec<u8>>, Vec<u32>)>> = Mutex::new(Vec::new());
    unsafe fn flicker_check(gps: *mut u8) {
        let dims = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        if !(1..=1000).contains(&dims.0) || !(1..=1000).contains(&dims.1) {
            return;
        }
        let Ok(mut st) = FLICKER.lock() else { return };
        for (li, (off, _)) in LAYERS.iter().enumerate() {
            let cells = *(gps.add(*off) as *const *const u8);
            let rows: Vec<Vec<u8>> = (0..dims.1).map(|y| (0..dims.0).map(|x| cell(cells, dims, x, y).map_or(b' ', |c| *c)).collect()).collect();
            if st.len() <= li {
                st.push((li, rows.clone(), rows.clone(), vec![0; rows.len()]));
                continue;
            }
            let (_, prev2, prev1, count) = &mut st[li];
            for y in 0..rows.len().min(prev1.len()).min(prev2.len()).min(count.len()) {
                if rows[y] == prev2[y] && rows[y] != prev1[y] {
                    count[y] += 1;
                    if count[y] == 6 {
                        log(&format!("flicker layer {li} row {y}: [{}] / [{}]", decode(rows[y].trim_ascii()), decode(prev1[y].trim_ascii())));
                    }
                }
            }
            *prev2 = std::mem::replace(prev1, rows);
        }
    }

    #[no_mangle]
    pub unsafe extern "C" fn dfhooks_prerender() {
        if !installed() {
            return;
        }
        if crate::online::DIRTY.swap(false, Relaxed) {
            if let Ok(mut g) = STATE.lock() {
                if let Some(st) = g.as_mut() {
                    st.cache.clear();
                }
            }
            REFILL.store(true, Relaxed);
        }
        if REFILL.swap(false, Relaxed) && std::panic::catch_unwind(|| refill_boxes()).is_err() {
            log("internal error while refilling text boxes");
        }
        let gps = win::exe_base().add(rva("GPS"));
        if REPORT_FRAMES.load(Relaxed) > 0 {
            report_frame_end();
        }
        if REPORT_ASK.swap(false, Relaxed) {
            start_report(gps);
        }
        if FLICKER_ON.load(Relaxed) {
            let _ = std::panic::catch_unwind(|| flicker_check(gps));
        }
        measure_budgets(gps);
        // the last running text of the pass has no piece after it. Drawn now it is too late for this frame (the
        // game shows the pass before prerender), so it is remembered: the next pass flushes it as soon as it is
        // complete again (a static page: legends, descriptions)
        if RUSSIAN.load(Relaxed) {
            if let (Ok(p), Ok(mut tail)) = (PARA.lock(), TAIL.lock()) {
                // kept when the pass flushed it itself (nothing open now): clearing it would leave every second
                // frame English (the text blinks)
                if let Some(p) = p.as_ref().filter(|p| p.pieces >= 2) {
                    *tail = Some((p.which, p.x, p.y, p.text.clone()));
                }
            }
            if std::panic::catch_unwind(|| flush(gps)).is_err() {
                log("internal error in running text handling");
            }
        }
        if let Ok(mut p) = PARA.lock() {
            *p = None; // pieces join only within one draw pass
        }
        if let Ok(mut l) = LAST.lock() {
            *l = None;
        }
        if let Ok(mut r) = RECENT.lock() {
            r.clear();
        }
        if DEV.load(Relaxed) {
            click_step();
        }
        if LABEL_ON.load(Relaxed) && !matches!(*LABEL_UNTIL.lock().unwrap(), Some(t) if Instant::now() < t) {
            LABEL_ON.store(false, Relaxed);
        }
        if let Ok(mut st) = STARTS.lock() {
            st[1] = std::mem::take(&mut st[0]);
        }
        KEYWORDS_AT.store(u32::MAX, Relaxed); // a new frame: the talk menu draws its label again
        if let Ok(mut e) = ENDS.lock() {
            e[1] = std::mem::take(&mut e[0]);
        }
        let frame = FRAME.fetch_add(1, Relaxed);
        if frame % 30 == 0 {
            keep_fonts();
        }
        if DEV.load(Relaxed) && frame % 20 == 0 {
            dev_commands(gps);
        }
    }

    // ---- dev harness (config: dev=1): lets tests drive and read the real game ----

    /// Executes and deletes dfrus\cmd.txt. Lines: `dump <file>` (screen text), `key <sym hex> <mod hex>`.
    unsafe fn dev_commands(gps: *mut u8) {
        // rename first: it fails while the writer still holds the file, so a command never runs twice
        let (path, taken) = (dir().join("cmd.txt"), dir().join("cmd.run"));
        if std::fs::rename(&path, &taken).is_err() {
            return;
        }
        let text = std::fs::read_to_string(&taken).unwrap_or_default();
        let _ = std::fs::remove_file(&taken);
        for line in text.lines() {
            let f: Vec<&str> = line.split_whitespace().collect();
            match f.as_slice() {
                ["dump", name] => dump_screen(gps, GPS_SCREEN, &dir().join(name)),
                // the top layer: popups and hover boxes the main dump does not show (V13)
                ["dumptop", name] => dump_screen(gps, LAYERS[1].0, &dir().join(name)),
                ["layers", name] => dump_layers(gps, &dir().join(name)),
                ["fontcheck"] => font_check(),
                ["trace", n] => TRACE.store(n.parse().unwrap_or(0), Relaxed),
                ["flicker", on] => FLICKER_ON.store(*on == "on", Relaxed),
                ["glyphdump"] => glyph_dump(),
                // hold the pointer at x y (tooltips) until "hover off"
                ["hover", "off"] => HOVER.store(false, Relaxed),
                ["hover", x, y] if REAL_MOUSE_STATE.load(Relaxed) != 0 => {
                    let (Ok(x), Ok(y)) = (x.parse(), y.parse()) else { continue };
                    FAKE_MOUSE[0].store(x, Relaxed);
                    FAKE_MOUSE[1].store(y, Relaxed);
                    HOVER.store(true, Relaxed);
                    push_focus();
                    let mut ev = [0u8; 64];
                    ev[0..4].copy_from_slice(&0x400u32.to_ne_bytes());
                    ev[20..24].copy_from_slice(&x.to_ne_bytes());
                    ev[24..28].copy_from_slice(&y.to_ne_bytes());
                    push_event(&mut ev);
                }
                ["click", x, y] if REAL_MOUSE_STATE.load(Relaxed) != 0 => {
                    let (Ok(x), Ok(y)) = (x.parse(), y.parse()) else { continue };
                    FAKE_MOUSE[0].store(x, Relaxed);
                    FAKE_MOUSE[1].store(y, Relaxed);
                    CLICK.store(40, Relaxed);
                }
                // mouse wheel over x y: n ticks, negative scrolls down (lists the game scrolls by wheel only)
                ["wheel", x, y, n] if REAL_MOUSE_STATE.load(Relaxed) != 0 => {
                    let (Ok(x), Ok(y), Ok(n)) = (x.parse::<i32>(), y.parse::<i32>(), n.parse::<i32>()) else { continue };
                    FAKE_MOUSE[0].store(x, Relaxed);
                    FAKE_MOUSE[1].store(y, Relaxed);
                    HOVER.store(true, Relaxed);
                    push_focus();
                    // SDL_MouseWheelEvent: type 0x403, x @16, y @20, direction @24, preciseY @32, mouseX @36, mouseY @40
                    let mut ev = [0u8; 64];
                    ev[0..4].copy_from_slice(&0x403u32.to_ne_bytes());
                    ev[20..24].copy_from_slice(&n.signum().to_ne_bytes());
                    ev[32..36].copy_from_slice(&(n.signum() as f32).to_ne_bytes());
                    ev[36..40].copy_from_slice(&x.to_ne_bytes());
                    ev[40..44].copy_from_slice(&y.to_ne_bytes());
                    for _ in 0..n.unsigned_abs() {
                        push_event(&mut ev);
                    }
                }
                ["key", sym, mods] => {
                    let (Ok(sym), Ok(mods)) = (u32::from_str_radix(sym, 16), u16::from_str_radix(mods, 16)) else { continue };
                    push_key(sym, mods);
                }
                _ => log(&format!("dev: unknown command: {line}")),
            }
        }
    }

    /// Text of one layer's cells (main screen GPS_SCREEN, or the top layer with the hover boxes)
    unsafe fn dump_screen(gps: *mut u8, cells_off: usize, path: &std::path::Path) {
        let (dimx, dimy) = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let screen = *(gps.add(cells_off) as *const *const u8);
        if screen.is_null() || !(1..=1000).contains(&dimx) || !(1..=1000).contains(&dimy) {
            return log(&format!("dev: dump refused, grid {dimx}x{dimy}"));
        }
        let mut out = format!("grid {dimx}x{dimy}\n");
        for y in 0..dimy {
            let row: Vec<u8> = (0..dimx).map(|x| *screen.add(((x * dimy + y) * 8) as usize)).collect();
            out += decode(&row).trim_end();
            out.push('\n');
        }
        let _ = std::fs::write(path, out);
    }

    /// Sprite layers of the main buffer, one symbol per cell: '.' none, else bit 1 texpos, 2 lower, 4 anchored.
    unsafe fn dump_layers(gps: *mut u8, path: &std::path::Path) {
        let (dimx, dimy) = (*(gps.add(GPS_DIMX) as *const i32), *(gps.add(GPS_DIMY) as *const i32));
        let sprites = LAYERS[0].1.map(|o| *(gps.add(o) as *const *const i32));
        if sprites.iter().any(|p| p.is_null()) || !(1..=1000).contains(&dimx) || !(1..=1000).contains(&dimy) {
            return log("dev: layers refused");
        }
        let mut out = String::new();
        for y in 0..dimy {
            for x in 0..dimx {
                let cell = (x * dimy + y) as usize;
                let m = (0..3).filter(|i| *sprites[*i].add(cell) != 0).map(|i| 1u8 << i).sum::<u8>();
                out.push(if m == 0 { '.' } else { (b'0' + m) as char });
            }
            out.push('\n');
        }
        let _ = std::fs::write(path, out);
    }

    /// Stands in for SDL_GetMouseState while a dev click runs; otherwise the real one.
    unsafe extern "C" fn get_mouse_state(x: *mut i32, y: *mut i32) -> u32 {
        let stage = CLICK.load(Relaxed);
        if stage == 0 && !HOVER.load(Relaxed) {
            let real: unsafe extern "C" fn(*mut i32, *mut i32) -> u32 = core::mem::transmute(REAL_MOUSE_STATE.load(Relaxed));
            return real(x, y);
        }
        if !x.is_null() {
            *x = FAKE_MOUSE[0].load(Relaxed);
        }
        if !y.is_null() {
            *y = FAKE_MOUSE[1].load(Relaxed);
        }
        (20..30).contains(&stage) as u32
    }

    /// One frame of a dev click: pointer motion, then left button down and up, as SDL events.
    unsafe fn click_step() {
        let stage = CLICK.load(Relaxed);
        if stage == 0 {
            return;
        }
        // SDL_MouseMotionEvent 0x400: windowID @8, x @20, y @24. SDL_MouseButtonEvent 0x401/0x402: button @16,
        // state @17, clicks @18, x @20, y @24.
        let kind = match stage {
            40 => 0x400u32,
            30 => 0x401,
            20 => 0x402,
            _ => 0,
        };
        if kind == 0x400 {
            push_focus();
        }
        if kind != 0 {
            let mut ev = [0u8; 64];
            ev[0..4].copy_from_slice(&kind.to_ne_bytes());
            ev[8] = 1; // the game's only window
            if kind != 0x400 {
                ev[16..19].copy_from_slice(&[1, (kind == 0x401) as u8, 1]);
            }
            ev[20..24].copy_from_slice(&FAKE_MOUSE[0].load(Relaxed).to_ne_bytes());
            ev[24..28].copy_from_slice(&FAKE_MOUSE[1].load(Relaxed).to_ne_bytes());
            push_event(&mut ev);
        }
        CLICK.store(stage - 1, Relaxed);
    }

    unsafe fn push_event(ev: &mut [u8; 64]) {
        let push = win::proc_addr(b"SDL2.dll\0", b"SDL_PushEvent\0");
        if push.is_null() {
            return log("dev: SDL_PushEvent not found");
        }
        let push: unsafe extern "C" fn(*mut u8) -> i32 = core::mem::transmute(push);
        // events must carry the game window's real id: the first window SDL knows (ids start at 1)
        let from_id = win::proc_addr(b"SDL2.dll\0", b"SDL_GetWindowFromID\0");
        let flags = win::proc_addr(b"SDL2.dll\0", b"SDL_GetWindowFlags\0");
        if !from_id.is_null() && !flags.is_null() {
            let from_id: unsafe extern "C" fn(u32) -> *mut u8 = core::mem::transmute(from_id);
            let flags: unsafe extern "C" fn(*mut u8) -> u32 = core::mem::transmute(flags);
            if let Some(id) = (1..16u32).find(|&i| !from_id(i).is_null()) {
                ev[8..12].copy_from_slice(&id.to_ne_bytes());
                log(&format!("dev: event {:#x} window {id} flags {:#x}", u32::from_ne_bytes(ev[0..4].try_into().unwrap()), flags(from_id(id))));
            } else {
                log("dev: no SDL window found");
            }
        }
        push(ev.as_mut_ptr());
    }

    /// The game drops input while its window is unfocused (locked screen, other window in front):
    /// tell it the window has keyboard focus and the pointer (SDL_WINDOWEVENT 0x200: ENTER 10, FOCUS_GAINED 12).
    unsafe fn push_focus() {
        for what in [10u8, 12] {
            let mut ev = [0u8; 64];
            ev[0..4].copy_from_slice(&0x200u32.to_ne_bytes());
            ev[12] = what;
            push_event(&mut ev);
        }
    }

    unsafe fn push_key(sym: u32, mods: u16) {
        push_focus();
        for (kind, state) in [(SDL_KEYDOWN, 1u8), (SDL_KEYDOWN + 1, 0)] {
            let mut ev = [0u8; 64];
            ev[0..4].copy_from_slice(&kind.to_ne_bytes());
            ev[12] = state;
            ev[20..24].copy_from_slice(&sym.to_ne_bytes());
            ev[24..26].copy_from_slice(&mods.to_ne_bytes());
            push_event(&mut ev);
        }
    }
}

#[cfg(test)]
mod sig_tests {
    use super::*;

    #[test]
    fn signature_found_once_with_wildcards() {
        let hay = [0x90, 0x48, 0x8B, 0x05, 0x11, 0x22, 0x33, 0x44, 0xC3, 0x48, 0x8B, 0x06];
        assert_eq!(find_unique(&hay, &parse_sig("48 8B 05 ?? ?? ?? ?? C3")), Ok(1));
        assert_eq!(find_unique(&hay, &parse_sig("48 8B")), Err(2));
        assert_eq!(find_unique(&hay, &parse_sig("48 8B 07")), Err(0));
    }

    /// Every signature finds its function or global in the installed 53.17 exe at the address the hook was
    /// written against (skipped when the game is not at its usual place)
    #[test]
    fn signatures_resolve_in_the_game_exe() {
        let Ok(exe) = std::fs::read(r"D:\SteamLibrary\steamapps\common\Dwarf Fortress\Dwarf Fortress.exe") else { return };
        let nt = u32::from_le_bytes(exe[0x3C..0x40].try_into().unwrap()) as usize;
        let sections = u16::from_le_bytes(exe[nt + 6..nt + 8].try_into().unwrap()) as usize;
        let first = nt + 24 + u16::from_le_bytes(exe[nt + 20..nt + 22].try_into().unwrap()) as usize;
        let s = (0..sections).map(|i| first + i * 40).find(|&s| &exe[s..s + 6] == b".text\0").unwrap();
        let u = |o: usize| u32::from_le_bytes(exe[o..o + 4].try_into().unwrap()) as usize;
        let (rva, size, raw) = (u(s + 12), u(s + 8), u(s + 20));
        let text = &exe[raw..raw + size.min(u(s + 16))];
        for (name, sig, disp) in sigs::SIGS {
            let at = find_unique(text, &parse_sig(sig)).unwrap_or_else(|n| panic!("{name}: {n} matches"));
            let got = if *disp < 0 { rva + at } else {
                let f = at + *disp as usize;
                (rva as i64 + f as i64 + 4 + i32::from_le_bytes(text[f..f + 4].try_into().unwrap()) as i64) as usize
            };
            let want = match *name {
                "ADDST" => 0xAF3400, "ADDST_TOP" => 0xAF34E0, "ADDST_FLAG" => 0xAF3310, "TEXT_BOX_SET" => 0x871C80,
                "MARKUP_BOX_SET" => 0xD69BA0, "LOAD_MULTI_PDIM" => 0x1335CE0, "TEXT_BOX_CLEAR" => 0x14F9D0,
                "MARKUP_BOX_CLEAR" => 0xE4E00, "MARKUP_BOX_WRAP" => 0xD69970, "GPS" => 0x266C870, "TEXTURES" => 0x23B2A58,
                "FONT_BASE" => 0x23EFCD0, "IAT_GET_MOUSE_STATE" => 0x1600718, _ => panic!("unknown {name}"),
            };
            assert_eq!(got, want, "{name}");
        }
    }
}