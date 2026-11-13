-- The scenes of tools/mamerefute.lua (REFUTE_SCENE): each a function(api, s) run as a coroutine;
-- api.step(keys) holds the keys of U D L R A J for one tick and returns the state after it (the game
-- reads the keys one pass after the line they were decided on: every scene reacts two lines late).
-- They are the refuter's own scripts for map 2 (build/archive/m2/arcade/refute_run.md).
local scenes = {}

local function find(s, pred)
  for _, o in ipairs(s.objs) do
    if pred(o) then return o end
  end
end
local function nearest(s, pred)
  local best, bd
  for _, o in ipairs(s.objs) do
    if pred(o) then
      local d = math.abs(o.x - s.x)
      if not bd or d < bd then best, bd = o, d end
    end
  end
  return best, bd
end
local function faces_left(s) return s.aim >= 4 end
local function target_ok(o) return o.dying == 0 and (o.hit & 0x0b) ~= 0 end

-- Map 2's way: right on the upper floor (y 480), down to the left over the ledges, right on the
-- lower floor (y 736).
local function route_dir(s)
  if s.y <= 480 then return "R" end
  if s.y < 736 then return "L" end
  return "R"
end

-- the walk's shooting cycle: 3 ticks walking, a standing attack, a crouched one
local function cycle(t, dir)
  local ph = t % 8
  if ph < 3 then return dir elseif ph < 5 then return dir .. "A" elseif ph < 6 then return "D" else return "DA" end
end

-- stopped by something: a standing punch, then a crouched one, each only with the fist on it
-- ($FFB3C6 bit 2), so nothing is fired
local function punch_cycle(api, s, dir)
  if (s.hits & 4) ~= 0 then s = api.step(dir .. "A") else s = api.step(dir) end
  s = api.hold(dir, 3)
  s = api.hold("D", 3)
  if (s.hits & 4) ~= 0 then s = api.step("DA") else s = api.step("D") end
  s = api.hold("D", 3)
  s = api.hold(dir, 2)
  return s
end

-- walks the way until cond(s); mode "shoot" (the cycle) or "quiet" (no shot: punches only where stopped)
local function walk(api, s, cond, mode)
  local still, last_x = 0, s.x
  while not cond(s) do
    local dir = route_dir(s)
    if s.x == last_x and s.state == 0 then still = still + 1 else still = 0 end
    last_x = s.x
    if mode == "quiet" then
      if still >= 6 then
        s = punch_cycle(api, s, dir)
        still = 0
      else
        s = api.step(dir)
      end
    else
      s = api.step(cycle(s.tick, dir))
    end
  end
  return s
end

-- walks (no attack) on the current floor to x within 1 px, facing as it comes
local function walk_to(api, s, x)
  local guard = 0
  while math.abs(s.x - x) > 1 and guard < 600 do
    s = api.step(s.x < x and "R" or "L")
    guard = guard + 1
  end
  -- the keys act two lines late: let him stop
  s = api.hold("", 3)
  return s
end
local function face(api, s, right)
  if faces_left(s) == right then
    s = api.step(right and "R" or "L")
    s = api.hold("", 2)
  end
  return s
end

local function van_of(s) return find(s, function(o) return o.type == 0x0c end) end
local function passenger_of(s)
  return nearest(s, function(o) return (o.b23 & 2) ~= 0 and o.dying == 0 and o.type ~= 0x0e end)
end

-- one jump; attack pressed on the given ticks of the flight (they act two ticks later)
local function jump_shots(api, s, at)
  s = api.step("J")
  local guard = 0
  while s.state ~= 1 and guard < 8 do s = api.step("") guard = guard + 1 end
  local n = 0
  while s.state == 1 do
    n = n + 1
    local k = ""
    for _, a in ipairs(at) do if n == a then k = "A" end end
    s = api.step(k)
  end
  return api.hold("", 2)
end

-- the van's fight from the boss point: back to x 1336, jump shots at the window, then the passengers
local function van_fight(api, s, opts)
  opts = opts or {}
  local stand_x = opts.x or 1336
  while true do
    local van = van_of(s)
    local tgt = passenger_of(s)
    if s.state ~= 0 then
      s = api.step("")
    elseif tgt then
      local right = tgt.x >= s.x
      if faces_left(s) == right then
        s = api.step(right and "R" or "L")
      else
        s = api.step((s.tick % 4 < 2) and "A" or "")
      end
    elseif math.abs(s.x - stand_x) > 8 then
      s = api.step(s.x > stand_x and "L" or "R")
    elseif faces_left(s) then
      s = api.step("R")
      s = api.hold("", 2)
    elseif van and target_ok(van) and (not opts.hold or van.age >= opts.hold) then
      if opts.stand then
        s = api.step((s.tick % 4 < 2) and "A" or "")
      else
        s = jump_shots(api, s, opts.at or {2, 10})
      end
    else
      s = api.step("")
    end
  end
