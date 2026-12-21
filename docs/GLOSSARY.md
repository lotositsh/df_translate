# Glossary

Binding for every translation batch. `tools/check.py` reads the table: when the English string contains the term as a whole word (case-insensitive), the Russian string must match one of the comma-separated `stems` (regular expressions, case-insensitive). A glossary miss is a warning that the translator must either fix or justify in the `note` column.

Terms not listed here: pick the plainest Russian word and stay consistent inside your batch.

| en | ru | stems |
|---|---|---|
| dwarf | дварф | дварф |
| refuse | мусор | мусор |
| plump helmet | пухлошлемник | пухлошлемник |
| dwarves | дварфы | дварф |
| dwarven | дварфийский | дварф |
| fortress | крепость | крепост |
| embark | высадка (verb: высадиться) | высад |
| world | мир | мир |
| region | регион | регион |
| civilization | цивилизация | цивилиз |
| site | место | мест |
| stockpile | склад | склад |
| workshop | мастерская | мастерск |
| zone | зона | зон |
| burrow | нора | нор |
| squad | отряд | отряд |
| militia | ополчение | ополчен |
| military | войска | войск, воен |
| noble | знать (one person: дворянин) | знат, дворян |
| nobles | знать | знат, дворян |
| labor | работа | работ |
| work detail | наряд | наряд |
| work order | заказ | заказ |
| job | задание | задани |
| manager | управляющий | управляющ |
| bookkeeper | счетовод | счетовод |
| broker | маклер | маклер |
| mayor | мэр | мэр |
| expedition leader | глава экспедиции | глав\S* экспедиц |
| trade depot | торговый пост | торгов\S* пост |
| caravan | караван | караван |
| merchant | купец | куп[ец] |
| item | предмет | предмет |
| creature | существо | существ |
| unit | существо | существ |
| citizen | житель | жител |
| resident | жилец | жил[еь]ц |
| visitor | гость | гост |
| pet | питомец | питом |
| livestock | скот | скот |
| building | здание | здани |
| construction | конструкция | конструкц |
| designation | разметка | размет |
| announcement | объявление | объявлен |
| report | отчёт | отч[её]т |
| stairs | лестница | лестниц |
| ramp | пандус | пандус |
| fortification | бойница | бойниц |
| engrave | гравировать | гравир |
| smooth | шлифовать (adj: гладкий) | шлиф, гладк |
| trap | ловушка | ловуш |
| lever | рычаг | рычаг |
| floodgate | шлюз | шлюз |
| hatch | люк | люк |
| tavern | таверна | таверн |
| temple | храм | храм |
| library | библиотека | библиотек |
| hospital | больница | больниц |
| guildhall | гильдия | гильди |
| dormitory | общая спальня | спальн |
| bedroom | спальня | спальн |
| dining hall | столовая | столов |
| office | кабинет | кабинет |
| tomb | гробница | гробниц |
| meeting area | место сбора | сбор |
| pasture | пастбище | пастбищ |
| farm plot | грядка | грядк |
| garbage dump | свалка | свалк |
| artifact | артефакт | артефакт |
| migrant | мигрант | мигрант |
| siege | осада | осад |
| ambush | засада | засад |
| thought | мысль | мысл |
| need | потребность | потребн, нуж |
| mood | настроение | настроен |
| skill | навык | навык |
| profession | профессия | професси |
| uniform | форма | форм |
| equipment | снаряжение | снаряжен |
| schedule | расписание | расписан |
| weapon | оружие | оружи |
| armor | броня | брон, доспех |
| ammunition | боеприпасы | боеприпас |
| ore | руда | руд |
| bar | слиток | слит |
| gem | самоцвет | самоцвет |
| boulder | валун | валун |
| log | бревно | бр[её]в |
| seed | семя | сем[яеё] |
| cloth | ткань | ткан |
| thread | нить | нит |
| leather | кожа | кож |
| bone | кость | кост |
| drink | напиток | напит, пить, пь |
| meal | блюдо | блюд |
| barrel | бочка | боч |
| bin | ящик | ящик |
| bag | мешок | меш |
| cage | клетка | клет |
| coffin | гроб | гроб |
| cabinet | шкаф | шкаф |
| chest | сундук | сундук |
| adventurer | приключенец | приключен |
| legends | легенды | легенд |
| save | сохранить | сохран |
| load | загрузить | загруз |
| settings | настройки | настройк |

Fixed phrases: `Strike the earth!` = `Вгрызайтесь в землю!`. Not translated: `Dwarf Fortress`, `DF`, `Steam`, `FPS`, key names (`Enter`, `Esc`, `Tab`, `Shift`, `Ctrl`, `Alt`), generated names (see `docs/NAMING.md`).
