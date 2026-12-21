import sys
HARD={'m':'ый ого ому ый ым ом','f':'ая ой ой ую ой ой','n':'ое ого ому ое ым ом','p':'ые ых ым ые ыми ых'}
VEL={'m':'ий ого ому ий им ом','f':'ая ой ой ую ой ой','n':'ое ого ому ое им ом','p':'ие их им ие ими их'}
SOFT={'m':'ий его ему ий им ем','f':'яя ей ей юю ей ей','n':'ее его ему ее им ем','p':'ие их им ие ими их'}
POSS={'m':'ий ьего ьему ий ьим ьем','f':'ья ьей ьей ью ьей ьей','n':'ье ьего ьему ье ьим ьем','p':'ьи ьих ьим ьи ьими ьих'}
def adj(l,g):
    pre=''
    if '-' in l: pre,l=l.rsplit('-',1); pre+='-'
    if l in('кошачий','гномий'): st,t=l[:-2],POSS
    elif l=='синий': st,t=l[:-2],SOFT
    elif l.endswith('ий'): st,t=l[:-2],VEL
    elif l.endswith('ый'): st,t=l[:-2],HARD
    elif l.endswith('ой'): st,t=l[:-2],HARD
    else: raise SystemExit('adj '+l)
    e=t[g].split()
    if l.endswith('ой') and g=='m': e[0]='ой'
    return [pre+st+x for x in e]
