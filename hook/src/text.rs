//! Pure translation core: display encoding, dictionary, lexicon, patterns. No OS calls; covered by `cargo test`.
use std::collections::HashMap;

// ---------- display encoding: CP437 with Cyrillic in 176..=239, Ё/ё at 244/245 ----------

pub fn encode_char(c: char) -> Option<u8> {
    Some(match c {
        '\0'..='\x7f' => c as u8,
        'А'..='я' => (c as u32 - 0x410 + 176) as u8,
        '\u{E080}'..='\u{E0FF}' => (c as u32 - 0xE000) as u8,
        'Ё' => 244,
        'ё' => 245,
        '«' => 174,
        '»' => 175,
        '°' => 248,
        // the game font has no dashes: a hyphen reads the same
        '—' | '–' => b'-',
        _ => return None,
    })
}

pub fn encode(s: &str) -> Vec<u8> {
    s.chars().map(|c| encode_char(c).unwrap_or(b'?')).collect()
}

/// For logs and screen dumps. Bytes outside ASCII/Cyrillic become '?' (0 becomes a space).
/// A shorter full wording of a thing's name for a narrow column (V1, P11: never a cut): the material in the plain
/// genitive instead of "из" + genitive («брёвна из гоблошляпника» -> «брёвна гоблошляпника», «блоки из каменной
/// соли» -> «блоки каменной соли»), and a wood named by its tree («брёвна из древесины дуриана» -> «брёвна
/// дуриана»). Only "из" between two words ("3 из 20" keeps it). Then, the last resort before English: of two
/// leading adjectives the first, a quality word of the item kind, goes («шипованные серебряные шары» ->
/// «серебряные шары»: the raws' ADJECTIVE of a trap part). A dye of leaves is named by its plant first («краситель
/// из листьев красного шпината» -> «краситель из красного шпината», embark list 2026-12-04). One step per call;
/// None when nothing shortens.
pub fn compact(ru: &str) -> Option<String> {
    let letter = |c: Option<char>| c.is_some_and(|c| c.is_alphabetic() && !c.is_ascii());
    for (from, to) in [(" из листьев ", " из "), (" из древесины ", " "), (" из ", " ")] {
        if let Some(i) = ru.find(from).filter(|&i| letter(ru[..i].chars().last()) && letter(ru[i + from.len()..].chars().next())) {
            return Some(format!("{}{}{}", &ru[..i], to, &ru[i + from.len()..]));
        }
    }
    let adj = |w: &str| ["ый", "ий", "ой", "ая", "яя", "ое", "ее", "ые", "ие"].iter().any(|e| w.ends_with(e));
    let words: Vec<&str> = ru.split(' ').collect();
    (words.len() >= 3 && adj(words[0]) && adj(words[1])).then(|| words[1..].join(" "))
}

/// The wordings of `ru` from compact(), shortest last.
pub fn compact_all(ru: &str) -> Vec<String> {
    std::iter::successors(compact(ru), |c| compact(c)).take(3).collect()
}

/// A long line in a field of `width` cells (a breadcrumb tab, V5): the part before its first ", " (the name) when it
/// fits, else its first whole words; no cut mark (live check 6, Working rules: no "..."). None when the line fits
/// as it is or not even one word fits.
pub fn crumb(ru: &[u8], width: usize) -> Option<Vec<u8>> {
    if ru.len() <= width {
        return None;
    }
    let name = ru.windows(2).position(|w| w == b", ").map_or(ru, |i| &ru[..i]);
    if name.len() <= width {
        return Some(name.to_vec());
    }
    let mut out: Vec<u8> = Vec::new();
    for w in name.split(|c| *c == b' ') {
        if out.len() + usize::from(!out.is_empty()) + w.len() > width {
            break;
        }
        if !out.is_empty() {
            out.push(b' ');
        }
        out.extend_from_slice(w);
    }
    (!out.is_empty()).then_some(out)
}

/// Russian text without an empty "()" or "( )" and the space before it.
pub fn drop_empty_parens(mut ru: Vec<u8>) -> Vec<u8> {
    for e in [&b" ()"[..], b" ( )", b"()", b"( )"] {
        while let Some(i) = ru.windows(e.len()).position(|w| w == e) {
            ru.drain(i..i + e.len());
        }
    }
    ru
}

pub fn decode(b: &[u8]) -> String {
    b.iter()
        .map(|&c| match c {
            0 => ' ',
            1..=0x7f => c as char,
            176..=239 => char::from_u32(c as u32 - 176 + 0x410).unwrap(),
            244 => 'Ё',
            245 => 'ё',
            174 => '«',
            175 => '»',
            _ => '?',
        })
        .collect()
}

fn lower_first(b: &mut [u8]) {
    if let Some(c) = b.first_mut() {
        *c = match *c {
            b'A'..=b'Z' => *c + 32,
            176..=207 => *c + 32,
            244 => 245,
            x => x,
        }
    }
}

/// "Poet.  She", "Poet. She": the end of one sentence and the start of the next
/// A name slot must not end inside its epithet: "Ura Tombdust the Ghost| of Burying of The Rough Scorpion" splits after
/// "Burying" (an epithet "the [Adj] X of Y" takes one bare word; an entity after "of" starts with "The").
fn epithet_cut(kind: Kind, cap: &[u8], after: &[u8]) -> bool {
    if !matches!(kind, Kind::Any | Kind::Unit) {
        return false;
    }
    let Some(rest) = after.strip_prefix(b" of ") else { return false };
    let Some(t) = cap.windows(5).rposition(|w| w == b" the ") else { return false };
    let tail = &cap[t + 5..];
    !tail.is_empty()
        && tail.split(|&c| c == b' ').all(|w| w.first().is_some_and(u8::is_ascii_uppercase))
        && rest.first().is_some_and(u8::is_ascii_uppercase)
        && !rest.starts_with(b"The ")
}

/// A history date that opens a sentence: "In 125, ", "In the early spring of 12, ", "In a time before time, ".
fn date_lead(c: &[u8]) -> bool {
    let Some(r) = c.strip_prefix(b"In ") else { return false };
    let Some(i) = r.windows(2).position(|w| w == b", ") else { return false };
    let d = &r[..i];
    let num = |w: &[u8]| !w.is_empty() && w.iter().all(u8::is_ascii_digit);
    num(d) || d == b"a time before time" || (d.starts_with(b"the ") && num(d.rsplit(|&b| b == b' ').next().unwrap_or(b"")))
}

fn sentence_break(s: &[u8]) -> bool {
    s.windows(3).any(|w| matches!(w[0], b'.' | b'!' | b'?') && w[1] == b' ' && (w[2] == b' ' || w[2].is_ascii_uppercase() || w[2] == b'"'))
}

fn upper_first(b: &mut [u8]) {
    if let Some(c) = b.first_mut() {
        *c = match *c {
            b'a'..=b'z' => *c - 32,
            208..=239 => *c - 32,
            245 => 244,
            x => x,
        }
    }
}

// ---------- lexicon ----------

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Gender {
    M,
    F,
    N,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Case {
    Nom,
    Gen,
    Dat,
    Acc,
    Ins,
    Prep,
}

fn parse_case(s: &str) -> Option<Case> {
    Some(match s {
        "nom" => Case::Nom,
        "gen" => Case::Gen,
        "dat" => Case::Dat,
        "acc" => Case::Acc,
        "ins" => Case::Ins,
        "prep" => Case::Prep,
        _ => return None,
    })
}

pub struct Noun {
    pub gender: Gender,
    pub anim: bool,
    /// pluralia tantum (ножницы): always rendered and agreed as plural
    pub pl_only: bool,
    /// singular nom gen dat acc ins prep, then plural in the same order
    pub forms: [String; 12],
}

pub enum Modifier {
    /// Agreeing adjective by lemma (masculine nominative singular); `poss` marks the лисий/медвежий type.
    /// `tree`: the adjective names a plant, so a following tree part takes its tree sense ("ивовый ствол").
    Adj { lemma: String, poss: bool, tree: bool },
    /// Invariable text placed after the noun ("из гранита").
    Post(String),
}

// Adjective endings: 5 paradigms x (m, f, n, pl) x 6 cases. "*" in accusative = nominative or genitive by animacy.
const HARD: [[&str; 6]; 4] = [
    ["", "ого", "ому", "*", "ым", "ом"],
    ["ая", "ой", "ой", "ую", "ой", "ой"],
    ["ое", "ого", "ому", "ое", "ым", "ом"],
    ["ые", "ых", "ым", "*", "ыми", "ых"],
];
// stem in к г х, or stressed -ой after ж ш ч щ (мягкий, большой)
const VELAR: [[&str; 6]; 4] = [
    ["", "ого", "ому", "*", "им", "ом"],
    ["ая", "ой", "ой", "ую", "ой", "ой"],
    ["ое", "ого", "ому", "ое", "им", "ом"],
    ["ие", "их", "им", "*", "ими", "их"],
];
// unstressed after ж ш ч щ (хороший, свежий)
const SIBILANT: [[&str; 6]; 4] = [
    ["", "его", "ему", "*", "им", "ем"],
    ["ая", "ей", "ей", "ую", "ей", "ей"],
    ["ее", "его", "ему", "ее", "им", "ем"],
    ["ие", "их", "им", "*", "ими", "их"],
];
const SOFT: [[&str; 6]; 4] = [
    ["", "его", "ему", "*", "им", "ем"],
    ["яя", "ей", "ей", "юю", "ей", "ей"],
    ["ее", "его", "ему", "ее", "им", "ем"],
    ["ие", "их", "им", "*", "ими", "их"],
];
const POSS: [[&str; 6]; 4] = [
    ["", "ьего", "ьему", "*", "ьим", "ьем"],
    ["ья", "ьей", "ьей", "ью", "ьей", "ьей"],
    ["ье", "ьего", "ьему", "ье", "ьим", "ьем"],
    ["ьи", "ьих", "ьим", "*", "ьими", "ьих"],
];

pub fn adj_form(lemma: &str, poss: bool, gender: Gender, plural: bool, case: Case, anim: bool) -> String {
    let n = lemma.chars().count();
    if n < 3 {
        return lemma.to_string();
    }
    let stem: String = lemma.chars().take(n - 2).collect();
    let ending: String = lemma.chars().skip(n - 2).collect();
    let last = stem.chars().last().unwrap();
    let table = match ending.as_str() {
        _ if poss => &POSS,
        "ый" => &HARD,
        "ой" if "кгхжшчщ".contains(last) => &VELAR,
        "ой" => &HARD,
        "ий" if "кгх".contains(last) => &VELAR,
        "ий" if "жшчщ".contains(last) => &SIBILANT,
        "ий" => &SOFT,
        _ => return lemma.to_string(), // not an adjective we can decline: keep as is
    };
    let row = if plural { 3 } else { gender as usize };
    let mut case = case;
    if table[row][case as usize] == "*" {
        case = if anim { Case::Gen } else { Case::Nom };
    }
    if row == 0 && case == Case::Nom {
        return lemma.to_string();
    }
    stem + table[row][case as usize]
}

/// Parsed noun phrase: modifiers in source order + head noun.
pub struct Np<'a> {
    pub noun: &'a Noun,
    pub plural: bool,
    pub mods: Vec<&'a Modifier>,
    /// what the thing is made of, already in Russian ("из шерсти ламы"): "llama wool trousers"
    pub material: Option<String>,
    /// a creature before a person noun, declined with it: "elf chaos adept" -> "эльф-адепт хаоса"
    pub race: Option<&'a Noun>,
    /// the animal a being is shaped like, declined after it: "hyena devil" -> "дьявол-гиена" (like "человек-гиена")
    pub like: Option<&'a Noun>,
    /// a generated name after the noun, in all six cases (apposition: "человеком Ксемом Прошлая Отметка")
    pub name: Option<Box<[String; 6]>>,
}

impl Np<'_> {
    pub fn render(&self, case: Case) -> String {
        let mut out = String::new();
        for m in &self.mods {
            if let Modifier::Adj { lemma, poss, .. } = m {
                out += &adj_form(lemma, *poss, self.noun.gender, self.plural, case, self.noun.anim);
                out.push(' ');
            }
        }
        let form = case as usize + if self.plural { 6 } else { 0 };
        // a race before a person (эльф-адепт хаоса); after a person named with an adjective, joined to its last word
        // ("dwarf dark slayer" -> тёмный убийца-дварф, not дварф-тёмный убийца, V3)
        let after = self.noun.forms[0].split(' ').next().is_some_and(|w| self.noun.forms[0].contains(' ') && ["ый", "ий", "ой", "ая", "яя", "ое", "ее"].iter().any(|e| w.ends_with(e)));
        if let Some(r) = self.race.filter(|_| !after) {
            out += &r.forms[form];
            out.push('-');
        }
        out += &self.noun.forms[form];
        if let Some(r) = self.race.filter(|_| after) {
            out.push('-');
            out += &r.forms[form];
        }
        if let Some(l) = self.like {
            out.push('-');
            out += &l.forms[form];
        }
        for m in &self.mods {
            if let Modifier::Post(t) = m {
                out.push(' ');
                out += t;
            }
        }
        // the name comes last: "титан холма Аб", not "титан Аб холма"
        if let Some(m) = &self.material {
            out.push(' ');
            out += m;
        }
        if let Some(n) = &self.name {
            out.push(' ');
            out += &n[case as usize];
        }
        out
    }
    /// Index into "m|f|n|pl" agreement variants.
    pub fn agree_index(&self) -> usize {
        if self.plural {
            3
        } else {
            self.noun.gender as usize
        }
    }
}

// ---------- patterns ----------

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    /// an adjective of the lexicon ("auburn"); in Russian `{2:of=1}` agrees with the noun phrase of slot 1
    Adj,
    Np,
    /// a creature in a message: "The X", "the X", arena "X N", or a proper name (kept as is)
    Unit,
    /// a person by kinship after "the" ("wife of the bleak creature Apasi Shoretakes"): derived patterns only
    /// (person_variants)
    Person,
    /// any text the translator itself can translate (dictionary, pattern or noun phrase)
    Tr,
    /// "A, B and C" (also "A, B, and C", "A and B"): every item translates like Tr; joined "A, B и C"
    List,
    /// `@name`: a piece from a named table (dict rows "@name:<en>"), for fragments that must not translate
    /// anywhere else ("angry" as a habit trigger); `@name+`: a list of such pieces
    Table(u64),
    TableList(u64),
    Any,
    /// the figure of a legends page by the given name alone ("Ral", "In 66, Ral became a bard"): one name word;
    /// declined and agreeing with the gender of the page header (`subject`)
    Given,
    Num,
    /// a generated name inside a book title ("Errors In Ignorance"): Russian, nominative or genitive
    Name,
    /// one lowercase word of the language list ("most exalted savant"): its Russian noun
    Word,
    /// a made-up lowercase word naming a generated thing ("oddom", a generated instrument): transliterated
    Coined,
    Made,
}

fn table_id(name: &str) -> u64 {
    name.bytes().fold(0xcbf29ce484222325u64, |a, b| (a ^ b as u64).wrapping_mul(0x100000001b3))
}

enum Tok {
    Lit(Vec<u8>),
    Slot(u8, Kind),
}

/// The Russian word form after a number: 0 after 1 (21, 101), 1 after 2-4 (22), 2 after 5-20 and the rest.
fn count_form(digits: &[u8]) -> usize {
    let n = digits.iter().rev().take(2).rev().fold(0, |n, d| n * 10 + d.saturating_sub(b'0') as usize);
    match (n % 10, n % 100) {
        (_, 11..=14) => 2,
        (1, _) => 0,
        (2..=4, _) => 1,
        _ => 2,
    }
}

enum RuTok {
    Lit(Vec<u8>),
    /// slot, case, capitalize, slot kind, English article the template left before it ("The {1}")
    Form(u8, Case, bool, Kind, Option<&'static [u8]>),
    /// slot, variants m|f|n|pl
    /// slot, a slot whose feminine wins ("{1+3?стал|стала|...}": a queen is a woman, V12), m|f|n|pl
    Agree(u8, Option<u8>, [Vec<u8>; 4]),
    /// number slot, word forms after 1 | 2-4 | 5 and more ("{1?очко|очка|очков}")
    Count(u8, [Vec<u8>; 3]),
    /// adjective slot; the noun phrase slot it agrees with, or a fixed gender and number; case; capitalize; the noun
    /// the adjectives stand before (invariable modifiers go after it)
    AdjOf(u8, Option<u8>, Gender, bool, Case, bool, Option<Vec<u8>>),
}

struct Pattern {
    toks: Vec<Tok>,
    ru: Vec<RuTok>,
    center: bool,
    /// a book title template (flag "t"): also tried on `any` slots
    title: bool,
    /// flag "T": tried only on `any` slots (a bare name "Veils" is a title there, not on a line of its own)
    only_title: bool,
    /// flag "k": a combat report row (R2: Ctrl+F3 shows combat text in English)
    combat: bool,
}

/// Patterns by their edge text: a line is tried only on the patterns whose first literal starts it or, for a pattern
/// that starts with a slot, whose last literal ends it. Scanning all ~50k patterns for every nested slot piece took
/// most of the 250 ms limit on long art-form sentences. Keys are lowercase (the any-case pass uses the same index).
#[derive(Default)]
struct PatIndex {
    head: HashMap<Vec<u8>, Vec<u32>>,
    tail: HashMap<Vec<u8>, Vec<u32>>,
    /// a slot at both ends: tried on every line
    open: Vec<u32>,
}

/// how many edge bytes a key holds (a longer literal is keyed by its first / last EDGE bytes)
const EDGE: usize = 12;

impl PatIndex {
    fn build(pats: &[Pattern]) -> Self {
        let mut ix = PatIndex::default();
        fn lit(t: Option<&Tok>) -> Option<&[u8]> {
            match t {
                Some(Tok::Lit(l)) if !l.is_empty() => Some(l.as_slice()),
                _ => None,
            }
        }
        for (i, p) in pats.iter().enumerate() {
            if let Some(l) = lit(p.toks.first()) {
                ix.head.entry(l[..l.len().min(EDGE)].to_ascii_lowercase()).or_default().push(i as u32);
            } else if let Some(l) = lit(p.toks.last()) {
                ix.tail.entry(l[l.len() - l.len().min(EDGE)..].to_ascii_lowercase()).or_default().push(i as u32);
            } else {
                ix.open.push(i as u32);
            }
        }
        ix
    }

