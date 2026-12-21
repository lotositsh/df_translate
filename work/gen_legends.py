# generates data/patterns_legends.tsv (run from the project root)
import re
L=["# Legends mode: event sentences, site/figure descriptions (M4)"]
sea={"spring":"весны","summer":"лета","autumn":"осени","winter":"зимы"}
GEN=[]  # generic date + any sentence: after every specific dated pattern
GEN.append("In {1:num}, {2:tr}\tВ {1} г. {2}")
for k,p in {"early":"В начале","late":"В конце"}.items():
    for s,g in sea.items(): GEN.append(f"In the {k} {s} of {{1:num}}, {{2:tr}}\t{p} {g} {{1}} г. {{2}}")
for s,g in sea.items(): GEN.append(f"In the mid{s} of {{1:num}}, {{2:tr}}\tВ середине {g} {{1}} г. {{2}}")

# the 12 seasons are one table slot (@seasonof, data/m1/s047_legends.tsv): a row per spelled-out season made every
# free-slot row 12 rows (H7: 10.9k rows behind "In the ", slow lines)
DATES=[("In {dd:num}, ","В {dd} г. "),("In the {ds:@seasonof} of {dd:num}, ","В {ds} {dd} г. ")]
# H7: an event before year 0 (exe 0xb796a0 "In " + "a time before time")
GEN.append("In a time before time, {2:tr}\tВ незапамятные времена {2}")
DATES.append(("In a time before time, ","В незапамятные времена "))
# rows for a page figure named alone or a same-race object (user's legends 2026-12-05), undated: the GEN date rows take
# "In 66, " and translate the rest through these (spelling the dates out for them made dated lines 20 ms slower)
LATE=[]
SUBJ=[("The {s1:np} {s2:unit}","{s1:nom,cap} {s2}",True),("The {s1:np} {s2:unit} the {s3:any}","{s1:nom,cap} {s2} the {s3}",True)]
BARE=[("{s2:unit}","{s2}",False),("{s2:unit} the {s3:any}","{s2} the {s3}",False)]
OBJ=[("the {o1:np} {o2:unit}","{o1:CASE} {o2}"),("the {o1:np} {o2:unit} the {o3:any}","{o1:CASE} {o2} the {o3}")]

def build(en,ru):
    names=[]
    def num(m):
        if m.group(1) not in names: names.append(m.group(1))
        return "{%d:%s}"%(names.index(m.group(1))+1,m.group(2))
    en2=re.sub(r"\{(\w+):([@\w+]+)\}",num,en)
    def r(m):
        n=m.group(1); hint=m.group(2); rest=m.group(3) or ""
        return "{%d%s%s}"%(names.index(n)+1,"+%d"%(names.index(hint)+1) if hint else "",rest)
    ru2=re.sub(r"\{(\w+)(?:\+(\w+))?((?:[:?][^}]*)?)\}",r,ru)
    return en2+"\t"+ru2

def ag(s): return s  # placeholder

def events(en,ru_sp,ru_bare,objects=False,dated=False,hint=None):
    """en has <S> and optionally <O>; ru_sp/ru_bare use {S} {Sag:a|b|c|d} {O:case} {Oag:a|b|c|d}. With no ru_bare a
    name-only subject (the page figure) takes ru_sp, its gender from the hook"""
    auto=ru_bare is None
    ru_bare=ru_bare or ru_sp
    for sv in (SUBJ,BARE):
        for s_en,s_ru,sp in sv:
            ru_t=ru_sp if sp else ru_bare
            # a figure of the page figure's race has no race noun: the name in a unit slot (see ev)
            for o_en,o_ru in (OBJ+[("{o2:unit}","{o2:CASE}")] if "<O>" in en else [(None,None)]):
                e=en.replace("<S>",s_en)
                t=ru_t.replace("{S}",s_ru)
                t=re.sub(r"\{Sag:([^}]*)\}",lambda m:"{%s%s?%s}"%("s1" if sp else "s2","+"+hint if hint else "",m.group(1)),t)
                if o_en:
                    e=e.replace("<O>",o_en)
                    t=re.sub(r"\{O:(\w+)\}",lambda m:o_ru.replace("CASE",m.group(1)),t)
                    t=re.sub(r"\{Oag:([^}]*)\}",lambda m:"{%s?%s}"%("o1" if "o1" in o_ru else "o2",m.group(1)),t)
                if not sp and "s1" in t: continue
                if sp and dated:
                    for pe,pr in DATES: L.append(build(pe+e.replace("The {s1","the {s1",1),pr+t.replace("{s1:nom,cap}","{s1:nom}",1)))
                elif sp: L.append(build(e,t))
                elif auto and "{s3" in e: continue  # the page figure is named by one word
                elif auto or o_en=="{o2:unit}": LATE.append(build(e.replace("{s2:unit}","{s2:given}") if auto else e,t))
                else:
                    # a bare name cannot be told from a date prefix by the unit slot: spell each date out
                    for pe,pr in DATES: L.append(build(pe+e,pr+t))

STAL="стал|стала|стало|стали"
def v(a,b,c,d): return "{Sag:%s|%s|%s|%s}"%(a,b,c,d)
for art in ("a","an"):
    events(f"<S> became {art} {{p:np}} in {{a:any}}.","{S} "+v("стал","стала","стало","стали")+" {p:ins} в {a}.",None,hint="p")
    events(f"<S> became {art} {{p:np}} of {{a:any}}.","{S} "+v("стал","стала","стало","стали")+" {p:ins} в {a}.",None,hint="p")
    events(f"<S> stopped being {art} {{p:np}} in {{a:any}}.","{S} "+v("перестал","перестала","перестало","перестали")+" быть {p:ins} в {a}.",None,hint="p")
    events(f"<S> decided to become {art} {{p:np}}, operating out of {{a:any}}.","{S} "+v("решил","решила","решило","решили")+" стать {p:ins}, действуя из {a}.",None)
    events(f"<S> gave up being {art} {{p:np}} to become {art} {{q:np}} in {{a:any}}.","{S} "+v("перестал","перестала","перестало","перестали")+" быть {p:ins} и "+v("стал","стала","стало","стали")+" {q:ins} в {a}.",None)
events("<S> became the {p:np} of {a:any}.","{S} "+v("стал","стала","стало","стали")+" {p:ins} в {a}.",None,hint="p")
events("<S> settled in {a:any}.","{S} "+v("поселился","поселилась","поселилось","поселились")+" в {a}.","{S}: поселение в {a}.")
events("<S> began wandering the depths of the world.","{S} "+v("начал","начала","начало","начали")+" скитаться по глубинам мира.","{S}: начало скитаний по глубинам мира.")
events("<S> began wandering {a:any}.","{S} "+v("начал","начала","начало","начали")+" скитаться по {a}.","{S}: начало скитаний по {a}.")
events("<S> returned to {a:any}.","{S} "+v("вернулся","вернулась","вернулось","вернулись")+" в {a}.","{S}: возвращение в {a}.")
events("<S> started working at {a:any} in {b:any}.","{S} "+v("начал","начала","начало","начали")+" работать в {a} ({b}).",None)
events("<S> ruled from {a:any} in {b:any}.","{S} "+v("правил","правила","правило","правили")+" из {a} в {b}.","{S}: правление из {a} в {b}.")
events("<S> became an enemy of {a:any}.","{S} "+v("стал","стала","стало","стали")+" врагом {a}.","{S}: вражда с {a}.")
events("<S> attacked <O>.","{S} "+v("напал","напала","напало","напали")+" на {O:acc}.","{S}: нападение на {O:acc}.")
events("<S> attacked {a:any} at {b:any}.","{S} "+v("напал","напала","напало","напали")+" на {a} в {b}.","{S}: нападение на {a} в {b}.")
events("<S> struck down <O> in {a:any}.","{S} "+v("убил","убила","убило","убили")+" {O:acc} в {a}.","{S}: убийство {O:gen} в {a}.")
events("<S> devoured a {t:np} of {a:any} in {b:any}.","{S} "+v("сожрал","сожрала","сожрало","сожрали")+" {t:acc} из {a} в {b}.","{S}: поедание {t:gen} из {a} в {b}.")
events("<S> devoured <O> in {a:any}.","{S} "+v("сожрал","сожрала","сожрало","сожрали")+" {O:acc} в {a}.","{S}: поедание {O:gen} в {a}.")
events("<S> routed {a:any} and destroyed {b:any}.","{S} "+v("разгромил","разгромила","разгромило","разгромили")+" {a} и разрушил{Sag:|а|о|и} {b}.","{S}: разгром {a}, разрушение {b}.")
events("<S> fought with <O>. While defeated, the latter escaped unscathed.","{S} "+v("сразился","сразилась","сразилось","сразились")+" с {O:ins}. Потерпев поражение, {Oag:тот ушёл невредимым|та ушла невредимой|то ушло невредимым|те ушли невредимыми}.","{S}: бой с {O:ins}. Потерпев поражение, {Oag:тот ушёл невредимым|та ушла невредимой|то ушло невредимым|те ушли невредимыми}.",dated=True)

events("<S> stopped working at {a:any} in {b:any}.","{S} "+v("прекратил","прекратила","прекратило","прекратили")+" работу в {a} ({b}).",None)
events("<S> visited {a:any} to gather information.","{S} "+v("посетил","посетила","посетило","посетили")+" {a}, чтобы собрать сведения.",None)
events("<S> made a journey to {a:any}.","{S} "+v("отправился","отправилась","отправилось","отправились")+" в путешествие в {a}.",None)
events("<S> lost a fortune gambling in {a:any} at {b:any} and went into debt.","{S} "+v("проиграл","проиграла","проиграло","проиграли")+" состояние в азартных играх в {a} ({b}) и "+v("залез","залезла","залезло","залезли")+" в долги.",None)
events("<S> attacked {x:unit}.","{S} "+v("напал","напала","напало","напали")+" на {x}.","{S}: нападение на {x}.")
for verb,ruv in (("smashed","раздроблен|раздроблена|раздроблено|раздроблены"),("ripped","разорван|разорвана|разорвано|разорваны"),("torn off","оторван|оторвана|оторвано|оторваны"),("torn out","вырван|вырвана|вырвано|вырваны"),("bitten off","откушен|откушена|откушено|откушены"),("gouged out","выдавлен|выдавлена|выдавлено|выдавлены")):
    for s_en,s_ru,_ in SUBJ:
        for x_en,x_ru in (("{x:unit}","{x}"),("{x:unit} the {y:any}","{x} the {y}")):
            en=s_en+"'s {b:np} was "+verb+" by "+x_en+"."
            ru="{b:nom,cap} {s1:gen} {s2}"+(" the {s3}" if "s3" in s_en else "")+" {b?"+ruv+"}; виновник - "+x_ru+"."
            L.append(build(en,ru))
# victim
for art in ("a","an"):
    events(f"<S> was struck down by {art} {{t:np}} in {{a:any}}.","{S} "+v("был убит","была убита","было убито","были убиты")+" {t:ins} в {a}.","{S}: гибель от руки {t:gen} в {a}.")
events("<S> was struck down by <O> with {w:any} in {a:any}.","{S} "+v("был убит","была убита","было убито","были убиты")+" {O:ins} (оружие: {w}) в {a}.",None)
events("<S> was struck down by <O> in {a:any}.","{S} "+v("был убит","была убита","было убито","были убиты")+" {O:ins} в {a}.","{S}: гибель от руки {O:gen} в {a}.")
# led attacks
for prep in ("in","at"):
    for s_en,s_ru,_ in SUBJ[:2]:
        pass
def led(prep):
    for s_en,s_ru,_ in SUBJ:
        s_en=s_en.replace("s1","l1").replace("s2","l2").replace("s3","l3"); s_ru=s_ru.replace("s1","l1").replace("s2","l2").replace("s3","l3")
        for o_en,o_ru in OBJ:
            en=f"{{x:any}} attacked {{y:any}} {prep} {{a:any}}. {s_en} led the attack, and the defenders were led by {o_en}."
            ru="{x}: нападение на {y} "+("в" if prep in("in","at") else "")+" {a}. Нападавших возглавлял{l1?|а|о|и} "+"{l1:nom} {l2}"+(" the {l3}" if "l3" in s_en else "")+", защитников - "+o_ru.replace("CASE","nom")+"."
            for pe,pr in DATES: L.append(build(pe+en,pr+ru))
led("in"); led("at")
# "during The Second Rampage of the dragon Etog in Lunchfissures": the event name in the genitive after "во время"
ORDG=[("",""),("First ","первого "),("Second ","второго "),("Third ","третьего "),("Fourth ","четвёртого "),("Fifth ","пятого "),("Sixth ","шестого "),("Seventh ","седьмого "),("Eighth ","восьмого "),("Ninth ","девятого "),("Tenth ","десятого ")]
for o,rg in ORDG:
    for ar in ("A","a","An","an"):
        L.append(build(ar+" {a:np} was stolen from {b:any} by {x:any} during The %sRampage of {u:unit} in {s:any} and brought to {d:any}."%o,"{a:nom"+(",cap" if ar[0]=="A" else "")+"} {a?похищен|похищена|похищено|похищены} из {b}; похититель - {x}, во время %sбуйства {u:gen} в {s:prep}; {a?доставлен|доставлена|доставлено|доставлены} в {d}."%rg))
    for o_en,o_ru in OBJ:
        o_ru=o_ru.replace("CASE","nom")
        for ar in ("A","a","An","an"):
            L.append(build(ar+" {a:np} was stolen from {b:any} by "+o_en+" during The %sRampage of {u:unit} in {s:any} and brought to {d:any}."%o,"{a:nom"+(",cap" if ar[0]=="A" else "")+"} {a?похищен|похищена|похищено|похищены} из {b}; похититель - "+o_ru+", во время %sбуйства {u:gen} в {s:prep}; {a?доставлен|доставлена|доставлено|доставлены} в {d}."%rg))
    L.append(build("{a:any} was stolen from {b:any} by {x:any} during The %sRampage of {u:unit} in {s:any} and brought to {d:any}."%o,"{a}: похищено из {b}; похититель - {x}, во время %sбуйства {u:gen} в {s:prep}; доставлено в {d}."%rg))
# artifacts, organizations, places
def P(en,ru): L.append(en+"\t"+ru)
# a figure of the page figure's race has no race noun (see ev): the name alone in a unit slot
for o_en,o_ru in OBJ+[("{o2:unit}","{o2:CASE}")]:
    o_ru=o_ru.replace("CASE","nom")
    for art in ("A","a","An","an"): L.append(build(art+" {a:np} was stolen from {b:any} by "+o_en+" during {c:any} and brought to {d:any}.","{a:nom"+(",cap" if art[0]=="A" else "")+"} {a?похищен|похищена|похищено|похищены} из {b}; похититель - "+o_ru+", во время {c}; {a?доставлен|доставлена|доставлено|доставлены} в {d}."))
    L.append(build("{a:any} was stolen from {b:any} by "+o_en+" during {c:any} and brought to {d:any}.","{a}: похищено из {b}; похититель - "+o_ru+", во время {c}; доставлено в {d}."))
    L.append(build("{a:any} was stored in {b:any} by "+o_en+".","{a}: помещено на хранение в {b}; поместил - "+o_ru+"."))
    L.append(build("{a:any} was claimed by "+o_en+".","{a}: присвоено; владелец - "+o_ru+"."))
    L.append(build("{a:any} was created by "+o_en+".","{a}: создано; создатель - "+o_ru+"."))
P("{1:any} was lost in {2:any}.","{1}: утеряно в {2}.")
P("{1:any} was created in {2:any} by the {3:np} {4:unit}.","{1}: создано в {2}; создатель - {3:nom} {4}.")
P("{1:any} was found in {2:any} by the {3:np} {4:unit}.","{1}: найдено в {2}; нашедший - {3:nom} {4}.")
P("{1:any} was authored by the {2:np} {3:unit} in {4:any}.","{1}: написано в {4}; автор - {2:nom} {3}.")
P("{1:any} was authored by {2:any} in {3:any}.","{1}: написано в {3}; автор - {2}.")
P("{1:any} and {2:any} swore to support {3:any} in war if the latter did likewise.","{1} и {2}: клятва поддержать {3} в войне при взаимности.")
P("{1:any} swore to support {2:any} in war if the latter did likewise.","{1}: клятва поддержать {2} в войне при взаимности.")
P("{1:any} accepted an offer of peace from {2:any}.","{1}: принято предложение мира от {2}.")
P("{1:any} defeated {2:any} and pillaged {3:any}.","{1}: победа над {2}, разграбление {3}.")
P("{1:any} defeated {2:any} and destroyed {3:any}.","{1}: победа над {2}, разрушение {3}.")
P("{1:any} routed {2:any} and destroyed {3:any}.","{1}: разгром {2}, разрушение {3}.")
P("{1:any} constructed {2:any} in {3:any}.","{1}: возведение {2} в {3}.")
P("{1:any} held a recital of {2:any} in {3:any} as part of {4:any}.","{1}: исполнение {2} в {3} в рамках {4}.")
P("{1:any} could be found within {2:any}.","{1} находится в пределах {2}.")
P("{1:any} was a mysterious lair.","{1} - таинственное логово.")
P("{1:any} was a cave.","{1} - пещера.")
P("{1:any} was a fortress.","{1} - крепость.")
P("{1:any} was a Dark fortress.","{1} - тёмная крепость.")
P("{1:any} was a forest retreat.","{1} - лесное убежище.")
P("{1:any} was a market in {2:any}.","{1} - рынок в {2}.")
P("{1:any} was a tavern in {2:any}.","{1} - таверна в {2}.")
P("{1:any} was an underworld spire in {2:any}.","{1} - шпиль преисподней в {2}.")
P("{1:any} was a legendary {2:np}.","{1}: легендарн{2?ый|ая|ое|ые} {2:nom}.")
for art in ("a","an"):
    for en,ru in (("goblin","гоблинская"),("elven","эльфийская"),("dwarven","дварфийская"),("human","человеческая"),("kobold","кобольдская")):
        P(f"{{1:any}} was {art} {en} civilization of the {{2:any}}.",f"{{1}} - {ru} цивилизация, {{2}}.")
        P(f"{{1:any}} was {art} {en} group from the {{2:any}}.",f"{{1}} - {ru} группа, {{2}}.")
