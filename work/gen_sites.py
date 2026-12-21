def mh(s):
    y='и' if s[-1] in 'кгх' else 'ы'
    return [s,s+'а',s+'у',s,s+'ом',s+'е'],[s+y,s+'ов',s+'ам',s+y,s+'ами',s+'ах']
def ms(s): b=s[:-1]; return [s,b+'я',b+'ю',s,b+'ем',b+'е'],[b+'и',b+'ей',b+'ям',b+'и',b+'ями',b+'ях']
def fa(s,g):
    b=s[:-1]; y='и' if b[-1] in 'кгх' else 'ы'
    return [s,b+y,b+'е',b+'у',b+'ой',b+'е'],[b+y,g,b+'ам',b+y,b+'ами',b+'ах']
def fai(s,g): b=s[:-1]; return [s,b+'и',b+'е',b+'у',b+'ой',b+'е'],[b+'и',g,b+'ам',b+'и',b+'ами',b+'ах']
def fja(s,g): b=s[:-1]; return [s,b+'и',b+'е',b+'ю',b+'ей',b+'е'],[b+'и',g,b+'ям',b+'и',b+'ями',b+'ях']
def fs(s,g): b=s[:-1]; return [s,b+'и',b+'и',s,b+'ью',b+'и'],[b+'и',g,b+'ям',b+'и',b+'ями',b+'ях']
def no(s): b=s[:-1]; return [s,b+'а',b+'у',s,b+'ом',b+'е'],[b+'а',b,b+'ам',b+'а',b+'ами',b+'ах']
def ne(s,g): b=s[:-1]; return [s,b+'я',b+'ю',s,b+'ем',b+'е'],[b+'я',g,b+'ям',b+'я',b+'ями',b+'ях']
def ni(s):
    if s.endswith('ище'):
        b=s[:-1]; return [s,b+'а',b+'у',s,b+'ем',b+'е'],[b+'а',b[:-0 or None],b+'ам',b+'а',b+'ами',b+'ах']
    b=s[:-1]; return [s,b+'я',b+'ю',s,b+'ем',s],[b+'я',b[:-1]+'ий',b+'ям',b+'я',b+'ями',b+'ях']
def pl(f): return f,f
# adjectives: soft/hard stem
def adj(stem,g,soft=False):
    if g=='m': return [stem+'ый',stem+'ого',stem+'ому',stem+'ый',stem+'ым',stem+'ом'],[stem+'ые',stem+'ых',stem+'ым',stem+'ые',stem+'ыми',stem+'ых']
    if g=='f': return [stem+'ая',stem+'ой',stem+'ой',stem+'ую',stem+'ой',stem+'ой'],[stem+'ые',stem+'ых',stem+'ым',stem+'ые',stem+'ыми',stem+'ых']
    return [stem+'ое',stem+'ого',stem+'ому',stem+'ое',stem+'ым',stem+'ом'],[stem+'ые',stem+'ых',stem+'ым',stem+'ые',stem+'ыми',stem+'ых']
def comb(a,n,mode='s'):  # adjective + noun: sg from sg, pl from pl
    return [x+' '+y for x,y in zip(a[0],n[0])],[x+' '+y for x,y in zip(a[1],n[1])]
def withgen(n,g): return [x+' '+g for x in n[0]],[x+' '+g for x in n[1]]
def out(en,enpl,ga,forms):
    sg,p=forms
    if ga[0]=='p': sg=p
    print('\t'.join(['n',en,enpl,ga,'|'.join(sg+p)]))