    /// the patterns that could match `s`, in file order (the first match wins)
    fn candidates(&self, s: &[u8]) -> Vec<u32> {
        let lo = s.to_ascii_lowercase();
        let mut out = self.open.clone();
        for k in 1..=lo.len().min(EDGE) {
            out.extend(self.head.get(&lo[..k]).into_iter().flatten());
            out.extend(self.tail.get(&lo[lo.len() - k..]).into_iter().flatten());
        }
        out.sort_unstable();
        out
    }
}

impl Pattern {
    /// Cheap test before slot matching: the line starts and ends with the pattern's edge text and contains
    /// every literal piece. Most of ~15k patterns fail here, so slots (which translate pieces) are tried rarely.
    fn could_match(&self, input: &[u8], ci: bool) -> bool {
        fn lit(t: &Tok) -> Option<&[u8]> {
            if let Tok::Lit(l) = t { Some(l.as_slice()) } else { None }
        }
        if self.toks.first().and_then(lit).is_some_and(|l| !starts_ci(input, l, ci))
            || self.toks.last().and_then(lit).is_some_and(|l| !ends_ci(input, l, ci))
        {
            return false;
        }
        self.toks.iter().filter_map(lit).all(|l| l.is_empty() || input.windows(l.len()).any(|w| same(w, l, ci)))
    }
}

fn same(a: &[u8], b: &[u8], any_case: bool) -> bool {
    if any_case { a.eq_ignore_ascii_case(b) } else { a == b }
}


/// Written in title case or in capitals ("Room Completed (3 Of 20)", "FACT OR FICTION"): most words start with a
/// capital. A sentence with a few names in it is not: retrying it in any case costs much and finds nothing
/// A noun-phrase slot may be capitalized at the start of its line, and also after an indefinite article or "own":
/// the game capitalizes building names ("near a fine Trade Depot", "near his own fine Bed"), and no name follows "a".
/// `c` is a slice of the line that starts at `start` (match_toks and render pass slices of one input).
fn np_free(c: &[u8], start: *const u8) -> bool {
    if c.as_ptr() == start {
        return true;
    }
    let before = unsafe { std::slice::from_raw_parts(start, c.as_ptr().offset_from(start) as usize) };
    let w = |p: &[u8]| before.ends_with(p) || before == &p[1..];
    w(b" a ") || w(b" an ") || w(b" own ") || before == b"A " || before == b"An "
}

fn odd_case(s: &[u8]) -> bool {
    // title case leaves short function words lowercase ("Age of the Dragon"): they do not count
    const SMALL: [&[u8]; 12] = [b"of", b"the", b"and", b"a", b"an", b"in", b"on", b"at", b"to", b"for", b"by", b"with"];
    let words: Vec<&[u8]> = s.split(|c| *c == b' ').filter(|w| w.first().is_some_and(u8::is_ascii_alphabetic)).collect();
    let content: Vec<&&[u8]> = words.iter().filter(|w| !SMALL.contains(w)).collect();
    let caps = content.iter().filter(|w| w[0].is_ascii_uppercase()).count();
    words.len() >= 2 && caps * 2 > content.len()
}

/// Item marks around a name, outermost first: x({«+iron spear+»})x = wear x/X/XX, (foreign) {?} «decorated» +quality+.
/// Returns (opening marks, the name, closing marks); a mark counts only when it closes on the other side.
fn item_marks(s: &[u8]) -> (&[u8], &[u8], &[u8]) {
    // CP437: 174 «, 175 », 240 ≡, 15 ☼
    const PAIRS: [(u8, u8); 10] = [(b'(', b')'), (b'{', b'}'), (174, 175), (b'-', b'-'), (b'+', b'+'), (b'*', b'*'), (240, 240), (15, 15), (b'x', b'x'), (b'X', b'X')];
    let mut n = 0;
    while s.len() > 2 * n + 2 && PAIRS.contains(&(s[n], s[s.len() - 1 - n])) {
        n += 1;
    }
    (&s[..n], &s[n..s.len() - n], &s[s.len() - n..])
}

/// Empty key slots of a dictionary row as pattern slots: two spaces after a word ("press  or", "press  and  or",
/// "клавишу , чтобы") are where the game writes a key name; a sentence gap (".  ") is not one. None without slots,
/// or when English and Russian have a different number of them.
fn key_slots(en: &str, ru: &str) -> Option<(String, String)> {
    let fill = |s: &str, any: bool| {
        let (mut out, mut n, mut rest) = (String::new(), 0, s);
        while let Some(i) = rest.find("  ") {
            out.push_str(&rest[..i]);
            let after = rest[i..].trim_start_matches(' ');
            if rest[..i].ends_with(|c: char| c.is_alphabetic()) && !after.is_empty() {
                n += 1;
                let slot = if any { format!("{{{n}:any}}") } else { format!("{{{n}}}") };
                let sep = if after.starts_with(|c: char| c.is_alphabetic() || c == '(') { " " } else { "" };
                out.push_str(&format!(" {slot}{sep}"));
            } else {
                out.push_str(&rest[i..rest.len() - after.len()]);
            }
            rest = after;
        }
        out.push_str(rest);
        (out, n)
    };
    if en.contains(['{', '}']) || ru.contains(['{', '}']) {
        return None;
    }
    let ((e, ne), (r, nr)) = (fill(en, true), fill(ru, false));
    (ne > 0 && ne == nr).then_some((e, r))
}

fn starts_ci(s: &[u8], p: &[u8], ci: bool) -> bool {
    s.len() >= p.len() && same(&s[..p.len()], p, ci)
}

fn ends_ci(s: &[u8], p: &[u8], ci: bool) -> bool {
    s.len() >= p.len() && same(&s[s.len() - p.len()..], p, ci)
}

/// Splits "text {a} more {b}" into literal and brace parts.
fn split_braces(s: &str) -> Result<Vec<(bool, &str)>, String> {
    let mut out = Vec::new();
    let mut rest = s;
    while let Some(i) = rest.find('{') {
        if i > 0 {
            out.push((false, &rest[..i]));
        }
        let j = rest[i..].find('}').ok_or_else(|| format!("unclosed '{{' in: {s}"))? + i;
        out.push((true, &rest[i + 1..j]));
        rest = &rest[j + 1..];
    }
    if !rest.is_empty() {
        out.push((false, rest));
    }
    Ok(out)
}

fn slot_id(s: &str) -> Result<u8, String> {
    s.parse::<u8>().map_err(|_| format!("bad slot id '{s}'"))
}

fn parse_pattern(en: &str, ru: &str) -> Result<Pattern, String> {
    let mut toks = Vec::new();
    let mut kinds: HashMap<u8, Kind> = HashMap::new();
    for (brace, part) in split_braces(en)? {
        if !brace {
            toks.push(Tok::Lit(part.as_bytes().to_vec()));
            continue;
        }
        let (id, kind) = part.split_once(':').ok_or_else(|| format!("slot needs a kind: {{{part}}}"))?;
        let kind = match kind {
            "np" => Kind::Np,
            "unit" => Kind::Unit,
            "given" => Kind::Given,
            "person" => Kind::Person,
            "tr" => Kind::Tr,
            "list" => Kind::List,
            "any" => Kind::Any,
            "num" => Kind::Num,
            "name" => Kind::Name,
            "word" => Kind::Word,
            "coined" => Kind::Coined,
            "made" => Kind::Made,
            "adj" => Kind::Adj,
            k if k.starts_with('@') && k.ends_with('+') => Kind::TableList(table_id(&k[1..k.len() - 1])),
            k if k.starts_with('@') => Kind::Table(table_id(&k[1..])),
            k => return Err(format!("unknown slot kind '{k}'")),
        };
        if matches!(toks.last(), Some(Tok::Slot(..))) {
            return Err(format!("adjacent slots in: {en}"));
        }
        kinds.insert(slot_id(id)?, kind);
        toks.push(Tok::Slot(slot_id(id)?, kind));
    }
    let mut rut = Vec::new();
    // the Russian text before a slot and the case of the noun phrase right before it, for names with no case given
    let (mut before, mut prev_case) = (String::new(), None);
    for (brace, part) in split_braces(ru)? {
        if !brace {
            before.push_str(part);
            rut.push(RuTok::Lit(encode(part)));
        } else if let Some((id, vars)) = part.split_once('?') {
            let (id, hint) = match id.split_once('+') {
                Some((a, b)) => (a, Some(slot_id(b)?)),
                None => (id, None),
            };
            let id = slot_id(id)?;
            if kinds.get(&id) == Some(&Kind::Num) {
                let v: Vec<Vec<u8>> = vars.split('|').map(encode).collect();
                let v: [Vec<u8>; 3] = v.try_into().map_err(|_| format!("need 3 forms 1|2-4|5 after a number: {{{part}}}"))?;
                rut.push(RuTok::Count(id, v));
                continue;
            }
            if !matches!(kinds.get(&id), Some(Kind::Np | Kind::Unit | Kind::Person | Kind::Name | Kind::Word | Kind::Given)) {
                return Err(format!("agreement needs an np slot: {{{part}}}"));
            }
            let v: Vec<Vec<u8>> = vars.split('|').map(encode).collect();
            let v: [Vec<u8>; 4] = v.try_into().map_err(|_| format!("need 4 variants m|f|n|pl: {{{part}}}"))?;
            before = vars.split('|').next().unwrap_or("").to_string(); // "{1?вернулся|...} в {5}": the verb counts
            rut.push(RuTok::Agree(id, hint, v));
        } else {
            let (id, opts) = part.split_once(':').unwrap_or((part, ""));
            let id = slot_id(id)?;
            let kind = *kinds.get(&id).ok_or_else(|| format!("slot {id} is not in the English side: {en}"))?;
            if kind == Kind::Adj {
                // {2:of=1}: agrees with the noun phrase of slot 1; {2:f}, {2:pl}, {2:n,gen}: a gender or plural and a case
                let (mut of, mut g, mut pl, mut case, mut up, mut set, mut noun) = (None, Gender::M, false, Case::Nom, false, false, None);
                for o in opts.split(',').filter(|o| !o.is_empty()) {
                    match o {
                        "cap" => up = true,
                        o if o.starts_with("noun=") => noun = Some(encode(&o[5..])),
                        "m" => (g, set) = (Gender::M, true),
                        "f" => (g, set) = (Gender::F, true),
                        "n" => (g, set) = (Gender::N, true),
                        "pl" => (pl, set) = (true, true),
                        o if o.starts_with("of=") => {
                            let s = slot_id(&o[3..])?;
                            if !matches!(kinds.get(&s), Some(Kind::Np)) {
                                return Err(format!("of= needs an np slot: {{{part}}}"));
                            }
                            (of, set) = (Some(s), true);
                        }
                        o => case = parse_case(o).ok_or_else(|| format!("unknown option '{o}'"))?,
                    }
                }
                if !set {
                    return Err(format!("an adj slot needs of=<np slot> or m/f/n/pl: {{{part}}}"));
                }
                rut.push(RuTok::AdjOf(id, of, g, pl, case, up, noun));
                before.clear();
                continue;
            }
            let (mut case, mut cap, mut given) = (Case::Nom, false, false);
            for o in opts.split(',').filter(|o| !o.is_empty()) {
                if o == "cap" {
                    cap = true;
                } else if matches!(kind, Kind::Np | Kind::Unit | Kind::Person | Kind::Name | Kind::Word | Kind::Coined | Kind::Made | Kind::Any | Kind::Given) {
                    case = parse_case(o).ok_or_else(|| format!("unknown option '{o}'"))?;
                    given = true;
                } else {
                    return Err(format!("case on a non-np slot: {{{part}}}"));
                }
            }
            if !given && matches!(kind, Kind::Any | Kind::Unit | Kind::Given) {
                // "дварфом {4}": a name after its race takes the race's case; else the case the words before ask for
                case = match prev_case {
                    Some(c) if before == " " => c,
                    _ => case_before(&before).unwrap_or(Case::Nom),
                };
            }
            prev_case = matches!(kind, Kind::Np | Kind::Unit | Kind::Person).then_some(case);
            before.clear();
            // "молить The {1}": the article is part of the name ("The Azure Fragrance" -> «Лазурный аромат»)
            let mut the = None;
            if kind == Kind::Any {
                if let Some(RuTok::Lit(l)) = rut.last_mut() {
                    for a in [&b"The "[..], b"the "] {
                        if l.ends_with(a) && (l.len() == 4 || l[l.len() - 5] == b' ') {
                            l.truncate(l.len() - 4);
                            the = Some(a);
                            break;
                        }
                    }
                }
            }
            rut.push(RuTok::Form(id, case, cap, kind, the));
        }
    }
    Ok(Pattern { toks, ru: rut, center: false, title: false, only_title: false, combat: false })
}

/// The case a name takes after these Russian words (therules.ru): a preposition ("из" Gen, "к" Dat, "с" Ins,
/// "о" Prep; "в"/"на" Prep for a place, Acc after a word of motion or aim: "вернулся в", "нападение на") or a
/// verbal noun that governs a genitive ("основание {N}", "завоевание {N}").
fn case_before(text: &str) -> Option<Case> {
    let words: Vec<String> = text.split_whitespace().map(|w| w.trim_matches(|c: char| !c.is_alphabetic()).to_lowercase()).collect();
    if !text.ends_with(' ') || text.trim_end().ends_with(|c: char| ",:;(«\"-—".contains(c)) {
        return None;
    }
    let (last, prev) = (words.last()?.as_str(), words.len().checked_sub(2).map(|i| words[i].as_str()).unwrap_or(""));
    const MOTION: [&str; 26] = ["напад", "напал", "возвращ", "вернул", "бегств", "бежал", "вступ", "наём", "принят", "доставл", "путешеств",
        "притязан", "претендент", "работ", "прошёл", "разделён", "переселил", "переехал", "отправил", "прибыл", "вторг", "поход",
        "атак", "перенес", "переправ", "приведён"];
    Some(match last {
        "из" | "от" | "до" | "для" | "без" | "у" | "около" | "против" | "после" | "вокруг" | "возле" | "среди" | "кроме" | "ради" | "вместо" | "из-за" => Case::Gen,
        "к" | "ко" | "по" => Case::Dat,
        "с" | "со" | "над" | "под" | "перед" | "между" => Case::Ins,
        "о" | "об" | "при" => Case::Prep,
        "в" | "во" | "на" if MOTION.iter().any(|m| prev.starts_with(m)) => Case::Acc,
        "в" | "во" | "на" => Case::Prep,
        "плена" | "землёй" | "наёмником" | "замена" | "осада" | "захват" => Case::Gen,
        // nouns of the templates that govern a genitive ("разгром «X»", "стал врагом «Y»", "смерть Z")
        "разгром" | "кража" | "смерть" | "смерти" | "натиска" | "натиск" | "членом" | "рабом" | "узником" | "врагом" => Case::Gen,
        // "в рамках", "во время", "в честь", "в ходе", "в пределах", "во имя"
        "рамках" | "время" | "честь" | "ходе" | "пределах" | "имя" => Case::Gen,
        // a verbal noun in any case governs a genitive: основание, изучения, поселения, строительства, в исследовании
        w if ["ние", "ния", "нии", "нию", "нием", "тие", "тия", "тии", "ство", "ства", "стве", "ству", "ством"].iter().any(|e| w.ends_with(e)) => Case::Gen,
        _ => return None,
    })
}

// ---------- translator ----------

pub struct Translation {
    /// display-encoded bytes with a trailing NUL (the game's std::string copy reads size+1)
    pub bytes: Vec<u8>,
    /// re-center: caller positioned the text using the English length
    pub center: bool,
    /// natural unshortened variant (same encoding, trailing NUL), shown when the frame has room for it
    pub full: Option<Vec<u8>>,
    /// right-aligned field (dict flag "r"): a longer Russian grows to the left, into blank cells
    pub right: bool,
    /// cells this string may occupy, measured by the hook from the last frame it was drawn in (0 = unknown)
    pub budget: std::sync::atomic::AtomicU16,
}

#[derive(Default)]
pub struct Translator {
    /// R2: a combat row ("k" pattern) took part in the last translation
    combat_hit: std::cell::Cell<bool>,
    /// en -> (ru, centered, ru_full)
    dict: HashMap<Vec<u8>, (Vec<u8>, bool, Option<Vec<u8>>)>,
    /// lowercase key -> key: the game writes one phrase in several letter cases
    dict_ci: HashMap<Vec<u8>, Vec<u8>>,
    /// sentence pairs of multi-sentence rows, while the dictionary loads
    pairs: HashMap<Vec<u8>, Vec<u8>>,
    /// keys flagged "r": right-aligned fields
    right: std::collections::HashSet<Vec<u8>>,
    /// rows flagged "keep": this exact text stays English (no case-insensitive match from another row: ALERT)
    kept: std::collections::HashSet<Vec<u8>>,
    nouns: Vec<Noun>,
    /// plant genitive rows as a material: "из свинохвоста" (lexicon `g ... t`)
    made_of: HashMap<String, Modifier>,
    /// nouns that name a part of a plant ("leaves", "seeds"): after a plant they keep the genitive (lexicon `p`)
    plant_parts: std::collections::HashSet<String>,
    /// W7: raws item adjectives with their item noun (lexicon `i`: "giant" + "axe blade", "large serrated" + "disc"):
    /// (English words, Russian lemmas, noun key)
    item_adjs: Vec<(String, Vec<Modifier>, String)>,
    /// English key -> (index into nouns, plural)
    noun_keys: HashMap<String, (usize, bool)>,
    mods: HashMap<String, Modifier>,
    patterns: Vec<Pattern>,
    /// built on first use after loading; a loader drops it
    pat_index: std::cell::OnceCell<PatIndex>,
    /// (table, en) -> ru: named tables of fragments (see Kind::Table)
    tables: HashMap<(u64, Vec<u8>), Vec<u8>>,
    /// sentences left English inside a partly translated paragraph (for the capture log)
    pub misses: std::cell::RefCell<Vec<Vec<u8>>>,
    /// bug report trace: when Some, each dictionary row or pattern that matches is noted ("d1 pattern #812")
    pub why: std::cell::RefCell<Option<Vec<String>>>,
    /// dictionary keys translated lately, newest last: a title cut short ("Historical f...") is the one just seen
    recent: std::cell::RefCell<std::collections::VecDeque<Vec<u8>>>,
    /// whole lines translated lately (en, ru), newest last: the legends trail cuts a name seen on its page
    /// ("Ushmal Sedme...")
    recent_lines: std::cell::RefCell<std::collections::VecDeque<(Vec<u8>, Vec<u8>)>>,
    /// time limit of the outermost translate call: nested slots (lists of translated clauses) can backtrack
    /// exponentially on a long sentence with no translation; past the limit it stays English
    deadline: std::cell::Cell<Option<std::time::Instant>>,
    /// time limit of the whole outermost text: its sentences and color segments each get SEARCH_LIMIT of
    /// their own (`fresh_budget`), but never past this
    cap: std::cell::Cell<Option<std::time::Instant>>,
    depth: std::cell::Cell<u32>,
    /// texts being translated right now (outermost first): a slot that leads back to one of them is a cycle
    /// ("{1:list}." -> slot "X" -> "X." again), which only burns the nesting levels a title deeper down needs
    active: std::cell::RefCell<Vec<Vec<u8>>>,
    /// the second pass over a line: pattern words match in any letter case (the game writes one phrase as a
    /// sentence, in title case or in capitals). The first pass is exact: case may carry sense ("The {np}" opens
    /// a sentence, "the {np}" goes inside one)
    any_case: std::cell::Cell<bool>,
    /// the outermost line speaks of a woman (she, her, female, woman) and of no man: names in it are hers
    fem: std::cell::Cell<bool>,
    /// the figure of the open legends page (its header `Ral Alåthtoral, "Ral Boltslaws", female dwarf`): its given
    /// name and whether she is a woman. The page names her by the given name alone ("In 66, Ral became a bard"), and
    /// same-race figures without their race: the header is the only place that tells her gender
    subject: std::cell::RefCell<Option<(Vec<u8>, bool)>>,
    /// slot pieces already translated during the current line: backtracking asks for the same piece many times
    slot_memo: std::cell::RefCell<HashMap<(u8, Vec<u8>), Option<Vec<u8>>>>,
    /// generated names (data/names.tsv): `any` slots and whole lines that are a name
    pub names: crate::names::Names,
}

/// Every word outside the slots with a capital first letter: "The Sun Sets on {1:name}" -> "The Sun Sets On {1:name}"
fn title_case(en: &str) -> String {
    let mut out = String::with_capacity(en.len());
    let (mut depth, mut word_start) = (0, true);
    for c in en.chars() {
        match c {
            '{' => depth += 1,
            '}' => depth -= 1,
            _ => {}
        }
        out.push(if depth == 0 && word_start { c.to_ascii_uppercase() } else { c });
        word_start = c == ' ';
    }
    out
}

/// "the {A:np} {B:unit}" (race + name) also as "the {A:person}": one slot for a person by kinship ("the wife of
/// the bleak creature Apasi Shoretakes", Translator::person). The Russian loses its {B} token.
/// One variant per pair.
fn person_variants(en: &str, ru: &str) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let mut from = 0;
    while let Some(i) = en[from..].find(":np} {").map(|i| i + from) {
        from = i + 1;
        let a_start = match en[..i].rfind('{') { Some(x) => x, None => continue };
        let a = &en[a_start + 1..i];
        let b_start = i + ":np} ".len();
        let Some(b_len) = en[b_start..].find('}') else { continue };
        let b_tok = &en[b_start..b_start + b_len + 1];
        let Some(b) = b_tok.strip_prefix('{').and_then(|t| t.strip_suffix(":unit}")) else { continue };
        if !en[..a_start].ends_with("the ") && !en[..a_start].ends_with("The ") {
            continue;
        }
        let en2 = format!("{}{{{a}:person}}{}", &en[..a_start], &en[b_start + b_tok.len()..]);
        // drop " {B}" or "{B}" (with any options) from the Russian
        let Some(r) = ru.find(&format!("{{{b}")).filter(|&r| ru[r + 1 + b.len()..].starts_with(['}', ':'])) else { continue };
        let Some(r_end) = ru[r..].find('}').map(|e| r + e + 1) else { continue };
        let r_start = if ru[..r].ends_with(' ') { r - 1 } else { r };
        out.push((en2, format!("{}{}", &ru[..r_start], &ru[r_end..])));
    }
    out
}

/// A line that speaks of a woman and of no man ("Milu Beakdust was a human maelstrom worshipper. She was ..."):
/// the bearer of the names in it is a woman. A line with both stays masculine (the game's own default).
/// The adventurer in a unit slot ("You punch the goblin", "The goblin bites you"): rendered as вы/вас/вам/вами
fn is_you(s: &[u8]) -> bool {
    s.eq_ignore_ascii_case(b"you")
}

fn female_line(s: &[u8]) -> bool {
    let words = || s.split(|c| !c.is_ascii_alphabetic()).map(|w| w.to_ascii_lowercase());
    let has = |set: &[&str]| words().any(|w| set.contains(&std::str::from_utf8(&w).unwrap_or("")));
    // a woman's title names her too ("the lady Rel Kajethtikbo": «леди Рел», not «Рела»)
    has(&["she", "her", "hers", "herself", "female", "woman", "goddess", "lady", "queen", "princess", "duchess", "baroness", "countess", "empress", "chieftess", "doyenne"])
        && !has(&["he", "him", "his", "himself", "male", "man"])
}