P("{1:any} the {2:np}, b. {3:num} d. {4:num}","{1}, {2:nom}, годы жизни: {3}-{4}")
P("{1:any} the {2:np}, d. {3:num}","{1}, {2:nom}, год смерти: {3}")

# ===================== M4 round 2: every event shape from the exe pieces ========================
LAST=[]   # patterns that start with a free slot: after all species patterns (first match wins)
CONS={"nom":"супруг","gen":"супруга","dat":"супругу","acc":"супруга","ins":"супругом","prep":"супруге"}

def forms(p, ent=False):
    """person phrases: (english, ru(case), agreement slot or 'm'). p = slot prefix. The name slot is 'any' (name and
    epithet together): a unit slot costs a parse at every split point, and there are thousands of these patterns"""
    out=[]
    for cons in (False,True):
        e=("the consort of " if cons else "")+"the {%s1:np} {%s2:any}"%(p,p)+(" of {%sE:any}"%p if ent else "")
        def ru(c,cons=cons):
            b=(CONS[c]+" {%s1:gen} {%s2}"%(p,p)) if cons else "{%s1:%s} {%s2}"%(p,c,p)
            return b+(" ({%sE})"%p if ent else "")
        out.append((e,ru,"m" if cons else p+"1"))
    return out

def pv(m):
    if "|" in m: return m
    head,_,last=m.rpartition(" ")
    if last.endswith("ся") and " " not in m:  # сразился -> сразилась, сразилось, сразились
        b=pv(last[:-2]).split("|")
        return "|".join([b[0]+"ся"]+[x+"сь" for x in b[1:]])
    if last.endswith("л"): return m+"|"+m+"а|"+m+"о|"+m+"и"
    # past tense without -л in the masculine: воздвиг -> воздвигла, принёс -> принесла
    st=(head+" " if head else "")+last.replace("ё","е")+"л"
    return m+"|"+st+"а|"+st+"о|"+st+"и"
def agr(slot,variants,fixed,hint=None):
    # hint: a slot whose feminine wins ("the dwarf X became the queen" -> стала, V12)
    return variants.split("|")[0] if fixed=="m" else "{%s%s?%s}"%(slot,"+"+hint if hint else "",variants)
def capfirst(t):
    return re.sub(r"^\{s1:nom\}","{s1:nom,cap}",t) if t.startswith("{s1:nom}") else (t[0].upper()+t[1:] if t.startswith("супруг") else t)

def ev(en, ru, bare=None, ent=False, oent=False, hint=None):
    """en: <S> subject, <O> person object. ru: {S}, [verb] (past tense agreeing with S), {Sag:a|b|c|d},
    {O:case}, {Oag:a|b|c|d}. bare: Russian for a name-only subject ('{S}: ...'), put into LAST."""
    # an HF page names a figure of the page figure's own race without the race ("In 7, Stozu married Ngoso
    # Sewermenace", user's legends 2026-12-05): an object in a unit slot (a name, not any text: an any slot took "and
    # subdued the elf X"), declined as a name; its gender from the hook (the page figure's header) or masculine
    objs=forms("o",oent)+[("{o:unit}",lambda c:"{o:%s}"%c,"o")] if "<O>" in en else [(None,None,None)]
    if "{S}" not in ru: ru="{S} "+ru
    # no noun-phrase form for a name-only subject: the page figure itself ("In 66, Ral became a bard in X"), its
    # verb agrees with the gender the hook took from the page header
    auto=bare is None
    if auto:
        bare=re.sub(r"\[([^\]]+)\]",lambda m:"{Sag:%s}"%pv(m.group(1)),ru)
    for se,sru,sag in forms("s",ent):
        for oe,oru,oag in objs:
            e=en.replace("<S>","The "+se[4:]) if not se.startswith("the consort") else en.replace("<S>","The "+se[4:])
            t=ru.replace("{S}",capfirst(sru("nom")))
            t=re.sub(r"\[([^\]]+)\]",lambda m:agr("s1",pv(m.group(1)),sag,hint),t)
            t=re.sub(r"\{Sag:([^}]*)\}",lambda m:agr("s1",m.group(1),sag,hint),t)
            if oe:
                e=e.replace("<O>",oe)
                t=re.sub(r"\{O:(\w+)\}",lambda m:oru(m.group(1)),t)
                t=re.sub(r"\{Oag:([^}]*)\}",lambda m:agr(oag,m.group(1),oag),t)
            L.append(build(e,t))
    if bare:
        for bn,bt in (("{b:any}","{b}"),):
            for oe,oru,oag in objs:
                e=en.replace("<S>",bn); t=bare.replace("{S}",bt)
                t=re.sub(r"\{Sag:([^}]*)\}",lambda m:agr("b",m.group(1),"b",hint),t)
                if oe:
                    e=e.replace("<O>",oe)
                    t=re.sub(r"\{O:(\w+)\}",lambda m:oru(m.group(1)),t)
                    t=re.sub(r"\{Oag:([^}]*)\}",lambda m:agr(oag,m.group(1),oag),t)
                (LATE if auto or oe=="{o:unit}" else LAST).append(build(e.replace("{b:any}","{b:given}") if auto else e,t))

def art(w): return "an" if w[0] in "aeiou" else "a"
# --- entity links: "became a member of X", "ceased to be a slave of X"
LINKS=[("member of","членом {a}","member","вступление в {a}","выход из {a}"),
 ("former member of","бывшим членом {a}","member","выход из {a}","выход из {a}"),
 ("mercenary for","{Sag:наёмником|наёмницей|наёмником|наёмниками} {a}","m","наём в {a}","прекращение службы в {a}"),
 ("former mercenary of","{Sag:бывшим наёмником|бывшей наёмницей|бывшим наёмником|бывшими наёмниками} {a}","m","прекращение службы в {a}","прекращение службы в {a}"),
 ("slave of","{Sag:рабом|рабыней|рабом|рабами} {a}","m","порабощение {a}","освобождение от {a}"),
 ("former slave of","{Sag:бывшим рабом|бывшей рабыней|бывшим рабом|бывшими рабами} {a}","m","освобождение от {a}","освобождение от {a}"),
 ("prisoner of","{Sag:узником|узницей|узником|узниками} {a}","m","плен у {a}","освобождение из плена {a}"),
 ("former prisoner of","{Sag:бывшим узником|бывшей узницей|бывшим узником|бывшими узниками} {a}","m","освобождение из плена {a}","освобождение из плена {a}"),
 ("worker of","{Sag:работником|работницей|работником|работниками} {a}","m","начало работы на {a}","прекращение работы на {a}"),
 ("criminal in the eyes of","{Sag:преступником|преступницей|преступником|преступниками} в глазах {a}","m","преступление против {a}","прощение {a}"),
 ("claimant for","{Sag:претендентом|претенденткой|претендентом|претендентами} на {a}","m","притязания на {a}","отказ от притязаний на {a}")]
for en,ruins,_,bare_in,bare_out in LINKS:
    a=art(en)
    ev(f"<S> became {a} {en} {{a:any}}.","[стал] "+ruins+".","{S}: "+bare_in+".")
    ev(f"<S> ceased to be {a} {en} {{a:any}}.","[перестал] быть "+ruins.replace("{Sag:","{Sag:")+".","{S}: "+bare_out+".")
# left / expelled / recruited
ev("<S> left {a:any}.","[покинул] {a}.","{S}: уход из {a}.")
# a figure's part in a battle (exe ", an assault on ", " in defense of "; user's legends 2026-12-05)
ev("<S> fought in {w:any}, an assault on {a:any}.","[сражался|сражалась|сражалось|сражались] в {w:prep} - нападении на {a:acc}.")
ev("<S> fought in {w:any} in defense of {a:any}.","[сражался|сражалась|сражалось|сражались] в {w:prep}, защищая {a:acc}.")
ev("<S> was expelled from {a:any}.","{Sag:был изгнан|была изгнана|было изгнано|были изгнаны} из {a}.","{S}: изгнание из {a}.")
ev("<S> was expelled.","{Sag:был изгнан|была изгнана|было изгнано|были изгнаны}.","{S}: изгнание.")
ev("<S> was recruited into {a:any}.","{Sag:был принят|была принята|было принято|были приняты} в {a}.","{S}: принятие в {a}.")
ev("<S> stopped working for {a:any}.","[прекратил] работу на {a}.","{S}: прекращение работы на {a}.")
ev("<S> escaped from the prisons of {a:any}.","[бежал|бежала|бежало|бежали] из тюрем {a}.","{S}: побег из тюрем {a}.")
ev("<S> escaped from the slavery of {a:any}.","[бежал|бежала|бежало|бежали] из рабства у {a}.","{S}: побег из рабства у {a}.")
ev("<S> escaped from {a:any}.","[бежал|бежала|бежало|бежали] из {a}.","{S}: побег из {a}.")
ev("<S> fled to {a:any}.","[бежал|бежала|бежало|бежали] в {a}.","{S}: бегство в {a}.")
ev("<S> fled into {a:any}.","[бежал|бежала|бежало|бежали] в {a}.","{S}: бегство в {a}.")
ev("<S> fled from {a:any}.","[бежал|бежала|бежало|бежали] из {a}.","{S}: бегство из {a}.")
ev("<S> abandoned the settlement of {a:any}.","[покинул] поселение {a}.","{S}: оставление поселения {a}.")
ev("<S> gave up on their occupation of {a:any}.","[отказался|отказалась|отказалось|отказались] от занятия {a}.","{S}: отказ от занятия {a}.")
ev("<S> took up residence in {a:any}.","[поселился|поселилась|поселилось|поселились] в {a}.","{S}: поселение в {a}.")
ev("<S> visited {a:any}.","[посетил] {a}.","{S}: посещение {a}.")
ev("<S> was imprisoned by {a:any}.","{Sag:был заключён|была заключена|было заключено|были заключены} под стражу: {a}.","{S}: заключение под стражу ({a}).")
ev("<S> was enslaved by {a:any}.","{Sag:был порабощён|была порабощена|было порабощено|были порабощены}: {a}.","{S}: порабощение ({a}).")
ev("<S> was released.","{Sag:был освобождён|была освобождена|было освобождено|были освобождены}.","{S}: освобождение.")
ev("<S> was arrested.","{Sag:был арестован|была арестована|было арестовано|были арестованы}.","{S}: арест.")
ev("<S> was recognized and arrested.","{Sag:был опознан и арестован|была опознана и арестована|было опознано и арестовано|были опознаны и арестованы}.","{S}: опознание и арест.")

# --- positions
ev("<S> became the captain of the guard of {a:any}.","[стал] капитаном стражи в {a}.","{S}: назначение капитаном стражи в {a}.")
ev("<S> became the {p:np} of {a:any}.","[стал] {p:ins} в {a}.","{S}: назначение на должность ({p:gen}) в {a}.",hint="p")
ev("<S> became the {p:np} of {a:any}.","[стал] {p:ins} в {a}.",None,ent=True,hint="p")
for how,ruhow in (("as a matter of course","в силу обычного порядка"),("through force of argument","силой убеждения"),("with threats of violence","под угрозой насилия"),(", pushed by a wave of popular support","на волне народной поддержки")):
    sep="" if how.startswith(",") else " "
    for ent in (True,):
        ev("<S> created the position of {p:np}"+sep+how+".","[создал] должность ({p:nom}) "+ruhow+".","{S}: создание должности ({p:nom}) "+ruhow+".",ent=True)
        ev("<S> created the position of {p:np}"+sep+how+".","[создал] должность ({p:nom}) "+ruhow+".",None)
# a usurper forces the post into being (world region5: "the human X of The Fatal Empire compelled the creation of the
# position of law-giver with threats of violence.")
for ent in (True,False):
    ev("<S> compelled the creation of the position of {p:np} with threats of violence.","[вынудил] создать должность ({p:nom}) под угрозой насилия.","{S}: вынужденное создание должности ({p:nom}) под угрозой насилия.",ent=ent)
ev("<S> was appointed to the position of {p:np} of {a:any}.","{Sag:был назначен|была назначена|было назначено|были назначены} на должность ({p:gen}) в {a}.","{S}: назначение на должность ({p:gen}) в {a}.")
ev("<S> was elected to the position of {p:np} of {a:any}.","{Sag:был избран|была избрана|было избрано|были избраны} на должность ({p:gen}) в {a}.","{S}: избрание на должность ({p:gen}) в {a}.")
ev("<S> received the title of {p:np} of {a:any}.","[получил] титул ({p:gen}) в {a}.","{S}: получение титула ({p:gen}) в {a}.")
ev("<S> was removed from the position of {p:np} of {a:any}.","{Sag:был смещён|была смещена|было смещено|были смещены} с должности ({p:gen}) в {a}.","{S}: смещение с должности ({p:gen}) в {a}.")
ev("<S> ruled from {a:any} of {b:any} in {c:any}.","[правил] из {a} ({b}) в {c}.","{S}: правление из {a} ({b}) в {c}.")
ev("<S> ruled from {a:any} in {b:any}.","[правил] из {a} в {b}.",None,ent=True)
ev("<S> ruled from {a:any} of {b:any} in {c:any}.","[правил] из {a} ({b}) в {c}.",None,ent=True)

# --- links between people
HFL=[("the master of","мастером","мастера"),("the apprentice of","учеником","ученика"),("the spouse of","{Sag:супругом|супругой|супругом|супругами}","супруга"),("the former spouse of","{Sag:бывшим супругом|бывшей супругой|бывшим супругом|бывшими супругами}","бывшего супруга"),
 ("the parent of","родителем","родителя"),("the pet of","питомцем","питомца"),("the owner of","владельцем","владельца"),("the child of","ребёнком","ребёнка")]
for en,ins,gen in HFL:
    ev(f"<S> became {en} <O>.","[стал] "+ins+" {O:gen}.","{S}: связь с {O:ins}.")
for en,ru in (("began an apprenticeship under","[начал] обучение у {O:gen}."),("was denied an apprenticeship under","{Sag:получил отказ|получила отказ|получило отказ|получили отказ} в обучении у {O:gen}."),("began traveling with","[начал] путешествовать с {O:ins}."),("became romantically involved with","[вступил] в романтические отношения с {O:ins}."),("married","[заключил] брак с {O:ins}."),("divorced","[развёлся|развелась|развелось|развелись] с {O:ins}."),("made peace with","[заключил] мир с {O:ins}."),("formed a friendship with","[подружился|подружилась|подружилось|подружились] с {O:ins}.")):
    ev(f"<S> {en} <O>.",ru,"{S}: "+{"began an apprenticeship under":"начало обучения у {O:gen}","was denied an apprenticeship under":"отказ в обучении у {O:gen}","began traveling with":"начало путешествия с {O:ins}","became romantically involved with":"романтическая связь с {O:ins}","married":"брак с {O:ins}","divorced":"развод с {O:ins}","made peace with":"мир с {O:ins}","formed a friendship with":"дружба с {O:ins}"}[en]+".")

# --- deaths and dangers (hf died / change hf state)
DEAD=[("died of old age","умер от старости"),("died of thirst","умер от жажды"),("died of an illness","умер от болезни"),("died in a cage","умер в клетке"),("died in a trap","погиб в ловушке"),
 ("died in magma","погиб в магме"),("died in the cold","умер от холода"),("died in the heat","умер от жары"),("died in the dark","умер во тьме"),("died after colliding with an obstacle","погиб, столкнувшись с препятствием"),
 ("was drowned","утонул"),("was encased in cooling lava","оказался заключён в застывшей лаве"),("was encased in cooling magma","оказался заключён в застывшей магме"),("was encased in ice","оказался заключён во льду"),
 ("fell into a deep chasm","упал в глубокую пропасть"),("burned up in magma","сгорел в магме"),("was scared to death","умер от страха"),("was scalded to death","умер от ожогов"),("was impaled on spikes","был насажен на шипы"),
 ("was killed by a flying object","был убит летящим предметом"),("was killed by a trap","был убит ловушкой"),("was killed by a vehicle","был убит транспортным средством"),("was killed by falling rocks","был убит падающими камнями"),("was killed by spikes","был убит шипами"),
 ("was crushed by a bridge","был раздавлен мостом"),("was crushed by a drawbridge","был раздавлен подъёмным мостом"),("was crushed by a rock","был раздавлен камнем"),("was crushed under a collapsing ceiling","был раздавлен обрушившимся потолком"),
 ("was beheaded","был обезглавлен"),("was executed","был казнён"),("was hacked to pieces","был изрублен на куски"),("was buried alive","был погребён заживо"),("was burned alive","был сожжён заживо"),("was crucified","был распят"),
 ("was fed to beasts","был скормлен зверям"),("was drained of blood","был обескровлен"),("was murdered","был убит"),("was slain","был убит"),("was slaughtered","был зарезан"),("was shot and killed","был застрелен"),("was struck down","был сражён"),("was scuttled","был потоплен")]
def sag4(r):
    w=r.split(" ",1); first=w[0]; rest=" "+w[1] if len(w)>1 else ""
    if first=="был":
        p,rest2=(w[1].split(" ",1)+[""])[:2]; rest2=" "+rest2 if rest2 else ""
        if p.endswith("ён"): f,n,pl=p[:-2]+"ена",p[:-2]+"ено",p[:-2]+"ены"
        elif p.endswith("ят"): f,n,pl=p+"а",p+"о",p+"ы"
        elif p.endswith("ит"): f,n,pl=p+"а",p+"о",p+"ы"
        else: f,n,pl=p+"а",p+"о",p+"ы"
        return "|".join(["был "+p+rest2,"была "+f+rest2,"было "+n+rest2,"были "+pl+rest2])
    # active: умер/погиб/сгорел/упал/утонул/оказался...
    if first.endswith("ся"):
        b=first[:-2]; return "|".join([first+rest,b+"ась"+rest,b+"ось"+rest,b+"ись"+rest])
    if first=="умер": return "|".join(["умер"+rest,"умерла"+rest,"умерло"+rest,"умерли"+rest])
    return "|".join([first+rest,first+"а"+rest,first+"о"+rest,first+"и"+rest])