end


-- an enemy on his floor, in view, that his straight shot can meet
local LEVEL = {[0x01] = true, [0x2b] = true, [0x1d] = true, [0x03] = true, [0x09] = true, [0x05] = true}
local function level_target(s, range)
  return nearest(s, function(o)
    return LEVEL[o.type] and target_ok(o) and math.abs(o.y - s.y) <= 8 and math.abs(o.x - s.x) <= range
      and o.x > s.cam_x + 4 and o.x < s.cam_x + 252
  end)
end
-- a pickup lying ahead on his floor (solid types 0-5)
local function pickup_ahead(s, dir)
  for _, c in ipairs(s.solids) do
    if c.type <= 5 and math.abs(c.y - s.y) < 40 then
      local d = (dir == "R") and (c.x - s.x) or (s.x - c.x)
      if d > -14 and d < 40 then return c end
    end
  end
end

-- The walk with weapon 0 only, one shot at a time: an enemy on his floor within RANGE is faced and
-- shot (never with the fist on something: the press would be a punch), obstacles are punched, a
-- pickup ahead is waited out (never taken). opts.pickups = true takes them.
local function careful(api, s, cond, opts)
  opts = opts or {}
  local range = opts.range or 120
  local still, last_x, cool = 0, s.x, 0
  while not cond(s) do
    local dir = route_dir(s)
    cool = cool - 1
    local tgt = (not opts.nofire) and level_target(s, range)
    if s.state ~= 0 then
      s = api.step(dir)
      still = 0
    elseif tgt then
      local right = tgt.x >= s.x
      if faces_left(s) == right then
        s = api.step(right and "R" or "L")
        s = api.step("")
      elseif cool <= 0 and s.nshots == 0 and (s.hits & 4) == 0 then
        s = api.step("A")
        cool = opts.cool or 5
      else
        s = api.step("")
      end
      still = 0
    elseif (not opts.pickups) and pickup_ahead(s, dir) then
      s = api.step("")
      still = 0
    else
      if s.x == last_x then still = still + 1 else still = 0 end
      last_x = s.x
      if still >= 6 then
        s = punch_cycle(api, s, dir)
        still = 0
      else
        s = api.step(dir)
      end
    end
  end
  return s
end

-- stands for n ticks (keys optional)
local function stand(api, s, n, keys)
  return api.hold(keys or "", n)
end

-- no key at all
function scenes.none(api, s)
  while true do s = api.step("") end
end

-- the whole map shooting (the pickups taken as they come), then the van to the map's clear
function scenes.clear(api, s)
  s = walk(api, s, function(s) return s.boss_point ~= 0 end, "shoot")
  api.note("the boss point")
  van_fight(api, s)
end

-- the whole map with no shot; at the boss point he stands at x 1304 and leaves the van alone
function scenes.quiet(api, s)
  s = walk(api, s, function(s) return s.boss_point ~= 0 end, "quiet")
  api.note("the boss point")
  s = walk_to(api, s, 1304)
  s = face(api, s, true)
  while true do s = api.step("") end
end


-- weapon 0 only, a shot at a time, pickups waited out; the van by jump shots; to the clear
function scenes.w0walk(api, s)
  s = careful(api, s, function(s) return s.boss_point ~= 0 end)
  api.note("the boss point")
  van_fight(api, s)
end

-- the quiet walk to x (REFUTE_ARG "x" or "x:floor y"), then he stands and never attacks
function scenes.stand(api, s)
  local x, y = api.arg:match("(%d+):?(%d*)")
  x, y = tonumber(x), tonumber(y) or 480
  s = walk(api, s, function(s) return s.y == y and s.state == 0 and ((y == 480 and s.x >= x) or (y == 736 and s.x >= x)) end, "quiet")
  api.note("standing")
  while true do s = api.step("") end
end

-- the first hostage pair: he stops when it comes, shoots the taker only while he shows himself
-- (+$27 = 7), a shot at a time
function scenes.pairkill(api, s)
  s = walk(api, s, function(s) return find(s, function(o) return o.type == 0x03 end) end, "quiet")
  api.note("the pair")
  local cool = 0
  while true do
    local t = find(s, function(o) return o.type == 0x03 end)
    cool = cool - 1
    if t and t.dying == 0 and t.hit == 7 and s.nshots == 0 and cool <= 0 and (s.hits & 4) == 0 then
      s = api.step("A")
      cool = 4
    else
      s = api.step("")
    end
  end