/// A legends page header `Båx Zongsmoosta, "Båx Soldwitches", female goblin` -> (given name, a woman?).
/// A header with no gender (a forgotten beast, `"Usan Mistpoisons", forgotten beast`) gives `Some(None)`: the page
/// changed, its figure has no gender to remember.
fn page_subject(s: &[u8]) -> Option<Option<(Vec<u8>, bool)>> {
    let open = s.windows(3).position(|w| w == b", \"")?;
    let close = open + 3 + s[open + 3..].windows(3).position(|w| w == b"\", ")?;
    let quoted = &s[open + 3..close];
    if quoted.is_empty() || !quoted[0].is_ascii_uppercase() && quoted[0] < 128 || s[..open].contains(&b'.') {
        return None;
    }
    let given = quoted.split(|&c| c == b' ').next()?.to_vec();
    let rest = &s[close + 3..];
    Some(if rest.starts_with(b"female ") {
        Some((given, true))
    } else if rest.starts_with(b"male ") {
        Some((given, false))
    } else {
        None
    })
}

/// Search time for one displayed string. The result is cached, so the worst case is one short stall.
const SEARCH_LIMIT: std::time::Duration = std::time::Duration::from_millis(250);
/// Search time for one whole text of several sentences (a unit sheet paragraph, an item description).
const TEXT_LIMIT: std::time::Duration = std::time::Duration::from_millis(1000);

fn data_lines(text: &str) -> impl Iterator<Item = (usize, Vec<&str>)> {
    text.lines()
        .enumerate()
        .filter(|(_, l)| !l.trim().is_empty() && !l.starts_with('#'))
        .map(|(i, l)| (i + 1, l.split('\t').collect()))
}

/// Markup tags of the game's text boxes: `[C:7:0:1]` color, `[B]` blank line, `[P]` paragraph, `[R]` line
/// break, `[VAR:...]` filled in by the game, `[LPAGE:...]`..`[/LPAGE]` a link. Yields (start, end) of each tag.
fn markup_tags(s: &[u8]) -> impl Iterator<Item = (usize, usize)> + '_ {
    let mut i = 0;
    std::iter::from_fn(move || {
        while i + 2 < s.len() {
            let start = i;
            i += 1;
            // a closing tag ([/LPAGE]) ends a link: [LPAGE:HF:4955]the dwarf Edëm[/LPAGE]
            let close = (s[start + 1] == b'/') as usize;
            if s[start] == b'[' && s.get(start + 1 + close).is_some_and(u8::is_ascii_uppercase) {
                let len = close + s[start + 1 + close..].iter().take_while(|c| c.is_ascii_alphanumeric() || matches!(c, b':' | b'_' | b'-')).count();
                if s.get(start + 1 + len) == Some(&b']') {
                    i = start + len + 2;
                    return Some((start, i));
                }
            }
        }
        None
    })
}

/// The sentences of a text: each ends with . ! or ? before a space ("Use dyes here.  Requires a barrel.").
fn sentences(s: &[u8]) -> Vec<&[u8]> {
    let mut out = Vec::new();
    let mut start = 0;
    for i in 0..s.len() {
        if matches!(s[i], b'.' | b'!' | b'?') && s.get(i + 1) == Some(&b' ') {
            out.push(s[start..=i].trim_ascii());
            start = i + 1;
        }
    }
    if s[start..].trim_ascii().len() > 0 {
        out.push(s[start..].trim_ascii());
    }
    out
}

/// Text in columns: runs separated by three or more spaces, with their start offsets. None for one column.
fn columns(s: &[u8]) -> Option<Vec<(usize, &[u8])>> {
    let mut cols = Vec::new();
    let (mut i, mut start) = (0, None);
    while i < s.len() {
        if s[i] == b' ' {
            let run = s[i..].iter().take_while(|c| **c == b' ').count();
            if run >= 3 || i + run == s.len() {
                if let Some(st) = start.take() {
                    cols.push((st, &s[st..i]));
                }
            }
            i += run;
            continue;
        }
        start.get_or_insert(i);
        i += 1;
    }
    if let Some(st) = start {
        cols.push((st, &s[st..]));
    }
    (cols.len() > 1).then_some(cols)
}

impl Translator {
    /// Text box source with markup: each block between [B]/[P]/[R] is translated as plain text, all of it or
    /// none, and keeps its first color. Blocks with game variables ([VAR:...]) or no translation stay as they are.
    fn translate_markup(&self, s: &[u8]) -> Option<Vec<u8>> {
        let mut out = Vec::new();
        let mut any = false;
        let mut block: Vec<(usize, usize)> = Vec::new(); // tags in the current block
        let mut from = 0;
        let mut flush = |from: usize, to: usize, tags: &[(usize, usize)], out: &mut Vec<u8>| {
            let raw = &s[from..to];
            // the block with its tags is a dictionary row: its Russian carries its own tags, put where the words
            // are ("[C:6:0:0]Склады[C:7:0:0]"); matching colors to words would split "Склад|ы" inside a word
            let key = raw.trim_ascii();
            if let Some((ru, _, full)) = self.dict.get(key).filter(|_| key.iter().any(u8::is_ascii_alphabetic)) {
                any = true;
                out.extend_from_slice(&raw[..raw.len() - raw.trim_ascii_start().len()]);
                out.extend_from_slice(full.as_ref().unwrap_or(ru));
                out.extend_from_slice(&raw[raw.trim_ascii_end().len()..]);
                return;
            }
            let mut plain = Vec::new();
            let mut at = from;
            for &(a, b) in tags {
                plain.extend_from_slice(&s[at..a]);
                at = b;
            }
            plain.extend_from_slice(&s[at..to]);
            let vars = tags.iter().any(|&(a, _)| s[a..].starts_with(b"[VAR"));
            let text = plain.trim_ascii();
            let colors: Vec<(usize, usize)> = tags.iter().copied().filter(|&(a, _)| s[a..].starts_with(b"[C:")).collect();
            // colored segments first: the whole block of several sentences read at once first spent the search time
            // of its segments (the values paragraph stayed English)
            self.fresh_budget();
            if !vars && colors.len() > 1 {
                if let Some(t) = self.translate_colored(s, from, to, &colors) {
                    any = true;
                    out.extend_from_slice(&t);
                    return;
                }
            }
            self.fresh_budget();
            let ru = (!vars && text.iter().any(u8::is_ascii_alphabetic)).then(|| self.translate(text)).flatten();
            match ru {
                Some(t) => {
                    any = true;
                    // a color that starts the block colors the Russian; one that starts mid-sentence ("a large
                    // [C:6]Stockpile[C:7] and") would paint the whole block: the words of it cannot be placed
                    if let Some(&(a, b)) = colors.first().filter(|&&(a, _)| !s[from..a].iter().any(u8::is_ascii_alphabetic)) {
                        out.extend_from_slice(&s[a..b]);
                    }
                    out.extend_from_slice(&t.full.unwrap_or(t.bytes)[..]);
                    out.pop(); // NUL
                    if plain.last() == Some(&b' ') {
                        out.push(b' ');
                    }
                }
                None => out.extend_from_slice(raw),
            }
        };
        for (a, b) in markup_tags(s) {
            if matches!(&s[a..b], b"[B]" | b"[P]" | b"[R]") {
                flush(from, a, &block, &mut out);
                out.extend_from_slice(&s[a..b]);
                block.clear();
                from = b;
            } else {
                block.push((a, b));
            }
        }
        flush(from, s.len(), &block, &mut out);
        any.then_some(out)
    }

    /// A block with several colors ("[C:2]She has good focus, [C:4]but she has a poor memory."). Segments that
    /// end a sentence are translated one by one; otherwise the block is translated whole and each later color
    /// goes back before the Russian of the conjunction that starts its segment (but -> но). None: no translation.
    fn translate_colored(&self, s: &[u8], from: usize, to: usize, colors: &[(usize, usize)]) -> Option<Vec<u8>> {
        let mut segs: Vec<(&[u8], &[u8])> = Vec::new(); // (color tag, text)
        if colors[0].0 > from && s[from..colors[0].0].iter().any(u8::is_ascii_alphabetic) {
            return None; // text before the first color: keep the simple path
        }
        for (i, &(a, b)) in colors.iter().enumerate() {
            let end = colors.get(i + 1).map_or(to, |c| c.0);
            segs.push((&s[a..b], &s[b..end]));
        }
        let body = |t: Translation| {
            let b = t.full.unwrap_or(t.bytes);
            b[..b.len() - 1].to_vec()
        };
        let mut out = Vec::new();
        if segs.iter().all(|(_, t)| { let t = t.trim_ascii(); t.is_empty() || matches!(t.last(), Some(b'.' | b'!' | b'?')) }) {
            let mut any = false;
            for (tag, text) in &segs {
                out.extend_from_slice(tag);
                let core = text.trim_ascii();
                self.fresh_budget();
                match (!core.is_empty()).then(|| self.translate(core)).flatten() {
                    Some(t) => {
                        any = true;
                        out.extend_from_slice(&body(t));
                    }
                    None => out.extend_from_slice(core),
                }
                if text.last() == Some(&b' ') {
                    out.push(b' ');
                }
            }
            return any.then_some(out);
        }
        let plain: Vec<u8> = segs.iter().flat_map(|(_, t)| t.iter().copied()).collect();
        let mut ru = body(self.translate(plain.trim_ascii())?);
        let mut inserts = Vec::new();
        let mut placed = vec![false; segs.len()];
        // a highlighted piece inside the sentence ("He felt [C:3]love [C:7]as ..."): find its Russian (a table
        // fragment or its own translation); its color starts there, and the next color right after it unless
        // the next piece is found on its own
        let found: Vec<Option<(usize, usize)>> = (0..segs.len())
            .map(|i| {
                let core = segs[i].1.trim_ascii().trim_ascii_end();
                let core = core.strip_suffix(b".").unwrap_or(core);
                if i == 0 || core.is_empty() {
                    return None;
                }
                let mut cands: Vec<Vec<u8>> =
                    self.tables.iter().filter(|((_, en), _)| en.as_slice() == core).map(|(_, ru)| ru.clone()).collect();
                if let Some(t) = self.translate(core) {
                    cands.push(body(t));
                }
                cands.retain(|c| !c.trim_ascii().is_empty());
                cands.sort_by_key(|c| std::cmp::Reverse(c.len()));
                cands.iter().find_map(|c| {
                    let c = c.trim_ascii_start().strip_prefix(b",").unwrap_or(c).trim_ascii_start();
                    ru.windows(c.len()).position(|w| w == c).map(|at| (at, c.len()))
                })
                // the comma before a phrase belongs to the phrase's color, not to the word before it
                .map(|(at, len)| if at >= 2 && &ru[at - 2..at] == b", " { (at - 2, len + 2) } else { (at, len) })
            })
            .collect();
        for i in 1..segs.len() {
            if let Some((at, len)) = found[i] {
                inserts.push((at, segs[i].0.to_vec()));
                placed[i] = true;
                if let Some(next) = segs.get(i + 1).filter(|_| found[i + 1].is_none() && !placed[i + 1]) {
                    inserts.push((at + len, next.0.to_vec()));
                    placed[i + 1] = true;
                }
            }
        }
        for (k, (tag, text)) in segs.iter().enumerate().skip(1) {
            if placed[k] {
                continue;
            }
            let word = text.trim_ascii_start().split(|c| *c == b' ').next().unwrap_or(b"");
            let conj = match word {
                b"but" | b"yet" => " но ",
                b"though" | b"although" => " хотя ",
                b"and" => " и ",
                _ => continue,
            };
            let needle = encode(conj);
            if let Some(i) = ru.windows(needle.len()).rposition(|w| w == needle.as_slice()) {
                inserts.push((i + 1, tag.to_vec()));
            }
        }
        inserts.sort();
        for (i, tag) in inserts.into_iter().rev() {
            ru.splice(i..i, tag);
        }
        out.extend_from_slice(segs[0].0);
        out.extend_from_slice(&ru);
        if plain.last() == Some(&b' ') {
            out.push(b' ');
        }
        Some(out)
    }

    /// dict.tsv: en, ru, budget (ignored here), flags ("c" = centered). Returns load errors (bad lines are skipped).
    pub fn load_dict(&mut self, text: &str) -> Vec<String> {
        self.pat_index.take();
        let mut errs = Vec::new();
        for (n, f) in data_lines(text) {
            if f.len() < 2 || f[0].is_empty() {
                errs.push(format!("dict:{n}: need en<TAB>ru"));
                continue;
            }
            // flags: c = centered; skip / frag / keep rows carry no translation;
            // wide = no translation fits the English width: English stays unless the frame has room for ru_full
            if let Some((name, en)) = f[0].strip_prefix('@').and_then(|k| k.split_once(':')) {
                // a table fragment: the natural (full) wording, never shown on its own
                let ru = f.get(5).filter(|x| !x.is_empty()).unwrap_or(&f[1]);
                if !ru.is_empty() {
                    self.tables.insert((table_id(name), encode(en)), encode(ru));
                }
                continue;
            }
            let flags: Vec<&str> = f.get(3).map(|x| x.split(',').collect()).unwrap_or_default();
            let full = f.get(5).filter(|x| !x.is_empty()).map(|x| encode(x));
            let wide = flags.contains(&"wide");
            if flags.contains(&"keep") {
                self.kept.insert(encode(f[0]));
            }
            if flags.iter().any(|x| matches!(*x, "skip" | "frag" | "keep")) || (wide && full.is_none()) || (!wide && f[1].is_empty()) {
                continue;
            }
            // words this English text uses in lowercase are English words, never made-up names
            for w in f[0].split(|c: char| !c.is_ascii_alphabetic()).filter(|w| w.len() > 2 && w.starts_with(|c: char| c.is_ascii_lowercase())) {
                self.names.english.insert(w.to_string());
            }
            let ru = if wide { encode(f[0]) } else { encode(f[1]) };
            // a help sentence with color tags is also looked up without them: text the game laid out word by
            // word reaches the joiner with its tags already gone (colors are lost, the words are Russian)
            let key = encode(f[0]);
            if markup_tags(&key).next().is_some() {
                let bare = |b: &[u8]| {
                    let mut out = Vec::new();
                    let mut at = 0;
                    for (a, z) in markup_tags(b) {
                        out.extend_from_slice(&b[at..a]);
                        at = z;
                    }
                    out.extend_from_slice(&b[at..]);
                    out
                };
                let (k, r) = (bare(&key), bare(&ru));
                let k = k.trim_ascii().to_vec();
                if !k.is_empty() && !self.dict.contains_key(&k) {
                    self.dict.insert(k, (r.trim_ascii().to_vec(), false, None));
                }
            }
            if flags.contains(&"r") {
                self.right.insert(key.clone());
            }
            // the game also hands such a text over sentence by sentence (a tooltip laid out row by row: "Use dyes
            // here to color thread and cloth." apart from "Requires a barrel..."): with as many Russian sentences as
            // English ones, each pair is a row too, unless a row of its own says otherwise
            if !wide && markup_tags(&key).next().is_none() {
                let (es, rs) = (sentences(&key), sentences(&ru));
                if es.len() > 1 && es.len() == rs.len() {
                    for (e, r) in es.into_iter().zip(rs) {
                        self.pairs.entry(e.to_vec()).or_insert(r.to_vec());
                    }
                }
            }
            // a key name the game puts into the text: the row keeps an empty slot ("To recenter, press  or hold+drag
            // ..."), the drawn line has the key there ("press wasd or"), read through a slot pattern
            if !wide {
                if let Some(p) = key_slots(f[0], f[1]).and_then(|(e, r)| parse_pattern(&e, &r).ok()) {
                    self.patterns.push(p);
                }
            }
            self.dict_ci.insert(key.to_ascii_lowercase(), key.clone());
            self.dict.insert(key, (ru, flags.contains(&"c"), full));
        }
        // after all rows: a row of its own wins over a sentence taken from a longer one
        for (e, r) in std::mem::take(&mut self.pairs) {
            if !self.dict.contains_key(&e) {
                self.dict_ci.insert(e.to_ascii_lowercase(), e.clone());
                self.dict.insert(e, (r, false, None));
            }
        }
        errs
    }

    /// lexicon.tsv: `n en_sg en_pl <m|f|n><a|i> f1|..|f12`, `a en lemma [p]`, `g en text-after-noun`.
    pub fn load_lexicon(&mut self, text: &str) -> Vec<String> {
        let mut errs = Vec::new();
        for (n, f) in data_lines(text) {
            match (f[0], f.len()) {
                ("n", 5) => {
                    let forms: Vec<String> = f[4].split('|').map(String::from).collect();
                    let gender = match f[3].chars().next() {
                        Some('m') => Gender::M,
                        Some('f') => Gender::F,
                        Some('n' | 'p') => Gender::N,
                        _ => {
                            errs.push(format!("lexicon:{n}: gender must be m/f/n/p"));
                            continue;
                        }
                    };
                    let Ok(forms) = <[String; 12]>::try_from(forms) else {
                        errs.push(format!("lexicon:{n}: need 12 forms"));
                        continue;
                    };
                    let i = self.nouns.len();
                    self.nouns.push(Noun { gender, anim: f[3].ends_with('a'), pl_only: f[3].starts_with('p'), forms });
                    self.noun_keys.insert(f[1].to_string(), (i, false));
                    // the lexicon's English words are never made-up names ("iron book bindings" is no "биндингс")
                    for w in f[1].split(' ').chain(f[2].split(' ')).filter(|w| w.len() > 2) {
                        self.names.english.insert(w.to_string());
                    }
                    if !f[2].is_empty() {
                        // an English plural equal to the singular keeps the singular reading
                        self.noun_keys.entry(f[2].to_string()).or_insert((i, true));
                    }
                }
                ("a", 3 | 4) => {
                    let (poss, tree) = (f.get(3) == Some(&"p"), f.get(3) == Some(&"t"));
                    self.mods.insert(f[1].to_string(), Modifier::Adj { lemma: f[2].to_string(), poss, tree });
                }
                ("g", 3 | 4) => {
                    self.mods.insert(f[1].to_string(), Modifier::Post(f[2].to_string()));
                    // 't': a plant; a thing made of it takes "из" ("платье из свинохвоста")
                    if f.get(3) == Some(&"t") {
                        self.made_of.insert(f[1].to_string(), Modifier::Post(format!("из {}", f[2])));
                    }
                }
                ("p", 2) => {
                    self.plant_parts.insert(f[1].to_string());
                }
                ("i", 4) => {
                    let adjs = f[2].split(' ').map(|l| Modifier::Adj { lemma: l.to_string(), poss: false, tree: false }).collect();
                    self.item_adjs.push((f[1].to_string(), adjs, f[3].to_string()));
                }
                _ => errs.push(format!("lexicon:{n}: unknown line shape")),
            }
        }
        errs
    }

    /// patterns.tsv: en_pattern, ru_template, flags ("c" = centered).
    pub fn load_patterns(&mut self, text: &str) -> Vec<String> {
        self.pat_index.take();
        let mut errs = Vec::new();
        let mut variants = Vec::new();
        for (n, f) in data_lines(text) {
            if f.len() < 2 {
                errs.push(format!("patterns:{n}: need en<TAB>ru"));
                continue;
            }
            match parse_pattern(f[0], f[1]) {
                Ok(mut p) => {
                    p.center = f.get(2).is_some_and(|x| x.contains('c'));
                    p.title = f.get(2).is_some_and(|x| x.contains('t') || x.contains('T'));
                    p.only_title = f.get(2).is_some_and(|x| x.contains('T'));
                    p.combat = f.get(2).is_some_and(|x| x.contains('k'));
                    // the game writes titles in title case ("The Sun Sets On Boldness"): that spelling too
                    let tc = title_case(f[0]);
                    let title_variant = (p.title && tc != f[0]).then(|| parse_pattern(&tc, f[1]).ok()).flatten()
                        .map(|mut v| { (v.title, v.only_title, v.center, v.combat) = (p.title, p.only_title, p.center, p.combat); v });
                    self.patterns.push(p);
                    self.patterns.extend(title_variant);
                    // the same sentence with one slot for a person by kinship ("the wife of the troll X"): tried
                    // only after every pattern of the file, so it never takes a line a written pattern reads
                    for (en, ru) in person_variants(f[0], f[1]) {
                        match parse_pattern(&en, &ru) {
                            Ok(v) => variants.push(v),
                            Err(e) => errs.push(format!("patterns:{n}: derived {en}: {e}")),
                        }
                    }
                }
                Err(e) => errs.push(format!("patterns:{n}: {e}")),
            }
        }
        self.patterns.extend(variants);
        errs
    }