NOUN={'died of old age': 'смерть от старости', 'died of thirst': 'смерть от жажды', 'died of an illness': 'смерть от болезни', 'died in a cage': 'смерть в клетке', 'died in a trap': 'гибель в ловушке', 'died in magma': 'гибель в магме', 'died in the cold': 'смерть от холода', 'died in the heat': 'смерть от жары', 'died in the dark': 'смерть во тьме', 'died after colliding with an obstacle': 'гибель при столкновении с препятствием', 'was drowned': 'гибель от утопления', 'was encased in cooling lava': 'заключение в застывшую лаву', 'was encased in cooling magma': 'заключение в застывшую магму', 'was encased in ice': 'заключение в лёд', 'fell into a deep chasm': 'падение в глубокую пропасть', 'burned up in magma': 'сгорание в магме', 'was scared to death': 'смерть от страха', 'was scalded to death': 'смерть от ожогов', 'was impaled on spikes': 'гибель на шипах', 'was killed by a flying object': 'гибель от летящего предмета', 'was killed by a trap': 'гибель от ловушки', 'was killed by a vehicle': 'гибель под транспортным средством', 'was killed by falling rocks': 'гибель под падающими камнями', 'was killed by spikes': 'гибель на шипах', 'was crushed by a bridge': 'гибель под мостом', 'was crushed by a drawbridge': 'гибель под подъёмным мостом', 'was crushed by a rock': 'гибель под камнем', 'was crushed under a collapsing ceiling': 'гибель под обрушившимся потолком', 'was beheaded': 'обезглавливание', 'was executed': 'казнь', 'was hacked to pieces': 'расчленение', 'was buried alive': 'погребение заживо', 'was burned alive': 'сожжение заживо', 'was crucified': 'распятие', 'was fed to beasts': 'скармливание зверям', 'was drained of blood': 'обескровливание', 'was murdered': 'убийство', 'was slain': 'убийство', 'was slaughtered': 'убийство', 'was shot and killed': 'убийство выстрелом', 'was struck down': 'убийство', 'was scuttled': 'потопление'}
BY={'was murdered','was slain','was slaughtered','was shot and killed','was struck down','was beheaded','was executed','was hacked to pieces','was buried alive','was burned alive','was crucified','was fed to beasts','was drained of blood'}
for en,r in DEAD:
    f4=sag4(r)
    ev(f"<S> {en}.","{Sag:"+f4+"}.","{S}: "+NOUN[en]+".")
    ev(f"<S> {en} in {{a:any}}.","{Sag:"+f4+"} в {a}.","{S}: "+NOUN[en]+" в {a}.")
    if en in BY:
        ev(f"<S> {en} by <O>.","{Sag:"+f4+"} {O:ins}.","{S}: "+NOUN[en]+" ({O:ins}).")
        ev(f"<S> {en} by <O> in {{a:any}}.","{Sag:"+f4+"} {O:ins} в {a}.","{S}: "+NOUN[en]+" в {a} ({O:ins}).")

# --- fights
FIGHT=[("ambushed","[устроил] засаду на {O:acc}.","засада на {O:acc}"),("confronted","[вступил] в противостояние с {O:ins}.","противостояние с {O:ins}"),
 ("got into a brawl with","[затеял] драку с {O:ins}.","драка с {O:ins}"),("happened upon","[наткнулся] на {O:acc}.","встреча с {O:ins}"),
 ("cornered","[загнал] в угол {O:acc}.","загнан в угол: {O:nom}"),("surprised","[застал] врасплох {O:acc}.","нападение врасплох на {O:acc}"),
 ("clashed with","[вступил] в схватку с {O:ins}.","схватка с {O:ins}"),("fought with","[сразился] с {O:ins}.","бой с {O:ins}"),
 ("fought with and subdued","[сразился] с {O:ins} и {Sag:усмирил|усмирила|усмирило|усмирили} {O:acc}.","бой с {O:ins} и усмирение"),
 ("abducted","[похитил] {O:acc}.","похищение {O:gen}")]
for en,ru,bn in FIGHT:
    ev(f"<S> {en} <O>.",ru,"{S}: "+bn+".")
ev("<S> abducted <O> from {a:any}.","[похитил] {O:acc} из {a}.","{S}: похищение {O:gen} из {a}.")
ev("<S> managed to escape from <O> 's onslaught.","{Sag:сумел|сумела|сумело|сумели} спастись от натиска {O:gen}.","{S}: спасение от натиска {O:gen}.")
ev("<S> managed to escape from {x:any} 's onslaught.","{Sag:сумел|сумела|сумело|сумели} спастись от натиска {x}.","{S}: спасение от натиска {x}.")
ev("<S> was forced to make a hasty escape.","{Sag:был вынужден|была вынуждена|было вынуждено|были вынуждены} поспешно бежать.","{S}: поспешное бегство.")
ev("<S> stole {x:any} from {a:any}.","[украл] {x} из {a}.","{S}: кража {x} из {a}.")
ev("<S> prayed inside {a:any}.","[молился|молилась|молилось|молились] в {a}.","{S}: молитва в {a}.")
ev("<S> began worshipping {a:any}.","[начал] поклоняться {a}.","{S}: начало поклонения {a}.")
ev("<S> began hunting great beasts.","[начал] охоту на великих зверей.","{S}: начало охоты на великих зверей.")
ev("<S> began hunting great beasts in {a:any}.","[начал] охоту на великих зверей в {a}.","{S}: начало охоты на великих зверей в {a}.")
ev("<S> became crazed.","{Sag:обезумел|обезумела|обезумело|обезумели}.","{S}: безумие.")
ev("<S> was taken by a fey mood.","{Sag:был охвачен|была охвачена|было охвачено|были охвачены} причудливым настроением.","{S}: причудливое настроение.")
ev("<S> was taken by a fell mood.","{Sag:был охвачен|была охвачена|было охвачено|были охвачены} мрачным настроением.","{S}: мрачное настроение.")
for en,ru in (("attaining rank in society","достичь высокого положения в обществе"),("becoming a legendary warrior","стать легендарным воином"),("bringing peace to the world","принести мир в мир"),("crafting a masterwork","создать шедевр"),("creating a great work of art","создать великое произведение искусства"),("falling in love","влюбиться"),("making a great discovery","совершить великое открытие"),("mastering a skill","в совершенстве овладеть умением"),("seeing the great natural wonders of the world","увидеть великие чудеса природы"),("starting a family","создать семью")):
    ev(f"<S> began dreaming of {en}.","[начал] мечтать: "+ru+".","{S}: начало мечты — "+ru+".")
# the wounded part
for verb,ruv in (("stabbed","пробит|пробита|пробито|пробиты"),("slashed","рассечён|рассечена|рассечено|рассечены"),("burned away","сожжён|сожжена|сожжено|сожжены")):
    for s_en,s_ru,_ in SUBJ:
        for x_en,x_ru in (("{x:unit}","{x}"),("{x:unit} the {y:any}","{x} the {y}"),("the {y1:np} {y2:unit}","{y1:nom} {y2}"),("the {y1:np} {y2:unit} the {y3:any}","{y1:nom} {y2} the {y3}")):
            en=s_en+"'s {b:np} was "+verb+" by "+x_en+"."
            L.append(build(en,"{b:nom,cap} {s1:gen} {s2}"+(" the {s3}" if "s3" in s_en else "")+" {b?"+ruv+"}; виновник - "+x_ru+"."))
# attacker as a species phrase for the earlier smashed/ripped shapes
for verb,ruv in (("smashed","раздроблен|раздроблена|раздроблено|раздроблены"),("ripped","разорван|разорвана|разорвано|разорваны"),("torn off","оторван|оторвана|оторвано|оторваны"),("torn out","вырван|вырвана|вырвано|вырваны"),("bitten off","откушен|откушена|откушено|откушены"),("gouged out","выдавлен|выдавлена|выдавлено|выдавлены")):
    for s_en,s_ru,_ in SUBJ:
        for x_en,x_ru in (("the {y1:np} {y2:unit}","{y1:nom} {y2}"),("the {y1:np} {y2:unit} the {y3:any}","{y1:nom} {y2} the {y3}")):
            en=s_en+"'s {b:np} was "+verb+" by "+x_en+"."
            L.append(build(en,"{b:nom,cap} {s1:gen} {s2}"+(" the {s3}" if "s3" in s_en else "")+" {b?"+ruv+"}; виновник - "+x_ru+"."))
LAST.append("While defeated, the latter escaped unscathed.\tПотерпев поражение, противник ушёл невредимым.")

# --- artifacts: "{a} was V by <O>" and the like (the artifact is a name; the holder a person or an entity)
def evx(en, ru, ru_ent=None, ent=False, second=False):
    """en has {a:any} first and <O> (and <Q> when second) for persons; entity form (LAST) when ru_ent is given"""
    for oe,oru,oag in forms("o",ent):
        for qe,qru,qag in (forms("q") if second else [(None,None,None)]):
            e=en.replace("<O>",oe); t=re.sub(r"\{O:(\w+)\}",lambda m:oru(m.group(1)),ru)
            if qe:
                e=e.replace("<Q>",qe); t=re.sub(r"\{Q:(\w+)\}",lambda m:qru(m.group(1)),t)
            L.append(build(e,t))
    if ru_ent: LAST.append(build(en.replace("<O>","{x:any}").replace("<Q>","{y:any}"),ru_ent))
# specific forms first: the shorter ones would take the rest of the sentence into their last slot
evx("{a:any} was claimed by <O> from afar.","{a}: присвоено издалека; владелец - {O:nom}.","{a}: присвоено издалека; владелец - {x}.")
evx("{a:any} was stolen from {b:any} by <O> during {c:any} and brought to {d:any}.","{a}: похищено из {b}; похититель - {O:nom}, во время {c}; доставлено в {d}.","{a}: похищено из {b}; похититель - {x}, во время {c}; доставлено в {d}.")
for ar in ("A","a","An","an"):
    L.append(build(ar+" {a:np} was stolen from {b:any} by {x:any} during {c:any} and brought to {d:any}.","{a:nom"+(",cap" if ar[0]=="A" else "")+"} {a?похищен|похищена|похищено|похищены} из {b}; похититель - {x}, во время {c}; {a?доставлен|доставлена|доставлено|доставлены} в {d}."))
AV=[("claimed","присвоено","владелец"),("inherited","унаследовано","наследник"),("acquired","приобретено","приобрёл"),("sanctified","освящено","освятил"),("dropped","оставлено","обронил"),("recovered","возвращено","нашёл"),("confiscated","конфисковано","конфисковал"),("hidden","спрятано","спрятал")]
# the heirloom forms first: the plain "acquired in X by <O>." would take the rest into <O>
for v_,rv,who in AV:
    evx("{a:any} was %s in {b:any} by <O> as an heirloom of the {f:any} family after the death of {d:any}."%v_,"{a}: "+rv+" в {b} как семейная реликвия рода {f} после смерти {d:gen}; "+who+" - {O:nom}.","{a}: "+rv+" в {b} как семейная реликвия рода {f} после смерти {d:gen}; "+who+" - {x}.")
    evx("{a:any} was %s by <O> as an heirloom of the {f:any} family after the death of {d:any}."%v_,"{a}: "+rv+" как семейная реликвия рода {f} после смерти {d:gen}; "+who+" - {O:nom}.","{a}: "+rv+" как семейная реликвия рода {f} после смерти {d:gen}; "+who+" - {x}.")
for v,rv,who in AV:
    if v=="claimed": continue  # already present
    evx("{a:any} was %s by <O>."%v,"{a}: "+rv+"; "+who+" - {O:nom}.","{a}: "+rv+"; "+who+" - {x}.")
    evx("{a:any} was %s in {b:any} by <O>."%v,"{a}: "+rv+" в {b}; "+who+" - {O:nom}.","{a}: "+rv+" в {b}; "+who+" - {x}.")
evx("{a:any} was claimed by <O>.","{a}: присвоено; владелец - {O:nom}.","{a}: присвоено; владелец - {x}.")
evx("{a:any} was hidden in {b:any} by <O>.","{a}: спрятано в {b}; спрятал - {O:nom}.","{a}: спрятано в {b}; спрятал - {x}.")
evx("{a:any} was stored in {b:any} by <O>.","{a}: помещено на хранение в {b}; поместил - {O:nom}.","{a}: помещено на хранение в {b}; поместил - {x}.")
evx("{a:any} was created in {b:any} by <O>.","{a}: создано в {b}; создатель - {O:nom}.","{a}: создано в {b}; создатель - {x}.")
evx("{a:any} was created by <O>.","{a}: создано; создатель - {O:nom}.","{a}: создано; создатель - {x}.")
evx("{a:any} was made a family heirloom by <O>.","{a}: стало семейной реликвией; владелец - {O:nom}.","{a}: стало семейной реликвией; владелец - {x}.")
# a rampage named without "and brought to": the event name in the genitive after "во время", not a «name» in quotes
for o,rg in ORDG:
    evx("{a:any} was stolen from {b:any} by <O> during The %sRampage of {u:unit} in {s:any}."%o,"{a}: похищено из {b}; похититель - {O:nom}, во время %sбуйства {u:gen} в {s:prep}."%rg,"{a}: похищено из {b}; похититель - {x}, во время %sбуйства {u:gen} в {s:prep}."%rg)
evx("{a:any} was stolen from {b:any} by <O>.","{a}: похищено из {b}; похититель - {O:nom}.","{a}: похищено из {b}; похититель - {x}.")
evx("{a:any} was stolen from {b:any} by <O> during {c:any}.","{a}: похищено из {b}; похититель - {O:nom}, во время {c}.","{a}: похищено из {b}; похититель - {x}, во время {c}.")
evx("{a:any} was offered to <O> by <Q>.","{a}: преподнесено {O:dat}; даритель - {Q:nom}.",None,second=True)
evx("{a:any} was offered to <O> of {e:any} by <Q>.","{a}: преподнесено {O:dat} ({e}); даритель - {Q:nom}.",None,second=True)
for w,rw in (("the {p:np}","{p:gen}"),("a {p:np}","{p:gen}"),("an {p:np}","{p:gen}")):
    for tail,rtail in (("",""),(" of {l:any}"," ({l})")):
        L.append(build("{a:any} was made a symbol of "+w+tail+" by {e:any}.","{a}: объявлено символом "+rw+rtail+"; объявил - {e}."))
# the item stolen from a site/place, thief a person: existing patterns; the thief an entity
LAST.append("{a:any} was offered to {o:any} by {y:any}.\t{a}: преподнесено ({o}); даритель - {y}.")

# --- ceremonies, processions, competitions
KINDS=[("ceremony","церемония"),("procession","шествие"),("performance","представление"),("competition","состязание"),("foot race","забег"),("wrestling competition","соревнование по борьбе"),("flying race","воздушные гонки"),("music competition","музыкальное состязание"),("poetry competition","поэтическое состязание"),("dance competition","танцевальное состязание"),("gladiatory competition","гладиаторское состязание"),("throwing competition","соревнование по метанию")]
for k,rk in KINDS:
    a=art(k)
    LAST.append(build("{e:any} held %s %s in {s:any} as part of {f:any}."%(a,k),"{e}: %s в {s} в рамках {f}."%rk))
    LAST.append(build("{e:any} held %s %s in {s:any}."%(a,k),"{e}: %s в {s}."%rk))
# a throwing competition names the thrown thing (world region5: "held a crossbow throwing competition in X")
for tail,rtail in ((" as part of {f:any}"," в рамках {f}"),("","")):
    LAST.append(build("{e:any} held a {w:np} throwing competition in {s:any}%s."%tail,"{e}: соревнование по метанию ({w:gen}) в {s}%s."%rtail))
    LAST.append(build("{e:any} held an {w:np} throwing competition in {s:any}%s."%tail,"{e}: соревнование по метанию ({w:gen}) в {s}%s."%rtail))
# mercenaries in a battle (world region5: "The Sword of Shades were hired by the attackers.")
for side,rside in (("attackers","нападавшие"),("defenders","защитники")):
    for v in ("were","was"):
        L.append(build("{a:any} %s hired by the %s."%(v,side),"{a}: наняты (%s)."%rside))
LAST.append("{e:any} held a poetry recital of {x:any} in {s:any} as part of {f:any}.\t{e}: декламация {x} в {s} в рамках {f}.")
for en,ru in (("a telling of the story of the ascension of <O> to the position of {p:np} of {e:any} in {y:num}","рассказ о возвышении {O:gen} до должности ({p:gen}) в {e} в {y} году"),):
    pass
FEAT=[("costumes","костюмы"),("images","изображения"),("candles","свечи"),("incense burning","воскурение благовоний"),("banners","знамёна"),("flowers","цветы"),("acrobats","акробаты"),("storytelling","рассказывание историй"),
 ("an order of precedence","порядок старшинства"),("criers in front","глашатаи впереди"),("a moving performance stage","передвижная сцена")]
for en,ru in FEAT: L.append(en+"\t"+ru)
for en,ru in (("a performance of","исполнение"),("a recital of","декламация"),("an improvised recital of","импровизированная декламация"),("the carrying of","ношение"),("the scattering of","рассыпание"),("the giving of","одаривание"),("the sacrifice of","жертвоприношение")):
    L.append(en+" {x:any}\t"+ru+" {x}")
for oe,oru,oag in forms("o"):
    L.append(build("a telling of the story of the ascension of "+oe+" to the position of {p:np} of {e:any} in {y:num}","рассказ о возвышении "+oru("gen")+" до должности ({p:gen}) в {e} в {y} году"))
