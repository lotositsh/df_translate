//! Generated names (docs/NAMING.md): the English gloss is rebuilt in Russian from the game's own name words
//! (data/names.tsv, made by tools/gen_names.py); native words of every language are transliterated.
use crate::text::{adj_form, encode, Case, Gender};
use std::collections::HashMap;

struct Head {
    places: String,
    g: Gender,
    pl: bool,
    /// nom, gen, dat, acc, ins, prep
    forms: [String; 6],
}

struct Mod {
    places: String,
    lemma: String,
    /// possessive paradigm (третий, паучий: третьего, паучья)
    poss: bool,
}

#[derive(Default)]
pub struct Names {
    heads: HashMap<String, Vec<Head>>,
    mods: HashMap<String, Vec<Mod>>,
    /// native word -> languages ("DE", "G", ...)
    native: HashMap<String, String>,
    /// book topics ("quadratic formula", lowercase, no article) -> Russian phrase
    topics: HashMap<String, Head>,
    /// words the dictionary uses in lowercase: English, never a made-up name ("Produces", "About", "the")
    pub english: std::collections::HashSet<String>,
}

/// One Russian noun phrase: [adjective] head [genitive]
struct Phrase<'a> {
    pre: Vec<&'a Mod>,
    head: Option<&'a Head>,
    /// genitives after the head: nouns used as modifiers ("the Tin Mischief"), then the "of" word
    post: Vec<&'a Head>,
    /// a lone adjective that names a person ("Ушмала Мглистого"): animate accusative
    anim: bool,
    /// the person is a woman: a lone adjective epithet is feminine ("Ушмал Мрачная")
    fem: bool,
}

impl Phrase<'_> {
    fn render(&self) -> String {
        self.render_case(Case::Nom)
    }

    /// nominative or genitive (the only forms the name words have)
    fn render_case(&self, case: Case) -> String {
        let (g, pl) = self.head.map_or((if self.fem { Gender::F } else { Gender::M }, false), |h| (h.g, h.pl));
        // "принесённый в жертву": only the first word agrees
        let agree = |m: &Mod| match m.lemma.split_once(' ') {
            Some((a, rest)) => format!("{} {rest}", adj_form(a, m.poss, g, pl, case, self.anim)),
            None => adj_form(&m.lemma, m.poss, g, pl, case, self.anim),
        };
        let mut w: Vec<String> = self.pre.iter().map(|m| agree(m)).collect();
        w.extend(self.head.map(|h| h.forms[case as usize].clone()));
        w.extend(self.post.iter().map(|h| h.forms[1].clone()));
        w.join(" ")
    }
}

/// Letters of a name word, lowercase, accents dropped (the game writes `Itéb`, its XML export `Iteb`)
fn letters(b: &[u8]) -> Option<String> {
    // CP437 128..=154 and 160..=165 (Ç ü é â ä à å ç ê ë è ï î ì Ä Å É æ Æ ô ö ò û ù ÿ Ö Ü, á í ó ú ñ Ñ)
    const HI: &[u8; 27] = b"cueaaaaceeeiiiaaeaaooouuyou";
    b.iter()
        .map(|&c| match c {
            b'a'..=b'z' => Some(c as char),
            b'A'..=b'Z' => Some(c.to_ascii_lowercase() as char),
            b'-' => Some('-'),
            128..=154 => Some(HI[c as usize - 128] as char),
            160..=165 => Some(b"aiounn"[c as usize - 160] as char),
            _ => None,
        })
        .collect()
}

fn cap(s: &str) -> String {
    let mut c = s.chars();
    c.next().map_or(String::new(), |f| f.to_uppercase().chain(c).collect())
}