    /// Parses "modifier* noun" (lowercase ASCII English) into a noun phrase.
    /// A noun phrase that starts the displayed string may be capitalized only because it starts it
    /// ("Aardvark, "); inside a sentence a capital means a name or concept ("Histories of Sloth"), not a noun.
    fn np_at(&self, s: &[u8], at_start: bool) -> Option<Np<'_>> {
        let s = item_marks(s).1;
        // in the any-case pass (a title: "The Age of Bronze Colossus and Swamp Titan") capitals carry no sense either
        let free = at_start || self.any_case.get();
        if self.parse_np(s).is_some() || !free || !s.iter().any(u8::is_ascii_uppercase) {
            return self.parse_np(s);
        }
        // "Aardvark" (sentence case), then "Adder Man" (arena unit names are Title Case)
        self.parse_np(&[&[s[0].to_ascii_lowercase()], &s[1..]].concat()).or_else(|| self.parse_np(&s.to_ascii_lowercase()))
    }

    /// "The X" / "the X" / arena "X N" (Title Case name + number) -> (noun phrase, number suffix);
    /// a proper name (every word capitalized) -> (None, ""): rendered unchanged, no gender known.
    fn unit(&self, s: &[u8], at_start: bool) -> Option<(Option<Np<'_>>, Vec<u8>)> {
        // a pronoun is not a name: "He likes ..." must not become "He любит: ..."
        if matches!(s, b"He" | b"She" | b"It" | b"They" | b"he" | b"she" | b"it" | b"they" | b"His" | b"Her" | b"Its" | b"Their") {
            return None;
        }
        for art in [&b"The "[..], b"the "] {
            if let Some(rest) = s.strip_prefix(art) {
                if let Some(np) = self.parse_np(rest) {
                    return Some((Some(np), Vec::new()));
                }
                return self.person(rest).map(|np| (Some(np), Vec::new()));
            }
        }
        if let Some(sp) = s.iter().rposition(|&c| c == b' ') {
            if sp + 1 < s.len() && s[sp + 1..].iter().all(u8::is_ascii_digit) {
                if let Some(np) = self.np_at(&s[..sp], true) {
                    return Some((Some(np), s[sp..].to_vec()));
                }
            }
        }
        if let Some(np) = self.np_at(s, at_start) {
            return Some((Some(np), Vec::new()));
        }
        // fortress style "Urist McAxe, Miner": the name as is, the profession translated
        if let Some(c) = s.windows(2).position(|w| w == b", ") {
            if let (Some((None, name)), Some(prof)) = (self.unit(&s[..c], at_start), self.tr_slot(&s[c + 2..])) {
                return Some((None, [&name[..], &b", "[..], &prof].concat()));
            }
        }
        // a generated name with its epithet ("Shedim Mawparches the Tin Mischief")
        if let Some(ru) = self.names.render(s, true) {
            return Some((None, ru));
        }
        let english = |w: &[u8]| std::str::from_utf8(w).is_ok_and(|w| self.names.english.contains(&w.to_ascii_lowercase()));
        let name = !s.is_empty() && s.split(|&c| c == b' ').all(|w| w.first().is_some_and(|c| c.is_ascii_uppercase() || !c.is_ascii()) && !english(w));
        name.then(|| (None, s.to_vec()))
    }

    /// Materials the game lists in a row ("Iron Gold Silver Copper Nickel Zinc", the world map's minerals) -> a list
    /// written like the English one, capitalized nominatives with no commas: "Железо Золото Серебро Медь Никель Цинк".
    /// Commas would not fit: the wrapped list must stay in the rows the English had. A material has a noun and an
    /// adjective in the lexicon (iron: железо / железный).
    fn material_run(&self, input: &[u8]) -> Option<Vec<u8>> {
        if !self.material_list(input) || !input.contains(&b' ') {
            return None;
        }
        let s = std::str::from_utf8(input).ok()?;
        let ru: Vec<Vec<u8>> = s.split(' ').map(|w| {
            let mut b = encode(&self.nouns[self.noun_keys[&w.to_ascii_lowercase()].0].forms[0]);
            upper_first(&mut b);
            b
        }).collect();
        Some(ru.join(&b' '))
    }

    /// Every word is a material ("Platinum Tin Lead"): a row of the world map's mineral list, also the row the game
    /// wrapped it onto. Neighbours that name one material ("Clay Loam", a soil) are no list.
    pub fn material_list(&self, input: &[u8]) -> bool {
        let Ok(s) = std::str::from_utf8(input) else { return false };
        let words: Vec<&str> = s.split(' ').collect();
        let is_mat = |w: &&str| w.starts_with(|c: char| c.is_ascii_uppercase()) && {
            let l = w.to_ascii_lowercase();
            self.noun_keys.contains_key(&l) && self.mods.contains_key(&l)
        };
        let compound = (2..=3).any(|len| words.windows(len).any(|w| self.noun_keys.contains_key(&w.join(" ").to_ascii_lowercase())));
        words.iter().all(is_mat) && !compound
    }

    /// A person after "the" in one slot (the game's "the {race} {name}"): "human Xem Pastmarked" -> человек Ксем
    /// Прошлая Отметка, the name declining with the noun; by kinship, "wife of the bleak creature Apasi Shoretakes"
    /// -> жена мрачного существа Апаси ..., the other person in the genitive after the relative's noun.
    fn person(&self, rest: &[u8]) -> Option<Np<'_>> {
        if let Some(of) = rest.windows(4).position(|w| w == b" of ") {
            if let Some(mut np) = self.parse_np(&rest[..of]).filter(|np| np.noun.anim) {
                let inner = &rest[of + 4..];
                let other = self.person(inner.strip_prefix(b"the ").or_else(|| inner.strip_prefix(b"The "))?)?;
                np.material = Some(other.render(Case::Gen));
                return Some(np);
            }
        }
        // race + name: the longest noun phrase in front of a generated name
        let spaces = rest.iter().enumerate().filter(|(_, c)| **c == b' ').map(|(i, _)| i);
        for sp in spaces.collect::<Vec<_>>().into_iter().rev() {
            let name = &rest[sp + 1..];
            if !name.first().is_some_and(|c| c.is_ascii_uppercase() || !c.is_ascii()) {
                continue;
            }
            if let Some(mut np) = self.parse_np(&rest[..sp]).filter(|np| np.noun.anim) {
                let forms: Option<Vec<String>> = [Case::Nom, Case::Gen, Case::Dat, Case::Acc, Case::Ins, Case::Prep].iter()
                    .map(|&c| self.names.render_case(name, true, c, true, self.fem.get()).map(|b| decode(&b)))
                    .collect();
                np.name = Some(Box::new(forms?.try_into().ok()?));
                return Some(np);
            }
        }
        None
    }

    /// A tr slot: the text itself, or a label the game reuses in lowercase inside a sentence
    /// ("I have improved my striking": the dictionary holds "Striking").
    fn tr_slot(&self, c: &[u8]) -> Option<Vec<u8>> {
        // nested tr slots re-run every pattern at every split point: bound the depth and the piece length so a
        // long line nothing matches (a description paragraph) fails fast instead of stalling a frame
        thread_local!(static DEPTH: std::cell::Cell<u8> = const { std::cell::Cell::new(0) });
        // a slot is part of one sentence: a piece that spans two would come back half English
        if c.len() > 400 || DEPTH.get() >= 4 || sentence_break(c) {
            return None;
        }
        let key = (DEPTH.get(), c.to_vec());
        if let Some(hit) = self.slot_memo.borrow().get(&key) {
            return hit.clone();
        }
        DEPTH.set(DEPTH.get() + 1);
        let r = self.tr_slot_inner(c);
        DEPTH.set(DEPTH.get() - 1);
        if !self.timed_out() {
            self.slot_memo.borrow_mut().insert(key, r.clone());
        }
        r
    }

    fn tr_slot_inner(&self, c: &[u8]) -> Option<Vec<u8>> {
        // inside composed text the natural form is used: the piece has no width budget of its own
        let strip = |t: Translation| {
            let b = t.full.unwrap_or(t.bytes);
            b[..b.len() - 1].to_vec()
        };
        // a sentence after a date or an opener ("In 125, the dwarf X was the victor."): its "the" lost the capital, so the
        // rows of the sentence itself ("The {np} {any} was the victor.") come first, a free-slot row only after them (H7)
        if let Some(rest) = c.strip_prefix(b"the ") {
            if let Some(t) = self.translate(&[b"The ", rest].concat()) {
                let mut out = strip(t);
                lower_first(&mut out);
                return Some(out);
            }
        }
        if let Some(t) = self.translate(c) {
            return Some(strip(t));
        }
        // a sentence the game continues ("She is X, though she is conflicted..."): the dictionary has it with a period
        if c.first().is_some_and(u8::is_ascii_uppercase) && c.last().is_some_and(u8::is_ascii_alphanumeric) {
            // ... or with a colon when it is a label ("Desired metal cages ...: 0 of 1")
            for mark in [b'.', b':'] {
                if let Some(t) = self.translate(&[c, &[mark]].concat()) {
                    let mut out = strip(t);
                    if out.last() == Some(&mark) {
                        out.pop();
                        return Some(out);
                    }
                }
            }
        }
        let first = *c.first()?;
        if !first.is_ascii_lowercase() {
            return None;
        }
        let mut out = strip(self.translate(&[&[first.to_ascii_uppercase()], &c[1..]].concat())?);
        lower_first(&mut out);
        Some(out)
    }

    /// W4: "Item, Item, Item" where every item starts with a capital and translates on its own (the game cut list
    /// keeps its whole items, then ", ..."); None when an item has no translation (its misses are dropped)
    fn capital_list(&self, input: &[u8]) -> Option<Vec<u8>> {
        let cut = input.ends_with(b"...");
        let body = if cut { &input[..input.len() - 3] } else { input };
        let mut items: Vec<&[u8]> = Vec::new();
        let mut rest = body;
        while let Some(i) = rest.windows(2).position(|w| w == b", ") {
            items.push(&rest[..i]);
            rest = &rest[i + 2..];
        }
        items.push(rest);
        // a whole line of phrases ("Ore of tin"), never a slot of a pattern: "Urist, Woodworker" is a name and its
        // profession, which the unit rows read together
        // a sentence after a name ("Abure Kamabaafata, Brewer cancels Sow Seeds: ...") is no item
        // a use is written in sentence case ("Ore of tin"); a title ("The Wilds, My Life") or a name is Title Case
        let phrase = |i: &[u8]| i.first().is_some_and(u8::is_ascii_uppercase) && !i.iter().any(|c| b".:!?\"".contains(c))
            && i.split(|c| *c == b' ').skip(1).any(|w| w.first().is_some_and(u8::is_ascii_lowercase));
        let whole = if cut { &items[..items.len() - 1] } else { &items[..] };
        if self.depth.get() != 1 || items.len() < 2 || !whole.iter().all(|i| phrase(i)) || !items.last().is_some_and(|i| i.first().is_some_and(u8::is_ascii_uppercase)) {
            return None;
        }
        let n = self.misses.borrow().len();
        let ru: Option<Vec<Vec<u8>>> = whole.iter().map(|i| self.translate(i).map(|t| {
            let b = t.full.unwrap_or(t.bytes);
            b[..b.len() - 1].to_vec()
        })).collect();
        let Some(ru) = ru else {
            self.misses.borrow_mut().truncate(n);
            return None;
        };
        let mut out = ru.join(&b", "[..]);
        if cut {
            out.extend_from_slice(b", ...");
        }
        Some(out)
    }

    /// Items of an English list, each translated like a Tr slot; joined the Russian way ("A, B и C").
    fn list_slot(&self, s: &[u8], table: Option<u64>) -> Option<Vec<u8>> {
        let item = |p: &[u8]| match table {
            Some(t) => self.tables.get(&(t, p.to_vec())).cloned().or_else(|| self.noted_item(t, p)),
            None => self.tr_slot(p),
        };
        // a single piece is a list of one
        if let Some(one) = item(s) {
            return Some(one);
        }
        // separators inside a note "(... and ...)" do not split the list
        let depth: Vec<i32> = if s.contains(&b'(') {
            s.iter().scan(0, |d, c| { *d += (*c == b'(') as i32 - (*c == b')') as i32; Some(*d) }).collect()
        } else {
            Vec::new()
        };
        let top = |i: usize| depth.get(i).is_none_or(|d| *d == 0);
        // the last " and " that leaves every item known: an item may have its own "and" ("without debate and strife")
        let splits = (0..s.len()).rev().filter(|&i| top(i)).filter_map(|i| {
            if s[i..].starts_with(b", and ") {
                Some((i, i + 6))
            } else if s[i..].starts_with(b" and ") && !s[..i].ends_with(b",") {
                Some((i, i + 5))
            } else {
                None
            }
        });
        // table items are hash lookups; free items are full translations: those keep the one rightmost split
        let items = splits.take(if table.is_some() { usize::MAX } else { 1 }).find_map(|(i, j)| {
            let (head, last) = (&s[..i], &s[j..]);
            let mut from = 0;
            let mut parts: Vec<&[u8]> = Vec::new();
            for k in 0..head.len() {
                if head[k] == b',' && top(k) {
                    parts.push(&head[from..k]);
                    from = k + 1;
                }
            }
            parts.push(&head[from..]);
            parts.into_iter().map(|p| p.trim_ascii()).chain([last]).map(|p| item(p)).collect::<Option<Vec<Vec<u8>>>>()
        })?;
        let n = items.len();
        Some([items[..n - 1].join(&b", "[..]), encode(" и "), items[n - 1].clone()].concat())
    }

    /// A table item with the game's note after it: a personal value changed by an event ("values nature (a turn-around
    /// after seeing the kobold Fatralbus's dead body in 102)", user report 2026-12-01). The note is read by the rows
    /// "m:<note>" / "f:<note>" (tools/gen_thoughts.py): the event names the person's own deeds, so it takes the
    /// gender of the line.
    fn noted_item(&self, t: u64, p: &[u8]) -> Option<Vec<u8>> {
        let inner = p.strip_suffix(b")")?;
        let open = inner.iter().position(|c| *c == b'(')?;
        let base = self.tables.get(&(t, inner[..open].trim_ascii_end().to_vec()))?;
        let key = [if self.fem.get() { &b"f:"[..] } else { b"m:" }, &inner[open + 1..]].concat();
        let note = self.translate(&key)?;
        let note = note.full.unwrap_or(note.bytes);
        Some([&base[..], b" (", &note[..note.len() - 1], b")"].concat())
    }

    /// A historical figure's name ("Nisa Desertwhip": a native first name and a gloss): Russian in a case; None for
    /// an English word that is no name ("Boldness": the strict reading, not the slot one) and for a title in quotes
    fn hf_name(&self, s: &[u8], case: Case) -> Option<Vec<u8>> {
        if !s.contains(&b' ') {
            return None;
        }
        self.names.render_case(s, false, case, true, false).filter(|r| !r.starts_with(&encode("«")) && !r.iter().any(u8::is_ascii_alphabetic))
    }

    /// A bound book as a list item, whole or cut by the game to its column ("Rhyolite-bound C...", "Bituminous
    /// Coal-..."): the full wording «Кодекс в переплёте из риолита» and, for a narrow column, the short full
    /// wording «Кодекс: риолит» (L16: the legends list column holds 19 cells); the hook draws the one that fits.
    fn bound_codex(&self, input: &[u8]) -> Option<Translation> {
        let s = std::str::from_utf8(input).ok()?;
        let body = s.strip_suffix("...").unwrap_or(s);
        // a list item is Title Case; "emerald-bound codex" inside a sentence is the noun phrase rule's
        if !body.starts_with(|c: char| c.is_ascii_uppercase()) {
            return None;
        }
        let i = body.rfind('-')?;
        let tail = body[i + 1..].to_ascii_lowercase();
        if !(tail == "bound codex" || body.len() < s.len() && "bound codex".starts_with(&tail)) {
            return None;
        }
        let mat = self.parse_np(body[..i].to_ascii_lowercase().as_bytes())?;
        let z = |t: String| [encode(&t), vec![0]].concat();
        Some(Translation {
            bytes: z(format!("Кодекс: {}", mat.render(Case::Nom))),
            full: Some(z(format!("Кодекс в переплёте из {}", mat.render(Case::Gen)))),
            center: false,
            right: false,
            budget: Default::default(),
        })
    }

    /// The text a cut name ("Honey Yellow Ber", without the game's "...") had before the cut word ended: the word
    /// completed from the lexicon's nouns when all nouns that continue it agree on that word ("honey yellow beryl"),
    /// in the case of the input. None when the cut falls between words or the word is not unique.
    fn complete_cut(&self, body: &[u8]) -> Option<Vec<u8>> {
        let s = std::str::from_utf8(body).ok()?;
        if s.ends_with(' ') || !s.contains(' ') {
            return None;
        }
        let low = s.to_ascii_lowercase();
        let words: Vec<&str> = self.noun_keys.keys().filter(|k| k.len() > low.len() && k.starts_with(&low) && !k.contains('@'))
            .map(|k| &k[..k[low.len()..].find(' ').map_or(k.len(), |i| low.len() + i)]).collect();
        // the shortest completion, when every other one is that word or its plural ("beryl", "beryls"); two nouns
        // that continue the word differently are ambiguous ("giant cave spider s": silk / skull)
        let one = |words: &[&str]| -> Option<String> {
            let w = *words.iter().min_by_key(|w| w.len())?;
            words.iter().all(|o| *o == w || o.strip_prefix(w).is_some_and(|r| matches!(r, "s" | "es"))).then(|| w.to_string())
        };
        if let Some(w) = one(&words) {
            return Some(format!("{s}{}", &w[low.len()..]).into_bytes());
        }
        if !words.is_empty() {
            return None;
        }
        // no whole noun continues it: the one lexicon word that completes the cut word into a noun phrase the parser
        // reads ("giant raven parc" -> parchment)
        let (head, frag) = low.rsplit_once(' ')?;
        let cands: Vec<&str> = self.noun_keys.keys().chain(self.mods.keys())
            .filter(|k| k.len() > frag.len() && k.starts_with(frag) && !k.contains(' ') && !k.contains('@'))
            .map(String::as_str)
            .filter(|k| self.parse_np(format!("{head} {k}").as_bytes()).is_some())
            .collect();
        let w = one(&cands)?;
        Some(format!("{s}{}", &w[frag.len()..]).into_bytes())
    }

    /// A title or name the game cut to its field (`body` = the text before its "..."), translated whole or as whole
    /// words + "..." (P11: never a cut Russian word); None when nothing reads it.
    fn cut_title(&self, body: &[u8]) -> Option<Translation> {
        let z = |b: &Vec<u8>| [b.as_slice(), &[0]].concat();
        let done = |bytes: Vec<u8>, center| Some(Translation { bytes: z(&bytes), center, full: None, right: false, budget: Default::default() });
        let starts = |k: &&Vec<u8>| k.len() > body.len() && k.starts_with(body);
        // a comma: a cut list or name, never a dictionary title
        let key = if body.contains(&b',') {
            None
        } else {
            // a label and the same label with its colon are one title ("Historical figures", "Historical figures:")
            let mut hits: Vec<&Vec<u8>> = self.dict.keys().filter(starts).collect();
            hits.sort_by_key(|k| k.len());
            let one = hits.first().filter(|f| hits.iter().all(|k| *k == **f || k.strip_suffix(b":") == Some(&f[..])));
            match one {
                Some(k) => Some((*k).clone()),
                None => self.recent.borrow().iter().rev().find(|k| starts(k)).cloned(),
            }
        };
        let line = || self.recent_lines.borrow().iter().rev().find(|(k, _)| starts(&k)).map(|(_, ru)| ru.clone());
        if let Some(k) = key {
            let (ru, _, full) = &self.dict[&k];
            return Some(Translation { bytes: z(ru), center: false, full: full.as_ref().map(z), right: false, budget: Default::default() });
        }
        // a name on its own page ("Ertal Zirilo..." in the legends trail, V5): the whole line where the field has room,
        // else its first whole words in the cells the game gave the English («Эртал»), no cut mark
        if let Some(ru) = line() {
            let short = crumb(&ru, body.len() + 3);
            return Some(Translation { bytes: z(&short.unwrap_or_else(|| ru.clone())), center: false, full: Some(z(&ru)), right: false, budget: Default::default() });
        }
        // a generated name the game cut to its field (rivers on the world map: "Arrowmonkey the Responsibl..."):
        // the whole words before the cut, without a dangling "the"/"of", then the game's "..." for the words it
        // dropped (no Russian word is cut, P11)
        // a thing's name cut inside its last word ("Honey Yellow Ber...", "Giant Raven Parc..."): a cut word is never
        // glossed alone (V6: «Жёлтый мёд...» for a beryl); the lexicon's one noun that continues it completes it
        if let Some(full) = self.complete_cut(body) {
            if let Some(t) = self.translate(&full) {
                let ru = t.full.unwrap_or(t.bytes);
                return done([ru[..ru.len() - 1].trim_ascii_end(), b"..."].concat(), false);
            }
        }
        if !body.contains(&b',') {
            let mut words: Vec<&[u8]> = body.split(|c| *c == b' ').collect();
            if !body.ends_with(b" ") {
                words.pop(); // the cut word
                // a cut inside an epithet ("Poetscrubbed the Grooved T..."): the epithet goes whole, no adjective
                // left without its noun («Оттирание поэта бороздчатый...», V12)
                if let Some(t) = words.iter().rposition(|w| matches!(*w, b"the" | b"The")).filter(|&t| t > 0) {
                    words.truncate(t);
                }
            }
            while words.last().is_some_and(|w| w.is_empty() || matches!(*w, b"the" | b"of" | b"The" | b"Of")) {
                words.pop();
            }
            let head = words.join(&b' ');
            if !head.is_empty() {
                if let Some(t) = self.translate(&head) {
                    let ru = &t.bytes[..t.bytes.len() - 1];
                    // a thing's name cut inside a word whose end no lexicon word gives ("mountain goat lea...": leather
                    // or lead): the words before it name another thing («горный козёл...»), so the English stays (V6);
                    // a person's or a place's name keeps its whole words («Ометху...», «Мартышка стрелы...»)
                    if !body.ends_with(b" ") && self.parse_np(head.to_ascii_lowercase().as_slice()).is_some() {
                        return None;
                    }
                    let ru = ru.strip_suffix(&encode("»")[..]).unwrap_or(ru);
                    return done([ru.trim_ascii_end(), b"..."].concat(), false);
                }
            }
        }
        None
    }

    /// A text the game cut inside its last word ("mountain goat lea...", "Bat Parchment Sc..."): the fragment is no
    /// word of its own, so no pattern may read it (a transliteration slot made «леа», «воо», «бл»: V6)
    fn cut_in_word(&self, body: &[u8]) -> bool {
        let last = body.rsplit(|c| *c == b' ').next().unwrap_or(body);
        let w = String::from_utf8_lossy(last).to_ascii_lowercase();
        !last.is_empty() && body.contains(&b' ') && last.iter().all(u8::is_ascii_alphabetic)
            && !self.names.english.contains(&w) && !self.noun_keys.contains_key(&w) && !self.mods.contains_key(&w)
    }

    /// W7: one word that is only an adjective ("large"), not a material that is also a noun ("limestone, gold and
    /// pecan": a list of materials)
    fn pure_adj(&self, w: &str) -> bool {
        let w = w.to_ascii_lowercase();
        !w.contains(' ') && matches!(self.mods.get(&w), Some(Modifier::Adj { .. })) && !self.noun_keys.contains_key(&w)
    }

    pub fn parse_np(&self, s: &[u8]) -> Option<Np<'_>> {
        self.parse_np_in(s, true)
    }

    /// `made_ok`: a plant before a thing may be its material ("платье из свинохвоста"); off inside a material that
    /// already stands behind "из" ("платье из ткани свинохвоста")
    fn parse_np_in(&self, s: &[u8], made_ok: bool) -> Option<Np<'_>> {
        let s = std::str::from_utf8(s).ok()?;
        // W7 (live6_prep_items_trapparts): an item adjective written with a comma before the next one (raws ADJECTIVE
        // "large, serrated" + material + "disc"): one noun phrase, every adjective agreeing
        if let Some(i) = s.find(", ").filter(|&i| self.pure_adj(&s[..i])) {
            return self.parse_np_in(format!("{} {}", &s[..i], &s[i + 2..]).as_bytes(), made_ok);
        }
        // clothing sized for another creature puts its size before the item adjective ("small sleek tin mask", arena
        // 2026-12-04): the size, then the W7 phrase below
        if let Some((first, rest)) = s.split_once(' ') {
            if let (true, Some(m)) = (self.pure_adj(first), self.mods.get(&first.to_ascii_lowercase())) {
                if self.item_adjs.iter().any(|(adj, _, _)| rest.strip_prefix(adj.as_str()).is_some_and(|r| r.starts_with(' '))) {
                    if let Some(mut np) = self.parse_np_in(rest.as_bytes(), made_ok) {
                        np.mods.insert(0, m);
                        return Some(np);
                    }
                }
            }
        }
        // W7: the raws item adjective before the material ("giant iron axe blades", "large kapok daggers"): the
        // thing's adjective, only before its own item noun ("giant bone bolts" is the bone of a giant)
        for (adj, lemmas, noun) in &self.item_adjs {
            let Some(rest) = s.strip_prefix(adj.as_str()).and_then(|r| r.strip_prefix(' ')) else { continue };
            let head = self.noun_keys.get(noun.as_str()).map(|h| h.0);
            let words: Vec<&str> = rest.split(' ').collect();
            let own = head.is_some() && (1..=words.len().min(3)).any(|n| self.noun_keys.get(&words[words.len() - n..].join(" ")).map(|h| h.0) == head);
            if let Some(mut np) = own.then(|| self.parse_np_in(rest.as_bytes(), made_ok)).flatten() {
                for l in lemmas.iter().rev() {
                    np.mods.insert(0, l);
                }
                return Some(np);
            }
        }
        // a bound book ("moss agate-bound codex"): the thing, then its binding -> кодекс в переплёте из мшистого агата
        if let Some(i) = s.find("-bound ") {
            let mut np = self.parse_np(s[i + 7..].as_bytes())?;
            np.material = Some(match self.parse_np(s[..i].as_bytes()) {
                Some(mat) => format!("в переплёте из {}", mat.render(Case::Gen)),
                // a wood named by its adjective ("oaken-bound codex") -> в дубовом переплёте
                None => match self.mods.get(&s[..i].to_ascii_lowercase()) {
                    Some(Modifier::Adj { lemma, poss, .. }) => format!("в {} переплёте", adj_form(lemma, *poss, Gender::M, false, Case::Prep, false)),
                    _ => return None,
                },
            });
            return Some(np);
        }
        // a being named by its tie to another ("mate of the lumbering horror", the spouse caste of a night creature,
        // V3): the head, then the other in the genitive -> пара грузного ужаса. A whole noun key wins ("hag of shadow")
        if let Some(i) = s.find(" of the ").filter(|_| !self.noun_keys.contains_key(s)) {
            if let (Some(mut np), Some(of)) = (self.parse_np_in(s[..i].as_bytes(), made_ok), self.parse_np(s[i + 8..].as_bytes())) {
                if np.material.is_none() {
                    np.material = Some(of.render(Case::Gen));
                    return Some(np);
                }
            }
        }
        // head noun = longest suffix on a word boundary that is a noun key
        let starts = std::iter::once(0).chain(s.match_indices(' ').map(|(i, _)| i + 1));
        for start in starts {
            let Some(&(ni, plural)) = self.noun_keys.get(&s[start..]) else { continue };
            let mut mods = Vec::new();
            let mut material = None;
            let mut race = None;
            let mut plant_gen: Option<String> = None;
            // a being shaped like an animal ("hyena devil" -> дьявол-гиена): a hyphen pair, even when the animal has a
            // genitive row for materials ("кожа гиены"). A civilized race (the entity raws' creatures) goes first as a
            // race instead ("elf chaos adept" -> эльф-адепт хаоса, below); a word with an adjective keeps it.
            let civilized = |f: &str| matches!(f, "dwarf" | "elf" | "goblin" | "human" | "kobold") || f.ends_with(" man");
            let first = start.checked_sub(1).map(|e| &s[..e]);
            if let Some(&(mi, false)) = first.filter(|f| self.nouns[ni].anim && !civilized(f) && !matches!(self.mods.get(*f), Some(Modifier::Adj { .. }))).and_then(|f| self.noun_keys.get(f)) {
                if self.nouns[mi].anim {
                    return Some(Np { noun: &self.nouns[ni], plural: plural || self.nouns[ni].pl_only, mods, material: None, race: None, like: Some(&self.nouns[mi]), name: None });
                }
            }
            // W12 (live6_world_artifacts): a civilized race alone before a person ("human lord of chaos") is the race,
            // joined by a hyphen (человек-лорд хаоса), never the genitive of its `g` row (лорд хаоса человека)
            if let Some(&(ri, false)) = first.filter(|f| self.nouns[ni].anim && mods.is_empty() && matches!(*f, "dwarf" | "elf" | "goblin" | "human" | "kobold")).and_then(|f| self.noun_keys.get(f)) {
                if self.nouns[ri].anim {
                    return Some(Np { noun: &self.nouns[ni], plural: plural || self.nouns[ni].pl_only, mods, material: None, race: Some(&self.nouns[ri]), like: None, name: None });
                }
            }
            // a plant part is the whole head ("blades" of grass), not the last word of a thing ("axe blade", W7)
            let mut made = made_ok && !self.plant_parts.contains(&s[start..]);
            // one material behind "из": with another one ("pig tail fiber"), the plant keeps the genitive
            if start > 0 && made && self.parse_mods(&s[..start - 1], &mut mods, true)
                && mods.iter().filter(|m| matches!(m, Modifier::Post(t) if t.starts_with("из "))).count() > 1 {
                mods.clear();
                made = false;
            }
            // a material from a creature or plant ("giant cave toad leather", "pig tail fiber") is one group behind
            // "из": "мешок из кожи гигантской пещерной жабы", not "кожаный мешок гигантской пещерной жабы"
            let mut words = Vec::new();
            let sourced = start > 0 && !self.nouns[ni].anim && self.parse_mods(&s[..start - 1], &mut words, false)
                && words.iter().any(|m| matches!(m, Modifier::Post(t) if !t.starts_with("из ")))
                && words.iter().any(|m| matches!(m, Modifier::Adj { .. }) || matches!(m, Modifier::Post(t) if t.starts_with("из ")))
                && self.parse_np_in(s[..start - 1].as_bytes(), false).is_some();
            if sourced {
                mods.clear();
            }
            if start > 0 && (sourced || mods.is_empty() && !self.parse_mods(&s[..start - 1], &mut mods, made)) {
                // the words before the thing name its material: "llama wool trousers" -> "штаны из шерсти ламы"
                // the material may be followed by adjectives: "alpaca wool left glove" = (alpaca wool) (left) glove
                let prefix = &s[..start - 1];
                let mut found = None;
                for k in std::iter::once(prefix.len()).chain(prefix.rmatch_indices(' ').map(|(i, _)| i)) {
                    let (mat, adj) = (&prefix[..k], prefix.get(k + 1..).unwrap_or(""));
                    let mut adj_mods = Vec::new();
                    if !self.parse_mods(adj, &mut adj_mods, made) {
                        continue;
                    }
                    // a creature word with another sense (pike: пика / щука) is the animal when it names a material
                    let m = match self.noun_keys.get(&format!("{mat}@animal")) {
                        Some(&(ai, apl)) => Some(Np { noun: &self.nouns[ai], plural: apl, mods: Vec::new(), material: None, race: None, like: None, name: None }),
                        None => self.parse_np_in(mat.as_bytes(), false),
                    };
                    if let Some(m) = m {
                        found = Some((m, adj_mods));
                        break;
                    }
                }
                let Some((m, adj_mods)) = found else { continue };
                mods = adj_mods;
                // a creature before a person ("elf chaos adept", "goblin captain"): both declined, joined by a hyphen
                if m.noun.anim && self.nouns[ni].anim && m.mods.is_empty() && m.material.is_none() && m.race.is_none() {
                    race = Some(m.noun);
                    return Some(Np { noun: &self.nouns[ni], plural: plural || self.nouns[ni].pl_only, mods, material: None, race, like: None, name: None });
                }
                // from a creature: plain genitive ("шерсть овцы", "кожа щуки"); a being of a place or weather too
                // ("hill titan" -> титан холма, "blizzard wraith" -> призрак метели); a thing made of a material: "из"
                // ("штаны из шерсти ламы")
                // a material word that only repeats the thing ("gem rough gems": a job item of the gem class, L11) adds
                // nothing: «неогранённые самоцветы», not «неогранённые самоцветы из самоцвета»
                let repeats = m.mods.is_empty() && m.material.is_none()
                    && self.nouns[ni].forms[0].rsplit(' ').next() == Some(m.noun.forms[0].as_str());
                if !repeats {
                    material = Some(if m.noun.anim || self.nouns[ni].anim { m.render(Case::Gen) } else { format!("из {}", m.render(Case::Gen)) });
                    plant_gen = (!m.noun.anim && !self.nouns[ni].anim).then(|| m.render(Case::Gen));
                }
            }
            // a word with a tree sense (trunk: хобот / ствол) takes it after a plant name: an adjective ("абрикосовый
            // ствол") or a thing it is "made of" ("pecan trunk" -> ствол пекана: the genitive, not "из")
            let tree = mods.iter().any(|m| matches!(m, Modifier::Adj { tree: true, .. }))
                || start > 0 && self.made_of.contains_key(&s[..start - 1]); // a plant row ("tower-cap": грибошляпника)
            let (ni, plural) = match self.noun_keys.get(&format!("{}@tree", &s[start..])) {
                Some(&hit) if tree => hit,
                Some(&hit) if plant_gen.is_some() => {
                    material = plant_gen.take();
                    hit
                }
                _ => (ni, plural),
            };
            // a creature word with another sense, standing alone ("pikes", "The pike attacks"): the animal;
            // with a material or an adjective ("iron pike") it keeps the other sense
            let (ni, plural) = match self.noun_keys.get(&format!("{}@animal", &s[start..])) {
                Some(&hit) if mods.is_empty() && material.is_none() => hit,
                _ => (ni, plural),
            };
            return Some(Np { noun: &self.nouns[ni], plural: plural || self.nouns[ni].pl_only, mods, material, race, like: None, name: None });
        }
        None
    }

    /// Segments `s` into modifier keys, longest key first, with backtracking.
    /// `made`: the head is a thing, not a part of a plant: a plant before it is its material ("из свинохвоста")
    fn parse_mods<'a>(&'a self, s: &str, out: &mut Vec<&'a Modifier>, made: bool) -> bool {
        if s.is_empty() {
            return true;
        }
        let mut ends: Vec<usize> = s.match_indices(' ').map(|(i, _)| i).collect();
        ends.push(s.len());
        for &end in ends.iter().rev() {
            if let Some(m) = made.then(|| self.made_of.get(&s[..end])).flatten().or_else(|| self.mods.get(&s[..end])) {
                out.push(m);
                if end == s.len() || self.parse_mods(&s[end + 1..], out, made) {
                    return true;
                }
                out.pop();
            }
        }
        false
    }

    fn slot_ok(&self, kind: Kind, cap: &[u8], start: *const u8) -> bool {
        !cap.is_empty()
            && match kind {
                // a name never runs past the end of its sentence ("the sight of The Taupe Poet.  When possible,
                // she ..."): the text is then split into sentences and each one translated
                // nor starts with a preposition: "by the {np} {any}" must not leave "of the troll X" to the name
                // nor holds the clause after it ("Sog Sportesteem during The Rampage of ...": "during" is no name word)
                // nor holds the date that opens a history sentence ("In 125, X won." is the date row around X won.)
                Kind::Any => !cap.ends_with(b".") && !sentence_break(cap) && !cap.windows(8).any(|w| w == b" during ") && !date_lead(cap)
                    && ![&b"of "[..], b"in ", b"at ", b"on ", b"by ", b"to ", b"from "].iter().any(|p| cap.starts_with(p)),
                Kind::Num => cap.iter().all(u8::is_ascii_digit),
                Kind::Adj => std::str::from_utf8(cap).is_ok_and(|a| self.parse_mods(a, &mut Vec::new(), false)),
                // a book title's [NAME] is title words or a historical figure ("Never Underestimate Nisa Desertwhip")
                Kind::Name => self.names.title_part(cap, Case::Nom).is_some() || self.hf_name(cap, Case::Nom).is_some(),
                Kind::Word => self.names.word(cap, Case::Nom).is_some(),
                Kind::Coined => self.names.coined(cap, Case::Nom).is_some() && self.np_at(cap, false).is_none(),
                Kind::Made => self.names.made(cap, Case::Nom).is_some(),
                Kind::Np => self.np_at(cap, np_free(cap, start)).is_some(),
                Kind::Unit => is_you(cap) || self.unit(cap, cap.as_ptr() == start).is_some(),
                // one word read as a name (not an English word, not a pronoun): an entity ("The Bent Sins") is no figure
                Kind::Given => !cap.contains(&b' ') && matches!(self.unit(cap, false), Some((None, _))),
                Kind::Person => cap.windows(4).any(|w| w == b" of ") && self.person(cap).is_some(),
                Kind::Tr => self.tr_slot(cap).is_some(),
                Kind::List => self.list_slot(cap, None).is_some(),
                Kind::Table(t) => self.tables.contains_key(&(t, cap.to_vec())),
                Kind::TableList(t) => self.list_slot(cap, Some(t)).is_some(),
            }
    }

    fn match_toks<'a>(&self, toks: &[Tok], input: &'a [u8], caps: &mut Vec<(u8, &'a [u8])>, start: *const u8) -> bool {
        if self.timed_out() {
            return false;
        }
        match toks.split_first() {
            None => input.is_empty(),
            Some((Tok::Lit(l), rest)) => starts_ci(input, l, self.any_case.get()) && self.match_toks(rest, &input[l.len()..], caps, start),
            Some((&Tok::Slot(id, kind), rest)) => {
                let Some(Tok::Lit(next)) = rest.first() else {
                    // last token: takes the rest
                    let ok = self.slot_ok(kind, input, start);
                    if ok {
                        caps.push((id, input));
                    }
                    return ok;
                };
                // a noun phrase is the longest one ("the lizard fiend Midil": fiend is the head, not a name word)
                let ci = self.any_case.get();
                let ends: Box<dyn Iterator<Item = usize>> = if matches!(kind, Kind::Np) { Box::new((1..input.len()).rev()) } else { Box::new(1..input.len()) };
                for end in ends {
                    if starts_ci(&input[end..], next, ci) && !epithet_cut(kind, &input[..end], &input[end..]) && self.slot_ok(kind, &input[..end], start) {
                        caps.push((id, &input[..end]));
                        if self.match_toks(rest, &input[end..], caps, start) {
                            return true;
                        }
                        caps.pop();
                    }
                }
                false
            }
        }
    }

    fn render(&self, p: &Pattern, caps: &[(u8, &[u8])], start: *const u8) -> Vec<u8> {
        let cap = |id: u8| caps.iter().find(|c| c.0 == id).map(|c| c.1).unwrap_or(b"");
        let mut out = Vec::new();
        for t in &p.ru {
            match t {
                RuTok::Lit(l) => out.extend_from_slice(l),
                RuTok::Form(id, case, up, kind, the) => {
                    let c = cap(*id);
                    let with_the = the.map(|a| [a, c].concat());
                    let mut part = match kind {
                        Kind::Tr => self.tr_slot(c).unwrap_or_else(|| c.to_vec()),
                        Kind::List => self.list_slot(c, None).unwrap_or_else(|| c.to_vec()),
                        Kind::Table(t) => self.tables.get(&(*t, c.to_vec())).cloned().unwrap_or_else(|| c.to_vec()),
                        Kind::TableList(t) => self.list_slot(c, Some(*t)).unwrap_or_else(|| c.to_vec()),
                        Kind::Person => self.person(c).map(|np| encode(&np.render(*case))).unwrap_or_else(|| c.to_vec()),
                        Kind::Unit if is_you(c) => encode(match case { Case::Nom => "вы", Case::Dat => "вам", Case::Ins => "вами", _ => "вас" }),
                        Kind::Given => self.names.render_case(c, true, *case, true, self.fem_of(c)).unwrap_or_else(|| c.to_vec()),
                        Kind::Unit => match self.unit(c, c.as_ptr() == start) {
                            Some((Some(np), num)) => [encode(&np.render(*case)), num].concat(),
                            // a proper name, or a book title in a name's place ("True Trenches, pitchblende-bound codex")
                            Some((None, name)) => self.names.render_case(c, true, *case, true, self.fem_of(c)).or_else(|| self.title(c)).unwrap_or(name),
                            None => c.to_vec(),
                        },
                        Kind::Any => match &with_the {
                            Some(t) => self.names.render_case(t, true, *case, false, self.fem_of(c)).or_else(|| self.title(c)).unwrap_or_else(|| t.clone()),
                            None => self.names.render_case(c, true, *case, false, self.fem_of(c))
                                .or_else(|| self.title(c))
                                .or_else(|| self.unit(c, false).and_then(|(np, _)| np).map(|np| encode(&np.render(*case))))
                                .unwrap_or_else(|| c.to_vec()),
                        },
                        Kind::Name => self.names.title_part(c, *case).map(|r| encode(&r)).or_else(|| self.hf_name(c, *case)).unwrap_or_else(|| c.to_vec()),
                        Kind::Word => self.names.word(c, *case).map(|r| encode(&r)).unwrap_or_else(|| c.to_vec()),
                        Kind::Coined => self.names.coined(c, *case).map(|r| encode(&r)).unwrap_or_else(|| c.to_vec()),
                        Kind::Made => self.names.made(c, *case).map(|r| encode(&r)).unwrap_or_else(|| c.to_vec()),
                        _ => match self.np_at(c, np_free(c, start)) {
                            // quality and decoration marks stay around the declined phrase: «+железным копьём+»
                            Some(np) => { let (a, _, b) = item_marks(c); [a, &encode(&np.render(*case))[..], b].concat() }
                            None => c.to_vec(), // num: raw game bytes
                        },
                    };
                    if *up {
                        upper_first(&mut part);
                    }
                    out.extend_from_slice(&part);
                }
                RuTok::AdjOf(id, of, g, pl, case, up, noun) => {
                    let a = cap(*id);
                    let target = match of {
                        Some(of) => { let c = cap(*of); self.np_at(c, np_free(c, start)).map(|np| (np.noun.gender, np.plural, np.noun.anim)) }
                        None => Some((*g, *pl, false)),
                    };
                    // one adjective or several in a row ("narrow cobalt"): each agrees; an invariable color
                    // ("цвета морской волны") stays as it is
                    let mut mods = Vec::new();
                    match (std::str::from_utf8(a).ok().filter(|a| self.parse_mods(a, &mut mods, false)), target) {
                        (Some(_), Some((g, pl, anim))) => {
                            let form = |m: &Modifier| match m {
                                Modifier::Adj { lemma, poss, .. } => adj_form(lemma, *poss, g, pl, *case, anim),
                                Modifier::Post(t) => t.clone(),
                            };
                            let words: Vec<String> = match noun {
                                None => mods.iter().map(|m| form(m)).collect(),
                                // "короткие уши со свободными мочками": the noun after the adjectives, before the rest
                                Some(n) => {
                                    let (adjs, posts): (Vec<&&Modifier>, Vec<&&Modifier>) = mods.iter().partition(|m| matches!(m, Modifier::Adj { .. }));
                                    adjs.iter().map(|m| form(m)).chain([decode(n)]).chain(posts.iter().map(|m| form(m))).collect()
                                }
                            };
                            let mut b = encode(&words.join(" "));
                            if *up {
                                upper_first(&mut b);
                            }
                            out.extend_from_slice(&b);
                        }
                        _ => out.extend_from_slice(a),
                    }
                }
                RuTok::Agree(id, hint, vars) => {
                    let agree = |c: &[u8]| {
                        let np = self.np_at(c, np_free(c, start))
                            .or_else(|| self.unit(c, c.as_ptr() == start).and_then(|u| u.0))
                            .or_else(|| self.person(c));
                        // "you" (the adventurer) agrees as plural: "Вы помогли"
                        if is_you(c) { 3 } else { np.map_or_else(|| self.names.title_agree(c).or_else(|| self.subject_female(c).map(usize::from)).unwrap_or(0), |np| np.agree_index()) }
                    };
                    let mut i = agree(cap(*id));
                    // a masculine race noun with a feminine title ("the dwarf Zan ... became the queen"): a woman
                    if i == 0 && hint.is_some_and(|h| agree(cap(h)) == 1) {
                        i = 1;
                    }
                    out.extend_from_slice(&vars[i]);
                }
                RuTok::Count(id, forms) => out.extend_from_slice(&forms[count_form(cap(*id))]),
            }
        }
        let q = |s: &str| encode(s);
        for (twice, once) in [(q("««"), q("«")), (q("»»"), q("»"))] {
            while let Some(i) = out.windows(2).position(|w| w == twice.as_slice()) {
                out.splice(i..i + 2, once.iter().copied());
            }
        }
        euphony(&out).unwrap_or(out)
    }

    /// A book title inside a sentence ("wrote Errors In Ignorance"): a pattern flagged "t", in «» quotes
    fn title(&self, c: &[u8]) -> Option<Vec<u8>> {
        let find = || self.patterns.iter().filter(|p| p.title && p.could_match(c, self.any_case.get())).find_map(|p| {
            let mut caps = Vec::new();
            self.match_toks(&p.toks, c, &mut caps, c.as_ptr()).then(|| [encode("«"), self.render(p, &caps, c.as_ptr()), encode("»")].concat())
        });
        // a title in the game's own spelling ("In the Time of", "In The Time Of"): exact first, then any case
        find().or_else(|| {
            let was = self.any_case.replace(true);
            let r = if was { None } else { find() };
            self.any_case.set(was);
            r
        })
    }

    /// English display string -> Russian display bytes, or None to leave the string alone.
    /// Whether the text is a ready dictionary row (case as the dictionary keeps it), not a phrase put together
    /// by patterns or the noun phrase parser
    pub fn is_dict_row(&self, input: &[u8]) -> bool {
        self.dict.contains_key(input) || self.dict.contains_key(&input.to_ascii_lowercase()[..])
    }

    /// R2: `translate`, but a combat report row stays English (None) while combat text is off (Ctrl+F3)
    pub fn translate_with(&self, input: &[u8], combat: bool) -> Option<Translation> {
        self.combat_hit.set(false);
        let t = self.translate(input);
        if !combat && self.combat_hit.get() { None } else { t }
    }

    /// Remembers the figure of a legends page from its header line (see `subject`); every drawn line passes here,
    /// cached or not: the page can be opened again from its tab. Returns the given names whose cached lines are
    /// stale when the figure changed (the old and the new one: a line may be drawn before the header)
    pub fn note_subject(&self, s: &[u8]) -> Vec<Vec<u8>> {
        let Some(sub) = page_subject(s) else { return Vec::new() };
        let old = std::mem::replace(&mut *self.subject.borrow_mut(), sub.clone());
        if old == sub {
            return Vec::new();
        }
        old.into_iter().chain(sub).map(|(g, _)| g).collect()
    }

    /// The page figure named by the given name alone ("Ral"): Some(a woman?). Another figure of her race has her
    /// family name too ("Ngoso Sewermenace" on the page of Ngoso): no match.
    fn subject_female(&self, name: &[u8]) -> Option<bool> {
        self.subject.borrow().as_ref().filter(|(g, _)| g == name).map(|(_, f)| *f)
    }

    /// Whether a name in a slot is a woman's: the page figure's own gender, else the line's (she, her)
    fn fem_of(&self, name: &[u8]) -> bool {
        self.subject_female(name).unwrap_or(self.fem.get())
    }

    pub fn translate(&self, input: &[u8]) -> Option<Translation> {
        if self.depth.get() == 0 {
            let now = std::time::Instant::now();
            self.deadline.set(Some(now + SEARCH_LIMIT));
            self.cap.set(Some(now + TEXT_LIMIT));
            self.slot_memo.borrow_mut().clear();
            self.active.borrow_mut().clear(); // left over if a translation panicked
            self.fem.set(female_line(input));
        } else if self.timed_out() || self.active.borrow().iter().any(|a| a == input) {
            return None;
        }
        self.depth.set(self.depth.get() + 1);
        self.active.borrow_mut().push(input.to_vec());
        let mut r = self.translate_inner(input);
        // nothing read the line as written: once more with the pattern words in any letter case (outermost only:
        // nested slots would repeat the search at every level)
        if r.is_none() && self.depth.get() == 1 && odd_case(input) && !self.timed_out() {
            self.any_case.set(true);
            self.slot_memo.borrow_mut().clear();
            r = self.translate_inner(input);
            self.any_case.set(false);
        }
        self.active.borrow_mut().pop();
        self.depth.set(self.depth.get() - 1);
        if let Some(t) = r.as_ref().filter(|_| self.depth.get() == 0 && !input.ends_with(b"...")) {
            let mut l = self.recent_lines.borrow_mut();
            if l.len() >= 512 {
                l.pop_front();
            }
            let ru = t.full.as_ref().unwrap_or(&t.bytes);
            l.push_back((input.to_vec(), ru[..ru.len() - 1].to_vec()));
        }
        r
    }

    /// bug report trace: notes a matched row with its nesting depth (1 = the drawn line itself)
    fn note(&self, what: impl FnOnce() -> String) {
        if let Some(w) = self.why.borrow_mut().as_mut() {
            w.push(format!("d{} {}", self.depth.get(), what()));
        }
    }

    /// A sentence or color segment of a longer text gets its own search time: a whole text shared one limit, so the
    /// sentences tried first (or with no translation) used it up and the rest stayed English (user report 2026-12-01:
    /// the values paragraph of the unit sheet and item descriptions were wholly English)
    fn fresh_budget(&self) {
        let d = std::time::Instant::now() + SEARCH_LIMIT;
        self.deadline.set(Some(self.cap.get().map_or(d, |c| c.min(d))));
    }

    fn timed_out(&self) -> bool {
        self.deadline.get().is_some_and(|d| std::time::Instant::now() > d)
    }

    fn translate_inner(&self, input: &[u8]) -> Option<Translation> {
        if input.is_empty() {
            return None;
        }
        let z = |b: &Vec<u8>| [b.as_slice(), &[0]].concat();
        let done = |bytes: Vec<u8>, center| Some(Translation { bytes: z(&bytes), center, full: None, right: false, budget: Default::default() });
        if let Some(t) = self.bound_codex(input) {
            return Some(t);
        }
        // a quoted line ("I prefer to be by myself."): the dictionary has it without quotes
        if input.len() > 2 && input[0] == b'"' && input[input.len() - 1] == b'"' {
            if let Some(t) = self.translate(&input[1..input.len() - 1]) {
                let body = t.full.unwrap_or(t.bytes);
                let body = &body[..body.len() - 1];
                // a name already in «» (a nickname: "Stirredfurnace" -> «Размешанная печь») keeps one pair
                if body.starts_with(&encode("«")) && body.ends_with(&encode("»")) {
                    return done(body.to_vec(), false);
                }
                return done([encode("«"), body.to_vec(), encode("»")].concat(), false);
            }
        }
        // the closing half of a quoted name (the embark panel draws `"` apart, then `Kinthief"`): the name without its
        // «», the quote kept, so the screen reads "Вор родства"
        if let Some(name) = input.strip_suffix(b"\"").map(|n| n.trim_ascii_end()).filter(|n| !n.is_empty() && !n.contains(&b'"')) {
            if let Some(t) = self.translate(name) {
                let body = t.full.unwrap_or(t.bytes);
                let body = &body[..body.len() - 1];
                let (l, r) = (encode("«"), encode("»"));
                let body = body.strip_prefix(&l[..]).and_then(|b| b.strip_suffix(&r[..])).unwrap_or(body);
                return done([body, &input[name.len()..]].concat(), false);
            }
        }
        // a repeated announcement: "The weather has cleared. x2" -> the sentence translated, the count kept
        if let Some(x) = input.windows(2).rposition(|w| w == b" x") {
            let (head, count) = (&input[..x], &input[x + 2..]);
            if !count.is_empty() && count.iter().all(u8::is_ascii_digit) && (head.ends_with(b".") || head.ends_with(b"!")) {
                if let Some(t) = self.translate(head) {
                    let body = t.full.unwrap_or(t.bytes);
                    return done([&body[..body.len() - 1], &input[x..]].concat(), false);
                }
            }
        }
        // a minecart track tile with its directions (H3: "chert Downward Track (NSEW)"): the caption translated, the
        // compass letters in Russian (С Ю В З)
        if let Some(body) = input.strip_suffix(b")") {
            if let Some(o) = body.windows(2).rposition(|w| w == b" (") {
                let dirs = &body[o + 2..];
                if (1..=4).contains(&dirs.len()) && dirs.iter().all(|c| b"NSEW".contains(c)) {
                    if let Some(t) = self.translate(&body[..o]) {
                        let head = t.full.unwrap_or(t.bytes);
                        let ru: Vec<&str> = dirs.iter().map(|c| match c { b'N' => "С", b'S' => "Ю", b'E' => "В", _ => "З" }).collect();
                        return done([&head[..head.len() - 1], b" (", &encode(&ru.concat()), b")"].concat(), false);
                    }
                }
            }
        }
        // the load screen save row (H2): '<name>, "<gloss>" 17th Opal, midwinter, 100' is one string: the name with its
        // gloss and the date translate apart (a slot-first row would be tried on every nested piece)
        if let Some(q) = input.windows(2).rposition(|w| w == b"\" ") {
            let (head, date) = (&input[..q + 1], &input[q + 2..]);
            if date.first().is_some_and(u8::is_ascii_digit) && head.contains(&b',') {
                if let (Some(h), Some(d)) = (self.translate(head), self.translate(date)) {
                    let (h, d) = (h.full.unwrap_or(h.bytes), d.full.unwrap_or(d.bytes));
                    return done([&h[..h.len() - 1], b" ", &d[..d.len() - 1]].concat(), false);
                }
            }
        }
        // a trait changed by an event: "He can be very happy and optimistic, after becoming a parent in 251." (live 2026-12-01)
        // -> the trait sentence with the note of noted_item in parentheses
        if input.ends_with(b".") && self.depth.get() == 1 {
            let body = &input[..input.len() - 1];
            let year = body.iter().rev().take_while(|c| c.is_ascii_digit()).count();
            if year > 0 && body[..body.len() - year].ends_with(b" in ") {
                for (at, _) in body.windows(2).enumerate().filter(|(_, w)| w == b", ") {
                    let note = &body[at + 2..];
                    if ![&b"after "[..], b"due to ", b"a turn-around ", b"a strengthening ", b"less extreme "].iter().any(|k| note.starts_with(k)) {
                        continue;
                    }
                    let key = [if self.fem.get() { &b"f:"[..] } else { b"m:" }, note].concat();
                    if let (Some(head), Some(n)) = (self.translate(&[&body[..at], &b"."[..]].concat()), self.translate(&key)) {
                        let (h, n) = (head.full.unwrap_or(head.bytes), n.full.unwrap_or(n.bytes));
                        let h = h[..h.len() - 1].strip_suffix(b".").unwrap_or(&h[..h.len() - 1]).to_vec();
                        return done([&h[..], b" (", &n[..n.len() - 1], b")."].concat(), false);
                    }
                }
            }
        }
        // a creature ingredient keeps its sex mark ("pond turtle, ♂ roast", "minced pond turtle, ♀, minced ..."; user report
        // 2026-12-01): read without the marks; one kind of mark goes back after the text, mixed marks are dropped
        // (a mark that ends the line is the rule below: "Adder, ♂")
        if input.windows(3).enumerate().any(|(i, w)| w[0] == b',' && w[1] == b' ' && matches!(w[2], 11 | 12) && i + 3 < input.len()) {
            let (mut bare, mut marks, mut i) = (Vec::new(), Vec::new(), 0);
            while i < input.len() {
                if input[i..].starts_with(b", ") && matches!(input.get(i + 2), Some(11 | 12)) {
                    marks.push(input[i + 2]);
                    i += 3;
                    continue;
                }
                bare.push(input[i]);
                i += 1;
            }
            if let Some(t) = self.translate(&bare) {
                let mut b = t.full.unwrap_or(t.bytes);
                b.pop(); // NUL
                if marks.iter().all(|m| *m == marks[0]) {
                    let at = b.len() - b.ends_with(b".") as usize;
                    b.splice(at..at, [b' ', marks[0]]);
                }
                return done(b, false);
            }
        }
        if markup_tags(input).next().is_some() {
            return self.translate_markup(input).and_then(|b| done(b, false));
        }
        if self.kept.contains(input) {
            return None;
        }
        if let Some((ru, center, full)) = self.dict.get(input) {
            let mut recent = self.recent.borrow_mut();
            if recent.len() >= 512 {
                recent.pop_front();
            }
            recent.push_back(input.to_vec());
            self.note(|| format!("dict [{}]", String::from_utf8_lossy(input)));
            return Some(Translation { bytes: z(ru), center: *center, full: full.as_ref().map(z), right: self.right.contains(input), budget: Default::default() });
        }
        // trailing spaces the game leaves before the next piece ("51 Years Old, "): matched without, kept after
        let trimmed = input.trim_ascii_end();
        if trimmed.len() < input.len() && !trimmed.is_empty() {
            if let Some(mut t) = self.translate(trimmed) {
                let pad = &input[trimmed.len()..];
                let add = |b: &mut Vec<u8>| { b.pop(); b.extend_from_slice(pad); b.push(0) };
                add(&mut t.bytes);
                if let Some(f) = t.full.as_mut() { add(f) }
                return Some(t);
            }
        }
        // leading spaces of a piece drawn after its number (" pts" after "30"): matched without, kept before
        let trimmed = input.trim_ascii_start();
        if trimmed.len() < input.len() && !trimmed.is_empty() {
            if let Some(mut t) = self.translate(trimmed) {
                let pad = &input[..input.len() - trimmed.len()];
                let add = |b: &mut Vec<u8>| { b.splice(0..0, pad.iter().copied()); };
                add(&mut t.bytes);
                if let Some(f) = t.full.as_mut() { add(f) }
                return Some(t);
            }
        }
        // the same phrase in another letter case ("expedition leader" under a name, key "Expedition Leader";
        // "Fact Or Fiction?", key "Fact or Fiction?"): the Russian takes the case of the English first letter
        if let Some((ru, _, full)) = self.dict_ci.get(&input.to_ascii_lowercase()).and_then(|k| self.dict.get(k)) {
            let fix = |b: &Vec<u8>| {
                let mut b = b.clone();
                if input[0].is_ascii_lowercase() { lower_first(&mut b) } else if input[0].is_ascii_uppercase() { upper_first(&mut b) }
                b
            };
            return Some(Translation { bytes: z(&fix(ru)), center: false, full: full.as_ref().map(|f| z(&fix(f))), right: false, budget: Default::default() });
        }
        // an item name inside its marks (unit inventory, stocks: "((-«iron war hammer»-))"): the name alone, marks kept
        let (a, inner, b) = item_marks(input);
        if !a.is_empty() {
            if let Some(t) = self.translate(inner) {
                let wrap = |x: Vec<u8>| [a, &x[..x.len() - 1], b, &[0]].concat();
                return Some(Translation { bytes: wrap(t.bytes), center: t.center, full: t.full.map(wrap), right: false, budget: Default::default() });
            }
        }
        // W13 (live6_fort_reports_log): "<Label>: <value>" whose label with its colon is a dictionary row ("Date:" ->
        // «Дата:»): the screen sense of the label, the value translated apart; a free-slot row would read the label as
        // any word ("Date" -> «Финик»)
        if let Some(i) = input.windows(2).position(|w| w == b": ").filter(|&i| i > 0 && input[0].is_ascii_uppercase()) {
            if let Some((label, _, _)) = self.dict.get(&input[..=i]) {
                let value = &input[i + 2..];
                let n = self.misses.borrow().len();
                if let Some(v) = self.translate(value) {
                    self.note(|| format!("label [{}]", String::from_utf8_lossy(&input[..=i])));
                    let v = v.full.unwrap_or(v.bytes);
                    return done([&label[..], b" ", &v[..v.len() - 1]].concat(), false);
                }
                self.misses.borrow_mut().truncate(n);
            }
        }
        // W12 (live6_world_artifacts): a name the game cut with no space before its dots ("... of change Slat..."): read
        // as the cut name the rows know ("Slat ..."), the dots put back on the word; only a wholly Russian result
        if let Some(body) = input.strip_suffix(b"...").filter(|b| b.last().is_some_and(u8::is_ascii_alphabetic)) {
            let word = body.rsplit(|c| *c == b' ').next().unwrap_or(body);
            if word.len() < body.len() && word.first().is_some_and(u8::is_ascii_uppercase) && self.depth.get() == 1 {
                let n = self.misses.borrow().len();
                if let Some(t) = self.translate(&[body, b" ..."].concat()) {
                    let b = t.full.unwrap_or(t.bytes);
                    let b = &b[..b.len() - 1];
                    if let Some(head) = b.strip_suffix(b" ...").filter(|h| !h.iter().any(u8::is_ascii_alphabetic)) {
                        return done([head, b"..."].concat(), false);
                    }
                }
                self.misses.borrow_mut().truncate(n);
            }
        }
        // W4: a list of capitalized items each of which translates on its own (a stone's uses: "Make steel bars, Make
        // pig iron bars, Make quicklime"), whole or cut by the game ("..., Glaze cla..."), before the patterns: their
        // catch-alls ("Make {1:any} {2:np}") would take the commas into a slot
        if let Some(ru) = self.capital_list(input) {
            return done(ru, false);
        }
        // cut inside a word: read as a cut title only, never by the patterns
        if let Some(body) = input.strip_suffix(b"...").filter(|b| b.len() >= 4 && self.cut_in_word(b)) {
            return self.cut_title(body);
        }
        if let Some(ru) = self.material_run(input) {
            return done(ru, false);
        }
        let ix = self.pat_index.get_or_init(|| PatIndex::build(&self.patterns));
        let cands = ix.candidates(input);
        for (i, p) in cands.iter().map(|&i| (i, &self.patterns[i as usize])).filter(|(_, p)| !p.only_title && p.could_match(input, self.any_case.get())) {
            let mut caps = Vec::new();
            if self.match_toks(&p.toks, input, &mut caps, input.as_ptr()) {
                if p.combat {
                    self.combat_hit.set(true);
                }
                self.note(|| {
                    let en: String = p.toks.iter().map(|t| match t { Tok::Lit(b) => decode(b), Tok::Slot(id, _) => format!("{{{id}}}") }).collect();
                    format!("pattern #{i} [{en}]")
                });
                // a slot inside parentheses that came out empty ("Goblins () in", V8): no empty "()" in Russian
                let ru = drop_empty_parens(self.render(p, &caps, input.as_ptr()));
                // a title inside a line is quoted («Истинные траншеи», кодекс ...); alone (its page heading) it is not
                if p.title && self.depth.get() > 1 {
                    return done([encode("«"), ru, encode("»")].concat(), p.center);
                }
                return done(ru, p.center);
            }
        }
        // a label with the number the code appends (H5: "Throne Room 50", "Garden Vegetables (10)"): the label as its
        // dictionary row, the number kept (after every pattern: "Year 100" and dates have rows of their own)
        let num_at = |s: &[u8]| s.iter().rposition(|c| !c.is_ascii_digit()).map(|i| i + 1).filter(|&i| i < s.len());
        let split = match input.strip_suffix(b")").and_then(|b| num_at(b).map(|i| (b, i))) {
            Some((b, i)) if b[..i].ends_with(b" (") => Some(i - 2),
            _ => num_at(input).filter(|&i| input[..i].ends_with(b" ")).map(|i| i - 1),
        };
        if let Some(head) = split.map(|i| &input[..i]).filter(|h| h.first().is_some_and(u8::is_ascii_uppercase) && self.is_dict_row(h)) {
            if let Some(t) = self.translate(head) {
                let body = t.full.unwrap_or(t.bytes);
                return done([&body[..body.len() - 1], &input[head.len()..]].concat(), false);
            }
        }
        // columns in one string ("Gold nuggets                  Ore of gold"): each column on its own, at its
        // own start; a column with no translation stays English
        if let Some(cols) = columns(input) {
            let mut out: Vec<u8> = Vec::new();
            let mut any = false;
            for (at, col) in cols {
                let ru = match self.translate(col) {
                    Some(t) => {
                        any = true;
                        let b = t.full.unwrap_or(t.bytes);
                        b[..b.len() - 1].to_vec()
                    }
                    None => col.to_vec(),
                };
                let pad = if out.is_empty() { at } else { at.saturating_sub(out.len()).max(2) };
                out.extend(std::iter::repeat(b' ').take(pad));
                out.extend_from_slice(&ru);
            }
            if any {
                return done(out, false);
            }
        }
        // a list the game cut short ("Make clay hive, Make clay crafts, Make cl..."): the whole items, then "..."
        if let Some(body) = input.strip_suffix(b"...").filter(|b| b.windows(2).any(|w| w == b", ")) {
            let items: Vec<&[u8]> = body.split(|c| *c == b',').map(|i| i.trim_ascii()).collect();
            let whole = &items[..items.len() - 1];
            let ru: Option<Vec<Vec<u8>>> = whole
                .iter()
                .map(|i| self.translate(i).map(|t| {
                    let b = t.full.unwrap_or(t.bytes);
                    b[..b.len() - 1].to_vec()
                }))
                .collect();
            if let Some(ru) = ru {
                return done([ru.join(&b", "[..]), b", ...".to_vec()].concat(), false);
            }
        }
        // a title the game cut to its field ("Historical f..." in the legends trail): the one dictionary entry it
        // starts, or a whole line seen lately (a name on its own page: "Arani, \"Aran..."), whole: never a cut
        // Russian (P11); the hook draws it where the field has room, else the English stays
        if let Some(t) = input.strip_suffix(b"...").filter(|b| b.len() >= 4).and_then(|body| self.cut_title(body)) {
            return Some(t);
        }
        // the game puts two spaces after a sentence: a row written with one space for a text of several sentences
        // (the slab "... once of the Underworld.  By X, I bind myself to this place.", V2) reads it whole first;
        // with any sentence left English the split below decides
        let gaps = input.windows(3).filter(|w| matches!(w[0], b'.' | b'!' | b'?') && w[1] == b' ' && w[2] == b' ').count();
        if gaps > 0 && !input.contains(&b'\n') {
            let mut one = Vec::with_capacity(input.len());
            for (i, &c) in input.iter().enumerate() {
                if !(c == b' ' && i >= 2 && input[i - 1] == b' ' && matches!(input[i - 2], b'.' | b'!' | b'?')) {
                    one.push(c);
                }
            }
            let n = self.misses.borrow().len();
            if let Some(t) = self.translate(&one).filter(|_| self.misses.borrow().len() == n) {
                return Some(t);
            }
            self.misses.borrow_mut().truncate(n);
        }
        // several sentences ("He is quite ambitious.  She ..."; one or two spaces, then a capital or a quote):
        // translate sentence by sentence; a sentence with no translation stays English (logged as a miss)
        let mut parts: Vec<&[u8]> = Vec::new();
        let mut start = 0;
        for i in 0..input.len() {
            let sp = input[i + 1..].iter().take_while(|c| **c == b' ').count();
            let next = input.get(i + 1 + sp);
            if matches!(input[i], b'.' | b'!' | b'?') && sp > 0 && next.is_some_and(|c| c.is_ascii_uppercase() || *c == b'"') {
                parts.push(&input[start..=i]);
                start = i + 1 + sp;
            }
        }
        if !parts.is_empty() {
            parts.push(&input[start..]);
            let mut any = false;
            let ru: Vec<Vec<u8>> = parts
                .iter()
                .map(|p| p.trim_ascii())
                .filter(|p| !p.is_empty())
                .map(|p| match { self.fresh_budget(); self.translate(p) } {
                    Some(t) => {
                        any = true;
                        let b = t.full.unwrap_or(t.bytes);
                        b[..b.len() - 1].to_vec()
                    }
                    None => match crate::online::get(p) {
                        // a finished sentence the dictionaries lack: the outer translator's answer, once it is here
                        Some(ru) => {
                            any = true;
                            encode(&ru)
                        }
                        None => {
                            if matches!(p.last(), Some(b'.' | b'!' | b'?')) {
                                crate::online::ask(p);
                            }
                            self.misses.borrow_mut().push(p.to_vec());
                            p.to_vec()
                        }
                    },
                })
                .collect();
            // a sentence left English on the exact pass of a line of its own: the any-case pass reads the whole line
            // first ("... was destroyed." after another sentence: the title "Toxic Substances in the Time of My
            // Ancestors" needs the "{1} In The Time of My Ancestors" row)
            let retry = !self.misses.borrow().is_empty() && self.depth.get() == 1 && !self.any_case.get() && odd_case(input);
            if any && !retry {
                return done(ru.join(&b' '), false);
            }
            self.misses.borrow_mut().clear(); // the whole input is logged as the miss
            if retry {
                return None;
            }
        }
        // the same text with different edge spaces ("Loading object files...  "): keep the game's spaces
        let core = input.trim_ascii();
        if !core.is_empty() && core.len() < input.len() {
            if let Some(t) = self.translate(core) {
                let lead = input.len() - input.trim_ascii_start().len();
                let trail = input.len() - input.trim_ascii_end().len();
                let body = &t.bytes[..t.bytes.len() - 1];
                return done([&input[..lead], body, &input[input.len() - trail..]].concat(), t.center);
            }
        }
        // W7: "large, serrated iron discs" is one noun phrase (an item adjective with its comma), not a list
        let adj_comma = input.windows(2).position(|w| w == b", ").filter(|&i| {
            std::str::from_utf8(&input[..i]).is_ok_and(|w| self.pure_adj(w))
        });
        if let Some(i) = adj_comma {
            if let Some(np) = self.parse_np(&[&input[..i], &input[i + 1..]].concat()) {
                let mut ru = encode(&np.render(Case::Nom));
                if input[0].is_ascii_uppercase() {
                    upper_first(&mut ru);
                }
                return done(ru, false);
            }
        }
        // a comma list of things each of which translates ("Ore of silver (50%), Ore of lead")
        if input.windows(2).any(|w| w == b", ") {
            let ru: Option<Vec<Vec<u8>>> = input
                .split(|c| *c == b',')
                .map(|i| i.trim_ascii())
                .map(|i| (!i.is_empty()).then(|| self.translate(i)).flatten().map(|t| {
                    let b = t.full.unwrap_or(t.bytes);
                    b[..b.len() - 1].to_vec()
                }))
                .collect();
            if let Some(ru) = ru {
                return done(ru.join(&b", "[..]), false);
            }
        }
        // bare noun phrase, optionally capitalized ("Steel battle axe")
        let mut lower = input.to_vec();
        lower[0] = lower[0].to_ascii_lowercase();
        // capitals inside a name ("Willow Sapling", "Sand pear tree Sapling") go lowercase too: the phrase
        // only parses if every word is a lexicon word, so proper names are not affected; a word after '/' too
        // ("mudstone Up/Down Stairway", tile hover)
        for i in 1..lower.len() {
            if lower[i - 1] == b' ' || lower[i - 1] == b'/' {
                lower[i] = lower[i].to_ascii_lowercase();
            }
        }
        let Some(np) = self.parse_np(&lower) else {
            // a title of its own row (lists of works: "Silty Depths", "Lepers Admired"; a river after its label:
            // "Brook: " + "Certainty of Confederating"): two words or more in title case, all words of the name
            // lists; one word stays English ("Veils" could be a label)
            let title_row = || {
                let mut words = input.split(|c| *c == b' ');
                (input.contains(&b' ') && words.all(|w| w.first().is_some_and(u8::is_ascii_uppercase) || matches!(w, b"of" | b"the" | b"and")))
                    .then(|| self.names.title_part(input, Case::Nom)).flatten()
                    .map(|t| { let mut b = encode(&t); upper_first(&mut b); b })
            };
            return self.names.render(input, false).or_else(title_row).and_then(|b| done(b, false));
        };
        let mut out = encode(&np.render(Case::Nom));
        if lower[0] != input[0] {
            upper_first(&mut out);
        }
        done(out, false)
    }
}

