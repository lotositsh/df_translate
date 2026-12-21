import re
LUA = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla\vanilla_procedural\scripts\generators\interactions\mythical.lua"
T = {
"cavern":"подземных пещер","under":"недр","deep":"глубин","below":"из глубин","cave":"пещер","tunnel":"туннелей",
"chaos":"хаоса","of chaos":"хаоса","of change":"перемен","maelstrom":"водоворота",
"shadow":"тени","of shadow":"тени","dark":"тьмы","of darkness":"тьмы",
"death":"смерти","of death":"смерти","bone":"костей","of bones":"костей","grave":"могилы","of the grave":"могилы",
"dream":"снов","of dreams":"снов","sleeping":"спящих","of sleep":"сна",
"earth":"земли","of earth":"земли","stone":"камня","of stone":"камня",
"fire":"огня","of fire":"огня","flame":"пламени","of flames":"пламени","inferno":"преисподней",
"gem":"самоцветов","of gems":"самоцветов","jewel":"драгоценностей","of jewels":"драгоценностей",
"crystal":"кристаллов","of crystals":"кристаллов","of crystal":"кристалла","light":"света","of light":"света",
"bright":"яркого света","shining":"сияния","storm":"бури","of storms":"бурь",
"lightning":"молнии","of lightning":"молнии","metal":"металла","of metal":"металла",
"steel":"стали","of steel":"стали","iron":"железа","of iron":"железа","bronze":"бронзы","of bronze":"бронзы",
"golden":"золота","of gold":"золота","silver":"серебра","of silver":"серебра",
"shrouded":"сокрытых","mist":"тумана","of mist":"тумана","fog":"мглы","of fog":"мглы","hidden":"сокрытого",
"moon":"луны","of the moon":"луны","lunar":"лунного света","of the eclipse":"затмения","crescent":"полумесяца",
"mountain":"гор","of the mountain":"горы","peak":"вершин","of the peak":"вершины","summit":"макушки","of the heights":"высот","ridge":"хребта",
"muck":"грязи","mud":"ила","of the mud":"ила","swamp":"болот","of the swamp":"болота","marsh":"топей","of the marsh":"топи",
"dread":"ужаса","of dread":"ужаса","nightmare":"кошмаров","of nightmares":"кошмаров","fear":"страха","of fear":"страха","terror":"трепета","of terror":"трепета",
"ocean":"океана","of the ocean":"океана","of oceans":"океанов","sea":"моря","of the sea":"моря","of seas":"морей",
"tidal":"приливов","of the tide":"прилива","of tides":"приливов","brine":"рассола","of brine":"рассола","foam":"пены","of foam":"пены",
"leaf":"листвы","of leaves":"листьев","verdant":"зелени","grass":"трав","of grasses":"трав","salt":"соли","of salt":"соли",
"sky":"небес","of the sky":"неба","blue":"синевы","cloud":"облаков","of the clouds":"облаков","of clouds":"облаков",
"star":"звёзд","of the stars":"звёзд","of stars":"звёзд","of the storm":"бури",
"tornado":"смерча","hurricane":"урагана","gale":"шквала","of the gale":"шквала","of gales":"шквалов",
"rain":"дождя","of the rain":"дождя","of rains":"дождей","sun":"солнца","of the sun":"солнца",
"day":"дня","dawn":"рассвета","of the dawn":"рассвета","of dawn":"зари","noon":"полудня","of the noon":"полудня","of noon":"полудня","morning":"утра",
"tree":"деревьев","of the trees":"деревьев","of trees":"деревьев","forest":"леса","of the forest":"леса","of forests":"лесов",
"bark":"коры","of bark":"коры","of branches":"ветвей","root":"корней","of root":"корня",
"volcano":"вулкана","of volcanoes":"вулканов","magma":"магмы","of magma":"магмы","lava":"лавы","of lava":"лавы","of eruptions":"извержений",
"water":"воды","of the waters":"вод","of water":"воды","flowing":"текучих вод","ice":"льда","of ice":"льда",
"wind":"ветра","of the wind":"ветра","of wind":"ветра",
}
src = open(LUA, encoding="utf-8").read()
adjs = []
for adj, after in re.findall(r'adj="([^"]*)",adj_after=(true|false)', src):
    if (adj, after) not in adjs: adjs.append((adj, after))
assert len(re.findall(r'adj="', src)) == 181
miss = [a for a, _ in adjs if a not in T]
assert not miss, miss
base = {}
for l in open("data/lex/l026.tsv", encoding="utf-8"):
    p = l.rstrip("\n").split("\t")
    if p[0] == "n" and p[1] in "servant follower cultist worshipper adept priest cleric shaman lord master ancient elder".split():
        base[p[1]] = p
names = "servant follower cultist worshipper adept priest cleric shaman lord master ancient elder".split()
assert all(n in base for n in names)
import glob
seen = set()
for f in ["data/lexicon.tsv"]+[g for g in glob.glob("data/lex/*.tsv") if "l027" not in g]:
    for l in open(f,encoding="utf-8"):
        p = l.split("	")
        if p[0] == "n" and len(p) > 1: seen.add(p[1])
out = []
for n in names:
    for adj, after in adjs:
        sg, pl = (f"{n} {adj}", f"{n}s {adj}") if after == "true" else (f"{adj} {n}", f"{adj} {n}s")
        if sg in seen: continue
        seen.add(sg)
        forms = "|".join(f + " " + T[adj] for f in base[n][4].split("|"))
        out.append("\t".join(["n", sg, pl, base[n][3], forms]))
open("data/lex/l027_mythical.tsv", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(len(out))