L.append("The event featured {1:list}.\tВ программе: {1}.")
L.append("It started at {1:any} and returned there after following its route.\tНачало шествия в {1}; после обхода маршрута оно вернулось туда же.")
L.append("It started at {1:any} and ended at {2:any} after following its route.\tНачало шествия в {1}; после обхода маршрута оно завершилось в {2}.")
L.append("It started at {1:any} and ended at {2:any}.\tНачало шествия в {1}; окончание в {2}.")
# occasion summaries on an event collection page (exe 0xd5e9f0: "<kind> occurred in <site>."; the procession
# "  It started at .." sentence follows as its own row above)
L.append(build("A holy period dedicated to {d:any} centered around the divine aspect of {z:@bsphere} occurred in {s:any}.","В {s:prep} прошёл священный период в честь {d:gen}, посвящённый божественному аспекту «{z}»."))
L.append(build("A holy period dedicated to {d:any} centered around {z:any} occurred in {s:any}.","В {s:prep} прошёл священный период в честь {d:gen} (в центре: {z})."))
L.append(build("A holy period dedicated to {d:any} occurred in {s:any}.","В {s:prep} прошёл священный период в честь {d:gen}."))
L.append(build("A festival commemorating {x:tr} occurred in {s:any}.","В {s:prep} прошёл памятный праздник ({x})."))
OCC=[("A fair","прошла ярмарка"),("A story recital","прошёл пересказ истории"),("A poetry recital","прошла декламация стихов"),
 ("A concert","прошёл концерт"),("A dance","прошёл танец"),("A performance","прошло представление"),("A procession","прошло шествие"),
 ("A ceremony","прошла церемония"),("A competition","прошло состязание"),("A dance competition","прошло танцевальное состязание"),
 ("A music competition","прошло музыкальное состязание"),("A poetry competition","прошло поэтическое состязание"),
 ("A foot race","прошёл забег"),("A flying race","прошли воздушные гонки"),("A wrestling competition","прошло соревнование по борьбе"),
 ("A gladiatory competition","прошло гладиаторское состязание"),
 ("The story of {x:tr}","прошло представление истории «{x}»"),("A recital of {x:tr}","прошла декламация: {x}"),
 ("A performance of {x:tr}","прошло исполнение: {x}"),
 # a one-name title ("Empires") is a generated name, not a phrase
 ("The story of {x:name}","прошло представление истории «{x}»"),("A recital of {x:name}","прошла декламация «{x}»"),("A performance of {x:name}","прошло исполнение «{x}»"),("A competition involving {x:tr}","прошло состязание: {x}"),
 ("A {x:any} throwing competition","прошло соревнование по метанию ({x})"),("A {x:any} race","прошли гонки ({x})")]
for en,ru in OCC:
    L.append(build(en+" occurred in {s:any}.","В {s:prep} "+ru+"."))

# --- magic: spires, rituals
ev("<S> thrust a spire of slade up from the underworld, naming it {n:any}, and established a gateway between worlds in {a:any}.","[воздвиг] шпиль из слейда из преисподней, назвав его {n}, и {Sag:создал|создала|создало|создали} врата между мирами в {a}.","{S}: шпиль из слейда из преисподней ({n}) и врата между мирами в {a}.")
ev("<S> thrust a spire of slade up from the underworld, naming it {n:any}, and established a gateway between worlds.","[воздвиг] шпиль из слейда из преисподней, назвав его {n}, и {Sag:создал|создала|создало|создали} врата между мирами.","{S}: шпиль из слейда из преисподней ({n}) и врата между мирами.")
ev("<S> thrust a spire of slade up from the underworld, naming it {n:any}.","[воздвиг] шпиль из слейда из преисподней, назвав его {n}.","{S}: шпиль из слейда из преисподней ({n}).")
ev("<S> created {a:any}.","[создал] {a}.","{S}: создание {a}.")
ev("<S> aided <O> in becoming a permanent part of the living world {r:tr}.","[помог] {O:dat} стать неотъемлемой частью живого мира, {r}.","{S}: помощь {O:dat} в превращении в часть живого мира, {r}.")
# the reason comes after the sentence ("... living world after pondering the ineffable subtleties of murder.": a
# circumstance row takes the tail)
ev("<S> aided <O> in becoming a permanent part of the living world.","[помог] {O:dat} стать неотъемлемой частью живого мира.","{S}: помощь {O:dat} в превращении в часть живого мира.")
REASONS=[("that war might rage forever","чтобы война бушевала вечно"),("to provide opportunities for acts of valor to be performed","чтобы появились возможности для подвигов доблести"),("in order to make thralls of everyone","чтобы сделать всех своими рабами"),
 ("in order that acts of torture be perpetrated","чтобы вершились пытки"),("that more might be murdered","чтобы убивали ещё больше"),("in order to make nightmares reality","чтобы кошмары стали явью"),("that it might bathe in misery forever","чтобы вечно купаться в страданиях"),
 ("that all should gaze upon a truly gruesome visage","чтобы все узрели поистине жуткий лик"),("that great fortresses might be raised and tested in siege","чтобы возводились и испытывались осадой великие крепости"),("to provide opportunities for courage to rise","чтобы появились возможности проявить мужество"),
 ("that more might die","чтобы умирало ещё больше"),("to create a monument to the boundaries between realities","чтобы создать памятник границам между реальностями"),("to sow the seeds of chaos therein","чтобы посеять в нём семена хаоса"),("in order to maintain balance in the universe","чтобы сохранить равновесие во вселенной"),("that weapons be made","чтобы создавалось оружие")]
for en,ru in REASONS: L.append(en+"\t"+ru)
LAST.append("The ritual took place in {a:any} using {b:any}.\tРитуал прошёл в {a} с использованием {b}.")
LAST.append("The ritual took place in {a:any}.\tРитуал прошёл в {a}.")

# V2 (live check 5, reports legends_entity_events / legends_hf_page_kind_kills): shapes from the exe pieces
# crimes of an office holder (0x1643e50: "accepting bribes in exchange for leniency", "embezzling funds"; " began ",
# " as the "): "<S> began embezzling funds as the bookkeeper of X."
for crime,inf,noun in (("accepting bribes in exchange for leniency","брать взятки за снисхождение","взятки за снисхождение"),
                       ("accepting bribes for leniency","брать взятки за снисхождение","взятки за снисхождение"),
                       ("embezzling funds","растрачивать средства","растрата средств")):
    ev("<S> began "+crime+" as the captain of the guard of {a:any}.","[начал] "+inf+", будучи капитаном стражи в {a}.","{S}: "+noun+" в должности капитана стражи в {a}.")
    ev("<S> began "+crime+" as the {p:np} of {a:any}.","[начал] "+inf+", будучи {p:ins} в {a}.","{S}: "+noun+" в должности ({p:gen}) в {a}.")
    ev("<S> began "+crime+".","[начал] "+inf+".","{S}: "+noun+".")
# a breach of the underworld (0x1700d90 " breached ", 0x1700d58 "the breach of ")
LAST.append("{1:any} breached the Underworld at {2:any}.	{1}: прорыв в Преисподнюю в {2}.")
LAST.append("{1:any} breached the Underworld.	{1}: прорыв в Преисподнюю.")
# bodies of the defeated (0x1702620..0x17027c0: "the body", "the bodies", impalement, sculptures, pillars, mounds):
# "the bodies of A, B and C were added to a gruesome sculpture by E in S." -> «E: тела (A, B и C) ... в S.»
BODY=[("impaled on {p:np}","насажено на {p:acc}","насажены на {p:acc}"),
      ("added to a gruesome sculpture","добавлено к жуткой скульптуре","добавлены к жуткой скульптуре"),
      ("added to a grotesque pillar","добавлено к гротескному столбу","добавлены к гротескному столбу"),
      ("added to a grisly mound","добавлено к страшной груде","добавлены к страшной груде"),
      ("hung from a {p:np}","подвешено на {p:prep}","подвешены на {p:prep}"),
      ("horribly mutilated","ужасно изувечено","ужасно изувечены"),
      ("flayed and the skin stretched over {p:np}","освежёвано, а кожа натянута на {p:acc}","освежёваны, а кожа натянута на {p:acc}"),
      ("animated","оживлено","оживлены")]
for how,one,many in BODY:
    for tail_en,tail_ru in ((" by {e:any} in {s:any}.","{e}: %s в {s}."),(" by {e:any}.","{e}: %s.")):
        for art_ in ("a ","an ","") if how.startswith("impaled on") else ("",):
            h=how.replace("{p:np}",art_+"{p:np}")
            L.append(build("The body of the {a1:np} {a2:any} was "+h+tail_en, tail_ru%("тело {a1:gen} {a2} "+one)))
            L.append(build("The bodies of {l:tr} were "+h+tail_en, tail_ru%("тела ({l}) "+many)))
            L.append(build("The body of {a:any} was "+h+tail_en, tail_ru%("тело ({a}) "+one)))
# the persons of such a list, each in the nominative: "the dwarf A, the dwarf B and the dwarf C" -> «дварф A, дварф B и
# дварф C» (literal "the " first: no free-slot catch-all)
LAST.append(build("the {a1:np} {a2:any}, {r:tr}","{a1:nom} {a2}, {r}"))
LAST.append(build("the {a1:np} {a2:any} and the {b1:np} {b2:any}","{a1:nom} {a2} и {b1:nom} {b2}"))
# roads and bridges built as a part of a road (0x16fdbd8 " connecting ", 0x16fdc20 " as a part of "): the
# connected sites with "между"
for en,ru in (("finished the construction of","завершение строительства"),("constructed","возведение"),("rebuilt","восстановление")):
    LAST.append(build("{1:any} %s {2:any} as a part of {3:any} connecting {4:any} and {5:any}."%en,"{1}: %s {2:gen} в составе {3:gen} между {4:ins} и {5:ins}."%ru))
    LAST.append(build("{1:any} %s {2:any} as a part of {3:any}."%en,"{1}: %s {2:gen} в составе {3:gen}."%ru))
    LAST.append(build("{1:any} %s {2:any} connecting {3:any} and {4:any}."%en,"{1}: %s {2:gen} между {3:ins} и {4:ins}."%ru))
# --- entities and sites
for en,ru in (("defeated","{1}: победа над {2}."),("conquered","{1}: завоевание {2}."),("destroyed","{1}: разрушение {2}."),("razed","{1}: сравнивание с землёй {2}."),("plundered","{1}: разграбление {2}."),("reclaimed","{1}: возвращение себе {2}."),("attacked","{1}: нападение на {2}."),
 ("abandoned","{1}: оставление {2}."),("rebuilt","{1}: восстановление {2}."),("replaced","{1}: замена {2}."),("finished the construction of","{1}: завершение строительства {2}."),("rejected an offer of peace from","{1}: отклонено предложение мира от {2}."),("refused an offer of peace from","{1}: отказ от предложения мира от {2}."),("accepted a peace offer from","{1}: принято предложение мира от {2}."),("toppled the government of","{1}: свержение власти в {2}."),("destroyed the settlement of","{1}: разрушение поселения {2}.")):
    # H7: the longer forms first (the short one's last slot took "X in/at Y" whole)
    LAST.append(build("{1:any} %s {2:any} in {3:any}."%en,ru[:-1]+" в {3}."))
    LAST.append(build("{1:any} %s {2:any} at {3:any}."%en,ru[:-1]+" в {3}."))
    LAST.append(build("{1:any} %s {2:any}."%en,ru))
LAST.append("{1:any} was destroyed.\t{1}: разрушено.")
LAST.append("{1:any} founded {2:any}.	{1}: основание {2}.")  # after the person forms: a free slot takes anything
LAST.append("{1:any} was founded.\t{1}: основано.")
LAST.append("{1:any} and {2:any} became embroiled in a dispute over {3:any}.\t{1} и {2}: спор из-за {3}.")
LAST.append("{1:any} and {2:any} formed an alliance.\t{1} и {2}: союз.")
for plural,pru in (("several","несколько {p:gen}"),):
    LAST.append(build("several {p:np} from {a:any} joined with {b:any} at {c:any}.","Несколько {p:gen} из {a} присоединились к {b} в {c}."))
    LAST.append(build("several {p:np} from {a:any} joined with {b:any}.","Несколько {p:gen} из {a} присоединились к {b}."))
for a_ in ("a","an"):
    LAST.append(build(a_+" lone {p:np} from {a:any} joined with {b:any} at {c:any}.","{p:nom,cap} из {a} {p?присоединился|присоединилась|присоединилось|присоединились} к {b} в {c}."))
ev("<S> founded {a:any}.","[основал] {a:acc}.",None)
ev("<S> constructed {a:any} for {c:any}.","{Sag:возвёл|возвела|возвело|возвели} {a} для {c}.","{S}: возведение {a} для {c}.")
ev("<S> constructed {a:any}.","{Sag:возвёл|возвела|возвело|возвели} {a}.","{S}: возведение {a}.")
ev("<S> tamed the {p:np} of {a:any}.","[приручил] {p:acc} из {a}.","{S}: приручение ({p:gen}) из {a}.")
# a sentence inside a date prefix starts with a lowercase 'the': species patterns get that form too, so the
# free-slot patterns below never take it

FIRST=[]  # long literal events: before the short free-slot ones ("{a} left {b}" would take "X's left lower leg")
# --- part 16 (world region5 tour): events with a bare-name subject ("{a}: ..." keeps the gender out)
FIRST.append("{a:any} aided {b:any} in becoming a permanent part of the living world after pondering the ineffable subtleties of {z:@bsphere}.\t{a}: помощь {b:dat} в обретении постоянного места в мире живых после размышлений о непостижимых тонкостях сферы «{z}».")
FIRST.append("{a:any} confronted {b:any}.\t{a}: противостояние с {b:ins}.")
for vb in ("torn off", "torn out", "bitten off", "severed", "gouged out"):
    FIRST.append("{a:any}'s {p:np} was %s by {b:any}.\t{a}: потеря - {p:nom}; виновник - {b}." % vb)
    FIRST.append("{a:any}'s {p:np} were %s by {b:any}.\t{a}: потеря - {p:nom}; виновник - {b}." % vb)
FIRST.append("{a:any} began wandering {r:any}.\t{a}: начало скитаний ({r}).")
FIRST.append("{a:any} became an enemy of {e:any}.\t{a}: вражда с {e:ins}.")
FIRST.append("{n:any} received its name from {u:any} after defeating {v:any}.\t{n}: имя дано {u:ins} после победы над {v:ins}.")
for k,rk in KINDS:
    FIRST.append(build("{e:any} held %s %s of {x:any} in {s:any} as part of {f:any}."%(art(k),k),"{e}: %s «{x}» в {s} в рамках {f}."%rk))
    FIRST.append(build("{e:any} held %s %s of {x:any} in {s:any}."%(art(k),k),"{e}: %s «{x}» в {s}."%rk))
L.append('The slab reads "I am {a:any}, {b:any}, once of the Underworld. By {c:any}, I bind myself to this place.".\tНа плите написано: «Я - {a}, {b}, некогда из Преисподней. Именем {c:gen} привязываю себя к этому месту».')
L.append('The slab reads "I am {a:any}, once of the Underworld. By {c:any}, I bind myself to this place.".\tНа плите написано: «Я - {a}, некогда из Преисподней. Именем {c:gen} привязываю себя к этому месту».')
L.append("{a:any} led the attack, and the defenders were led by {b:any}.\tВо главе нападения - {a}, во главе защитников - {b}.")

# event collection names: "The Second Rampage of the dragon Etog in Lunchfissures" (flag t: a name in «» inside other sentences)
ORD=[("","",""),("First ","Первое ","первое "),("Second ","Второе ","второе "),("Third ","Третье ","третье "),("Fourth ","Четвёртое ","четвёртое "),("Fifth ","Пятое ","пятое "),("Sixth ","Шестое ","шестое "),("Seventh ","Седьмое ","седьмое "),("Eighth ","Восьмое ","восьмое "),("Ninth ","Девятое ","девятое "),("Tenth ","Десятое ","десятое ")]
for o,ro,_ in ORD:
    head=(ro or "Буйство ") if ro else "Буйство "
    rr=(ro+"буйство ") if ro else "Буйство "
    L.append(build("The %sRampage of the {t:np} {x:unit} in {s:any}"%o, rr+"{t:gen} {x:gen} в {s:prep}")+"\tt")
    L.append(build("The %sRampage of {x:unit} in {s:any}"%o, rr+"{x:gen} в {s:prep}")+"\tt")
    L.append(build("The %sRampage of {x:unit}"%o, rr+"{x:gen}")+"\tt")

# world generation progress and the age summary (exe near " was a time when ")
for adv,ra in (("still ","ещё "),("again ","снова "),("yet ","всё ещё ")):
    L.append("{a:tr} was a time when living gods and mighty beasts %sheld sway.\t{a} - время, когда живые боги и могучие звери %sвластвовали миром."%(adv,ra))
L.append(", year {1:num}\t, год {1}")
L.append("Historical events {1:num}/{2:num} completed\tИсторические события: {1}/{2}")
L.append("Check for culled historical figures {1:num}/{2:num} completed\tПроверка выбывших исторических лиц: {1}/{2}")
L.append("{a:tr} event sort {1:num}/{2:num} completed\t{a}: сортировка событий {1}/{2}")
L.append("Historical figures {1:num}/{2:num} completed\tИсторические лица: {1}/{2}")
L.append("Competing were {1:unit} and {2:unit}.\tУчастники: {1} и {2}.")
# a figure's page names one competitor of many (user's legends 2026-12-05)
L.append("There were {1:num} competitors including {2:any}.\tУчастников: {1}, в том числе {2}.")
for n in range(3, 9):
    en=", ".join("{%d:unit}"%i for i in range(1,n))+" and {%d:unit}"%n
    ru=", ".join("{%d}"%i for i in range(1,n))+" и {%d}"%n
    L.append("Competing were %s.\tУчастники: %s."%(en,ru))

LAST[:0]=FIRST

# --- part 16b (books of region5): necromancy, looting, heirlooms, event topics of books
events("<S> learned the secrets of life and death from {a:any}.","{S} {Sag:постиг|постигла|постигло|постигли} тайны жизни и смерти из {a}.","{S}: постижение тайн жизни и смерти из {a}.")
for o,rg in ORDG:
    evx("{a:any} was looted from {b:any} by <O> during The %sPillaging of {s:any}."%o,"{a}: похищено из {b}; грабитель - {O:nom}, во время %sразграбления {s:gen}."%rg,"{a}: похищено из {b}; грабитель - {x}, во время %sразграбления {s:gen}."%rg)