fn translit(w: &str) -> String {
    const PAIRS: [(&str, &str); 8] = [("th", "т"), ("sh", "ш"), ("ch", "ч"), ("kh", "х"), ("zh", "ж"), ("ph", "ф"), ("gh", "г"), ("ng", "нг")];
    let mut out = String::new();
    let mut s = w;
    while let Some(c) = s.chars().next() {
        if let Some((en, ru)) = PAIRS.iter().find(|(en, _)| s.starts_with(en)) {
            out += ru;
            s = &s[en.len()..];
            continue;
        }
        let vowel_before = out.chars().last().is_some_and(|p| "аеиоуыэюя".contains(p));
        out += match c {
            'a' => "а",
            'e' if out.is_empty() => "э",
            'e' => "е",
            'i' => "и",
            'o' => "о",
            'u' => "у",
            'y' if vowel_before => "й",
            'y' => "и",
            'b' => "б", 'c' | 'k' | 'q' => "к", 's' => "с", 'd' => "д", 'f' => "ф", 'g' => "г", 'h' => "х",
            'j' => "дж", 'l' => "л", 'm' => "м", 'n' => "н", 'p' => "п", 'r' => "р", 't' => "т",
            // "Warosp" Варосп, "Iwethi" Ивети, but "Tawn" Таун
            'w' if s[1..].starts_with(['a', 'e', 'i', 'o', 'u', 'y']) => "в",
            'v' => "в", 'w' => "у", 'x' => "кс", 'z' => "з",
            _ => "",
        };
        s = &s[c.len_utf8()..];
    }
    out
}

impl Names {
    pub fn load(&mut self, text: &str) -> Vec<String> {
        let mut errs = Vec::new();
        for (n, l) in text.lines().enumerate().filter(|(_, l)| !l.is_empty() && !l.starts_with('#')) {
            let f: Vec<&str> = l.split('\t').collect();
            let g = |s: &str| match s {
                "m" => Some(Gender::M),
                "f" => Some(Gender::F),
                "n" => Some(Gender::N),
                _ => None,
            };
            match (f[0], f.len()) {
                ("h", 11) if g(f[3]).is_some() => self.heads.entry(f[1].into()).or_default().push(Head {
                    places: f[2].into(),
                    g: g(f[3]).unwrap(),
                    pl: f[4] == "1",
                    forms: std::array::from_fn(|i| f[5 + i].into()),
                }),
                ("m", 4) | ("m", 5) => self.mods.entry(f[1].into()).or_default().push(Mod { places: f[2].into(), lemma: f[3].into(), poss: f.get(4) == Some(&"poss") }),
                ("t", 10) if g(f[2]).is_some() => {
                    self.topics.insert(f[1].into(), Head { places: String::new(), g: g(f[2]).unwrap(), pl: f[3] == "1", forms: std::array::from_fn(|i| f[4 + i].into()) });
                }
                ("x", 3) => {
                    self.native.insert(f[2].into(), f[1].into());
                }
                _ => errs.push(format!("names:{}: unknown line shape", n + 1)),
            }
        }
        errs
    }

    fn head(&self, w: &str, place: char) -> Option<&Head> {
        self.heads.get(w)?.iter().find(|h| place == '*' || h.places.contains(place))
    }

    fn adj(&self, w: &str, place: char) -> Option<&Mod> {
        self.mods.get(w)?.iter().find(|m| place == '*' || m.places.contains(place))
    }