end

-- the first pair with RoboCop 28 px further left: he shoots only while the hostage can be hit (+$27 = 3)
function scenes.hostage(api, s)
  s = walk(api, s, function(s) return find(s, function(o) return o.type == 0x03 end) end, "quiet")
  api.note("the pair")
  s = walk_to(api, s, s.x - 28)
  s = face(api, s, true)
  local cool = 0
  while true do
    local h = find(s, function(o) return o.type == 0x04 end)
    cool = cool - 1
    if h and h.dying == 0 and h.hit == 3 and s.nshots == 0 and cool <= 0 and s.state == 0 then
      s = api.step("A")
      cool = 4
    else
      s = api.step("")
    end
  end
end

-- the first pair: he walks into it and keeps walking right (touches), no attack
function scenes.pairtouch(api, s)
  s = walk(api, s, function(s) return find(s, function(o) return o.type == 0x03 end) end, "quiet")
  api.note("the pair")
  while true do s = api.step("R") end
end

-- the first gunman up high (record 5, a pistol): he stops when it comes, waits 330 ticks under its
-- fire, walks back under it (x 331) and shoots straight up, a shot at a time
function scenes.gunman5(api, s)
  s = walk(api, s, function(s) return find(s, function(o) return o.type == 0x02 end) end, "quiet")
  api.note("the gunman")
  s = stand(api, s, 330)
  s = walk_to(api, s, 331)
  api.note("under him")
  local cool = 0
  for _ = 1, 400 do
    local g = find(s, function(o) return o.type == 0x02 end)
    cool = cool - 1
    if g and target_ok(g) and s.nshots == 0 and cool <= 0 then
      s = api.step("UA")
      cool = 6
    else
      s = api.step("U")
    end
  end
end

-- the gunman of record 44 (first action $E1): he walks under it (x 1067 on the lower floor), shoots
-- straight up a shot at a time, and stays 200 ticks after the second one is dead
function scenes.gunman44(api, s)
  s = walk(api, s, function(s) return s.y == 736 and s.state == 0 and s.x >= 1060 end, "quiet")
  s = walk_to(api, s, 1067)
  api.note("under record 44")
  local cool, dead_for = 0, 0
  while dead_for < 300 do
    local g = find(s, function(o) return o.type == 0x02 and math.abs(o.x - 1071) < 4 and o.y < 700 end)
    cool = cool - 1
    if g and target_ok(g) and s.nshots == 0 and cool <= 0 then
      s = api.step("UA")
      cool = 6
    else
      s = api.step("U")
    end
    if not g then dead_for = dead_for + 1 else dead_for = 0 end
  end
end

-- weapon 2: the crate's pickup taken; then he walks on with single shots only at what stands on
-- his floor, to the lower floor; there the rest of the 30 rounds a press every 20 ticks
function scenes.w2(api, s)
  s = careful(api, s, function(s) return s.weapon == 2 end, {pickups = true})
  api.note("weapon 2")
  s = careful(api, s, function(s) return s.weapon ~= 2 or (s.y == 736 and s.state == 0 and s.x >= 900) end, {pickups = true, cool = 16})
  api.note("the lower floor")
  local n = 0
  while s.weapon == 2 do
    s = api.step("A")
    s = api.hold("", 19)
    n = n + 1
  end
  api.note("weapon 2 spent")
  s = api.hold("", 60)
end

-- weapon 2 against a row: he takes it, walks to x 842 and stands; when two targets stand on his
-- floor on one side, 30 to 170 px away, he turns to them and fires once (three times at most)
function scenes.w2row(api, s)
  s = careful(api, s, function(s) return s.weapon == 2 end, {pickups = true})
  api.note("weapon 2")
  s = walk(api, s, function(s) return s.x >= 842 end, "quiet")
  local fired = 0
  for _ = 1, 700 do
    local nl, nr = 0, 0
    for _, o in ipairs(s.objs) do
      if LEVEL[o.type] and target_ok(o) and math.abs(o.y - s.y) <= 8 then
        local d = o.x - s.x
        if d > 30 and d < 170 then nr = nr + 1 elseif d < -30 and d > -170 then nl = nl + 1 end
      end
    end
    if (nl >= 2 or nr >= 2) and fired < 3 and s.nshots == 0 and s.state == 0 then
      local right = nr >= 2
      if faces_left(s) == right then
        s = api.step(right and "R" or "L")
        s = api.step("")
      elseif (s.hits & 4) == 0 then
        s = api.step("A")
        fired = fired + 1
        api.note("fired at a row")
        s = api.hold("", 24)
      else
        s = api.step("")
      end
    else
      s = api.step("")
    end
  end
end