# the looter won a fight first (world region5: "... by the cyclops X after defeating the dwarf Y.")
evx("{a:any} was looted from {b:any} by <O> after defeating <Q>.","{a}: похищено из {b}; грабитель - {O:nom}, после победы над {Q:ins}.",second=True)
evx("{a:any} was looted from {b:any} by <O> during {c:any}.","{a}: похищено из {b}; грабитель - {O:nom}, во время {c}.","{a}: похищено из {b}; грабитель - {x}, во время {c}.")
evx("{a:any} was looted from {b:any} by <O>.","{a}: похищено из {b}; грабитель - {O:nom}.","{a}: похищено из {b}; грабитель - {x}.")
L.append('The slab reads "{x:tr}".\tНа плите написано: «{x}».')
L.append('The secrets of life and death\tТайны жизни и смерти')
# event topics of books ("It concerns <event>."): noun phrases in the nominative
L.append(build("the start as a {p:np} of {u:unit} in {s:any} in {y:num}","начало пути {p:gen}: {u} в {s:prep} в {y} году"))
L.append(build("the start as a {p:np} of {u:unit}","начало пути {p:gen}: {u}"))
L.append(build("the start as an {p:np} of {u:unit} in {s:any} in {y:num}","начало пути {p:gen}: {u} в {s:prep} в {y} году"))
L.append(build("{u:unit}'s attack on {v:unit}","нападение {u:gen} на {v:acc}"))
L.append(build("{u:unit}'s attack on {v:any}","нападение {u:gen} на {v:acc}"))

# --- part 16c: ceremonies ("The event featured storytelling, candles, a performance of X and banners."), group subjects
L.append("The event featured {x:list}.\tВ программе: {x}.")
for en,ru in (("storytelling","рассказывание историй"),("candles","свечи"),("banners","знамёна"),("flowers","цветы"),("images","изображения"),
              ("costumes","костюмы"),("acrobats","акробаты"),("incense burning","курение благовоний"),("criers in front","глашатаи впереди"),
              ("an order of precedence","порядок старшинства"),("a moving performance stage","передвижная сцена")):
    L.append(en+"\t"+ru)
for en,ru in (("a performance of","исполнение"),("a recital of","декламация"),("a telling of the story of","рассказ истории"),
              ("the carrying of","пронесение"),("the scattering of","разбрасывание"),("the giving of","вручение"),("the sacrifice of","жертвоприношение")):
    if en == "a telling of the story of":
        # an event, not a name: a translated event phrase first, so the slot never swallows the rest of a list
        L.append(build(en+" {x:tr}",ru+": {x}"))
    L.append(build(en+" {x:any}",ru+" {x:gen}"))
L.insert(1,"several groups swore to support {1:any} in war if the latter did likewise.\tнесколько групп: клятва поддержать {1} в войне при взаимности.")

L.append("{1:num} events	событий: {1}")
L.append("1 event	1 событие")

# --- part 16d (user's world "Плоскость знамений"): expeditions, identities, conquests, mortality, religions
FIRST2=[]
FIRST2.append("{e:any} of The {f:any} launched an expedition to reclaim {s:any}.\t{e} ({f}): поход за возвращение {s:gen}.")
FIRST2.append("{e:any} launched an expedition to reclaim {s:any}.\t{e}: поход за возвращение {s:gen}.")
FIRST2.append('{a:any} assumed the identity "{i:any}".\t{a}: новый облик - «{i}».')
for sep in ("  ", " "):
    FIRST2.append("{x:any} defeated {y:any} and took over {s:any}."+sep+"The new government was called {g:any}.\t{x}: победа над {y:ins}, захват {s:gen}. Новое правление: {g}.")
    FIRST2.append("{x:any} defeated {y:any} and placed {u:any} in charge of {s:any}."+sep+"The new government was called {g:any}.\t{x}: победа над {y:ins}; во главе {s:gen} поставлен(а) {u}. Новое правление: {g}.")
FIRST2.append("{x:any} defeated {y:any} and took over {s:any}.\t{x}: победа над {y:ins}, захват {s:gen}.")
FIRST2.append("{x:any} defeated {y:any} and placed {u:any} in charge of {s:any}.\t{x}: победа над {y:ins}; во главе {s:gen} поставлен(а) {u}.")
for pos in ("his","her","its"):
    for en,ru in (("unable to face any possible judgment and the afterlife","не в силах предстать перед возможным судом и загробной жизнью"),
                  ("being too vain to give in to death","из тщеславия, не желая сдаваться смерти"),
                  ("{r:any}","{r}")):
        FIRST2.append("{a:any} became obsessed with %s own mortality and sought to extend %s life by any means %s.\t{a}: одержимость собственной смертностью и поиск способа продлить жизнь любой ценой (%s)."%(pos,pos,en,ru))
FIRST2.append("{r:any} formed in {s:any}.\t{r}: образование в {s:prep}.")
LAST[:0]=FIRST2
for g,rg in (("god","бог"),("goddess","богиня"),("deity","божество")):
    L.append(build("{r:any} was a {p:np} religion of {w:any} centered around the worship of {d:any}, a {q:np} %s of {z:@bsphere+}."%g,"{r} - религия ({p:nom}) мира {w}; в центре культа - {d}, %s ({q:nom}) сфер: {z}."%rg))
L.append(build("{r:any} was a {p:np} religion of {w:any} centered around the worship of various beings.","{r} - религия ({p:nom}) мира {w}, посвящённая почитанию разных существ."))

# Circumstances: the exe's reason/circumstance table (func 0xb72380) is appended to many history events ("... visited
# Routsparkles to gather information.", "... authored by X in Y after a nightmare."); a free slot before it would
# swallow it as part of a name. These go first: the sentence before the circumstance is translated as a whole.
CIRC = {
 "for an insurrection": "ради восстания", "to adventure": "ради приключений", "as a guide": "в качестве проводника",
 "in order to be rescued": "ради спасения", "due to their cosmic similarity": "из-за их космического сходства",
 "in order to maintain balance in the universe": "чтобы сохранить равновесие во вселенной",
 "to create a monument to the boundaries between realities": "чтобы воздвигнуть памятник границам между реальностями",
 "to sow the seeds of chaos therein": "чтобы посеять там семена хаоса",
 "to provide opportunities for courage to rise": "чтобы дать мужеству случай проявиться",
 "that more might die": "чтобы гибло больше", "that all should gaze upon a truly gruesome visage": "чтобы все узрели поистине жуткий лик",
 "because it was destined": "ибо так было суждено",
 "that great fortresses might be raised and tested in siege": "чтобы великие крепости возводились и испытывались осадой",
 "on a whim": "по прихоти", "that it might bathe in misery forever": "чтобы вечно купаться в страданиях",
 "that more might be murdered": "чтобы убийств стало больше", "in order to make nightmares reality": "чтобы сделать кошмары явью",
 "in order to make thralls of everyone": "чтобы сделать всех рабами", "in order that acts of torture be perpetrated": "чтобы творились пытки",
 "to provide opportunities for acts of valor to be performed": "чтобы дать случай для доблестных подвигов",
 "that war might rage forever": "чтобы война бушевала вечно", "in order to find a relative": "чтобы найти родственника",
 "to offer condolences": "чтобы выразить соболезнования", "in order to be brought to safety": "чтобы оказаться в безопасности",
 "to help with a rescue": "чтобы помочь в спасении", "due to insufficient work": "из-за нехватки работы",
 "to request work": "чтобы попросить работу", "that weapons be made": "чтобы изготовили оружие",
 "to vent at a priest": "чтобы излить гнев священнику", "to cry on a priest": "чтобы выплакаться священнику",
 "to vent at somebody in charge": "чтобы излить гнев начальству", "to cry on somebody in charge": "чтобы выплакаться начальству",
 "as the goal was not reached": "так как цель не была достигнута",
 "as insufficient progress was made toward the goal": "так как продвижение к цели было недостаточным",
 "after going the wrong direction": "свернув не туда", "after arriving at the location": "по прибытии на место",
 "as the relevant government was no longer in control": "так как прежняя власть утратила контроль",
 "after leaving the site": "после ухода с места", "after being reunited with a loved one": "после воссоединения с близким",
 "after a violent disagreement": "после жестокой ссоры", "after adoption": "после усыновления",
 "after invocation of the true name": "после призыва истинным именем", "in order to eradicate beasts": "чтобы истреблять чудовищ",
 "in order to entertain people": "чтобы развлекать людей", "in order to make a living as a warrior": "чтобы зарабатывать на жизнь воинским делом",
 "in order to study": "чтобы учиться", "in order to flee": "чтобы бежать",
 "after being exiled following a criminal conviction": "после изгнания по приговору суда",
 "in order to pursue scholarship": "чтобы заниматься наукой", "in order to be with the master": "чтобы быть рядом с наставником",
 "in order to become a citizen": "чтобы стать гражданином", "in order to continue working alone": "чтобы и дальше работать в одиночку",
 "due to jealousy": "из ревности", "due to a lack of performances": "из-за нехватки выступлений",
 "after being prevented from leaving": "после запрета уйти", "out of curiosity": "из любопытства",
 "to fill a role as a mercenary": "чтобы служить наёмником", "to fill a role as a performer": "чтобы выступать артистом",
 "to fill a role as a scholar": "чтобы служить учёным", "in order to drink": "чтобы выпить",
 "in order to admire architecture": "чтобы полюбоваться архитектурой", "in order to pray": "чтобы помолиться",
 "in order to relax": "чтобы отдохнуть", "to experience danger": "чтобы испытать опасность",
 "after being unable to find an artifact": "не сумев найти артефакт", "after failing to create an artifact": "после неудачной попытки создать артефакт",
 "due to lack of sleep": "из-за недосыпа", "after being trapped in a cage": "после заточения в клетке",
 "after a great deal of stress": "после сильного стресса", "after being unable to leave a location": "не сумев покинуть место",
 "due to envy of those that live on": "из зависти к живущим",
 "due to panic about what happens after death": "в страхе перед тем, что ждёт после смерти",
 "due to fear of death": "из страха смерти", "unable to face any possible judgment and the afterlife": "не в силах встретить суд и загробную жизнь",
 "being too proud to give in to death": "из гордости, не желая уступать смерти", "being too vain to give in to death": "из тщеславия, не желая уступать смерти",
 "having ambitions for which death was only a small obstacle": "с замыслами, для которых смерть лишь малая преграда",
 "due to fear of persecution": "из страха преследований", "as part of a trade negotiation": "в ходе торговых переговоров",
 "in order to cement the bonds of friendship": "чтобы скрепить узы дружбы", "as a symbol of everlasting peace": "в знак вечного мира",
 "on a pilgrimage": "в паломничестве", "to gather information": "чтобы собрать сведения", "in order to find sanctuary": "чтобы найти убежище",
 "due to a lack of funds": "из-за нехватки средств", "after taking heavy losses in battle": "после тяжёлых потерь в бою",
 "after a dream": "после сна", "after a nightmare": "после кошмара",
 "as the item was a favorite possession": "так как предмет был любимой вещью", "by preserving a part of the body": "сохранив часть тела",
 "after preying on the blood of civilized creatures": "после охоты на кровь разумных существ",
 "being unnaturally ageless": "из-за неестественной вечной молодости",
 "after accepting bribes in exchange for leniency": "после взяток за снисхождение", "after embezzling funds": "после растраты средств",
 "after receiving a cut of corruptly-obtained funds": "после получения доли нечестных денег", "from afar": "издалека",
 "during an infiltration mission": "во время тайного проникновения",
 # with a slot ("during {x}", "after {x}", "after defeating {x}" stay with the event patterns that already read them)
 "after pondering the ineffable subtleties of {x:@bsphere}": "поразмыслив над невыразимыми тонкостями сферы «{x}»",
 "in order to glorify {x:any}": "во славу {x:gen}", "in order to sanctify {x:any}": "чтобы почтить {x:acc}",
 "as an heirloom of the {x:any} family": "как реликвия рода {x:gen}",
 "as an heirloom of the {x:any} family after the death of {y:any}": "как реликвия рода {x:gen} после смерти {y:gen}",
 "as a symbol of authority within {x:any}": "как символ власти в {x:prep}", "to smooth the operation of {x:any}": "чтобы облегчить работу {x:gen}",
 "due to a belief in {x:@belief}": "из убеждения ({x})", "due to a shared interest in {x:tr}": "из общего интереса ({x})",
 "after the death of {x:any}": "после смерти {x:gen}", "after praying to {x:any}": "после молитвы {x:dat}",
 "after praying to {x:any} in a dedicated temple": "после молитвы {x:dat} в освящённом храме",
 "after performing the rites of {x:any} in a dedicated temple": "после обрядов {x:gen} в освящённом храме",
 "after incompletely performing the rites of {x:any} in an improperly dedicated temple": "после неполных обрядов {x:gen} в неправильно освящённом храме",
 "after incompletely performing the rites of {x:any} in an undedicated temple": "после неполных обрядов {x:gen} в неосвящённом храме",
 "after dreaming of {x:any}": "после сна о {x:prep}", "after abducting {x:any}": "после похищения {x:gen}",
 "after murdering {x:any}": "после убийства {x:gen}", "after acquiring {x:any}": "после приобретения {x:gen}",
 "after finding {x:any}": "после находки: {x}", "after a scholarly lecture in {x:any}": "после научной лекции в {x:prep}",
 "after a performance in {x:any}": "после выступления в {x:prep}",
}
CIRC_ROWS = []
for _en, _ru in sorted(CIRC.items(), key=lambda r: -len(r[0])):  # the longer form first ("... family after the death of")
    CIRC_ROWS.append(build("{s:tr} " + _en + ".", "{s}, " + _ru + "."))
# L6: an event can carry a circumstance and a reason (two calls of 0xb72380, joined by a space): "X received its name
# in S from Y in order to sanctify Z as the item was a favorite possession." The plain ones form table @circ; the chained
# rows go first, else a one-clause row with a final slot ("in order to sanctify {x}.") takes the second clause into {x}.
TABLES = []  # dict rows of named tables -> data/m1/t_legends.tsv (tables load from dict files only)
CHAIN = []
for _en, _ru in CIRC.items():
    if "{" not in _en:
        TABLES.append("@circ:%s\t%s\t\t\tcircumstance/reason clause (exe 0xb72380)" % (_en, _ru))
# every row carries one clause as a literal: the matcher's literal prefilter then skips it on other sentences (a row
# of two table slots, "{s:tr} {c:@circ} {d:@circ}.", has only " " and "." and ran on every sentence, past 250 ms)
for _en, _ru in sorted(CIRC.items(), key=lambda r: -len(r[0])):
    CHAIN.append(build("{s:tr} " + _en + " {d:@circ}.", "{s}, " + _ru + ", {d}."))
    if "{" in _en:
        CHAIN.append(build("{s:tr} {c:@circ} " + _en + ".", "{s}, {c}, " + _ru + "."))
CIRC_ROWS[:0] = CHAIN
# L6: naming an artifact (exe 0xba19b0): "<A> received its name[ in <S>][ from <O>]" + circumstance (rows above)
for _in, _rin in ((" in {b:any}", " в {b:prep}"), ("", "")):
    evx("{a:any} received its name%s from <O> after defeating {v:any}." % _in, "{a}: имя получено%s от {O:gen} после победы над {v:ins}." % _rin, "{a}: имя получено%s от {x:gen} после победы над {v:ins}." % _rin)
evx("{a:any} received its name in {b:any} from <O>.", "{a}: имя получено в {b:prep} от {O:gen}.", "{a}: имя получено в {b:prep} от {x:gen}.")
evx("{a:any} received its name from <O>.", "{a}: имя получено от {O:gen}.", "{a}: имя получено от {x:gen}.")
LAST.append("{a:any} received its name in {b:any}.\t{a}: имя получено в {b:prep}.")
LAST.append("{a:any} received its name.\t{a}: имя получено.")

# L6: convictions (exe 0xb95720, pieces in code order): "In <date>, [after being recognized and arrested[ by <E>], |
# due to ongoing surveillance ..., ]<S>[ confessed and] was [wrongfully ]convicted of <crime> | as a go-between in a
# conspiracy to commit <crime>[ by <E>][ and the corrupt <J>][ after <X> fooled <Y> with fabricated evidence]
# [ through the machinations of | at the behest of <H>]<punishment>." Punishment: " and sentenced to death", or in
# this order [ and sentenced to N hammerstroke(s)][ and beaten][ and exiled | and would have been imprisoned but for
# lack of accommodations | and imprisoned for a term of <term>]. The tail after the court is one tr slot (rows below
# are fragments "and ..."), so the head rows stay few. Then "<S> implicated A, B, and C during interrogation[ but did
# not reveal everything]." or "<S> revealed nothing during interrogation." (a sentence of its own).
CRIMES = [  # en, accusative after «за», genitive after «ради» (justice screen words of the dictionary)
    ("production order violation", "нарушение производственного приказа", "нарушения производственного приказа"),
    ("export prohibition violation", "нарушение запрета на вывоз", "нарушения запрета на вывоз"),
    ("job order violation", "нарушение рабочего приказа", "нарушения рабочего приказа"),
    ("conspiracy to slow labor", "сговор с целью замедлить работу", "сговора с целью замедлить работу"),
    ("attempted murder", "покушение на убийство", "покушения на убийство"), ("murder", "убийство", "убийства"),
    ("disorderly conduct", "нарушение порядка", "нарушения порядка"),
    ("building destruction", "разрушение здания", "разрушения здания"), ("vandalism", "вандализм", "вандализма"),
    ("attempted kidnapping", "попытку похищения", "попытки похищения"), ("kidnapping", "похищение", "похищения"),
    ("attempted theft", "попытку кражи", "попытки кражи"), ("theft", "кражу", "кражи"), ("robbery", "грабёж", "грабежа"),
    ("blood-drinking", "кровопийство", "кровопийства"), ("embezzlement", "растрату", "растраты"),
    ("treason", "измену", "измены"), ("espionage", "шпионаж", "шпионажа"), ("bribery", "подкуп", "подкупа")]
for _en, _acc, _gen in CRIMES:
    TABLES.append("@crime:%s\t%s\t\t\tcrime after 'convicted of' (exe 0xb95720)" % (_en, _acc))
    TABLES.append("@crimeg:%s\t%s\t\t\tcrime after 'a conspiracy to commit' (exe 0xb95720)" % (_en, _gen))
# the term (exe 0x547840 spells numbers below 20 in words, larger ones too: "twenty-one")
_EN_N = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_RU_N = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
_EN_T = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_RU_T = "двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
def _words(n):
    if n < 20: return _EN_N[n], _RU_N[n]
    t, u = divmod(n, 10)
    return _EN_T[t - 2] + ("-" + _EN_N[u] if u else ""), _RU_T[t - 2] + (" " + _RU_N[u] if u else "")
