-- dfrus dev tool (arena): spawns test objects and opens their sheets, so the translated descriptions can be read.
-- Run through DFHack (sh tools/dfhack.sh run dfrus-spawn ...); needs one creature in the arena (the creator).
--   dfrus-spawn item [q]       random item of a random material, quality q (0-5) or random
--   dfrus-spawn statue [q]     stone statue (the game draws its image), quality q or random
--   dfrus-spawn floor [q]      smooth floor tile + engraving of quality q
--   dfrus-spawn wall [q]       smooth wall tile + engraving of quality q
--   dfrus-spawn type <ITEM_TYPE[:SUBTYPE]> <MAT> [q]   one given item, e.g. type FOOD PLANT:MUSHROOM_HELMET_PLUMP:STRUCTURAL
--   dfrus-spawn show <item id> | showeng <x> <y> <z>   open the sheet of an item / an engraving
--   dfrus-spawn desc           print the open sheet's English text (raw description, engraving title)
--   dfrus-spawn clear          remove every item the tool spawned
--   dfrus-spawn scan <TYPE[,TYPE...]> [max]   a loaded world: every distinct existing item of those types (FOOD,
--                              MEAT, DRINK...): "list name<TAB>name<TAB>sheet text" lines into dfhack-config/dfrus-desc.txt
--   dfrus-spawn scaneng [max]   a loaded world: the sheets of its engravings ("title<TAB>text" lines), same file
--   dfrus-spawn collect <item|statue|floor|wall> <N> [q]   N spawns in a row; each sheet's English text is appended
--                              to dfhack-config/dfrus-desc.txt (one line each), the object removed after reading
-- Every spawn opens its sheet and prints the id; the English text is ready one frame later (desc).
local args = {...}
local cmd = args[1] or 'help'
local Q = {'ordinary', 'well-crafted', 'finely-crafted', 'superior', 'exceptional', 'masterful'}

local function creator()
    for _, u in ipairs(df.global.world.units.active) do
        if dfhack.units.isActive(u) then return u end
    end
    qerror('no creature: create one in the arena first')
end

local function quality(s)
    local q = tonumber(s)
    if not q then return math.random(0, 5) end
    if q < 0 or q > 5 then qerror('quality 0-5') end
    return q
end