/// "в второй" -> "во второй", "с сжатой" -> "со сжатой", "к всем" -> "ко всем": a slot after a preposition
/// can start with a cluster that takes the long form. None when nothing changes.
fn euphony(out: &[u8]) -> Option<Vec<u8>> {
    let s = decode(out);
    let cons = |c: char| "бвгджзйклмнпрстфхцчшщ".contains(c);
    let w: Vec<&str> = s.split(' ').collect();
    let mut changed = false;
    let mut r = Vec::with_capacity(w.len());
    for (i, word) in w.iter().enumerate() {
        let next: Vec<char> = w.get(i + 1).map(|n| n.trim_start_matches(['«', '(']).to_lowercase().chars().take(2).collect()).unwrap_or_default();
        let long = match (*word, next.as_slice()) {
            ("в" | "В", [a, b]) => ((*a == 'в' || *a == 'ф') && cons(*b)) || (*a == 'м' && *b == 'н'),
            ("с" | "С", [a, b]) => ((*a == 'с' || *a == 'з' || *a == 'ш' || *a == 'ж') && cons(*b)) || *a == 'щ' || (*a == 'м' && *b == 'н'),
            ("к" | "К", [a, b]) => (*a == 'м' && *b == 'н') || (*a == 'в' && (*b == 'с' || *b == 'т')),
            _ => false,
        };
        changed |= long;
        r.push(if long { format!("{word}о") } else { word.to_string() });
    }
    changed.then(|| encode(&r.join(" ")))
}