def _plural(n, one, few, many):
    return one if n % 10 == 1 and n % 100 != 11 else few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many
TERMS = [("one month", "один месяц"), ("one year", "один год")]
for n in range(2, 12):
    e, r = _words(n); TERMS.append(("%s months" % e, "%s %s" % (r, _plural(n, "месяц", "месяца", "месяцев"))))
for n in range(2, 100):
    e, r = _words(n)
    TERMS.append(("%s years" % e, "%s %s" % (r, _plural(n, "год", "года", "лет"))))
    TERMS.append(("more than %s years" % e, "%s %s с лишним" % (r, _plural(n, "год", "года", "лет"))))
for _e, _r in TERMS:
    TABLES.append("@term:%s\t%s\t\t\tprison term (exe 0xb95720)" % (_e, _r))
# punishment fragments after " and " (a tr slot of the head rows: "... by <E> and {p:tr}.")
PUN_X = [("", None), ("exiled", "изгнание"),
         ("would have been imprisoned but for lack of accommodations", "заключение (в тюрьме не нашлось места)"),
         ("imprisoned for a term of {t:@term}", "заключение на {t}")]
PUN = [("sentenced to death", ["смертная казнь"])]
for he, hr in (("", None), ("sentenced to 1 hammerstroke", "1 удар молотом"), ("sentenced to one hammerstroke", "1 удар молотом"),
               ("sentenced to {n:num} hammerstrokes", "удары молотом: {n}")):
    for be, br in (("", None), ("beaten", "избиение")):
        for xe, xr in PUN_X:
            parts = [(e, r) for e, r in ((he, hr), (be, br), (xe, xr)) if e]
            if parts: PUN.append((" and ".join(e for e, _ in parts), [r for _, r in parts]))
for pe_, pr in PUN:
    L.append(build(pe_, "наказание: " + ", ".join(pr)))
    # the corrupt judge follows the court with " and " too ("by <E> and the corrupt <J> and sentenced to death")
    L.append(build("the corrupt {j:any} and " + pe_, "продажный судья: {j}; наказание: " + ", ".join(pr)))
L.append(build("the corrupt {j:any}", "продажный судья: {j}"))
# the head: few rows with a person subject (agreement); the rest after "convicted " is one tr slot (fragments below)
# the longer form first: "<S> was convicted" would take "X confessed and" into the name slot
for ce, cv in ((" confessed and", "признал вину и |признала вину и |признало вину и |признали вину и "), ("", "")):
    for we, wr in (("", ""), ("wrongfully ", "несправедливо ")):
        pre = cv.split("|") if cv else [""] * 4
        agree = "|".join(pre[i] + w + wr + x for i, (w, x) in enumerate((("был ", "осуждён"), ("была ", "осуждена"), ("было ", "осуждено"), ("были ", "осуждены"))))
        _n = len(L)
        ev("<S>%s was %sconvicted {k:tr}." % (ce, we), "{Sag:%s} {k}." % agree)
        # the same sentence after a date or an opener starts with a lowercase "the" (an exact row: the any-case pass
        # over a long sentence runs out of the 250 ms)
        for _l in L[_n:]:
            _e, _r = _l.split("	")
            L.append("t" + _e[1:] + "	" + _r.replace("{1:nom,cap}", "{1:nom}", 1).replace("Супруг", "супруг", 1))
MID = [(" after {f:any} fooled {g:any} with fabricated evidence", "; ложные улики: {f} обманул(а) {g:acc}"),
       (" through the machinations of {h:any}", "; происками {h:gen}"), (" at the behest of {h:any}", "; по указке {h:gen}"),
       ("", "")]  # the plain court last: its free slot would take the rest
for ke, kr in (("of {c:@crime}", "за {c}"), ("as a go-between in a conspiracy to commit {c:@crimeg}", "как посредник в сговоре ради {c}")):
    for be, br in ((" by {e:any}", " (суд: {e})"), ("", "")):
        for me, mr in MID:
            for te, tr_ in ((" and {p:tr}", "; {p}"), ("", "")):
                L.append(build(ke + be + me + te, kr + br + mr + tr_))
# the arrest and surveillance openers come after the date and before the subject: a prefix row around a tr slot
L6F = []
L6F.append("after being recognized and arrested by {a:any}, {x:tr}\tпосле опознания и ареста ({a}) {x}")
L6F.append("after being recognized and arrested, {x:tr}\tпосле опознания и ареста {x}")
L6F.append("due to ongoing surveillance as the plot unfolded, {x:tr}\tблагодаря слежке по ходу заговора {x}")
L6F.append("due to ongoing surveillance on {w:list} as the plot unfolded, {x:tr}\tблагодаря слежке ({w}) по ходу заговора {x}")
for _e, _r in (("the contact", "связной"), ("a coconspirator,", "сообщник"), ("the target", "цель")):
    L.append(build(_e + " {a:any}", _r + " {a}"))
for _l in L6F:
    _e, _r = _l.split("	")
    for pe, pr in DATES: CIRC_ROWS.insert(0, build(pe + _e, pr + _r))
# interrogation: a sentence of its own after the conviction (no date, so a person subject, not a free slot)
# the people named: each an any slot (a person phrase translates there, not as a list item); four at most, the
# longest list first
for _le, _lr in (("{a:any}, {b:any}, {c:any}, and {d:any}", "{a}, {b}, {c} и {d}"), ("{a:any}, {b:any}, and {c:any}", "{a}, {b} и {c}"),
                 ("{a:any} and {b:any}", "{a} и {b}"), ("{a:any}", "{a}")):
    ev("<S> implicated %s during interrogation but did not reveal everything." % _le, "на допросе [назвал] сообщников: %s, но [раскрыл] не всё." % _lr)
    ev("<S> implicated %s during interrogation." % _le, "на допросе [назвал] сообщников: %s." % _lr)
ev("<S> revealed nothing during interrogation.", "ничего не [раскрыл] на допросе.")

# ===================== H7: event functions whose sentences no corpus held (tools/sample_legevents.py) =================
# Shapes from the literal order of each exe function (work/h7_fstrings.txt). Person subjects through ev() (agreement),
# entity/site subjects as "{1}: <noun phrase>" rows in H7F (free first slot: they go before the short LAST rows).
H7F = []
H7_L0 = len(L)  # the person rows go first: older short rows ("<S> abducted <O>.") took the longer sentences whole
def f4(p):  # passive participle in 4 forms: выжжен -> выжжена/выжжено/выжжены, сожжён -> сожжена
    s = p[:-2] + "ен" if p.endswith("ён") else p
    return "|".join([p, s + "а", s + "о", s + "ы"])
# --- relationships (0xb796a0)
PAIR = [("became childhood friends", "стали друзьями детства"),
        ("cemented a bond of friendship amidst the horror of combat", "скрепили дружбу среди ужасов битвы"),
        ("became lovers", "стали любовниками"), ("broke up", "расстались"),
        ("developed an athletic rivalry", "стали соперниками в атлетике"), ("developed a business rivalry", "стали деловыми соперниками"),
        ("became friends due to a shared scholarly interest", "подружились на почве общего интереса к науке"),
        ("became friends due to a shared artistic interest", "подружились на почве общего интереса к искусству"),
        ("become friends over a shared love of athletics", "подружились на почве общей любви к атлетике"),
        ("became friends", "подружились")]
for en, ru in PAIR:
    ev("<S> and <O> %s." % en, "{S} и {O:nom} %s." % ru, "{S} и {O:nom} %s." % ru)
for tail, rtail in ((" due to religious persecution", " из-за религиозных преследований"), (" due to persecution", " из-за преследований"), ("", "")):
    ev("<S> held a deep hatred of <O>%s." % tail, "[питал] глубокую ненависть к {O:dat}%s." % rtail, "{S}: глубокая ненависть к {O:dat}%s." % rtail)
ev("<S> formed a grudge against <O> over the latter's romantic relationship.", "[затаил] обиду на {O:acc} из-за {Oag:его|её|его|их} романтических отношений.", "{S}: обида на {O:acc} из-за {Oag:его|её|его|их} романтических отношений.")
ev("<S> formed a grudge against <O>.", "[затаил] обиду на {O:acc}.", "{S}: обида на {O:acc}.")
ev("<S> became infatuated with <O>.", "[увлёкся|увлеклась|увлеклось|увлеклись] {O:ins}.", "{S}: увлечение {O:ins}.")
ev("<S> was bent toward supernatural vengeance upon <O>.", "{Sag:был одержим|была одержима|было одержимо|были одержимы} сверхъестественной местью {O:dat}.", "{S}: одержимость сверхъестественной местью {O:dat}.")
ev("<S> recognized <O> as a capable and connected lieutenant with more autonomy to act on plots in the web of intrigue.", "[признал] в {O:prep} способного помощника со связями и [дал] {Oag:ему|ей|ему|им} больше свободы в паутине интриг.", "{S}: {O:nom} - способный помощник со связями и большей свободой в паутине интриг.")
# --- masterpieces (0xb7a080, 0xb7a2fe, 0xb7a9e0, 0xb7b3a0; lost: 0xb7b5b0 with the item phrase of 0xb7ba90/0xb7caf0)
MASTER = "мастерски выполненн{b?ый|ую|ое|ые} {b:acc}"
MP = [("constructed a masterful {b:np}", "{Sag:возвёл|возвела|возвело|возвели} " + MASTER), ("created a masterful engraving", "[создал] мастерскую гравюру"),
      ("created a masterful {b:np}", "[создал] " + MASTER)]
for ar in ("a", "an"):
    for en, ru in (("added a masterful image", "[украсил] {b:acc} мастерским изображением"), ("added a masterful covering", "[снабдил] {b:acc} мастерским покрытием"),
                   ("added masterful rings", "[украсил] {b:acc} мастерскими кольцами"), ("added masterful bands", "[украсил] {b:acc} мастерскими ободками"),
                   ("added masterful spikes", "[снабдил] {b:acc} мастерскими шипами"), ("added a masterful chain", "[снабдил] {b:acc} мастерской цепью"),
                   ("added a masterful rope", "[снабдил] {b:acc} мастерской верёвкой"), ("added masterful rollers", "[снабдил] {b:acc} мастерскими валиками"),
                   ("added a masterful handle", "[снабдил] {b:acc} мастерской рукоятью"), ("added masterful thread", "[украсил] {b:acc} мастерской нитью"),
                   ("added masterful cloth", "[украсил] {b:acc} мастерской тканью"), ("wove a masterful sewn image", "[вышил] мастерское изображение на {b:prep}"),
                   ("created a masterful illustration", "[создал] мастерскую иллюстрацию для {b:gen}"), ("created a masterful image set", "[создал] мастерский набор изображений для {b:gen}"),
                   ("attached a masterful instrument piece", "[прикрепил] мастерскую деталь инструмента к {b:dat}"),
                   ("added masterful coloration", "[украсил] {b:acc} мастерской раскраской"), ("made a masterful improvement", "[мастерски улучшил] {b:acc}")):
        MP.append(("%s to %s {b:np}" % (en, ar), ru))
for en, ru in MP:
    ev("<S> %s for {e:any} at {s:any}." % en, "%s для {e} в {s:prep}." % ru)
    ev("<S> %s for {e:any}." % en, "%s для {e}." % ru)
ev("<S> destroyed the masterful engraving created by <O> for {e:any} at {s:any}.", "[уничтожил] мастерскую гравюру, созданную {O:ins} для {e} в {s:prep}.")
ev("<S> destroyed the masterful {b:np} created by <O> for {e:any} at {s:any}.", "[уничтожил] " + MASTER + ", созданн{b?ый|ую|ое|ые} {O:ins} для {e} в {s:prep}.")
ev("<S> destroyed a masterpiece.", "[уничтожил] шедевр.", "{S}: уничтожение шедевра.")
HOWD = [(" by melting", " переплавкой"), (" by magma", " магмой"), (" during fortification carving", " при прорезании бойниц"), (" during mining", " при горных работах"),
        (" by falling debris", " падающими обломками"), (" by growing vegetation", " разросшимися растениями"), ("", "")]
for oe, oru, _ in forms("o"):
    for he, hr in HOWD + [(" by " + qe, " " + qru("ins")) for qe, qru, _ in forms("q")]:
        L.append(build("The masterful {b:np} created by %s for {e:any} at {s:any} was destroyed%s." % (oe, he),
                       "Мастерски выполненн{b?ый|ая|ое|ые} {b:nom}, созданн{b?ый|ая|ое|ые} %s для {e} в {s:prep}, {b?был уничтожен|была уничтожена|было уничтожено|были уничтожены}%s." % (oru("ins"), hr)))
        L.append(build("The masterful engraving created by %s for {e:any} at {s:any} was destroyed%s." % (oe, he),
                       "Мастерская гравюра, созданная %s для {e} в {s:prep}, была уничтожена%s." % (oru("ins"), hr)))
# --- attacks (0xb7ceb0, 0xb7d840): the follow-up sentences are sentences of their own (the translator splits them)
ev("<S> led the attack.", "[возглавил] нападение.", "{S}: во главе нападения.")
# follow-up sentences and specific rows: undated, at the front of L (H7S); a dated free-slot copy never runs, since
# the date row's inner sentence finds the older short rows first
H7S = ["The defenders were led by {x:any}.\tВо главе защитников - {x}.",
       "{g:any} were hired as scouts by the attackers.\tНападавшие наняли разведчиками: {g}.",
       "The defenders hired {g:any} as scouts.\tЗащитники наняли разведчиками: {g}."]
# --- entities and sites (0xb7d3e0 .. 0xb82140, 0xb98e30 .. 0xb9f290)
for en, ru in (("looted treasure and seized livestock from", "разграбление сокровищ и угон скота из"), ("stole treasure and livestock from", "кража сокровищ и скота из"),
               ("looted treasure from", "разграбление сокровищ из"), ("stole treasure from", "кража сокровищ из"),
               ("seized livestock from", "угон скота из"), ("stole livestock from", "кража скота из"), ("fled", "бегство из")):
    H7F.append("{1:any} %s {2:any}.\t{1}: %s {2}." % (en, ru))
H7F.append("{1:any} defeated {2:any} and raided {3:any}.\t{1}: победа над {2}, набег на {3}.")
H7F.append("{1:any} and {2:any} abandoned their settlement of {3:any}.\t{1} и {2}: оставление своего поселения {3}.")
H7F.append("{1:any} withered.\t{1}: увядание.")
H7F.append("{1:any} moved to {2:any}.\t{1}: переезд в {2}.")
H7S.append("{1:any} became the primary criminal organization in {2:any}.\t{1}: главная преступная организация в {2}.")
H7S.append("{1:any} fully incorporated into {2:any}.\t{1}: полное вхождение в {2}.")
H7S.append("{1:any} began operating at the direction of {2:any} at {3:any} under the leadership of {4:any}.\t{1}: начало работы по указанию {2} в {3} под руководством {4:gen}.")
H7S.append("{1:any} began operating at the direction of {2:any} at {3:any}.\t{1}: начало работы по указанию {2} в {3}.")
H7S.append("{1:any}, an insurrection against {2:any}, began in {3:any}.\t{1}: в {3} началось восстание против {2}.")
H7F.append("{1:any} made contact with {2:any} at {3:any}.\t{1}: установлен контакт с {2} в {3}.")
H7F.append("{1:any} made contact with {2:any}.\t{1}: установлен контакт с {2}.")
for v_, rv in (("rejected", "отклонено"), ("accepted", "принято")):
    H7S.append("{1:any} proposed by {2:any} was %s by {3:any} at {4:any}.\t{1}: предложение {2:gen} %s ({3}) в {4}." % (v_, rv))
    H7S.append("{1:any} proposed by {2:any} was %s by {3:any}.\t{1}: предложение {2:gen} %s ({3})." % (v_, rv))
H7F.append("{1:any} accepted an offer of peace from {2:any} at {3:any}.\t{1}: принято предложение мира от {2} в {3}.")
for en, ru in (("territory", "территории"), ("water rights", "прав на воду"), ("grazing rights", "прав на выпас"), ("fishing rights", "прав на рыбную ловлю"),
               ("rights-of-way", "права прохода"), ("livestock ownership", "владения скотом")):
    TABLES.append("@dispute:%s\t%s\t\t\tdispute subject, genitive (exe 0xb9afc0)" % (en, ru))
H7S.append("{1:any} and {2:any} became embroiled in a dispute over {3:@dispute}.\t{1} и {2}: спор из-за {3}.")
for tail, rtail in ((" and suffered great hardships", " и претерпели большие лишения"), (" and were never heard from again", " и пропали без вести"), ("", "")):
    H7F.append("merchants from {1:any} visited {2:any} at {3:any}%s.\tторговцы из {1} посетили {2} в {3}%s." % (tail, rtail))
    H7F.append("Merchants from {1:any} visited {2:any} at {3:any}%s.\tТорговцы из {1} посетили {2} в {3}%s." % (tail, rtail))
H7F.append("a caravan from {1:any} delivered tribute to {2:any} at {3:any}.\tкараван из {1} доставил дань {2:dat} в {3}.")
for en, ru in (("They reported a seizure of goods.", "Они сообщили о конфискации товаров."), ("They were greatly offended by the locals.", "Местные жители сильно их оскорбили."),
               ("They reported irregularities with their goods.", "Они сообщили о недостаче товаров."), ("The trade was highly profitable.", "Торговля была очень выгодной.")):
    L.append(en + "\t" + ru)
H7S.append("{1:any} were a population within {2:any}.\t{1} - население в пределах {2}.")
H7S.append("{1:any} was waged by {2:any} on {3:any}.\t{1}: войну вели {2} против {3}.")
# --- battles (0xb84174 tactics, 0xb84a50 the clash): clauses of one sentence
PLANS = [("made an outright foolish plan", "[составил] совершенно глупый план"), ("unrolled a brilliant tactical plan", "[развернул] блестящий тактический план"),
         ("made a poor plan", "[составил] плохой план"), ("put forth a sound plan", "[предложил] разумный план"), ("blundered terribly", "[допустил] ужасную ошибку"),
         ("hatched a stunning strategy", "[придумал] ошеломляющую стратегию"), ("used poor tactics", "[применил] плохую тактику"), ("used good tactics", "[применил] хорошую тактику")]