T=lambda a,b=None:(a,b)
adjt=lambda g:adj('тёмн',g)
out('castle','castles','mi',mh('замок')[0] and ([ 'замок','замка','замку','замок','замком','замке'],['замки','замков','замкам','замки','замками','замках']))
out('cave','caves','fi',fa('пещера','пещер'))
out('cavern','caverns','fi',fa('каверна','каверн'))
out('camp','camps','mi',ms('лагерь') and (['лагерь','лагеря','лагерю','лагерь','лагерем','лагере'],['лагеря','лагерей','лагерям','лагеря','лагерями','лагерях']))
out('counting house','counting houses','fi',comb(adj('счётн','f'),fa('палата','палат')))
out('dark fortress','dark fortresses','fi',comb(adj('тёмн','f'),fs('крепость','крепостей')))
dp=comb(adj('тёмн','f'),fa('яма','ям'))
out('dark pits','dark pits','pi',dp)
out('dark tower','dark towers','fi',comb(adj('тёмн','f'),fja('башня','башен')))
out('dungeon','dungeons','ni',ni('подземелье'))
out('fort','forts','mi',mh('форт'))
out('fortress','fortresses','fi',fs('крепость','крепостей'))
out('forest retreat','forest retreats','ni',comb(adj('лесн','n'),ni('убежище')))
out('guildhall','guildhalls','mi',withgen((['дом','дома','дому','дом','домом','доме'],['дома','домов','домам','дома','домами','домах']),'гильдии') if False else (['дом гильдии','дома гильдии','дому гильдии','дом гильдии','домом гильдии','доме гильдии'],['дома гильдий','домов гильдий','домам гильдий','дома гильдий','домами гильдий','домах гильдий']))
out('hamlet','hamlets','fi',fa('деревушка','деревушек'))
out('hillocks','hillocks','pi',pl(['холмы','холмов','холмам','холмы','холмами','холмах']))
out('important location','important locations','ni',comb(adj('важн','n'),no('место')))
out('inn tavern','inn taverns','mi',(['постоялый двор','постоялого двора','постоялому двору','постоялый двор','постоялым двором','постоялом дворе'],['постоялые дворы','постоялых дворов','постоялым дворам','постоялые дворы','постоялыми дворами','постоялых дворах']))
out('keep','keeps','mi',mh('донжон'))
out('labyrinth','labyrinths','mi',mh('лабиринт'))
out('lair','lairs','ni',no('логово'))
out('library','libraries','fi',fa('библиотека','библиотек'))
out('market','markets','mi',(['рынок','рынка','рынку','рынок','рынком','рынке'],['рынки','рынков','рынкам','рынки','рынками','рынках']))
out('mead hall','mead halls','mi',comb(adj('медов','m'),mh('зал')))
out('monastery','monasteries','mi',(['монастырь','монастыря','монастырю','монастырь','монастырём','монастыре'],['монастыри','монастырей','монастырям','монастыри','монастырями','монастырях']))
out('mountain halls','mountain halls','pi',pl(['горные чертоги','горных чертогов','горным чертогам','горные чертоги','горными чертогами','горных чертогах']))
out('mysterious dungeon','mysterious dungeons','ni',comb(adj('таинственн','n'),ni('подземелье')))
out('mysterious palace','mysterious palaces','mi',comb(adj('таинственн','m'),(['дворец','дворца','дворцу','дворец','дворцом','дворце'],['дворцы','дворцов','дворцам','дворцы','дворцами','дворцах'])))
out('shrine','shrines','ni',ni('святилище'))
out('temple','temples','mi',mh('храм'))
out('tomb','tombs','fi',fa('гробница','гробниц'))
out('tower','towers','fi',fja('башня','башен'))
out('town','towns','mi',mh('город'))
out('city','cities','mi',mh('город'))
out('metropolis','metropolises','mi',mh('мегаполис'))
out('village','villages','fi',fja('деревня','деревень'))
out('underworld','underworlds','fi',(['преисподняя','преисподней','преисподней','преисподнюю','преисподней','преисподней'],['преисподние','преисподних','преисподним','преисподние','преисподними','преисподних']))
out('underworld spire','underworld spires','mi',withgen(mh('шпиль'),'преисподней'))
out('vault','vaults','ni',ni('хранилище'))
out('forest','forests','mi',mh('лес') and (['лес','леса','лесу','лес','лесом','лесе'],['леса','лесов','лесам','леса','лесами','лесах']))
out('grassland','grasslands','mi',(['луг','луга','лугу','луг','лугом','луге'],['луга','лугов','лугам','луга','лугами','лугах']))
out('hills','hills','pi',pl(['холмы','холмов','холмам','холмы','холмами','холмах']))
out('mountains','mountains','pi',pl(['горы','гор','горам','горы','горами','горах']))
out('ocean','oceans','mi',mh('океан'))
out('tundra','tundras','fi',fa('тундра','тундр'))
out('wetland','wetlands','fi',comb(adj('болотист','f'),fa('местность'[:-1]+'ь','') if False else fs('местность','местностей')))
out('desert','deserts','fi',fja('пустыня','пустынь'))
out('glacier','glaciers','mi',mh('ледник'))
out('lake','lakes','ni',no('озеро') and (['озеро','озера','озеру','озеро','озером','озере'],['озёра','озёр','озёрам','озёра','озёрами','озёрах']))
out('marsh','marshes','fi',fs('топь','топей'))
out('swamp','swamps','ni',(['болото','болота','болоту','болото','болотом','болоте'],['болота','болот','болотам','болота','болотами','болотах']))
out('savanna','savannas','fi',fa('саванна','саванн'))
out('shrubland','shrublands','mi',mh('кустарник'))
out('taiga','taigas','fi',fa('тайга','тайг'))
out('badlands','badlands','pi',pl(['пустоши','пустошей','пустошам','пустоши','пустошами','пустошах']))