local function pick(t) return t[math.random(#t)] end

local function inorganic(flag)
    local out = {}
    for i, m in ipairs(df.global.world.raws.inorganics.all) do
        if m.material.flags[flag] and not m.flags.SPECIAL then out[#out + 1] = i end
    end
    return pick(out)
end

local function wood()
    local out = {}
    for _, p in ipairs(df.global.world.raws.plants.trees) do out[#out + 1] = p.id end
    return dfhack.matinfo.find('PLANT:' .. pick(out) .. ':WOOD')
end

-- material for an item kind: metal, stone, wood, glass, bone or the given token
local function material(kind)
    if kind == 'metal' then return dfhack.matinfo.decode(0, inorganic('IS_METAL')) end
    if kind == 'stone' then return dfhack.matinfo.decode(0, inorganic('IS_STONE')) end
    if kind == 'gem' then return dfhack.matinfo.decode(0, inorganic('IS_GEM')) end
    if kind == 'wood' then return wood() end
    if kind == 'glass' then return dfhack.matinfo.find(pick({'GLASS_GREEN', 'GLASS_CLEAR', 'GLASS_CRYSTAL'})) end
    if kind == 'any' then return material(pick({'metal', 'stone', 'wood', 'glass'})) end
    local mi = dfhack.matinfo.find(kind)
    if not mi then qerror('unknown material ' .. kind) end
    return mi
end

-- item types the generator draws from, with the material kinds they take
local KINDS = {
    WEAPON = 'metal', ARMOR = 'metal', HELM = 'metal', SHIELD = 'wood', AMMO = 'metal', TRAPCOMP = 'metal',
    PANTS = 'metal', GLOVES = 'metal', SHOES = 'metal', TOOL = 'any', INSTRUMENT = 'any', TOY = 'any',
    DOOR = 'any', FLOODGATE = 'any', BED = 'wood', CHAIR = 'any', TABLE = 'any', COFFIN = 'any', BOX = 'any',
    CABINET = 'any', ARMORSTAND = 'any', WEAPONRACK = 'any', STATUE = 'stone', SLAB = 'stone', QUERN = 'stone',
    MILLSTONE = 'stone', BLOCKS = 'stone', BOULDER = 'stone', BAR = 'metal', CHAIN = 'metal', FLASK = 'metal',
    GOBLET = 'any', CAGE = 'any', BARREL = 'wood', BUCKET = 'wood', ANIMALTRAP = 'wood', BIN = 'wood',
    WINDOW = 'glass', FIGURINE = 'any', AMULET = 'any', SCEPTER = 'any', CROWN = 'any', RING = 'any',
    EARRING = 'any', BRACELET = 'any', GEM = 'gem', SMALLGEM = 'gem', ROUGH = 'gem', ANVIL = 'metal',
    HATCH_COVER = 'any', GRATE = 'any', PIPE_SECTION = 'any', SPLINT = 'wood', CRUTCH = 'wood',
    TRACTION_BENCH = 'wood', CATAPULTPARTS = 'wood', BALLISTAPARTS = 'wood', SIEGEAMMO = 'wood',
    BALLISTAARROWHEAD = 'metal', TOTEM = 'BONE', COIN = 'metal', QUIVER = 'LEATHER', BACKPACK = 'LEATHER',
}

local function subtype(itype, name)
    local defs = {
        WEAPON = 'weapons', ARMOR = 'armor', HELM = 'helms', SHIELD = 'shields', AMMO = 'ammo',
        TRAPCOMP = 'trapcomps', PANTS = 'pants', GLOVES = 'gloves', SHOES = 'shoes', TOOL = 'tools',
        INSTRUMENT = 'instruments', TOY = 'toys', SIEGEAMMO = 'siege_ammo',
    }
    local key = defs[df.item_type[itype]]
    if not key then return -1 end
    local list = df.global.world.raws.itemdefs[key]
    if #list == 0 then qerror('no subtypes for ' .. df.item_type[itype]) end
    if name then
        for _, d in ipairs(list) do if d.id == name then return d.subtype end end
        qerror('unknown subtype ' .. name)
    end
    return list[math.random(0, #list - 1)].subtype
end

local function open_item(it)
    local vs = df.global.game.main_interface.view_sheets
    vs.open = true
    vs.active_sheet = df.view_sheet_type.ITEM
    vs.active_id = it.id
    vs.viewing_itid:resize(0)
    vs.viewing_itid:insert('#', it.id)
    vs.scroll_position_item = 0
    vs.raw_description = "" -- else the sheet keeps the previous text (its raw and its wrapped rows)
    vs.description_width = 0
end

local function open_engraving(x, y, z)
    local vs = df.global.game.main_interface.view_sheets
    vs.open = true
    vs.active_sheet = df.view_sheet_type.ENGRAVING
    vs.viewing_x, vs.viewing_y, vs.viewing_z = x, y, z
    vs.raw_description = ""
    vs.description_width = 0
end

-- creates one item next to the creator, sets its quality, marks it as ours and opens its sheet
local function spawn(itype, sub, mi, q)
    local u = creator()
    local items = dfhack.items.createItem(u, itype, sub, mi.type, mi.index)
    local it = items and items[1]
    if not it then qerror('the game refused ' .. df.item_type[itype] .. ' of ' .. mi:getToken()) end
    it:setQuality(q)
    it.flags.forbid = true -- the tool's mark (clear finds them by it)
    open_item(it)
    print(('item %d: %s, %s, quality %d %s'):format(it.id, df.item_type[itype], mi:getToken(), q, Q[q + 1]))
    return it
end

-- calls done() once the open sheet holds its new text (the game writes it some frames after the sheet opens)
local function when_written(done)
    local vs = df.global.game.main_interface.view_sheets
    vs.raw_description = ''
    vs.engraving_title = ''
    vs.raw_description = "" -- else the sheet keeps the previous text (its raw and its wrapped rows)
    vs.description_width = 0
    local tries = 0
    local function poll()
        tries = tries + 1
        if vs.raw_description ~= '' or tries > 60 then return done() end
        dfhack.timeout(1, 'frames', poll)
    end
    dfhack.timeout(1, 'frames', poll)
end

local function engrave(shape, q, fixed_x, done)
    local u = creator()
    -- the game draws an image when a sheet first shows it: a statue's sheet makes one, the engraving borrows it
    local stone = material('stone')
    local st = dfhack.items.createItem(u, df.item_type.STATUE, -1, stone.type, stone.index)[1]
    open_item(st)
    when_written(function()
        local art_id, art_subid = st.image.id, st.image.subid
        dfhack.items.remove(st)
        -- the next free tile of the test row (y + 3 for floors, y + 5 for walls), from the creator's x
        local y = u.pos.y + (shape == 'floor' and 3 or 5)
        local x = fixed_x or u.pos.x - 6
        local engs = df.global.world.event.engravings
        local function taken(px)
            for i, e in ipairs(engs) do if e.pos.x == px and e.pos.y == y and e.pos.z == u.pos.z then return i end end
        end
        if fixed_x then -- collect: one tile, the previous engraving goes
            local i = taken(x)
            if i then engs[i]:delete(); engs:erase(i) end
        else
            while taken(x) do x = x + 1 end
        end
        local pos = xyz2pos(x, y, u.pos.z)
        dfhack.maps.getTileBlock(pos).tiletype[x % 16][y % 16] =
            shape == 'floor' and df.tiletype.StoneFloorSmooth or df.tiletype.StoneWallSmoothLRUD
        local e = df.engraving:new()
        e.artist = -1
        e.masterpiece_event = -1
        e.pos = pos
        e.flags.floor = shape == 'floor'
        if shape ~= 'floor' then e.flags.north = true end
        e.tile = 0
        e.art_id, e.art_subid = art_id, art_subid
        e.art_civ, e.art_site = -1, -1
        e.quality = q
        e.skill_rating = q * 3
        engs:insert('#', e)
        open_engraving(x, y, u.pos.z)
        print(('engraving %s at %d %d %d: quality %d %s, image %d/%d'):format(shape, x, y, u.pos.z, q, Q[q + 1], art_id, art_subid))
        if done then when_written(done) end
    end)
end

local function random_item(qs)
    local names = {}
    for k in pairs(KINDS) do names[#names + 1] = k end
    table.sort(names)
    for _ = 1, 20 do -- a refused combination tries another type
        local tname = pick(names)
        local itype = df.item_type[tname]
        local ok, it = pcall(function() return spawn(itype, subtype(itype), material(KINDS[tname]), quality(qs)) end)
        if ok then return it end
        print('skip ' .. tname .. ': ' .. tostring(it))
    end
    qerror('no item made')
end

-- one line per sheet: the English the game wrote for it (sentences keep their double spaces)
local function sheet_text()
    local vs = df.global.game.main_interface.view_sheets
    local t = vs.raw_description:gsub('%s+$', '')
    if vs.active_sheet == df.view_sheet_type.ENGRAVING and vs.engraving_title ~= '' then
        t = vs.engraving_title .. '\t' .. t
    end
    return t
end

local function collect(kind, n, qs)
    local out = dfhack.getDFPath() .. '/dfhack-config/dfrus-desc.txt'
    local u = creator()
    local done = 0
    local function step()
        if done == n then print(('collected %d into %s'):format(n, out)); return end
        done = done + 1
        local function write(after)
            return function()
                local f = io.open(out, 'a')
                f:write(sheet_text(), '\n')
                f:close()
                if after then after() end
                step()
            end
        end
        if kind == 'floor' or kind == 'wall' then
            engrave(kind, quality(qs), u.pos.x - 8, write())
        else
            local it = kind == 'statue' and spawn(df.item_type.STATUE, -1, material('stone'), quality(qs)) or random_item(qs)
            when_written(write(function() dfhack.items.remove(it) end))
        end
    end
    step()
end

-- every existing item of the given types (a loaded fortress): its list name and its sheet's text, one line each
-- ("name<TAB>description") into dfhack-config/dfrus-desc.txt; nothing is changed in the world
local function scan(types, max)
    local out = dfhack.getDFPath() .. '/dfhack-config/dfrus-desc.txt'
    local want = {}
    for t in types:gmatch('[^,]+') do
        want[df.item_type[t] or qerror('unknown item type ' .. t)] = true
    end
    local list, seen = {}, {}
    for _, it in ipairs(df.global.world.items.all) do
        if want[it:getType()] then
            local key = dfhack.items.getDescription(it, 0, true)
            if not seen[key] then seen[key] = true; list[#list + 1] = it end
        end
        if #list >= max then break end
    end
    print(('%d distinct items to read'):format(#list))
    local i = 0
    local function step()
        i = i + 1
        if i > #list then print('scanned into ' .. out); return end
        local it = list[i]
        open_item(it)
        when_written(function()
            local f = io.open(out, 'a')
            f:write(dfhack.items.getDescription(it, 0, true), '\t', dfhack.items.getDescription(it, 1, true), '\t', sheet_text(), '\n')
            f:close()
            step()
        end)
    end
    step()
end

-- the engravings of a loaded world (up to max): "title<TAB>sheet text" lines into dfhack-config/dfrus-desc.txt
local function scan_engravings(max)
    local out = dfhack.getDFPath() .. '/dfhack-config/dfrus-desc.txt'
    local engs = df.global.world.event.engravings
    local n = math.min(#engs, max)
    print(('%d engravings to read'):format(n))
    local i = -1
    local function step()
        i = i + 1
        if i >= n then print('scanned into ' .. out); return end
        local e = engs[i]
        open_engraving(e.pos.x, e.pos.y, e.pos.z)
        when_written(function()
            local f = io.open(out, 'a')
            f:write(sheet_text(), '\n')
            f:close()
            step()
        end)
    end
    step()
end

if cmd == 'scaneng' then
    scan_engravings(tonumber(args[2]) or 300)
elseif cmd == 'scan' then
    scan(args[2] or qerror('scan TYPE[,TYPE...] [max]'), tonumber(args[3]) or 500)
elseif cmd == 'item' then
    random_item(args[2])
elseif cmd == 'collect' then
    collect(args[2], tonumber(args[3]) or 10, args[4])
elseif cmd == 'statue' then
    spawn(df.item_type.STATUE, -1, material('stone'), quality(args[2]))
elseif cmd == 'type' then
    local tname, sname = (args[2] or ''):match('^([%u_]+):?([%u_%d]*)$')
    local itype = tname and df.item_type[tname]
    if not itype then qerror('item type? e.g. WEAPON:ITEM_WEAPON_AXE_BATTLE') end
    spawn(itype, subtype(itype, sname ~= '' and sname or nil), material(args[3] or KINDS[tname] or 'any'), quality(args[4]))
elseif cmd == 'floor' or cmd == 'wall' then
    engrave(cmd, quality(args[2]))
elseif cmd == 'show' then
    open_item(df.item.find(tonumber(args[2])) or qerror('no item ' .. tostring(args[2])))
elseif cmd == 'showeng' then
    open_engraving(tonumber(args[2]), tonumber(args[3]), tonumber(args[4]))
elseif cmd == 'desc' then
    local vs = df.global.game.main_interface.view_sheets
    print(sheet_text())
elseif cmd == 'clear' then
    local n = 0
    for i = #df.global.world.items.all - 1, 0, -1 do
        local it = df.global.world.items.all[i]
        if it.flags.forbid then dfhack.items.remove(it); n = n + 1 end
    end
    df.global.game.main_interface.view_sheets.open = false
    print(('removed %d items'):format(n))
else
    print('usage: dfrus-spawn item|statue|floor|wall [q] | type T[:SUB] MAT [q] | show ID | showeng X Y Z | desc | clear')
end