for en, ru in PLANS:
    ev("<S> %s" % en, ru)
    ev("<S> %s." % en, ru + ".")
for fe, fr in (("The forces were arrayed, and", "Войска выстроились"), ("The forces shifted, and", "Войска пришли в движение")):
    for je, jr in ((", but", ", но"), (" but", ", но"), (", and", ", и"), (" and", ", и")):
        L.append(build(fe + " {x:tr}" + je + " {y:tr}.", fr + ": {x}" + jr + " {y}."))
    L.append(build(fe + " {x:tr}.", fr + ": {x}."))
ev("<S> outmatched <O> with a cunning plan.", "[превзошёл|превзошла|превзошло|превзошли] {O:acc} хитрым замыслом.", "{S}: победа над {O:ins} хитрым замыслом.")
ev("<S> entirely outwitted <O>.", "полностью [перехитрил] {O:acc}.", "{S}: {O:nom} полностью перехитрён.")
ev("<S> outmanuevered <O>.", "[обошёл|обошла|обошло|обошли] {O:acc} манёвром.", "{S}: {O:nom} обойдён манёвром.")
for en, ru in (("brilliantly led", "под блестящим руководством"), ("inspiringly led", "под вдохновенным руководством"), ("ably led", "под умелым руководством"),
               ("poorly led", "под неумелым руководством"), ("led", "под руководством")):
    H7F.append("{1:any}, %s by {2:any}, clashed with {3:any} in {4:any}.\t{1} %s {2:gen}: схватка с {3} в {4}." % (en, ru))
    H7F.append("{1:any}, %s by {2:any}, clashed with {3:any}.\t{1} %s {2:gen}: схватка с {3}." % (en, ru))
# --- trips (0xb85b98), fights (0xb86990)
ev("<S> could not meet with their diplomatic target as there were no suitable representatives.", "не [смог] встретиться с целью переговоров: не нашлось подходящих представителей.", "{S}: встреча с целью переговоров не состоялась, не нашлось подходящих представителей.")
ev("<S> performed horrible experiments in {a:any}.", "[проводил] ужасные опыты в {a}.", "{S}: ужасные опыты в {a}.")
ev("<S> caroused in {a:any}.", "[кутил] в {a}.", "{S}: кутёж в {a}.")
for en, ru in (("masterwork", "шедевральное"), ("exceptional", "исключительное"), ("superior quality", "превосходное"), ("finely-crafted", "прекрасно сделанное"), ("well-crafted", "хорошо сделанное")):
    ev("<S> purchased %s equipment in {a:any}." % en, "[купил] %s снаряжение в {a}." % ru, "{S}: покупка снаряжения (%s) в {a}." % ru)
for en, ru, bn in FIGHT + [("attacked", "[напал] на {O:acc}.", "нападение на {O:acc}")]:
    ev("<S> %s <O> in {a:any}." % en, ru[:-1] + " в {a}.", "{S}: " + bn + " в {a}.")
ev("<S> eventually prevailed and <O> was forced to make a hasty escape.", "в итоге [одержал] верх, и {O:nom} {Oag:был вынужден|была вынуждена|было вынуждено|были вынуждены} поспешно бежать.")
ev("<S> was forced to retreat from {a:any}.", "{Sag:был вынужден|была вынуждена|было вынуждено|были вынуждены} отступить из {a}.", "{S}: вынужденное отступление из {a}.")
# --- the dead (0xb88020 undead, 0xb88530 deaths)
for en, ru in (("a murderous ghost", "кровожадным призраком"), ("a sadistic ghost", "призраком-садистом"), ("a violent ghost", "яростным призраком"),
               ("an angry ghost", "гневным призраком"), ("a moaning spirit", "стонущим духом"), ("a howling spirit", "воющим духом"),
               ("a secretive poltergeist", "скрытным полтергейстом"), ("an energetic poltergeist", "неугомонным полтергейстом"),
               ("a troublesome poltergeist", "докучливым полтергейстом"), ("a restless haunt", "беспокойным привидением"), ("a forlorn haunt", "унылым привидением")):
    TABLES.append("@ghost:%s\t%s\t\t\tghost kind, instrumental (exe 0xb88020)" % (en, ru))
for en, ru in (("was brought back from the dead", "{Sag:был возвращён|была возвращена|было возвращено|были возвращены} из мёртвых"),
               ("was disturbed from eternal rest", "{Sag:был потревожен|была потревожена|было потревожено|были потревожены} в вечном покое")):
    for ge, gr in ((" as {g:@ghost}", ", {g}"), ("", "")):
        ev("<S> %s by <O>%s in {a:any}." % (en, ge), ru + " {O:ins}" + gr + ", в {a}.")
        ev("<S> %s by <O>%s." % (en, ge), ru + " {O:ins}" + gr + ".")
        ev("<S> %s%s in {a:any}." % (en, ge), ru + gr + ", в {a}.")
ev("<S> came back from the dead once more, this time as {g:@ghost}.", "снова [вернулся|вернулась|вернулось|вернулись] из мёртвых, на этот раз {g}.")
ev("<S> came back from the dead as {g:@ghost}.", "[вернулся|вернулась|вернулось|вернулись] из мёртвых {g}.")
ev("<S> came back from the dead.", "[вернулся|вернулась|вернулось|вернулись] из мёртвых.", "{S}: возвращение из мёртвых.")
KILL = [("burned <O> in dragon fire", "[сжёг|сожгла|сожгло|сожгли] {O:acc} драконьим огнём"), ("burned <O> to death", "[сжёг|сожгла|сожгло|сожгли] {O:acc} насмерть"),
        ("shot and killed <O> with {w:any}", "[застрелил] {O:acc} (оружие: {w})"), ("shot and killed <O>", "[застрелил] {O:acc}"),
        ("mortally wounded <O>, who bled to death", "[смертельно ранил] {O:acc}, и {Oag:тот истёк|та истекла|то истекло|те истекли} кровью"),
        ("mortally wounded <O>, who suffocated", "[смертельно ранил] {O:acc}, и {Oag:тот задохнулся|та задохнулась|то задохнулось|те задохнулись}"),
        ("hacked <O> to pieces", "[изрубил] {O:acc} на куски"), ("executed <O>", "[казнил] {O:acc}"), ("beheaded <O>", "[обезглавил] {O:acc}"),
        ("crucified <O>", "[распял] {O:acc}"), ("buried <O> alive", "[похоронил] {O:acc} заживо"), ("left <O> out in the air", "[оставил] {O:acc} на воздухе"),
        ("drowned <O>", "[утопил] {O:acc}"), ("fed <O> to beasts", "[скормил] {O:acc} зверям"), ("slaughtered <O>", "[зарезал] {O:acc}"),
        ("drained <O> of blood", "[обескровил] {O:acc}"), ("murdered <O>", "[убил] {O:acc}"),
        ("threw <O> against an obstacle, causing immediate death", "[швырнул] {O:acc} о препятствие, убив на месте"),
        ("threw <O> into a pit of spikes", "[сбросил] {O:acc} в яму с шипами"), ("scared <O> to death", "[напугал] {O:acc} до смерти")]
for en, ru in KILL:
    ev("<S> %s in {a:any}." % en, ru + " в {a}.", "{S}: убийство {O:gen} в {a}.")
    ev("<S> %s." % en, ru + ".", "{S}: убийство {O:gen}.")
DIED = [("froze to death", "замёрз насмерть|замёрзла насмерть|замёрзло насмерть|замёрзли насмерть", "смерть от холода"),
        ("starved to death", "умер от голода|умерла от голода|умерло от голода|умерли от голода", "смерть от голода"),
        ("drowned", "утонул|утонула|утонуло|утонули", "гибель от утопления"),
        ("was banished by <O>", "был изгнан|была изгнана|было изгнано|были изгнаны", "изгнание")]
for en, r4, noun in DIED:
    by = " {O:ins}" if "<O>" in en else ""
    ev("<S> %s in {a:any}." % en, "{Sag:%s}%s в {a}." % (r4, by), "{S}: %s%s в {a}." % (noun, by))
    if en != "drowned":  # "The yaks have drowned." (an announcement) would read "have" as a name
        ev("<S> %s." % en, "{Sag:%s}%s." % (r4, by), "{S}: %s%s." % (noun, by))
# body parts (0xb82f5b): "<S>'s <part> was <verb> by <X>[ as a means of torture]."
PARTV = [("burned out", "выжжен"), ("burned away", "сожжён"), ("torn off", "оторван"), ("torn out", "вырван"), ("ripped off", "сорван"),
         ("stabbed out", "выколот"), ("slashed off", "отсечён"), ("slashed out", "вырезан"), ("broken away", "отломан"), ("burned", "обожжён"),
         ("ripped", "разорван"), ("stabbed", "пробит"), ("slashed", "рассечён"), ("smashed", "раздроблен")]
for verb, p in PARTV:
    for te, tr_ in ((" as a means of torture", " (пытка)"), ("", "")):
        for s_en, s_ru, _ in SUBJ:
            for x_en, x_ru in (("{x:unit}", "{x}"), ("the {y1:np} {y2:unit}", "{y1:nom} {y2}")):
                en = s_en + "'s {b:np} was " + verb + " by " + x_en + te + "."
                L.append(build(en, "{b:nom,cap} {s1:gen} {s2}" + (" the {s3}" if "s3" in s_en else "") + " {b?" + f4(p) + "}; виновник - " + x_ru + tr_ + "."))
        for pl in ("was", "were"):
            H7F.append("{a:any}'s {p:np} %s %s by {b:any}%s.\t{a}: потеря - {p:nom}; виновник - {b}%s." % (pl, verb, te, tr_))
# --- dreams, discoveries (0xb87c60, 0xb871c0)
for pos in ("his", "her", "its"):
    ev("<S> became obsessed with %s own mortality and sought to extend %s life by any means." % (pos, pos),
       "{Sag:стал одержим|стала одержима|стало одержимо|стали одержимы} собственной смертностью и [искал] способ продлить себе жизнь любой ценой.",
       "{S}: одержимость собственной смертностью и поиск способа продлить жизнь любой ценой.")
ev("<S> came to desire to rule the world.", "[возжелал] править миром.", "{S}: желание править миром.")
ev("<S> came to desire to bathe the world in chaos.", "[возжелал] погрузить мир в хаос.", "{S}: желание погрузить мир в хаос.")
# --- people and places (0xb83e1b, 0xb8d010 .. 0xb8fd70)
ev("<S> made a journey to unknown lands.", "[отправился|отправилась|отправилось|отправились] в путешествие в неведомые земли.", "{S}: путешествие в неведомые земли.")
ev("<S> was abducted from {a:any} by <O>.", "{Sag:был похищен|была похищена|было похищено|были похищены} из {a} {O:ins}.", "{S}: похищение из {a} ({O:ins}).")
ev("<S> decided to become a {p:np}, operating around {a:any}.", "[решил] стать {p:ins}, действуя в окрестностях {a}.", None)
ev("<S> arose from {a:any}.", "[восстал] из {a}.", "{S}: восстание из {a}.")
for en, r4, noun in (("was discarded in", "был брошен|была брошена|было брошено|были брошены", "останки брошены в"),
                     ("was buried in", "был похоронен|была похоронена|было похоронено|были похоронены", "погребение в"),
                     ("was entombed in", "был погребён|была погребена|было погребено|были погребены", "погребение в гробнице в")):
    ev("<S> %s {a:any}." % en, "{Sag:%s} в {a}." % r4, "{S}: %s {a}." % noun)
MOODS = [("was taken by a fey mood", "{Sag:был охвачен|была охвачена|было охвачено|были охвачены} причудливым настроением", "причудливое настроение"),
         ("was taken by a fell mood", "{Sag:был охвачен|была охвачена|было охвачено|были охвачены} мрачным настроением", "мрачное настроение"),
         ("withdrew from society", "[отдалился|отдалилась|отдалилось|отдалились] от общества", "уход от общества"),
         ("was possessed", "{Sag:был одержим|была одержима|было одержимо|были одержимы}", "одержимость"),
         ("began to skulk and brood", "[начал] прятаться и предаваться мрачным мыслям", "затворничество и мрачные мысли"),
         ("was striken by melancholy", "{Sag:был сражён|была сражена|было сражено|были сражены} меланхолией", "меланхолия"),
         ("became crazed", "{Sag:обезумел|обезумела|обезумело|обезумели}", "безумие"),
         ("went berserk", "[впал|впала|впало|впали] в боевое безумие", "боевое безумие"),
         ("stopped responding to the outside world", "[перестал] реагировать на внешний мир", "отрешённость от внешнего мира")]
for en, ru, noun in MOODS:
    ev("<S> %s in {a:any}." % en, ru + " в {a}.", "{S}: %s в {a}." % noun)
    ev("<S> %s." % en, ru + ".", "{S}: %s." % noun)
ev("<S> departed to {a:any}.", "[отбыл] в {a}.", "{S}: отбытие в {a}.")
ev("<S> moved to study in {a:any}.", "[переехал] учиться в {a}.", "{S}: переезд для учёбы в {a}.")
ev("<S> began wandering the area around {a:any}.", "[начал] скитаться в окрестностях {a}.", "{S}: начало скитаний в окрестностях {a}.")
for en, ins, gen in HFL + [("the deceased spouse of", "{Sag:покойным супругом|покойной супругой|покойным супругом|покойными супругами}", "покойного супруга")]:
    ev(f"<S> stopped being {en} <O>.", "[перестал] быть " + ins + " {O:gen}.", "{S}: конец связи с {O:ins}.")
    ev(f"<S> ceased being {en} <O>.", "[перестал] быть " + ins + " {O:gen}.", "{S}: конец связи с {O:ins}.")
    if en == "the deceased spouse of": ev(f"<S> became {en} <O>.", "[стал] " + ins + " {O:gen}.", "{S}: связь с {O:ins}.")
ev("<S> lost faith in <O>.", "[утратил] веру в {O:acc}.", "{S}: утрата веры в {O:acc}.")
ev("<S> lost faith in {a:any}.", "[утратил] веру в {a}.", "{S}: утрата веры в {a}.")
ev("<S> was no longer imprisoned by <O>.", "больше не {Sag:был узником|была узницей|было узником|были узниками} {O:gen}.", "{S}: конец заключения у {O:gen}.")
ev("<S> was no longer imprisoned by {a:any}.", "больше не {Sag:был узником|была узницей|было узником|были узниками} {a}.", "{S}: конец заключения у {a}.")
# --- persecution, ransom, justice (0xb9362b .. 0xb96d54)
for en, ru in ((" with a thousand or more others", "вместе с тысячей и более других"), (" with five hundred or more others", "вместе с пятью сотнями и более других"),
               (" with a hundred or more others", "вместе с сотней и более других"), (" with dozens of others", "вместе с десятками других"),
               (" with many others", "вместе со многими другими"), (" with some others", "вместе с некоторыми другими")):
    ev("<S> was expelled%s." % en, "{Sag:был изгнан|была изгнана|было изгнано|были изгнаны} %s." % ru, "{S}: изгнание %s." % ru)
ev("<S> and <O> were expelled.", "{S} и {O:nom} были изгнаны.", "{S} и {O:nom} были изгнаны.")
ev("<S> ransomed <O> to {a:any}.", "[отдал] {O:acc} за выкуп: {a}.", "{S}: {O:nom} отдан(а) за выкуп ({a}).")
ev("<S> was sent to {a:any}.", "{Sag:был отправлен|была отправлена|было отправлено|были отправлены} в {a}.", "{S}: отправка в {a}.")
ev("<S> was arrested by {a:any}.", "{Sag:был арестован|была арестована|было арестовано|были арестованы} ({a}).", "{S}: арест ({a}).")
ev("<S> was recognized and arrested by {a:any}.", "{Sag:был опознан и арестован|была опознана и арестована|было опознано и арестовано|были опознаны и арестованы} ({a}).", "{S}: опознание и арест ({a}).")
ev("<S> left the service of {a:any}.", "[оставил] службу у {a}.", "{S}: уход со службы у {a}.")
ev("<S> made peace with {a:any}.", "[заключил] мир с {a}.", "{S}: мир с {a}.")
ev("<S> was brought to the justice of {a:any}.", "{Sag:был предан|была предана|было предано|были преданы} суду {a}.", "{S}: предание суду {a}.")
ev("<S> was the victor.", "[одержал] победу.", "{S}: победа.")
# --- gambling (0xb9cb30)
for en, ru in (("made a fortune", "[сколотил] состояние"), ("did well", "[преуспел]"), ("lost a fortune", "[проиграл] состояние"),
               ("did poorly", "[потерпел] неудачу"), ("broke even", "[остался|осталась|осталось|остались] при своих")):
    for de, dr in ((" and went further into debt", " и ещё глубже [залез|залезла|залезло|залезли] в долги"), (" and went into debt", " и [залез|залезла|залезло|залезли] в долги"), ("", "")):
        ev("<S> %s gambling in {a:any} at {b:any}%s." % (en, de), "%s в азартных играх в {a} ({b})%s." % (ru, dr))
        ev("<S> %s gambling in {a:any}%s." % (en, de), "%s в азартных играх в {a}%s." % (ru, dr))