    /// "anvilcover" -> Покров наковальни, "feralcudgel" -> Свирепая дубина
    fn compound(&self, w: &str) -> Option<Phrase<'_>> {
        // the game does not always keep to the place flags ("Razorumber"): then any reading of the parts
        self.compound_at(w, 'F', 'R').or_else(|| self.compound_at(w, '*', '*'))
    }

    fn compound_at(&self, w: &str, front: char, rear: char) -> Option<Phrase<'_>> {
        let splits = || w.char_indices().skip(2).map(|(i, _)| (&w[..i], &w[i..])).filter(|(_, b)| b.chars().count() >= 2);
        // an adjective in front reads better than a genitive behind: try that reading across all splits first
        splits()
            .find_map(|(a, b)| Some(Phrase { pre: vec![self.adj(a, front)?], head: Some(self.head(b, rear)?), post: vec![], anim: false, fem: false }))
            // a noun with an adjective behind it is that adjective's noun: "rockfuchsia" -> Фуксиновые скалы
            .or_else(|| splits().find_map(|(a, b)| Some(Phrase { pre: vec![self.adj(b, rear)?], head: Some(self.head(a, front)?), post: vec![], anim: false, fem: false })))
            .or_else(|| splits().find_map(|(a, b)| Some(Phrase { pre: vec![], head: Some(self.head(b, rear)?), post: vec![self.head(a, front)?], anim: false, fem: false })))
    }

    /// words after "the": adjectives, a head noun (or a compound), "of" and one genitive
    fn the(&self, w: &[String]) -> Option<Phrase<'_>> {
        let (body, of) = match w.iter().position(|x| x == "of") {
            Some(i) if i + 2 == w.len() => {
                let hs = self.heads.get(&w[i + 1])?;
                (&w[..i], Some(hs.iter().find(|h| h.places.contains('O')).or(hs.first())?))
            }
            Some(_) => return None,
            None => (w, None),
        };
        let (last, adjs) = body.split_last()?;
        let (mut pre, mut post): (Vec<&Mod>, Vec<&Head>) = (vec![], vec![]);
        for a in adjs {
            match (self.mods.get(a).and_then(|m| m.first()), self.heads.get(a).and_then(|h| h.first())) {
                (Some(m), _) => pre.push(m),
                (None, Some(h)) => post.push(h), // "the Tin Mischief" -> Проказа олова
                _ => return None,
            }
        }
        // an adjective's abstract noun is no head after "the": "the Umbral" is Теневой, not Затенение
        let head = self.heads.get(last).and_then(|h| h.iter().find(|h| h.places.contains('T')).or(h.first().filter(|_| !self.mods.contains_key(last))));
        let head = match head {
            Some(h) => Some(h),
            // "the Urn-death of Ghosts": a hyphenated compound
            None => match self.compound(&last.replace('-', "")) {
                // "the Urn-death of Ghosts" -> Смерть урны призраков; adjectives before it go before its own:
                // "the Spotted Dumpling-League" -> Пятнистый союз клёцки
                Some(mut c) => {
                    pre.append(&mut c.pre);
                    c.pre = pre;
                    c.post.extend(post);
                    c.post.extend(of);
                    return Some(c);
                }
                // "the Murky": an adjective alone, masculine unless the line says the bearer is a woman (render_case)
                None if of.is_none() && post.is_empty() => {
                    pre.push(self.mods.get(last)?.first()?);
                    None
                }
                // a noun with its adjective after it (art titles "Lepers Admired"): the Russian order,
                // "Почитаемые прокажённые"
                None if of.is_none() && post.len() == 1 && pre.is_empty() => {
                    pre.push(self.mods.get(last)?.first()?);
                    post.pop()
                }
                None => return None,
            },
        };
        post.extend(of);
        Some(Phrase { pre, head, post, anim: false, fem: false })
    }

    /// A made-up lowercase word the game names a thing with (a generated instrument: "oddom", "saruth"):
    /// transliterated, declined like an inanimate noun, lowercase
    pub fn coined(&self, raw: &[u8], case: Case) -> Option<String> {
        let w = letters(raw).filter(|_| Self::made_shape(raw))?;
        // an English word is not made up ("four bars" is not the bars of a "four")
        if self.english.contains(&w) || self.heads.contains_key(&w) || self.mods.contains_key(&w) || self.compound(&w).is_some() {
            return None;
        }
        Some(decline_native(&translit(&w), case, false, false))
    }

    /// A word the frame itself says is made up (slot kind `made`: art-form beats, rhythms, instruments): transliterated
    /// even when it is also an English word ("emu", "ari")
    pub fn made(&self, raw: &[u8], case: Case) -> Option<String> {
        let w = letters(raw).filter(|_| Self::made_shape(raw))?;
        Some(decline_native(&translit(&w), case, false, false))
    }

    /// lowercase letters only, CP437 accented letters included
    fn made_shape(raw: &[u8]) -> bool {
        raw.len() >= 2 && raw.iter().all(|c| c.is_ascii_lowercase() || matches!(c, 128..=165))
    }

    /// A name inside a book title ("Errors In Ignorance", "Can the Denial Save The World?"): "the" phrase or one
    /// compound, lowercase Russian in the given case
    pub fn title_part(&self, s: &[u8], case: Case) -> Option<String> {
        if let Some(t) = self.topic(s) {
            return Some(t.forms[case as usize].clone());
        }
        let toks: Vec<&[u8]> = s.split(|c| *c == b' ').collect();
        let body = if matches!(toks[0], b"the" | b"The") { &toks[1..] } else { &toks[..] };
        if body.is_empty() || body.iter().any(|t| !t.first().is_some_and(u8::is_ascii_uppercase) && *t != b"of") {
            return None;
        }
        let low: Vec<String> = body.iter().map(|t| letters(t)).collect::<Option<_>>()?;
        let p = match low.len() {
            1 => self.the(&low).or_else(|| self.compound(&low[0]))?,
            _ => self.the(&low)?,
        };
        Some(p.render_case(case))
    }

    /// One lowercase word of the language list (a religious position: "most exalted savant"), Russian in a case
    pub fn word(&self, s: &[u8], case: Case) -> Option<String> {
        if !s.first()?.is_ascii_lowercase() || s.contains(&b' ') {
            return None;
        }
        let w = [letters(s)?];
        Some(self.the(&w).or_else(|| self.compound(&w[0]))?.render_case(case))
    }

    /// Agreement index of a title name's head (0 m, 1 f, 2 n, 3 plural) for "{1?Классический|...}"
    pub fn title_agree(&self, s: &[u8]) -> Option<usize> {
        if let Some(t) = self.topic(s) {
            return Some(if t.pl { 3 } else { t.g as usize });
        }
        let toks: Vec<&[u8]> = s.split(|c| *c == b' ').collect();
        let body = if matches!(toks[0], b"the" | b"The") { &toks[1..] } else { &toks[..] };
        let low: Vec<String> = body.iter().map(|t| letters(t)).collect::<Option<_>>()?;
        let p = if low.len() == 1 { self.the(&low).or_else(|| self.compound(&low[0]))? } else { self.the(&low)? };
        Some(p.head.map_or(0, |h| if h.pl { 3 } else { h.g as usize }))
    }

    /// A book topic ("the Quadratic Formula", "Toxic Substances")
    fn topic(&self, s: &[u8]) -> Option<&Head> {
        let s = std::str::from_utf8(s).ok()?.to_ascii_lowercase();
        self.topics.get(s.strip_prefix("the ").unwrap_or(&s))
    }

    /// One native word, transliterated to Cyrillic (every language, docs/NAMING.md)
    /// `other`: a word of no known language (kobolds, night creatures make up their names) is transliterated
    /// too, unless it is one of the English name words
    fn native_word(&self, raw: &[u8], other: bool) -> Option<String> {
        // "ABAAB" (a rhyme scheme), "McAxe": a capital inside the word is not a generated name
        // CP437 capitals with accents: Ç Ä Å É Æ Ö Ü Ñ
        let upper = |c: &u8| c.is_ascii_uppercase() || matches!(c, 128 | 142 | 143 | 144 | 146 | 153 | 154 | 165);
        // the game capitalizes ASCII letters only: a name may start with a lowercase accented one (übmatoslan)
        let first = |c: &u8| upper(c) || matches!(c, 128..=165);
        if !first(raw.first()?) || raw[1..].iter().any(upper) {
            return None;
        }
        let w = letters(raw)?;
        // a two-letter English function word starts running text, never a name: "In" (+ " the midwinter of 9, ...")
        // drawn alone was transliterated «Ин» (V2)
        if matches!(w.as_str(), "in" | "on" | "at" | "of" | "to" | "by" | "an" | "or" | "he" | "it" | "is" | "as" | "if" | "we" | "my" | "be" | "do" | "up") {
            return None;
        }
        // short native words spell many things: an English compound by the place flags wins ("Razorumber")
        if self.compound_at(&w, 'F', 'R').is_some() {
            return None;
        }
        // which languages can spell the whole word from their own words
        let langs = ["D", "E", "G", "H"].into_iter().filter(|l| self.spell(&w, l)).collect::<String>();
        // an English word ("Produces", "About") is no name, unless a language spells it and it stands where the
        // game puts a name (elf "Rale Çome, ...", goblin "Sad ...")
        if (langs.is_empty() || !other) && self.english.contains(&w) {
            return None;
        }
        if langs.is_empty() {
            let english = self.heads.contains_key(&w) || self.mods.contains_key(&w) || self.compound(&w).is_some();
            return (other && w.len() > 2 && !english).then(|| cap(&translit(&w)));
        }
        Some(cap(&translit(&w)))
    }

    fn spell(&self, w: &str, lang: &str) -> bool {
        // reach[i]: the first i chars are whole words of the language
        let ix: Vec<usize> = w.char_indices().map(|(i, _)| i).chain([w.len()]).collect();
        let mut reach = vec![false; ix.len()];
        reach[0] = true;
        for i in 0..ix.len() {
            if !reach[i] {
                continue;
            }
            for j in i + 1..ix.len() {
                if self.native.get(&w[ix[i]..ix[j]]).is_some_and(|l| l.contains(lang)) {
                    reach[j] = true;
                }
            }
        }
        reach[ix.len() - 1]
    }

    /// A whole name (an `any` slot or a whole line) in Russian, or None when it is not a name.
    /// Titles ("The Sheen of Burials") come in «» quotes, first word capitalized; personal names
    /// ("Datan Anvilcover the Murky") capitalize every word, like Russian nicknames.
    /// `slot`: the text stands where the game puts a name, so words of unknown origin are names too
    pub fn render(&self, s: &[u8], slot: bool) -> Option<Vec<u8>> {
        self.render_case(s, slot, Case::Nom, false, false)
    }

    /// The same in a case (therules.ru): native names decline by their ending, a lone adjective epithet agrees
    /// ("Ушмала Мглистого"), a noun nickname stays ("Датана Покров Наковальни", like "Ричарда Львиное Сердце"),
    /// a title in quotes declines ("в «Блеске погребений»"). `anim`: a person (animate accusative).
    /// `fem`: the person is a woman (the line says so): consonant names stay, a lone epithet is feminine.
    pub fn render_case(&self, s: &[u8], slot: bool, case: Case, anim: bool, fem: bool) -> Option<Vec<u8>> {
        self.render_one(s, slot, case, anim, fem)
            .or_else(|| self.render_nicknamed(s, slot, case, anim, fem))
            .or_else(|| self.render_located(s, slot, case))
    }

    /// A nickname between the first and the last name, in «» and not declined:
    /// Urist "Stirredfurnace" Likotbomrek -> Урист «Размешанная печь» Ликотбомрек
    fn render_nicknamed(&self, s: &[u8], slot: bool, case: Case, anim: bool, fem: bool) -> Option<Vec<u8>> {
        let a = s.iter().position(|&c| c == b'"')?;
        let b = a + 1 + s[a + 1..].iter().position(|&c| c == b'"')?;
        if a == 0 || s[a - 1] != b' ' || s.get(b + 1) != Some(&b' ') {
            return None;
        }
        let full = self.render_one(&[&s[..a], &s[b + 2..]].concat(), slot, case, anim, fem)?;
        let nick = self.render_one(&s[a + 1..b], true, Case::Nom, anim, fem)?;
        let (open, close) = (encode("«"), encode("»"));
        let nick = if nick.starts_with(&open) { nick } else { [open, nick, close].concat() };
        let sp = full.iter().position(|&c| c == b' ')?;
        Some([&full[..=sp], &nick[..], b" ", &full[sp + 1..]].concat())
    }

    /// Two names joined by the game: a place in a settlement ("The Foggy Thief in Stolenwind" -> «Туманный вор»
    /// в «Украденном ветре»), an event at a site ("The Second Theft at Stolenwind"), a group of a civilization
    /// ("The Bridled Lark of The Sheen of Burials" -> «Взнузданный жаворонок» «Блеска погребений»).
    /// The first name takes the case, the second keeps its own.
    fn render_located(&self, s: &[u8], slot: bool, case: Case) -> Option<Vec<u8>> {
        let seps: [(&[u8], &str, Case); 3] = [(b" in ", "в ", Case::Prep), (b" at ", "в ", Case::Prep), (b" of The ", "", Case::Gen)];
        for (sep, prep, c2) in seps {
            let Some(at) = s.windows(sep.len()).position(|w| w == sep) else { continue };
            let right = &s[at + sep.len() - if sep == b" of The " { 4 } else { 0 }..];
            if !right.first().is_some_and(u8::is_ascii_uppercase) {
                continue;
            }
            let (Some(a), Some(b)) = (self.render_case(&s[..at], slot, case, false, false), self.render_case(right, slot, c2, false, false)) else { continue };
            return Some([a, crate::text::encode(&format!(" {prep}")), b].concat());
        }
        // an event named after a name: "The Theft of Screamswam the Pungent Band" -> «Кража» «Плавания крика, едкой ленты»
        if s.starts_with(b"The ") {
            for at in s.windows(4).enumerate().filter(|(_, w)| *w == b" of ").map(|(i, _)| i) {
                let right = &s[at + 4..];
                if !right.first().is_some_and(u8::is_ascii_uppercase) {
                    continue;
                }
                if let (Some(a), Some(b)) = (self.render_case(&s[..at], slot, case, false, false), self.render_case(right, slot, Case::Gen, false, false)) {
                    return Some([a, b" ".to_vec(), b].concat());
                }
            }
        }
        // a group named after its civilization in native words: "Difikribus of Tloglayris" -> Дификрибус (Тлоглайрис)
        if let Some(at) = s.windows(4).position(|w| w == b" of ") {
            let (l, r) = (&s[..at], &s[at + 4..]);
            if !l.contains(&b' ') && !r.contains(&b' ') {
                if let (Some(a), Some(b)) = (self.native_word(l, true), self.native_word(r, true)) {
                    return Some(crate::text::encode(&format!("{} ({b})", decline_native(&a, case, false, false))));
                }
            }
        }
        None
    }

    fn render_one(&self, s: &[u8], slot: bool, case: Case, anim: bool, fem: bool) -> Option<Vec<u8>> {
        let toks: Vec<&[u8]> = s.split(|c| *c == b' ').collect();
        if toks.iter().any(|t| t.is_empty()) {
            return None;
        }
        let low: Vec<String> = toks.iter().map(|t| letters(t)).collect::<Option<_>>()?;
        if toks[0] == b"The" && toks.len() > 1 {
            let ru = cap(&self.the(&low[1..])?.render_case(case));
            return Some(encode(&format!("«{ru}»")));
        }
        let mut out: Vec<String> = Vec::new();
        let mut i = 0;
        while i < toks.len() && toks[i] != b"the" {
            match self.native_word(toks[i], slot) {
                Some(w) => out.push(decline_native(&w, case, anim, fem)),
                // a first name that splits into English words ("Rimtar" = rim + tar) before a surname gloss
                // ("Rimtar Gangink", V3): a word of two capitalized ones with no "the" is a person's name
                None if i == 0 && slot && toks.len() == 2 && self.compound(&low[1]).is_some() && toks[0][0].is_ascii_uppercase()
                    && self.compound(&low[0]).is_some() && !self.english.contains(&low[0]) =>
                {
                    out.push(decline_native(&cap(&translit(&low[0])), case, anim, fem))
                }
                None => break,
            }
            i += 1;
        }
        // personal names ("Datan Покров Наковальни, Злая Ведьма") capitalize every word like Russian nicknames;
        // a name with no native word in front is a title: «Плавание крика, едкая лента», «Баран цепи»
        let personal = !out.is_empty();
        let style = |ru: String| if personal { ru.split(' ').map(cap).collect::<Vec<_>>().join(" ") } else { ru };
        let mut ru: Vec<String> = Vec::new();
        if i < toks.len() && toks[i] != b"the" && toks[i][0].is_ascii_uppercase() {
            let c = self.compound(&low[i])?;
            ru.push(style(if personal { c.render() } else { c.render_case(case) }));
            i += 1;
        }
        if i < toks.len() {
            if toks[i] != b"the" || i + 1 == toks.len() || !toks[i + 1][0].is_ascii_uppercase() {
                return None;
            }
            let mut p = self.the(&low[i + 1..])?;
            // "Fayoba Oceanclam, Затонувшая Тень" but "Ushmal Мрачный"
            if let Some(last) = ru.last_mut().filter(|_| p.head.is_some()) {
                last.push(',');
            }
            p.anim = anim;
            p.fem = fem;
            // a noun nickname of a person stays ("Ричарда Львиное Сердце"); inside a title in quotes the
            // apposition declines with the name: «Отцами удара, величайшей войной»
            ru.push(style(if p.head.is_none() || !personal { p.render_case(case) } else { p.render() }));
        }
        if !ru.is_empty() {
            out.push(if personal { ru.join(" ") } else { format!("«{}»", cap(&ru.join(" "))) });
        } else if out.iter().zip(&low).all(|(o, l)| *o == *l) {
            return None; // not a name word anywhere
        }
        Some(encode(&out.join(" ")))
    }
}