def reg_m(s): return [s,s+'а',s+'у',s,s+'ом',s+'е'],[s+'ы',s+'ов',s+'ам',s+'ы',s+'ами',s+'ах']
def reg_f(s): return [s+'а',s+'ы',s+'е',s+'у',s+'ой',s+'е'],[s+'ы',s,s+'ам',s+'ы',s+'ами',s+'ах']
N={
'вино':('n','вино вина вину вино вином вине'),'пиво':('n','пиво пива пиву пиво пивом пиве'),
'мука':('f','мука муки муке муку мукой муке'),'сидр':('m','сидр сидра сидру сидр сидром сидре'),
'масло':('n','масло масла маслу масло маслом масле'),'мыло':('n','мыло мыла мылу мыло мылом мыле'),
'мёд':('m','мёд мёда мёду мёд мёдом мёде'),'медовуха':('f','медовуха медовухи медовухе медовуху медовухой медовухе'),
'яд':('m','яд яда яду яд ядом яде'),'воск':('m','воск воска воску воск воском воске'),
'молочко':('n','молочко молочка молочку молочко молочком молочке'),
'древесина':('f','древесина древесины древесине древесину древесиной древесине'),
'краситель':('m','краситель красителя красителю краситель красителем красителе'),
'спирт':('m','спирт спирта спирту спирт спиртом спирте'),'кровь':('f','кровь крови крови кровь кровью крови'),
'эль':('m','эль эля элю эль элем эле'),'ром':('m','ром рома рому ром ромом роме'),
'сахар':('m','сахар сахара сахару сахар сахаром сахаре'),'сироп':('m','сироп сиропа сиропу сироп сиропом сиропе'),
'белок':('m','белок белка белку белок белком белке'),'желток':('m','желток желтка желтку желток желтком желтке'),
'экстракт':('m','экстракт экстракта экстракту экстракт экстрактом экстракте'),
'глазурь':('f','глазурь глазури глазури глазурь глазурью глазури'),'керамика':('f','керамика керамики керамике керамику керамикой керамике'),
'хлопок':('m','хлопок хлопка хлопку хлопок хлопком хлопке'),'семя':('n','семя семени семени семя семенем семени'),
'гниль':('f','гниль гнили гнили гниль гнилью гнили'),'мазь':('f','мазь мази мази мазь мазью мази'),
'круор':('m','круор круора круору круор круором круоре'),
}
D={}
def d(k,adjs,head,tail=''): D[k]=(adjs,head,tail)
def dye(k,t): d(k,[],'краситель','из '+t)
def wood(k,t): d(k,[],'древесина',t)
def wine(k,t): d(k,[],'вино','из '+t)
def beer(k,t): d(k,[],'пиво','из '+t)
def flour(k,t): d(k,[],'мука','из '+t)
for k,t in [('acacia bark','коры акации'),('alder bark','коры ольхи'),('alder cone','шишек ольхи'),('almond shell','скорлупы миндаля'),('apple bark','коры яблони'),('apple leaf','листьев яблони'),('apricot bark','коры абрикоса'),('ash bark','коры ясеня'),('avocado skin','кожуры авокадо'),('banana leaf','листьев банана'),('banana peel','кожуры банана'),('bayberry','ягод восковницы'),('bayberry leaf','листьев восковницы'),('bilberry','черники'),('birch bark','коры берёзы'),('blackberry','ежевики'),('blueberry','голубики'),('cabbage leaf','листьев капусты'),('carrot','моркови'),('cherry bark','коры вишни'),('cherry leaf','листьев вишни'),('chestnut bark','коры каштана'),('chestnut hull','плюски каштана'),('chestnut leaf','листьев каштана'),('coffee bean','кофейных зёрен'),('cranberry','клюквы'),('eggplant','баклажана')]: dye(k+' dye',t)
d('dimple dye',['ямочный'],'краситель'); d('emerald dye',['изумрудный'],'краситель')
for k,t in [('almond','миндаля'),('apple','яблони'),('apricot','абрикоса'),('avocado','авокадо'),('bayberry','восковницы'),('bitter orange','померанца'),('cacao','какао'),('carambola','карамболы'),('cashew','кешью'),('cherry','вишни'),('citron','цитрона'),('coffee','кофе'),('custard-apple','анноны'),('date palm','финиковой пальмы'),('desert lime','пустынного лайма'),('durian','дуриана'),('feather','пернатого дерева'),('finger lime','пальчикового лайма')]: wood(k+' wood',t)
for k,t in [('apricot','абрикоса'),('artichoke','артишока'),('barley','ячменя'),('bayberry','ягод восковницы'),('beetroot','свёклы'),('bilberry','черники'),('blackberry','ежевики'),('blueberry','голубики'),('carambola','карамболы'),('carrot','моркови'),('cherry','вишни'),('cranberry','клюквы'),('date','фиников'),('durian','дуриана'),('fisher berry','рыбацкой ягоды'),('guava','гуавы'),('lychee','личи'),('mango','манго'),('papaya','папайи'),('parsnip','пастернака'),('passion fruit','маракуйи')]: wine(k+' wine',t)
for k,t in [('banana','банана'),('blood amaranth','кровавого амаранта'),('buckwheat','гречихи'),('cassava','маниока'),('finger millet','дагуссы'),('fonio','фонио'),('foxtail millet','могара'),('hard wheat','твёрдой пшеницы'),('kaniwa','каниуа'),('maize','кукурузы'),('pearl millet','жемчужного проса'),('pendant amaranth','поникшего амаранта')]: beer(k+' beer',t)
for k,t in [('barley','ячменя'),('blood amaranth','кровавого амаранта'),('buckwheat','гречихи'),('finger millet','дагуссы'),('flax','льна'),('fonio','фонио'),('foxtail millet','могара')]: flour(k+' flour',t)
d('Longland beer',['длинноземний'],'пиво'); d('Longland flour',['длинноземний'],'мука')
d('alcohol',[],'спирт'); d('blood',[],'кровь'); d('extract',[],'экстракт'); d('earthenware',[],'керамика'); d('ash glaze',['пепельный'],'глазурь')
d('egg white',['яичный'],'белок'); d('egg yolk',['яичный'],'желток'); d('cotton',[],'хлопок')
d('cotton seed',['хлопковый'],'семя'); d('flax seed',['льняной'],'семя'); d('cottonseed oil',['хлопковый'],'масло')
d('cottonseed oil soap',[],'мыло','из хлопкового масла'); d('hempseed oil',['конопляный'],'масло'); d('linseed oil',['льняной'],'масло')
d('kenaf seed oil',[],'масло','из семян кенафа'); d('olive oil',['оливковый'],'масло')
d('apple cider',['яблочный'],'сидр'); d('peach cider',['персиковый'],'сидр'); d('perry',['грушевый'],'сидр'); d('custard-apple cider',[],'сидр','из анноны')
for k,w in [('ale','эль'),('beer','пиво'),('rum','ром'),('sugar','сахар'),('syrup','сироп'),('wine','вино')]: d('dwarven '+k,['дварфийский'],w)
d('dwarven wheat flour',['дварфийский','пшеничный'],'мука')
for b,a in [('bumblebee','шмелиный'),('honey bee','пчелиный')]:
    d(b+' honey',[a],'мёд'); d(b+' royal jelly',[a,'маточный'],'молочко'); d(b+' venom',[a],'яд')