#[cfg(test)]
mod tests {
    #[test]
    fn euphony_long_prepositions() {
        let e = |s: &str| euphony(&encode(s)).map(|b| decode(&b));
        assert_eq!(e("кусает дварфа в второй палец").as_deref(), Some("кусает дварфа во второй палец"));
        assert_eq!(e("С сжатой кистью к всем").as_deref(), Some("Со сжатой кистью ко всем"));
        assert_eq!(e("в правую голень с силой"), None);
    }
    use super::*;

    /// V8 (report live5_legends_hf_page_kind_kills): «Гоблины () в «Верховном падении»: 5»
    #[test]
    fn no_empty_parentheses() {
        let d = |s: &str| decode(&drop_empty_parens(encode(s)));
        assert_eq!(d("Гоблины () в «Верховном падении»: 5"), "Гоблины в «Верховном падении»: 5");
        assert_eq!(d("Тролли ( ) в X"), "Тролли в X");
        assert_eq!(d("дракон (м)"), "дракон (м)");
    }

    /// V5 (report live5_legends_breadcrumbs): a trail tab holds 15 cells (the game cuts English to 12 + "...")
    #[test]
    fn crumb_words() {
        let c = |s: &str| crumb(&encode(s), 15).map(|b| decode(&b));
        // live check 6: no cut marks either (Working rules): whole words only, no "..."
        assert_eq!(c("Эртал Зирилосрам, «Эртал Огненные Судьбы», дракон (м)").as_deref(), Some("Эртал"));
        assert_eq!(c("Атсернунур, «Угольная щель»").as_deref(), Some("Атсернунур"));
        assert_eq!(c("Сооружения"), None);
    }