/// A transliterated name in a case (therules.ru, foreign names): consonant endings decline like "Урист",
/// -а/-я like "Ита", -й/-ь like "Тайлдус"/"Игорь"; endings -о -е -и -у -ю -э -ы stay.
/// A woman's name: -а/-я decline the same, -ь like "Любовь", other consonants stay ("у Ликот").
/// shortcut: `fem` comes only from the line's own words (Translator::fem); otherwise a woman's consonant name declines
fn decline_native(w: &str, case: Case, anim: bool, fem: bool) -> String {
    let Some(last) = w.chars().last() else { return w.to_string() };
    let stem: String = w.chars().take(w.chars().count() - 1).collect();
    let hush = |c: Option<char>| c.is_some_and(|c| "жшчщц".contains(c));
    let back = |c: Option<char>| c.is_some_and(|c| "гкхжшчщ".contains(c));
    let i = case as usize;
    match last {
        _ if case == Case::Nom => w.to_string(),
        'а' => stem.clone() + [if back(stem.chars().last()) { "и" } else { "ы" }, "е", "у", if hush(stem.chars().last()) { "ей" } else { "ой" }, "е"][i - 1],
        'я' => stem.clone() + ["и", if stem.ends_with('и') { "и" } else { "е" }, "ю", "ей", if stem.ends_with('и') { "и" } else { "е" }][i - 1],
        'ь' if fem => stem + ["и", "и", "ь", "ью", "и"][i - 1],
        _ if fem && !matches!(last, 'а' | 'я') => w.to_string(),
        'й' | 'ь' => stem + ["я", "ю", if anim { "я" } else { &w[w.len() - 2..] }, "ем", "е"][i - 1],
        'о' | 'е' | 'и' | 'у' | 'ю' | 'э' | 'ы' | 'ё' => w.to_string(),
        _ => w.to_string() + ["а", "у", if anim { "а" } else { "" }, if hush(Some(last)) { "ем" } else { "ом" }, "е"][i - 1],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn names() -> Names {
        let mut n = Names::default();
        let errs = n.load(concat!(
            "h\tcover\tR\tm\t0\tпокров\tпокрова\tпокрову\tпокров\tпокровом\tпокрове\n",
            "h\tanvil\tF\tf\t0\tнаковальня\tнаковальни\tнаковальне\tнаковальню\tнаковальней\tнаковальне\n",
            "m\tferal\tFT\tсвирепый\n",
            "h\tcudgel\tRT\tf\t0\tдубина\tдубины\tдубине\tдубину\tдубиной\tдубине\n",
            "h\tsheen\tT\tm\t0\tблеск\tблеска\tблеску\tблеск\tблеском\tблеске\n",
            "h\tburials\tO\tn\t1\tпогребения\tпогребений\tпогребениям\tпогребения\tпогребениями\tпогребениях\n",
            "m\tmurky\tT\tмрачный\n",
            "m\tthird\tT\tтретий\tposs\n",
            "h\ttheft\tT\tf\t0\tкража\tкражи\tкраже\tкражу\tкражей\tкраже\n",
            "x\tD\tdatan\n",
            "x\tG\tngus\n",
            "x\tG\tlu\n",
            "t\tquadratic formula\tf\t0\tквадратная формула\tквадратной формулы\tквадратной формуле\tквадратную формулу\tквадратной формулой\tквадратной формуле\n",
        ));
        assert!(errs.is_empty(), "{errs:?}");
        n
    }

    fn ru(n: &Names, s: &str) -> Option<String> {
        n.render(s.as_bytes(), true).map(|b| crate::text::decode(&b))
    }

    #[test]
    fn shapes() {
        let n = names();
        assert_eq!(ru(&n, "Datan Anvilcover").as_deref(), Some("Датан Покров Наковальни"));
        assert_eq!(ru(&n, "The Sheen of Burials").as_deref(), Some("«Блеск погребений»"));
        assert_eq!(ru(&n, "Ngus Feralcudgel the Murky").as_deref(), Some("Нгус Свирепая Дубина Мрачный"));
        assert_eq!(ru(&n, "Ngusluferalcudgel").as_deref(), Some("Нгуслуфералкудгел")); // no language spells it: made up
        assert_eq!(ru(&n, "Anvilcover").as_deref(), Some("«Покров наковальни»"));
        // adjectives before a compound, written with a hyphen too (group names "The Spotted Dumpling-League")
        assert_eq!(ru(&n, "The Murky Anvilcover").as_deref(), Some("«Мрачный покров наковальни»"));
        assert_eq!(ru(&n, "The Murky Anvil-Cover").as_deref(), Some("«Мрачный покров наковальни»"));
        // a noun with its adjective after it (art titles "Lepers Admired", "Floors Fortuitous"): the Russian order
        assert_eq!(n.title_part(b"Burials Murky", Case::Nom).as_deref(), Some("мрачные погребения"));
        assert_eq!(ru(&n, "Nguslu").as_deref(), Some("Нгуслу"));
        assert_eq!(ru(&n, "Datan").as_deref(), Some("Датан"));
        assert_eq!(ru(&n, "Datan the dwarf"), None);
        assert_eq!(ru(&n, "Sheen"), None);
        assert_eq!(ru(&n, "Chomber").as_deref(), Some("Чомбер")); // kobold: no language of its own
        assert_eq!(n.render(b"Chomber", false), None); // a whole line: could be an English word
        assert_eq!(n.title_part(b"the Sheen of Burials", Case::Gen).as_deref(), Some("блеска погребений"));
        assert_eq!(n.title_part(b"Anvilcover", Case::Gen).as_deref(), Some("покрова наковальни"));
        assert_eq!(n.title_part(b"the Murky", Case::Gen).as_deref(), Some("мрачного"));
        assert_eq!(n.title_part(b"the Quadratic Formula", Case::Gen).as_deref(), Some("квадратной формулы"));
        assert_eq!(n.title_agree(b"the Quadratic Formula"), Some(1));
        let rc = |s: &str, c, anim| n.render_case(s.as_bytes(), true, c, anim, false).map(|b| crate::text::decode(&b));
        assert_eq!(rc("The Sheen of Burials", Case::Prep, false).as_deref(), Some("«Блеске погребений»"));
        assert_eq!(rc("Datan Anvilcover", Case::Ins, true).as_deref(), Some("Датаном Покров Наковальни"));
        assert_eq!(rc("Ngus Feralcudgel the Murky", Case::Acc, true).as_deref(), Some("Нгуса Свирепая Дубина Мрачного"));
        assert_eq!(rc("Nguslu", Case::Gen, true).as_deref(), Some("Нгуслу")); // -у: indeclinable
        assert_eq!(rc("Anvilcover the Murky Sheen", Case::Ins, false).as_deref(), Some("«Покровом наковальни, мрачным блеском»"));
        // accented capitals as the game sends them (CP437 0x99 Ö): "Taksmo Ögthiso"
        assert_eq!(n.render(b"Ngus \x99gthiso", true).map(|b| crate::text::decode(&b)).as_deref(), Some("Нгус Огтисо"));
        // a word of a language that is also an English word is still a name there (elf "Çome", goblin "Sad")
        let mut n2 = names();
        n2.english.insert("datan".into());
        assert_eq!(n2.render(b"Ngus Datan", true).map(|b| crate::text::decode(&b)).as_deref(), Some("Нгус Датан"));
        assert_eq!(n2.render(b"Datan", false), None); // a line of its own: the English word
        // V2 (report live5_legends_entity_events): "In" drawn before "the midwinter of 9" is no name «Ин»
        assert_eq!(n2.render(b"In", false), None);
        assert_eq!(n2.render(b"On", true), None);
        assert_eq!(n.render(b"Datan", false).map(|b| crate::text::decode(&b)).as_deref(), Some("Датан"));
        // the game capitalizes ASCII only: a name starting with an accented letter stays lowercase (0x81 ü)
        assert_eq!(n.render(b"\x81gthiso", true).map(|b| crate::text::decode(&b)).as_deref(), Some("Угтисо"));
        // two names joined by the game: the first takes the case, the second its own (в + prepositional, genitive)
        assert_eq!(rc("The Third Theft at Datan", Case::Gen, false).as_deref(), Some("«Третьей кражи» в Датане"));
        assert_eq!(rc("The Sheen of Burials in Datan", Case::Nom, false).as_deref(), Some("«Блеск погребений» в Датане"));
        assert_eq!(rc("The Murky of The Sheen of Burials", Case::Nom, false).as_deref(), Some("«Мрачный» «Блеска погребений»"));
        // the line says she is a woman: a consonant name stays, a lone epithet is feminine
        let rf = |s: &str, c| n.render_case(s.as_bytes(), true, c, true, true).map(|b| crate::text::decode(&b));
        assert_eq!(rf("Ngus the Murky", Case::Nom).as_deref(), Some("Нгус Мрачная"));
        assert_eq!(rf("Ngus the Murky", Case::Gen).as_deref(), Some("Нгус Мрачной"));
        assert_eq!(rf("Ngus Feralcudgel the Murky", Case::Acc).as_deref(), Some("Нгус Свирепая Дубина Мрачную"));
    }
}