d('bumblebee mead',['шмелиный'],'медовуха'); d('bumblebee wax',['шмелиный'],'воск'); d('mead',[],'медовуха')
d('gnomeblight',['гномий'],'гниль'); d('golden salve',['золотой'],'мазь'); d('gutter cruor',['канавный'],'круор')
def phrase(adjs,head,tail):
    g,f=N[head]; f=f.split()
    cols=[adj(a,g) for a in adjs]
    out=[' '.join([c[i] for c in cols]+[f[i]]+([tail] if tail else [])) for i in range(6)]
    return g,out
OVR={'cotton':'хлопковый','earthenware':'керамический'}
rows=[l.rstrip('\n').split('\t') for l in open('work/m2/in/l019.tsv',encoding='utf8') if l.strip()]
GEM={}
def gem(k,adjs,noun,mod=None,nm='m'): GEM[k]=(adjs,noun,mod,nm)
gem('alexandrite',[],'александрит','александритовый');gem('almandine',[],'альмандин','альмандиновый')
gem('amber opal',['янтарный'],'опал');gem('aventurine',[],'авантюрин','авантюриновый')
gem('banded agate',['полосатый'],'агат');gem('bandfire opal',['пламенно-полосатый'],'опал')
for s,r in [('diamond','алмаз'),('opal','опал'),('pyrope','пироп'),('zircon','циркон')]: gem('black '+s,['чёрный'],r)
gem('bloodstone',[],'гелиотроп');gem('blue diamond',['голубой'],'алмаз');gem('blue garnet',['синий'],'гранат');gem('blue jade',['голубой'],'нефрит')
gem('bone opal',['костяной'],'опал');gem('brown jasper',['коричневый'],'яшм',None,'f');gem('brown zircon',['коричневый'],'циркон')
gem('carnelian',[],'сердолик','сердоликовый');gem("cat's eye",['кошачий'],'глаз');gem('cherry opal',['вишнёвый'],'опал')
gem('chrysoberyl',[],'хризоберилл');gem('chrysocolla',[],'хризоколл',None,'f');gem('chrysoprase',[],'хризопраз')
gem('cinnamon grossular',['коричный'],'гроссуляр');gem('citrine',[],'цитрин','цитриновый');gem('claro opal',['прозрачный'],'опал')
for s,r in [('diamond','алмаз'),('garnet','гранат'),('tourmaline','турмалин'),('zircon','циркон')]: gem('clear '+s,['бесцветный'],r)
gem('crystal opal',['хрустальный'],'опал');gem('demantoid',[],'демантоид');gem('dendritic agate',['древовидный'],'агат')
gem('faint yellow diamond',['бледно-жёлтый'],'алмаз');gem('fire agate',['огненный'],'агат');gem('fire opal',['огненный'],'опал');gem('fortification agate',['крепостной'],'агат')
def gemforms(adjs,noun,nm):
    if noun=='глаз': s,p=['глаз','глаза','глазу','глаз','глазом','глазе'],['глаза','глаз','глазам','глаза','глазами','глазах']
    elif nm=='f': s,p=reg_f(noun)
    else: s,p=reg_m(noun)
    g=nm
    sa=[adj(a,g) for a in adjs]; pa=[adj(a,'p') for a in adjs]
    return g,[' '.join([c[i] for c in sa]+[s[i]]) for i in range(6)]+[' '.join([c[i] for c in pa]+[p[i]]) for i in range(6)]
out=[]
for r in rows:
    k=r[1];pl=r[2] or k
    if k in GEM:
        adjs,noun,mod,nm=GEM[k]; g,f=gemforms(adjs,noun,nm)
        out.append('\t'.join(['n',k,pl,g+'i','|'.join(f)]))
        out.append('\t'.join(['a',k,mod]) if mod else '\t'.join(['g',k,'из '+f[1]])); continue
    fr=k.startswith('frozen ')
    base=k[7:] if fr else k
    adjs,head,tail=D[base]
    if fr: adjs=['замороженный']+adjs
    g,f=phrase(adjs,head,tail)
    out.append('\t'.join(['n',k,k,g+'i','|'.join(f+f)]))
    out.append('\t'.join(['a',k,OVR[k]]) if k in OVR else '\t'.join(['g',k,'из '+f[1]]))
open('work/m2/out/l019.tsv','w',encoding='utf8',newline='\n').write('\n'.join(out)+'\n')