    /// V1 (report live5_prep_items_wood): the embark item column holds 20 cells before the price
    #[test]
    fn compact_item_names() {
        let c = |s: &str| compact(s);
        assert_eq!(c("брёвна из гоблошляпника").as_deref(), Some("брёвна гоблошляпника"));
        assert_eq!(c("брёвна из древесины дуриана").as_deref(), Some("брёвна дуриана"));
        assert_eq!(c("блоки из каменной соли").as_deref(), Some("блоки каменной соли"));
        assert!(c("брёвна из гоблошляпника").unwrap().chars().count() <= 20);
        assert_eq!(c("Комната готова (3 из 20)"), None);
        assert_eq!(c("кожа седого сурка"), None);
        // trap parts (report live5_prep_items_trapparts): the raws' quality adjective goes last
        assert_eq!(compact_all("шипованные серебряные шары"), vec!["серебряные шары".to_string()]);
        assert_eq!(compact_all("грозные железные шипы"), vec!["железные шипы".to_string()]);
        assert_eq!(compact_all("брёвна из древесины дуриана"), vec!["брёвна дуриана".to_string()]);
        assert_eq!(compact_all("краситель из листьев красного шпината")[0], "краситель из красного шпината");
    }

    fn shipped() -> Translator {
        let mut t = Translator::default();
        let data = concat!(env!("CARGO_MANIFEST_DIR"), "/../data/");
        let read = |f: &str| std::fs::read_to_string(format!("{data}{f}")).unwrap();
        // same order as build_dist.sh: accepted batches first, hand-written dict last
        let mut m1: Vec<_> = std::fs::read_dir(format!("{data}m1")).unwrap().map(|e| e.unwrap().path()).collect();
        m1.sort();
        let mut dict: String = m1.iter().map(|p| std::fs::read_to_string(p).unwrap() + "
").collect();
        dict += &read("dict.tsv");
        let mut errs = t.load_dict(&dict);
        errs.extend(t.load_lexicon(&read("lexicon.tsv")));
        // accepted M2 batches, in name order like build_dist.sh
        let mut lex: Vec<_> = std::fs::read_dir(format!("{data}lex")).unwrap().map(|e| e.unwrap().path()).collect();
        lex.sort();
        for p in lex {
            errs.extend(t.load_lexicon(&std::fs::read_to_string(p).unwrap()));
        }
        errs.extend(t.load_patterns(&(read("patterns_instruments.tsv") + &read("patterns_books.tsv") + &read("patterns_talk.tsv") + &read("patterns_origin.tsv") + &read("patterns.tsv") + &read("patterns_ann.tsv") + &read("patterns_desc.tsv") + &read("patterns_gen.tsv") + &read("patterns_you.tsv") + &read("patterns_thoughts.tsv") + &read("patterns_legends.tsv") + &read("patterns_beasts.tsv") + &read("patterns_artforms.tsv") + &read("patterns_items.tsv") + &read("patterns_app.tsv") + &read("patterns_last.tsv"))));
        errs.extend(t.names.load(&read("names.tsv")));
        assert!(errs.is_empty(), "data errors: {errs:#?}");
        t
    }

    /// Coverage over real composed lines: copy the game's gamelog.txt to build/gamelog.txt, then
    /// `cargo test gamelog -- --nocapture` prints the share translated and samples of both kinds.
    #[test]
    fn gamelog() {
        let Ok(log) = std::fs::read(concat!(env!("CARGO_MANIFEST_DIR"), "/../build/gamelog.txt")) else { return };
        let t = shipped();
        let lines: std::collections::BTreeSet<&[u8]> =
            log.split(|&c| c == b'\n').map(|l| l.strip_suffix(b"\r").unwrap_or(l)).filter(|l| !l.is_empty()).collect();
        let (mut ok, mut miss) = (Vec::new(), Vec::new());
        for l in &lines {
            match t.translate(l) {
                Some(tr) => ok.push(format!("{} => {}", decode(l), decode(&tr.bytes[..tr.bytes.len() - 1]))),
                None => miss.push(decode(l)),
            }
        }
        println!("gamelog: {} of {} distinct lines translated", ok.len(), lines.len());
        ok.iter().step_by((ok.len() / 25).max(1)).for_each(|l| println!("  OK {l}"));
        miss.iter().step_by((miss.len() / 25).max(1)).for_each(|l| println!("  -- {l}"));
    }

    #[test]
    fn full_and_wide_rows() {
        let mut t = Translator::default();
        t.load_dict("Detailed mode\tПодр. режим\t\t\t\tПодробный режим\nHigh\t\t\twide\t\tВысокий\nKeep\t\t\twide\t\t\n");
        let text = |b: &[u8]| decode(&b[..b.len() - 1]);
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| (text(&r.bytes), r.full.as_deref().map(text)));
        assert_eq!(get("Detailed mode"), Some(("Подр. режим".into(), Some("Подробный режим".into()))));
        assert_eq!(get("High"), Some(("High".into(), Some("Высокий".into()))));
        assert_eq!(get("Keep"), None);
    }

    #[test]
    fn link_markup() {
        // the world generation chronicle: event sentences with links, translated before the game wraps them
        let t = shipped();
        let r = t.translate(b"In 76, [LPAGE:HF:6505]the goblin Snodub Goldtick[/LPAGE] became the master of [LPAGE:ENT:748]The Walled Wickedness[/LPAGE].[R]");
        let b = r.unwrap().bytes;
        let ru = decode(&b[..b.len() - 1]);
        assert!(ru.starts_with("В 76 г. гоблин ") && ru.ends_with(".[R]") && !ru.contains("LPAGE"), "{ru}");
    }

    #[test]
    fn material_rows() {
        let t = shipped();
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        // a list written like the English one: capitalized nominatives, no label, so it fits the rows the English had
        assert_eq!(get("Iron Gold Silver Copper"), Some("Железо Золото Серебро Медь".into()));
        assert!(t.material_list(b"Platinum Tin Lead") && !t.material_list(b"Flux stone layer"));
        // the layer row below is its own label (one call site per row), not joined to the minerals
        assert_eq!(get("Platinum Tin Lead"), Some("Платина Олово Свинец".into()));
        assert_eq!(get("Flux stone layer"), Some("Слой флюса".into()));
        // a soil is one material of several words ("clay loam"), not a list; a tile name goes on after it
        for soil in ["Silt Clay Loam Wall", "Silt Clay Loam", "Sandy Clay Loam"] {
            assert!(!t.material_list(soil.as_bytes()), "{soil}: {:?}", get(soil));
        }
    }

    #[test]
    fn title_case_literals() {
        assert_eq!(title_case("The Sun Sets on {1:name}"), "The Sun Sets On {1:name}");
        assert_eq!(title_case("{1:name} in the time of {2:name}"), "{1:name} In The Time Of {2:name}");
    }

    #[test]
    fn person_variant_patterns() {
        let v = person_variants("{1:any} was struck down by the {3:np} {4:unit} in {5:any}.", "{1} был сражён {3:ins} {4} в {5}.");
        assert_eq!(v, vec![("{1:any} was struck down by the {3:person} in {5:any}.".to_string(), "{1} был сражён {3:ins} в {5}.".to_string())]);
        let v = person_variants("The {1:np} {2:unit} attacked {3:any}.", "{1:nom,cap} {2} {1?напал|напала|напало|напали} на {3}.");
        assert_eq!(v[0].0, "The {1:person} attacked {3:any}.");
        assert_eq!(v[0].1, "{1:nom,cap} {1?напал|напала|напало|напали} на {3}.");
        assert!(person_variants("{1:np} {2:unit} ate.", "{1} {2} ел.").is_empty()); // no article: not the game's person
    }

