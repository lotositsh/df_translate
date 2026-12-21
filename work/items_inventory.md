# Item description inventory (exe runs, offsets in work/exe_runs_off.txt; 2026-11-14)
Pieces (exe 0x1735... region, Dwarf Fortress.exe): "This is a", "All " + "craftsman" + "ship is of the highest quality.", "It is ", "encrusted with", "studded with",
"decorated with", "glazed with", "encircled with bands of ", "This object ", "is adorned with hanging rings of", "menaces with spikes of", "It is made from ",
" is made from ", " are made from ", "The handle/rollers are made from", "The rope/chain is ", "It is sized for ", "The ingredients are ", quality words (" well-crafted",
" finely-crafted", " superior quality", " exceptional", " masterful", " exceptionally worked", " masterfully worked", " well-prepared", " finely-prepared",
" superiorly prepared", " masterfully prepared"), " created by an unknown artisan", " by an unknown artist", "This object is showing some wear / threadbare / in tatters /
heavily worn / mangled", image: "On the item ", "The item ", "On the coin's back ", "On the front of the coin ", "This engraving appears on a wall/floor", "This artwork appears on ",
" rendition of ", "The artwork relates to ", " finely-designed", " well-designed", " masterfully designed", "n exceptionally designed", " superiorly designed", "Engraved ",
"is the symbol of", "was commissioned by", poses (0x2c4... "surrounded by", "fighting with", "striking a menacing pose", ...), prepared food: ITEM_FOOD_BISCUITS/STEW/ROAST.
"the primeval leaf" = divine material (materials.lua: adjective x sphere name), added to lexicon l028.
Joins (confirmed by legends samples): "This is a <np>." / "All craftsmanship is of the highest quality." / "It is <kind> <list>[ and encircled with bands of <list>]." /
"This object [is adorned with hanging rings of <list>][ and ][menaces with spikes of <list>]." / "On the item is an image of <subj> in <material>." Lists: "A", "A and B", "A, B and C" (no Oxford comma).
Shapes NOT confirmed by a sample (patterns are inert if the game words them differently): quality-prefixed "This is a well-crafted X", "a masterfully designed image",
all pose sentences except "is surrounded by", "is made from" lines, wear lines, "sized for".
Skipped: "The artwork relates to <event>", "This engraving/artwork appears on ...", "The ingredients are ...", "This is a stack of / bundle of", "created by an unknown artisan",
book/slab/dice texts. Food: multi-ingredient names are only reached when the whole name is not already a valid noun phrase (np wins for "dwarven wine plump helmet roast").