-- the first bar shot from REFUTE_ARG's x: he walks there (the bar is down by then), fires 6 shots
-- 10 ticks apart and stands
function scenes.barx(api, s)
  local x = tonumber(api.arg)
  s = careful(api, s, function(s) return s.x >= x - 1 end, {nofire = true})
  s = api.hold("", 40)
  for _ = 1, 6 do
    s = api.step((s.hits & 4) == 0 and "A" or "")
    s = api.hold("", 9)
  end
  s = api.hold("", 20)
end

-- his fire rate: at the start he presses attack every other tick for 80 ticks (weapon 0), then holds it 60 ticks
function scenes.rate(api, s)
  s = api.hold("", 45)
  for _ = 1, 40 do
    s = api.step("A")
    s = api.step("")
  end
  s = api.hold("", 30)
  s = api.hold("A", 60)
  s = api.hold("", 30)
  -- straight up, then up-right, one shot each
  s = api.hold("U", 4)
  s = api.step("UA")
  s = api.hold("U", 30)
  s = api.hold("UR", 3)
  s = api.step("URA")
  s = api.hold("UR", 30)
  -- crouched
  s = api.hold("D", 4)
  s = api.step("DA")
  s = api.hold("D", 30)
  -- a jump: its length and height
  s = api.hold("", 10)
  s = api.step("J")
  s = api.hold("", 50)
end

-- the first bar: 12 weapon-0 shots at it once it is down, then two punches
function scenes.bar(api, s)
  s = careful(api, s, function(s) return s.x >= 748 end)
  api.note("at the bar")
  s = api.hold("", 30)
  for _ = 1, 12 do
    s = api.step((s.hits & 4) == 0 and "A" or "")
    s = api.hold("", 7)
  end
  api.note("the shots are done")
  s = careful(api, s, function(s) return s.x >= 800 end)
  s = api.hold("", 30)
end

-- the van left alone but for his body: at the boss point he waits for it and walks into it, again and again
function scenes.vantouch(api, s)
  s = walk(api, s, function(s) return s.boss_point ~= 0 end, "shoot")
  api.note("the boss point")
  s = walk_to(api, s, 1320)
  while true do
    local van = van_of(s)
    if van and target_ok(van) and s.state == 0 then s = api.step("R") else s = api.step("") end
  end
end

-- the van punched: he walks into its window's reach and presses attack whenever the fist is on something
function scenes.vanpunch(api, s)
  s = walk(api, s, function(s) return s.boss_point ~= 0 end, "shoot")
  api.note("the boss point")
  s = walk_to(api, s, 1320)
  while true do
    local van = van_of(s)
    if van and target_ok(van) and s.state == 0 then
      if (s.hits & 4) ~= 0 and (s.joy & 0x10) == 0 then s = api.step("RA") else s = api.step("R") end
    else
      s = api.step("")
    end
  end
end

-- the van fought with standing shots only (no jump)
function scenes.vanstand(api, s)
  s = careful(api, s, function(s) return s.boss_point ~= 0 end)
  api.note("the boss point")
  van_fight(api, s, {stand = true})
end

-- his death and the continue: no shot, no poke; he walks right until he dies, then stands
function scenes.mortal(api, s)
  s = walk(api, s, function(s) return s.x >= 600 end, "quiet")
  api.note("standing")
  while true do s = api.step("") end
end

-- weapon 2 against a row on the lower floor: the quiet walk (the pickup taken, no shot) to the
-- landing at y 736; there he stands, and fires once whenever two targets stand on his floor on one
-- side, 30 to 170 px away (three times at most)
function scenes.w2row2(api, s)
  s = walk(api, s, function(s) return s.y == 736 and s.state == 0 end, "quiet")
  api.note("the lower floor, weapon " .. s.weapon)
  local fired = 0
  for _ = 1, 400 do
    local nl, nr = 0, 0
    for _, o in ipairs(s.objs) do
      if LEVEL[o.type] and target_ok(o) and math.abs(o.y - s.y) <= 8 then
        local d = o.x - s.x
        if d > 30 and d < 170 then nr = nr + 1 elseif d < -30 and d > -170 then nl = nl + 1 end
      end
    end
    if (nl >= 2 or nr >= 2) and fired < 3 and s.nshots == 0 and s.state == 0 then
      local right = nr >= 2
      if faces_left(s) == right then
        s = api.step(right and "R" or "L")
        s = api.step("")
      elseif (s.hits & 4) == 0 then
        s = api.step("A")
        fired = fired + 1
        api.note("fired at a row")
        s = api.hold("", 24)
      else
        s = api.step("")
      end
    else
      s = api.step("")
    end
  end
end

return scenes