    /// A capitalized English word in a name slot is not a made-up name: "Produces: bars" never reads
    /// "Продукес: слитки". The dictionary uses it in lowercase somewhere; a kobold's name it never does.
    #[test]
    fn english_word_is_no_name() {
        let mut t = Translator::default();
        t.load_dict("bars	слитки
What the workshop produces	Что делает мастерская
");
        t.load_patterns("{1:unit}: {2:tr}	{1:nom,cap}: {2}
");
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get("Produces: bars"), None);
        assert_eq!(get("Snang: bars"), Some("Снанг: слитки".into()));
    }

    /// Bug report trace: `why` names the rows that made a translation, with their depth (L14)
    #[test]
    fn why_names_the_rows() {
        let mut t = Translator::default();
        t.load_dict("fortress	крепость
hill	холм
");
        t.load_patterns("{1:tr} and {2:tr}	{1} и {2}
");
        *t.why.borrow_mut() = Some(Vec::new());
        assert!(t.translate(b"fortress and hill").is_some());
        assert_eq!(t.why.borrow_mut().take().unwrap(), ["d2 dict [fortress]", "d2 dict [hill]", "d1 pattern #0 [{1} and {2}]"]);
        // off by default: nothing is noted
        assert!(t.translate(b"hill").is_some() && t.why.borrow().is_none());
    }

    /// The dictionary ignores letter case: the game writes one phrase in several spellings; the Russian takes the
    /// case of the English first letter
    #[test]
    fn dictionary_ignores_case() {
        let mut t = Translator::default();
        t.load_dict("Fact or Fiction?\tПравда или вымысел?\nExpedition Leader\tГлава экспедиции\nfortress\tкрепость\nFortress\tКрепость (режим)\n");
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get("Fact Or Fiction?").as_deref(), Some("Правда или вымысел?"));
        assert_eq!(get("FACT OR FICTION?").as_deref(), Some("Правда или вымысел?"));
        assert_eq!(get("fact or fiction?").as_deref(), Some("правда или вымысел?"));
        assert_eq!(get("expedition leader").as_deref(), Some("глава экспедиции"));
        // an exact key still wins: case may change the sense
        assert_eq!(get("Fortress").as_deref(), Some("Крепость (режим)"));
        assert_eq!(get("fortress").as_deref(), Some("крепость"));
    }

    /// An adjective slot agrees with a noun phrase of the same line: "His hair is auburn" -> Его волосы тёмно-рыжие
    #[test]
    fn adjective_agrees_with_its_noun() {
        let mut t = Translator::default();
        t.load_lexicon("n\thair\thair\tp\tволосы|волос|волосам|волосы|волосами|волосах|волосы|волос|волосам|волосы|волосами|волосах\nn\tskin\tskins\tf\tкожа|кожи|коже|кожу|кожей|коже|кожи|кож|кожам|кожи|кожами|кожах\na\tauburn\tтёмно-рыжий\ng\taqua\tцвета морской волны\n");
        t.load_patterns("His {1:np} is {2:adj}.\tЕго {1:nom} {2:of=1}.\n");
        t.load_patterns("Her skin is {1:adj} with a touch of {2:adj}.\tЕё кожа {1:f} с оттенком {2:n,gen}.\n");
        t.load_patterns("Her {1:adj} skin is {2:adj}.\tЕё {1:f,noun=кожа} {2:f}.\n");
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get("His hair is auburn.").as_deref(), Some("Его волосы тёмно-рыжие."));
        assert_eq!(get("His skin is auburn.").as_deref(), Some("Его кожа тёмно-рыжая."));
        assert_eq!(get("His hair is purple."), None); // not an adjective of the lexicon
        assert_eq!(get("His hair is aqua.").as_deref(), Some("Его волосы цвета морской волны.")); // invariable
        // with noun=: adjectives before the noun, invariable ones after it ("free-lobed short ears" -> короткие уши со
        // свободными мочками)
        assert_eq!(get("Her aqua auburn skin is auburn.").as_deref(), Some("Её тёмно-рыжая кожа цвета морской волны тёмно-рыжая."));
        // several adjectives in a row ("His narrow cobalt eyes"): each agrees
        assert_eq!(get("Her skin is auburn auburn with a touch of auburn.").as_deref(), Some("Её кожа тёмно-рыжая тёмно-рыжая с оттенком тёмно-рыжего."));
        // or in a gender, number and case the pattern gives: "Её кожа тёмно-рыжая с оттенком тёмно-рыжего"
        assert_eq!(get("Her skin is auburn with a touch of auburn.").as_deref(), Some("Её кожа тёмно-рыжая с оттенком тёмно-рыжего."));
    }

    /// Pattern words ignore letter case too: "Room Completed (3 Of 20)", "ROOM COMPLETED (3 of 20)"
    #[test]
    fn patterns_ignore_case() {
        let mut t = Translator::default();
        t.load_patterns("Room completed ({1:num} of {2:num})\tКомната готова ({1} из {2})\n");
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get("Room completed (3 of 20)").as_deref(), Some("Комната готова (3 из 20)"));
        assert_eq!(get("Room Completed (3 Of 20)").as_deref(), Some("Комната готова (3 из 20)"));
        assert_eq!(get("ROOM COMPLETED (3 OF 20)").as_deref(), Some("Комната готова (3 из 20)"));
    }

    /// The legends trail cuts a name seen on its page: the Russian of that line, whole (P11: never cut; the hook
    /// draws it where the field has room)
    #[test]
    fn cut_line_seen_before() {
        let mut t = Translator::default();
        t.load_dict("Ushmal Sedmeb the Murky	Ушмал Седмеб Мрачный
");
        let get = |t: &Translator, s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get(&t, "Ushmal Sedme..."), Some("Ушмал Седмеб Мрачный".into())); // the one dictionary key
        t.dict.clear();
        assert_eq!(get(&t, "Ushmal Sedme..."), None); // the full line was never translated
        t.recent_lines.borrow_mut().push_back((b"Arani, \"Aranbright\"".to_vec(), encode("Арани, «Араняркость»")));
        // short: the name in the cells the game gave the English (V5 crumb); full: the whole line where there is room
        assert_eq!(get(&t, "Arani, \"Ara..."), Some("Арани".into()));
        let full = t.translate(b"Arani, \"Ara...").and_then(|r| r.full).map(|f| decode(&f[..f.len() - 1]));
        assert_eq!(full.as_deref(), Some("Арани, «Араняркость»"));
    }

    /// legends_verbs (H7 corpus): a sentence after another in one line gets the any-case pass a line of its own gets
    #[test]
    fn second_sentence_any_case() {
        let mut t = Translator::default();
        t.load_patterns("{1:tr} In The Time of My Ancestors	«{1} во времена моих предков»
{1:tr} was destroyed.	{1} уничтожен(а).
{1:tr} fell.	{1} пал.
");
        t.load_dict("Toxic Substances	Ядовитые вещества
The Palace	Дворец
");
        let get = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(get("Toxic Substances in the Time of My Ancestors was destroyed.").as_deref(), Some("«Ядовитые вещества во времена моих предков» уничтожен(а)."));
        assert_eq!(get("The Palace fell.  Toxic Substances in the Time of My Ancestors was destroyed.").as_deref(),
            Some("Дворец пал. «Ядовитые вещества во времена моих предков» уничтожен(а)."));
    }

    /// L16 (report_1795250924): the legends written-content list cuts "<material>-bound Codex" to its 19-cell column
    /// ("Rhyolite-bound C...", "Bituminous Coal-..."); «Кодекс в переплёте из риолита» ran past the frame
    #[test]
    fn bound_codex_column() {
        let mut t = Translator::default();
        t.load_lexicon(concat!("n	rhyolite	rhyolite	mi	риолит|риолита|риолиту|риолит|риолитом|риолите|риолит|риолита|риолиту|риолит|риолитом|риолите
",
            "n	codex	codices	mi	кодекс|кодекса|кодексу|кодекс|кодексом|кодексе|кодексы|кодексов|кодексам|кодексы|кодексами|кодексах
"));
        for en in ["Rhyolite-bound C...", "Rhyolite-bound Codex", "Rhyolite-bo...", "Rhyolite-..."] {
            let r = t.translate(en.as_bytes()).unwrap_or_else(|| panic!("{en}"));
            assert_eq!(decode(&r.bytes[..r.bytes.len() - 1]), "Кодекс: риолит", "{en}");
            assert_eq!(r.full.map(|f| decode(&f[..f.len() - 1])).as_deref(), Some("Кодекс в переплёте из риолита"));
            assert!("Кодекс: риолит".chars().count() < 19);
        }
        assert!(t.bound_codex(b"Rhyolite-bound Scroll").is_none());
    }

    /// A pattern made only of slots ("{1:list}.", "{1:tr} and {2:tr}") matches whole sentences of other files:
    /// it must load after all of them, from patterns_last.tsv.
    #[test]
    fn catch_alls_load_last() {
        let data = concat!(env!("CARGO_MANIFEST_DIR"), "/../data/");
        let mut bad = Vec::new();
        for e in std::fs::read_dir(data).unwrap() {
            let path = e.unwrap().path();
            let name = path.file_name().unwrap().to_string_lossy().to_string();
            if !name.starts_with("patterns") || name == "patterns_last.tsv" {
                continue;
            }
            for (n, l) in std::fs::read_to_string(&path).unwrap().lines().enumerate() {
                let Some(en) = l.split('\t').next().filter(|_| !l.starts_with('#') && l.contains('\t')) else { continue };
                let (mut lit, mut slot, mut kinds) = (String::new(), String::new(), Vec::new());
                let mut depth = 0;
                for c in en.chars() {
                    match c {
                        '{' => depth += 1,
                        '}' => {
                            depth -= 1;
                            kinds.push(slot.split(':').nth(1).unwrap_or("").to_string());
                            slot.clear();
                        }
                        _ if depth == 0 => lit.push(c),
                        _ => slot.push(c),
                    }
                }
                // only free slots (tr, list, any) joined by spaces, commas, a period or "and"
                let free = !kinds.is_empty() && kinds.iter().all(|k| matches!(k.as_str(), "tr" | "list" | "any"));
                if free && lit.replace("and", "").chars().all(|c| matches!(c, ' ' | ',' | '.')) {
                    bad.push(format!("{name}:{}: {en}", n + 1));
                }
            }
        }
        assert!(bad.is_empty(), "slot-only patterns outside patterns_last.tsv: {bad:#?}");
    }

    /// W1, W3, W5, W16 (live check 6 traces and budgets): the fixed fields measured in cells get a Russian wording that
    /// fits (the short form, drawn where the full one has no room), never the English and never a cut
    #[test]
    fn measured_fields_have_a_fitting_wording() {
        let t = shipped();
        // (English, cells): unit sheet tabs Rooms 5 / Social 6, reports log tab Curses 6, citizens column Prof 5 (4 +
        // the gap), stocks header Plant 6 (centered 7 apart)
        for (en, cells) in [("Rooms", 5), ("Social", 6), ("Curses", 6), ("Prof", 4), ("Plant", 6)] {
            let tr = t.translate(en.as_bytes()).unwrap_or_else(|| panic!("{en}: no row"));
            let ru = decode(&tr.bytes[..tr.bytes.len() - 1]);
            assert!(ru.chars().count() <= cells && ru != en && !ru.contains('.'), "{en} -> {ru} ({cells} cells)");
        }
    }

    /// R2 (player request): with combat text off a combat row passes through untranslated, other rows still translate
    #[test]
    fn combat_text_toggle() {
        let t = shipped();
        let combat = b"The dwarf punches the goblin in the head with his left hand, bruising the muscle!";
        let other = b"Create new world";
        assert!(t.translate_with(combat, true).is_some());
        assert!(t.translate_with(combat, false).is_none());
        assert!(t.translate_with(other, false).is_some());
        assert!(t.translate_with(b"A motor nerve has been severed!", false).is_none());
    }

    /// A legends page names its figure by the given name alone: the verb takes her gender from the page header, and a
    /// stale line of another page's "Ral" is no longer hers
    #[test]
    fn page_figure_gender() {
        let t = shipped();
        let tr = |s: &str| { t.note_subject(s.as_bytes()); t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1])) };
        let line = "In 66, Ral became a bard in Anvilgleams.";
        assert_eq!(t.note_subject(br#"Ral Alathtoral, "Ral Boltslaws", female dwarf"#), vec![b"Ral".to_vec()]);
        assert_eq!(tr(line).as_deref(), Some("В 66 г. Рал стала бардом в «Отблесках наковальни»."));
        assert_eq!(t.note_subject(br#"Ral Ustuth, "Ral Hammerchants", male dwarf"#), vec![b"Ral".to_vec(), b"Ral".to_vec()]);
        assert_eq!(tr(line).as_deref(), Some("В 66 г. Рал стал бардом в «Отблесках наковальни»."));
        // the same header again changes nothing; a header with no gender forgets the figure
        assert!(t.note_subject(br#"Ral Ustuth, "Ral Hammerchants", male dwarf"#).is_empty());
        assert_eq!(page_subject(br#"Usan Sedmekuazi, "Usan Mistpoisons", forgotten beast"#), Some(None));
        assert_eq!(page_subject(b"In 1, Ral and Kib became lovers."), None);
    }

    /// tests/golden.tsv: English display string <TAB> expected Russian ("=" means: must stay untranslated).
    #[test]
    fn golden() {
        let t = shipped();
        let text = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../tests/golden.tsv")).unwrap();
        let mut fails = Vec::new();
        let mut n = 0;
        for (line, f) in data_lines(&text) {
            n += 1;
            let got = t.translate(f[0].as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
            let want = if f[1] == "=" { None } else { Some(f[1].to_string()) };
            if got != want {
                fails.push(format!("golden:{line}: {:?}\n   want {want:?}\n   got  {got:?}", f[0]));
            }
        }
        assert!(n > 0, "no golden cases");
        assert!(fails.is_empty(), "{} of {n} golden cases failed:\n{}", fails.len(), fails.join("\n"));
    }

    /// `PROBE=<file> cargo test probe -- --nocapture`: prints the translation of each line (or MISS); splits
    /// sentences so a miss names the sentence.
    #[test]
    fn probe() {
        let Ok(path) = std::env::var("PROBE") else { return };
        // PROBE_DIST=<folder with dict/lexicon/patterns/names.tsv>: the files the game loads, as init does
        let t = match std::env::var("PROBE_DIST") {
            Ok(d) => {
                let mut t = Translator::default();
                let read = |f: &str| std::fs::read_to_string(format!("{d}/{f}")).unwrap();
                let mut errs = t.load_dict(&read("dict.tsv"));
                errs.extend(t.load_lexicon(&read("lexicon.tsv")));
                errs.extend(t.load_patterns(&read("patterns.tsv")));
                errs.extend(t.names.load(&read("names.tsv")));
                assert!(errs.is_empty(), "data errors: {errs:#?}");
                t
            }
            Err(_) => shipped(),
        };
        // bytes, not UTF-8: game text carries CP437 name letters (Ü = 154)
        for line in std::fs::read(path).unwrap().split(|&c| c == b'\n') {
            let line = line.trim_ascii_end();
            let t0 = std::time::Instant::now();
            // PROBE_WHY=1: the rows that translated each line (as the bug report trace shows them)
            if std::env::var("PROBE_WHY").is_ok() {
                *t.why.borrow_mut() = Some(Vec::new());
            }
            t.note_subject(line);
            let r = t.translate(line);
            if let Some(why) = t.why.borrow_mut().take() {
                println!("WHY  {}", why.join(" | "));
            }
            let line = decode(line);
            let ms = t0.elapsed().as_millis();
            if ms > 50 {
                println!("SLOW {ms} ms: {line}");
            }
            match r {
                Some(r) => {
                    println!("OK   {}", decode(&r.bytes[..r.bytes.len() - 1]));
                    if let Some(f) = &r.full {
                        println!("FULL {}", decode(&f[..f.len() - 1]));
                    }
                }
                None => println!("MISS {line}"),
            }
        }
    }

    #[test]
    fn markup_blocks() {
        let t = shipped();
        let tr = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        // colored sentences keep their own colors; a sentence with no translation stays English
        assert_eq!(tr("[C:2:0:1]She is an optimist. [C:4:0:1]She is assertive."), Some("[C:2:0:1]Она оптимистка. [C:4:0:1]Она напориста.".into()));
        assert_eq!(tr("She is an optimist.  Zzyzx qwv."), Some("Она оптимистка. Zzyzx qwv.".into()));
        // a color that starts at "but" inside a sentence goes back before "но"
        let r = tr("[C:2:0:0]She has very good focus, [C:4:0:0]but she has a poor memory.  ").unwrap();
        assert!(r.starts_with("[C:2:0:0]") && r.contains(" [C:4:0:0]но "), "{r}");
        // paragraph marks stay; a block the dictionary lacks stays English, the rest is translated
        assert_eq!(tr("She is an optimist.[P]Zzyzx qwv."), Some("Она оптимистка.[P]Zzyzx qwv.".into()));
        // game variables are never touched
        assert_eq!(tr("[VAR:NAME:X] is an optimist."), None);
    }

    /// User report 2026-12-01 (Ideals tab): the values paragraph of three colors stayed wholly English. The whole block
    /// was read first and used the one search limit of the text, so its segments timed out. Also "she" takes the
    /// feminine of a value ("давила бы", "равнодушна").
    #[test]
    fn values_paragraph_segments() {
        let t = shipped();
        let tr = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        let r = tr("[P][C:7:0:0]Like others in her culture, she holds craftsdwarfship to be of the highest ideals and celebrates talented artisans and their masterworks, has a great deal of respect for the law, greatly prizes loyalty, sees friendship as one of the finer things in life, believes that honesty is a high ideal, greatly respects artists and their works, really respects those that take the time to master a skill, deeply respects those that work hard at their labors, respects fair-dealing and fair-play, values cooperation, finds merrymaking and partying worthwhile activities, values martial prowess, values leisure time, respects commerce, values knowledge and finds nature somewhat disturbing.  [C:3:0:1]She personally hates freedom and would crush the independent spirit wherever it is found, values cunning and does not care about family one way or the other.  [C:6:0:1]She dreams of mastering a skill.  ")
        .unwrap();
        for part in ["[C:7:0:0]Как и все в её культуре, она ", "[C:3:0:1]Лично она ненавидит свободу и давила бы ", "равнодушна к семье.",
                     "[C:6:0:1]Она мечтает овладеть мастерством."] {
            assert!(r.contains(part), "{part} | {r}");
        }
    }

    #[test]
    fn emotions_have_own_words() {
        // the wiki gives Fear and Terror the same word; the player must tell them apart
        let t = shipped();
        let tr = |s: &str| t.translate(s.as_bytes()).map(|r| decode(&r.bytes[..r.bytes.len() - 1]));
        assert_eq!(tr("He was afraid."), Some("Он испытал страх.".into()));
        assert_eq!(tr("She was terrified."), Some("Она испытала смертельный страх.".into()));
        assert_ne!(tr("Anger"), tr("Wrath"));
        assert_eq!(tr("She was mortified."), Some("Она испытала жгучий стыд.".into()));
        // a capitalized label reused in lowercase
        assert_eq!(tr("expedition leader"), Some("глава экспедиции".into()));
        assert_eq!(tr("51 Years Old, "), Some("Возраст: 51, ".into()));
        assert_eq!(tr("51 Years Old, \u{b}"), Some("Возраст: 51, \u{b}".into()));
        // a legends trail crumb cut to its field: several keys start so, the one just clicked wins
        assert_eq!(tr("Historical f..."), None);
        // short «Личности» for the 15-cell trail (V5), full «Исторические лица» where the field has room
        assert_eq!(tr("Historical figures"), Some("Личности".into()));
        assert_eq!(tr("Historical f..."), Some("Личности".into())); // whole words, never cut (P11)
        // ingredients of a meal are a list
        assert_eq!(tr("dwarven wine plump helmet roast"), Some("жаркое из дварфийского вина и толстошлемника".into()));
        // a race before a person noun: both declined, hyphen ("эльф-адепт хаоса", not "адепт хаоса эльфа")
        assert_eq!(tr("Last held by the elf chaos adept Inen Drillbulb"), Some("Последний владелец: эльф-адепт хаоса Инен Луковица Сверления".into()));
        // a being shaped like an animal, the animal with a genitive row ("hyena leather" -> кожа гиены): a hyphen
        // pair, the being first like "человек-гиена" (the bison devil of the golden lines: дьявол-бизон)
        assert_eq!(tr("hyena devil"), Some("дьявол-гиена".into()));
        assert_eq!(tr("lizard brute"), Some("громила-ящерица".into()));
        assert_eq!(tr("gecko monster"), Some("чудовище-геккон".into()));
        // a religious position: "most {superlative}" + a word of the language list, the adjective agreeing
        assert_eq!(tr("most exalted savant"), Some("высокочтимый мудрец".into()));
        // a thing made of a plant takes "из"; a part of the plant keeps the genitive
        assert_eq!(tr("pig tail dress"), Some("платье из свинохвоста".into()));
        assert_eq!(tr("goblin-cap crutch"), Some("костыль из гоблошляпника".into()));
        assert_eq!(tr("pig tail seeds"), Some("семена свинохвоста".into()));
        // the material of a creature or plant is one group behind "из" (not "платье свинохвоста из волокна")
        assert_eq!(tr("pig tail fiber dress"), Some("платье из волокна свинохвоста".into()));
        assert_eq!(tr("giant cave toad leather bag"), Some("мешок из кожи гигантской пещерной жабы".into()));
        assert_eq!(tr("cave spider silk dress"), Some("платье из шёлка пещерного паука".into()));
        // a work title ends at the end of its sentence
        let r = tr("Urdim likes iron and the sight of The Taupe Poet.  She absolutely detests flies.").unwrap();
        assert!(r.contains("«Землистый поэт».") && !r.contains("detests"), "{r}");
    }

    #[test]
    fn encoding_round_trip() {
        let s = "Съешь ещё этих мягких французских булок, да выпей чаю. ЁЖИК «Я»";
        assert_eq!(decode(&encode(s)), s);
        // name letters and quality marks keep their CP437 slots
        for b in [130u8, 164, 240, 15] {
            assert!(!(176..=239).contains(&b) && b != 244 && b != 245);
        }
    }

    #[test]
    fn adjective_paradigms() {
        use Case::*;
        use Gender::*;
        let f = |l, p, g, pl, c, a| adj_form(l, p, g, pl, c, a);
        assert_eq!(f("стальной", false, F, false, Nom, false), "стальная");
        assert_eq!(f("стальной", false, N, false, Ins, false), "стальным");
        assert_eq!(f("медный", false, M, false, Acc, false), "медный");
        assert_eq!(f("медный", false, M, false, Acc, true), "медного");
        assert_eq!(f("большой", false, M, true, Nom, false), "большие");
        assert_eq!(f("мягкий", false, F, false, Acc, false), "мягкую");
        assert_eq!(f("хороший", false, N, false, Gen, false), "хорошего");
        assert_eq!(f("синий", false, F, false, Nom, false), "синяя");
        assert_eq!(f("медвежий", true, F, false, Nom, false), "медвежья");
        assert_eq!(f("медвежий", true, M, true, Gen, false), "медвежьих");
    }
}