# --- artifacts and written forms (0xb9f690 .. 0xba1c80)
evx("{a:any} was offered by <O>.", "{a}: преподнесено; даритель - {O:nom}.", "{a}: преподнесено; даритель - {x}.")
evx("{a:any} was destroyed by <O> in {b:any}.", "{a}: уничтожено в {b}; уничтожил - {O:nom}.", "{a}: уничтожено в {b}; уничтожил - {x}.")
evx("{a:any} was destroyed by <O>.", "{a}: уничтожено; уничтожил - {O:nom}.", "{a}: уничтожено; уничтожил - {x}.")
evx("{a:any} was recovered from {b:any} by <O>.", "{a}: возвращено из {b}; вернул - {O:nom}.", "{a}: возвращено из {b}; вернул - {x}.")
evx("{a:any} was recovered by <O> from {b:any}.", "{a}: возвращено из {b}; вернул - {O:nom}.", "{a}: возвращено из {b}; вернул - {x}.")
evx("{a:any} was confiscated from {b:any} by <O>.", "{a}: конфисковано в {b}; конфисковал - {O:nom}.", "{a}: конфисковано в {b}; конфисковал - {x}.")
ev("<S> made a copy of the original {a:any} from {b:any}.", "[сделал] копию с оригинала {a} из {b}.", "{S}: копия с оригинала {a} из {b}.")
ev("<S> acquired a copy of {a:any} from {b:any}.", "[приобрёл|приобрела|приобрело|приобрели] копию {a} у {b}.", "{S}: приобретение копии {a} у {b}.")
for en, ru in (("a poetic form", "поэтическая форма"), ("a musical form", "музыкальная форма"), ("a dance form", "танцевальная форма")):
    H7S.append("{1:any}, %s, was created by {2:any} in {3:any}.\t{1} - %s: создано в {3}; создатель - {2}." % (en, ru))
    H7S.append("{1:any}, %s, was created by {2:any}.\t{1} - %s: создано; создатель - {2}." % (en, ru))
H7S.append("{1:any}, a work, was authored by {2:any} in {3:any}.\t{1} - произведение: написано в {3}; автор - {2}.")
H7S.append("{1:any}, a work, was authored by {2:any}.\t{1} - произведение: написано; автор - {2}.")
for k, rk in (("story recital", "пересказ истории"), ("poetry recital", "декламация стихов"), ("concert", "концерт"), ("dance", "танец"), ("performance", "представление")):
    H7F.append("{e:any} held a %s in {s:any} as part of {f:any}.\t{e}: %s в {s} в рамках {f}." % (k, rk))
    H7F.append("{e:any} held a %s in {s:any}.\t{e}: %s в {s}." % (k, rk))
# --- the coup (0xb91b75): a sentence of its own after the event
for n in range(4, 0, -1):
    names = ["{%d:any}" % i for i in range(1, n + 1)]
    en = names[0] if n == 1 else ", ".join(names[:-1]) + (", and " if n > 2 else " and ") + names[-1]
    ru = ", ".join("{%d:gen}" % i for i in range(1, n))
    ru = "{1:gen}" if n == 1 else ru + " и {%d:gen}" % n
    H7S.append("The support of %s was crucial to the coup.\tПоддержка %s сыграла ключевую роль в перевороте." % (en, ru))
ev("<S> abducted <O> from {a:any}.", "[похитил] {O:acc} из {a}.", "{S}: похищение {O:gen} из {a}.")
ev("<S> refused to reveal anything and was released.", "ничего не [раскрыл] и {Sag:был освобождён|была освобождена|было освобождено|были освобождены}.", "{S}: отказ что-либо раскрыть, освобождение.")
ev("<S> masterfully wrote {w:any} in {n:any}'s {b:np} for {e:any} at {s:any}.", "[мастерски написал] {w} в {b:prep} {n:gen} для {e} в {s:prep}.")
for en, ru in (("took up residence in", "[поселился|поселилась|поселилось|поселились] в"), ("was imprisoned in", "{Sag:был заключён|была заключена|было заключено|были заключены} в"),
               ("escaped from", "[бежал|бежала|бежало|бежали] из"), ("started working at", "[начал] работать в"), ("stopped working at", "[прекратил] работу в"),
               ("moved out of", "[съехал|съехала|съехало|съехали] из"), ("started hanging out at", "[стал] проводить время в"),
               ("stopped hanging out at", "[перестал] проводить время в"), ("laired within", "[устроил] логово в")):
    # no "{a} of {b}" form: it split "The Tower of Graves of The Rough Scorpion" at the first "of"
    ev("<S> %s {a:any} in {c:any}." % en, ru + " {a} в {c}.")
ev("<S> managed to escape from <O>'s onslaught.", "{Sag:сумел|сумела|сумело|сумели} спастись от натиска {O:gen}.", "{S}: спасение от натиска {O:gen}.")
for en, ru, noun in (("independently discovered", "независимо [открыл]", "независимое открытие"), ("was the very first to discover", "первым [открыл|открыла|открыло|открыли]", "первое открытие")):
    ev("<S> %s {x:tr}." % en, ru + ": {x}.", "{S}: %s - {x}." % noun)
for en, ru in (("created", "создание"), ("constructed", "возведение")):
    H7F.append("{1:any} %s {2:any} for {3:any}.	{1}: %s {2} для {3}." % (en, ru))  # generic: dated, after the person rows
H7S = [l if l.startswith("#") else build(*l.split("	", 1)) for l in H7S]
blk = L[H7_L0:]; del L[H7_L0:]; L[1:1] = H7S + blk
LAST[:0] = H7F

# ===================== L15: persecution (exe 0xb934b0 the sentence, 0xb9362b its follow-up) and collection names ======
L15_0 = len(L)
ev("<S> persecuted {r:any} in {s:any}.", "[преследовал] {r:acc} в {s}.", "{S}: преследование {r:gen} в {s}.", ent=True)
ev("<S> persecuted {r:any} in {s:any}.", "[преследовал] {r:acc} в {s}.", None)
# the follow-up is one sentence of clauses joined by " and " / ", and ": each clause a row without its period (a tr
# slot of the sentence rows below; after "and" a clause starts lowercase: tr_slot retries it capitalized)
CL = [("A thousand or more people were expelled", "Изгнано не меньше тысячи человек"),
      ("Five hundred or more people were expelled", "Изгнано не меньше пятисот человек"),
      ("A hundred or more people were expelled", "Изгнано не меньше ста человек"),
      ("Dozens of people were expelled", "Изгнаны десятки человек"), ("Several people were expelled", "Изгнано несколько человек"),
      ("A few people were expelled", "Изгнано немного людей"), ("Somebody was expelled", "Кто-то был изгнан"),
      ("Most property was confiscated", "Большая часть имущества конфискована"),
      ("Several major structures were destroyed along with several smaller sacred sites", "Разрушено несколько крупных сооружений и несколько малых святилищ"),
      ("Several major structures were destroyed along with smaller sacred sites", "Разрушено несколько крупных сооружений и малые святилища"),
      ("Several major structures were destroyed", "Разрушено несколько крупных сооружений"),
      ("Several sacred sites were desecrated", "Осквернено несколько святилищ"), ("Some sacred sites were desecrated", "Осквернены некоторые святилища")]
for _e, _r in ((" with a thousand or more others", "вместе с тысячей и более других"), (" with five hundred or more others", "вместе с пятью сотнями и более других"),
               (" with a hundred or more others", "вместе с сотней и более других"), (" with dozens of others", "вместе с десятками других"),
               (" with many others", "вместе со многими другими"), (" with some others", "вместе с некоторыми другими"), ("", "")):
    if _e:  # the bare "X was expelled." is patterns_last's "{1:tr} was expelled."
        CL.append(("{p:any} was expelled" + _e, "{p}: изгнание " + _r))
CL += [("{p:any} and some others were expelled", "{p} и некоторые другие: изгнание"), ("{p:any} and others were expelled", "{p} и другие: изгнание"),
       ("{p:any} and {q:any} were expelled", "{p} и {q}: изгнание"), ("{p:any} and {q:any} were destroyed", "{p} и {q}: разрушены")]
L15_SLOT = []  # free-slot clauses: after the person rows of the older blocks ("The {np} {any} was expelled." agrees)
for _e, _r in CL:
    if _e.startswith("{"):
        L15_SLOT.append(build(_e + ".", _r + "."))
        continue  # no joined sentence rows: " and " would land inside its name slot (the person rows below join)
    L.append(build(_e, _r))  # the clause alone (a tr slot after "and")
    L.append(build(_e + ".", _r + "."))
    L.append(build(_e + ", {y:tr}, and {z:tr}.", _r + ", {y}, а также {z}."))
    L.append(build(_e + ", and {z:tr}.", _r + ", а также {z}."))
    L.append(build(_e + " and {z:tr}.", _r + ", {z}."))
    L.append(build(_e + ", {y:tr}.", _r + ", {y}."))
# a person expelled, then more clauses ("X was expelled with dozens of others, most property was confiscated, and ...")
for _e, _r in ((" with a thousand or more others", " вместе с тысячей и более других"), (" with five hundred or more others", " вместе с пятью сотнями и более других"),
               (" with a hundred or more others", " вместе с сотней и более других"), (" with dozens of others", " вместе с десятками других"),
               (" with many others", " вместе со многими другими"), (" with some others", " вместе с некоторыми другими"), ("", "")):
    _x = "{Sag:был изгнан|была изгнана|было изгнано|были изгнаны}" + _r
    ev("<S> was expelled%s, {y:tr}, and {z:tr}." % _e, _x + ", {y}, а также {z}.")
    ev("<S> was expelled%s, and {z:tr}." % _e, _x + ", а также {z}.")
    ev("<S> was expelled%s and {z:tr}." % _e, _x + ", {z}.")
    ev("<S> was expelled%s, {y:tr}." % _e, _x + ", {y}.")
# event collection names (exe 0xbdd660 "The " [ordinal] Pillaging|Conquest|Surrender|Destruction " of "; the persecution
# "The [ordinal ]Persecution of <religion> in <site>") as names inside sentences (flag t) and as "<name> occurred."
def _fem(o): return o.replace("третье", "третья").replace("ое", "ая")
for o, ro, rl in ORD:
    for k, rk, f in (("Pillaging", "разграбление", False), ("Conquest", "завоевание", False), ("Destruction", "разрушение", False),
                     ("Surrender", "капитуляция", True), ("Persecution", "преследование", False)):
        lo = _fem(rl) if f else rl
        tail, rtail = (" of {x:any} in {s:any}", " {x:gen} в {s:prep}") if k == "Persecution" else (" of {x:any}", " {x:gen}")
        L.append(build("The %s%s%s occurred." % (o, k, tail), "произошл%s %s%s%s." % ("а" if f else "о", lo, rk, rtail)))
        L.append(build("The %s%s%s" % (o, k, tail), (lo + rk).capitalize() + rtail) + "\tt")
blk = L[L15_0:]; del L[L15_0:]; L[1:1] = blk  # before the free-slot rows of older blocks
L.extend(L15_SLOT)

LL=[]
for l in L:
    LL.append(l)
seen=set(); out=[]
# free-slot-first patterns are tried on every text of the game: they start with a literal date, which fails at once
LD=[]
for l in LAST:
    if l.startswith("{"):
        en,ru=l.split("	",1)
        for pe,pr in DATES: LD.append(build(pe+en,pr+ru))
    else: LD.append(l)
for l in CIRC_ROWS+GEN+LL+LD+LATE:
    if re.search(r'\{[A-Za-z]',l.split('	')[0]): l=build(*l.split('	',1))
    if l not in seen: seen.add(l); out.append(l)
# Age names after the megabeasts of the time (exe pieces "Age of " / "Age of the "): The Age of Bronze Colossus and
# Swamp Titan, Age of the Dragon, Age of Dragons. Fixed ages (Age of Myth...) are dictionary rows and win first.
for the in ("The ", ""):
    for l in (the+"Age of {1:np} and {2:np}	Эпоха {1:gen} и {2:gen}", the+"Age of the {1:np}	Эпоха {1:gen}", the+"Age of {1:np}	Эпоха {1:gen}"):
        if l not in seen: seen.add(l); out.append(l)
# Rows written by hand after the generator (were appended to the .tsv only; kept here so a rerun keeps them)
HAND = 'a telling of the story of the ascension of the {1:np} {2:any} to the position of {3:np} of {4:any} in {5:num}\tрассказ о возвышении {1:gen} {2} до должности ({3:gen}) в {4} в {5} году\na telling of the story of the ascension of the consort of the {1:np} {2:any} to the position of {3:np} of {4:any} in {5:num}\tрассказ о возвышении супруга {1:gen} {2} до должности ({3:gen}) в {4} в {5} году\nthe appointment of the {1:np} {2:unit} to the position of {3:tr} of {4:any} in {5:num}\tназначение {1:gen} {2:gen} на должность «{3}» ({4}) в {5} году\nthe ascension of the {1:np} {2:unit} to the position of {3:tr} of {4:any} in {5:num} in {6:any}\tвосхождение {1:gen} {2:gen} на должность «{3}» ({4}) в {5} году в {6:prep}\nthe ascension of the {1:np} {2:unit} to the position of {3:tr} of {4:any} in {5:num}\tвосхождение {1:gen} {2:gen} на должность «{3}» ({4}) в {5} году\nthe denial of apprenticeship of the {1:np} {2:unit} under the {3:np} {4:unit} in {5:any} in the {6:@seasonof} of {7:num}\tотказ {1:dat} {2:dat} в ученичестве у {3:gen} {4:gen} в {5:prep} в {6} {7} года\nthe denial of apprenticeship of the {1:np} {2:unit} under the {3:np} {4:unit} in the {6:@seasonof} of {7:num}\tотказ {1:dat} {2:dat} в ученичестве у {3:gen} {4:gen} в {6} {7} года\nthe start as a {1:tr} of the {2:np} {3:unit} in {4:any} in {5:num}\tначало пути {2:gen} {3:gen} («{1}») в {4:prep} в {5} году\nthe start as an {1:tr} of the {2:np} {3:unit} in {4:any} in {5:num}\tначало пути {2:gen} {3:gen} («{1}») в {4:prep} в {5} году\nThe artwork relates to {1:tr}.\tПроизведение посвящено событию: {1}.\n{1:any} held the story of {2:tr} as part of {3:any}.\t{1}: представление истории - {2}, в рамках «{3}».\n{1:any} held the story of {2:tr}.\t{1}: представление истории - {2}.\n{1:any}, "{2:any}" began.\tначалась война «{2}» ({1}).\nthe {1:np} {2:unit} fooled {3:any} into believing she was "{4:any}".\t{1:nom} {2} обманула {3:acc}, выдав себя за «{4}».\nthe {1:np} {2:unit} fooled {3:any} into believing he was "{4:any}".\t{1:nom} {2} обманул {3:acc}, выдав себя за «{4}».\nthe {1:np} {2:unit} fooled {3:any} into believing it was "{4:any}".\t{1:nom} {2} обмануло {3:acc}, выдав себя за «{4}».\nthe {1:np} {2:any} thrust a spire of slade up from the underworld, naming it {3:any}, and established a gateway between worlds.\t{1:nom} {2} {1?воздвиг|воздвигла|воздвигло|воздвигли} шпиль из слейда из преисподней, назвав его {3}, и {1?создал|создала|создало|создали} врата между мирами.\nThe {1:np} {2:any} thrust a spire of slade up from the underworld, naming it {3:any}, and established a gateway between worlds.\t{1:nom,cap} {2} {1?воздвиг|воздвигла|воздвигло|воздвигли} шпиль из слейда из преисподней, назвав его {3}, и {1?создал|создала|создало|создали} врата между мирами.\nGenerating world using parameter set {1:any}\tСоздание мира по набору параметров: {1}\nVanilla {1:tr}\tСтандартный набор: {1}\nCtrl+Mwheel down\tCtrl+колесо вниз\nCtrl+Mwheel up\tCtrl+колесо вверх\nVisitor cap range:\tПредел числа посетителей:\nThe Duel of {1:unit} and {2:unit} occurred.\tпроизошла дуэль: {1} и {2}.\n{1:any}, "{2:any}" occurred.\tпроизошло событие «{2}» ({1}).\n{1:any}, "{2:any}" ended.\tзавершилась война «{2}» ({1}).\nThe {1:np} {2:unit} led the attack.\t{1:nom,cap} {2} {1?возглавил|возглавила|возглавило|возглавили} нападение.\n{1:any} received its name in {2:any} from {3:unit} after defeating {4:unit}.\t{1}: имя получено в {2:prep} от {3:gen} после победы над {4:ins}.\nThe {1:num}st Pillaging of {2:any} occurred.\tпроизошло {1}-е разграбление {2:gen}.\nThe {1:num}nd Pillaging of {2:any} occurred.\tпроизошло {1}-е разграбление {2:gen}.\nThe {1:num}rd Pillaging of {2:any} occurred.\tпроизошло {1}-е разграбление {2:gen}.\nThe {1:num}th Pillaging of {2:any} occurred.\tпроизошло {1}-е разграбление {2:gen}.\nThe Pillaging of {1:any} occurred.\tпроизошло разграбление {1:gen}.'
# A false identity (exe 0xb90e6f "fooled X into believing she was "<identity>"") is a person: "the elf the bard Gica
# Fogblanket of The Sheen of Burials" -> за эльфа Гику Одеяло Тумана, барда («Блеск погребений»); no quotes inside quotes.
IDENT = [('the {4:np} the {5:np} {6:unit} of {7:any}', '{4:acc} {6:acc}, {5:acc} ({7})'), ('the {4:np} {6:unit} of {7:any}', '{4:acc} {6:acc} ({7})'),
         ('the {4:np} the {5:np} {6:unit}', '{4:acc} {6:acc}, {5:acc}'), ('the {4:np} {6:unit}', '{4:acc} {6:acc}')]
for pn, vb in (("she", "обманула"), ("he", "обманул"), ("it", "обмануло")):
    for ie, ir in IDENT:
        l = 'the {1:np} {2:unit} fooled {3:any} into believing %s was "%s".\t{1:nom} {2} %s {3:acc}, выдав себя за %s.' % (pn, ie, vb, ir)
        if l not in seen: seen.add(l); out.append(l)
        # the page figure by name alone ("In 7, Ngoso fooled The Handle of Wilt into believing he was ...")
        l = '{2:unit} fooled {3:any} into believing %s was "%s".\t{2} %s {3:acc}, выдав себя за %s.' % (pn, ie, vb, ir)
        if l not in seen: seen.add(l); out.append(build(*l.split("\t")))
for l in HAND.split("\n"):
    if l not in seen: seen.add(l); out.append(l)
NL="\n"
open("data/patterns_legends.tsv","w",encoding="utf-8",newline=NL).write(NL.join(out)+NL)
open("data/m1/t_legends.tsv","w",encoding="utf-8",newline=NL).write("# generated by work/gen_legends.py: named tables of legends sentences (L6)"+NL+NL.join(TABLES)+NL)
print(len(out))
