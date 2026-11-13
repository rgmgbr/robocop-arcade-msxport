-- The object table tick by tick under a scripted scene (the truth sheets of maps 2-7's types; run by
-- hand with the Makefile's MAMEENV and MAMEHEADLESS, every run in a folder of its own with
-- -seconds_to_run). Starts a game in a chosen stage (the stage tap of tools/mameplay.lua), plays a
-- named scenario from the first frame the player's state machine runs, and writes one line a machine
-- frame to trace.txt (tools/objtrace.py reads it and keeps one line a logic tick):
--
--   F <frame> k <$FF800A> cam <x> <y> scr <$FF84A2> <$FF8932> e <energy before the poke> held <inputs>
--     | P <$FFB234-$FFB27F> | G <$FFB3C6-$FFB3CB> <score $FFB214-17> <$FFB546> <$FF8FB9> <$FF9838>
--     | O <slot>:<72 bytes> ... | J <slot>:<40 bytes> ... | S <slot>:<16 bytes> ...
--
-- O the objects ($FF8FC8, $48 bytes each, 30 slots), J the enemies' projectiles ($FF983C, 40 bytes
-- each, 30 slots), S RoboCop's shots ($FFB286, 16 bytes each, 10 slots). snd.txt: every sound request
-- (a write of $FF8DD5) with the frame and the writer's PC. spr_<frame>.txt: the sprite RAM as shown
-- at each snapshot (the order of its entries is the drawing order).
--
-- Environment:
--   MAMEOBJ_STAGE   the map (the stage byte $FFB218), default 2
--   MAMEOBJ_SCEN    the scenario (below), default pair_wait
--   MAMEOBJ_DIFF    the DIP "Difficulty" (hex: 0800 Easy, 0c00 Normal, 0400 Hard, 0000 Hardest), default 0c00
--   MAMEOBJ_KEEP    types kept (hex, comma-separated); every other object is freed at the frame's end
--                   (a measurement aid: the scene alone); empty: nothing is freed
--   MAMEOBJ_FRAMES  frames played from control, default 1500
--   MAMEOBJ_SNAP    frames (from control) to snapshot: "a-b/step" or a list "a,b,c"
--   MAMEOBJ_ENERGY  his energy is put back to this (default 24) whenever it is below MAMEOBJ_FLOOR
--                   (default 12): he stays alive and every loss and gain shows in e
--   MAMEOBJ_SCORE   the score at control's start (8 BCD digits, e.g. 00005000), default: untouched
--   MAMEOBJ_WEAPON  his weapon (1-3, 48 rounds) from control's start, default: untouched
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local cpu = manager.machine.devices[":maincpu"]
local ports = manager.machine.ioport.ports
local function env(name, default) local v = os.getenv(name); if v == nil or v == "" then return default end; return v end
local stage = tonumber(env("MAMEOBJ_STAGE", "2"))
local scen = env("MAMEOBJ_SCEN", "pair_wait")
local diff = tonumber(env("MAMEOBJ_DIFF", "0c00"), 16)
local limit = tonumber(env("MAMEOBJ_FRAMES", "1500"))
local energy = tonumber(env("MAMEOBJ_ENERGY", "24"))
local floor = tonumber(env("MAMEOBJ_FLOOR", "12"))
local score0 = os.getenv("MAMEOBJ_SCORE")
local weapon = tonumber(env("MAMEOBJ_WEAPON", "0"))
local keep, keeping = {}, false
for t in env("MAMEOBJ_KEEP", ""):gmatch("%x+") do keep[tonumber(t, 16)] = true; keeping = true end
local snaps, snapspec = {}, env("MAMEOBJ_SNAP", "")
do
  local a, b, s = snapspec:match("^(%d+)%-(%d+)/(%d+)$")
  if a then for f = tonumber(a), tonumber(b), tonumber(s) do snaps[f] = true end
  else for f in snapspec:gmatch("%d+") do snaps[tonumber(f)] = true end end
end

local function dip(name, value)
  local f = ports[":DSW"].fields[name]
  if f then f.user_value = value end
end
dip("Difficulty", diff)

local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
                A = field("P1 Attack"), J = field("P1 Jump")}
local coin, start = field("Coin 1"), field("1 Player Start")

local frames, t0 = 0, nil
-- the stage tap: the game start's write of 1 to the stage byte becomes the chosen map
mameobj_stage = mem:install_write_tap(0xffb218, 0xffb219, "stage_select", function(offset, data, mask)
  if stage > 1 and frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
    return (stage << 8) | (data & 0xff)
  end
end)
-- the sound requests, with the writer's PC
local snd = assert(io.open("snd.txt", "w"))
mameobj_snd = mem:install_write_tap(0xff8dd4, 0xff8dd5, "snd_req", function(offset, data, mask)
  if (mask & 0x00ff) == 0 then return end
  snd:write(string.format("%d %06x %02x\n", t0 and (frames - t0) or -1, cpu.state["PC"].value, data & 0xff))
end)
-- the sprite list as shown: the copy of $FFC000 taken at the last DMA
local shown = {}
mameobj_dma = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)

local OBJ, OBJN, OBJL = 0xff8fc8, 30, 0x48
local function obj(typ, nth)        -- the nth (1-based) object of a type: its address, or nil
  local n = 0
  for k = 0, OBJN - 1 do
    local b = OBJ + OBJL * k
    if mem:read_u8(b) == typ then
      n = n + 1
      if n == (nth or 1) then return b end
    end
  end
end
local function rx() return mem:read_u16(0xffb238) end
local function ox(b) return mem:read_u16(b + 2) end

-- The scenarios: each returns the inputs held this frame (f = frames from control). A press of the
-- attack button is 2 frames down in every 10 (a new press each time).
local seen, since = false, 0
local function tap_a(f) return (f % 10 < 2) and "A" or "" end
local scenarios = {}
-- RoboCop walks right until the pair is there, then stands and never fires: the whole script.
function scenarios.pair_wait(f)
  if obj(3) then seen = true end
  return seen and "" or "R"
end
-- as pair_wait, then fires only while the taker shows himself (+$27 bit 0)
function scenarios.pair_kill(f)
  local t = obj(3)
  if t then seen = true end
  if not seen then return "R" end
  if t and mem:read_u8(t + 0x16) == 0 and (mem:read_u8(t + 0x27) & 1) ~= 0 then return tap_a(f) end
  return ""
end
-- RoboCop steps back 28 px when the pair comes (the taker then walks 25 ticks and more in view, so
-- the hostage can be shot: his +$38), turns to them, and fires only while she can be shot (her +$27)
local x0
function scenarios.pair_hostage(f)
  local h = obj(4)
  if obj(3) and not seen then seen = true; x0 = rx() end
  if not seen then return "R" end
  if x0 then
    if rx() > x0 - 28 then return "L" end
    x0 = nil
  end
  if mem:read_u8(0xffb245) ~= 2 then return "R" end
  if h and mem:read_u8(h + 0x16) == 0 and mem:read_u8(h + 0x18) == 1 and mem:read_u8(h + 0x27) ~= 0 then return tap_a(f) end
  return ""
end
-- as pair_wait, crouched from the moment the pair comes: the taker's bullets pass over him
function scenarios.pair_duck(f)
  if obj(3) then seen = true end
  return seen and "D" or "R"
end
-- RoboCop walks right all the time, never firing: into the pair, through it and on
function scenarios.pair_pass(f) return "R" end
-- as pair_wait, then walks back left 200 frames after the pair came
function scenarios.pair_away(f)
  if obj(3) and not seen then seen = true; since = f end
  if not seen then return "R" end
  if f - since > 200 then return "L" end
  return ""
end
-- as pair_pass with the taker's in-view count (+$38) kept at 26 (measurement only: the hostage can
-- then be shot and touched whenever he hides, without his 25 ticks of walk in view): RoboCop
-- walks into the pair and touches whichever of the two can be touched
function scenarios.pair_touch(f)
  local t = obj(3)
  if t and mem:read_u8(t + 0x16) == 0 then mem:write_u8(t + 0x38, 26) end
  return "R"
end
-- as pair_wait; 120 frames after the pair came the taker's x is put 400 px left of the camera
-- (measurement only: obj_after then removes him as an object out of its margins)
function scenarios.pair_gone(f)
  local t = obj(3)
  if t and not seen then seen = true; since = f end
  if not seen then return "R" end
  if t and f - since == 120 then mem:write_u16(t + 2, mem:read_u16(0xff8f7c) - 400) end
  return ""
end
-- as pair_wait, firing all the time from the moment the pair comes: what his shots do to the pair
-- in each phase (through both while he hides and she cannot be shot yet)
function scenarios.pair_fire(f)
  if obj(3) or obj(4) then seen = true end
  if not seen then return "R" end
  return tap_a(f)
end
-- RoboCop walks right until the chainsaw thug is there, then stands and never fires
function scenarios.saw_wait(f)
  if obj(9) then seen = true end
  return seen and "" or "R"
end
-- as saw_wait, then fires at him whenever he is on the ground on the side RoboCop faces after
-- turning to him (a press of the direction first)
function scenarios.saw_kill(f)
  local t = obj(9)
  if t then seen = true end
  if not seen then return "R" end
  if t and mem:read_u8(t + 0x16) == 0 and mem:read_u8(t + 0x2c) == 0 and mem:read_u8(t + 0x38) >= 4 then
    local side = (ox(t) > rx()) and "R" or "L"
    local aim = mem:read_u8(0xffb245)           -- 2 right, 6 left
    if (side == "R" and aim ~= 2) or (side == "L" and aim ~= 6) then return side end
    return tap_a(f)
  end
  return ""
end
-- as saw_wait, then punches him: steps to him while he attacks and presses attack
function scenarios.saw_punch(f)
  local t = obj(9)
  if t then seen = true end
  if not seen then return "R" end
  if t and mem:read_u8(t + 0x16) == 0 and mem:read_u8(t + 0x38) == 5 then
    local d = ox(t) - rx()
    local side = (d > 0) and "R" or "L"
    if math.abs(d) > 30 then return side end
    return tap_a(f)
  end
  return ""
end
-- as saw_wait, then fires straight up all the time: the leap passes over him
function scenarios.saw_up(f)
  if obj(9) then seen = true end
  if not seen then return "R" end
  return "U" .. tap_a(f)
end
-- the second chainsaw thug of map 2 (spawn 959, 479: it walks in from the right, state 1): the
-- first one (spawn 431) is freed as it comes (measurement only), RoboCop walks right, punching
-- whatever stops him (the crates at x 800-864: standing and crouched punches), until a thug that came from the right is there
local lastx, still = 0, 0
function scenarios.saw2(f)
  for k = 0, OBJN - 1 do
    local b = OBJ + OBJL * k
    if mem:read_u8(b) == 9 and mem:read_u16(b + 0x24) <= 2 and ox(b) < rx() then
      mem:write_u8(b, 0)
      mem:write_u16(0xff8fc6, mem:read_u16(0xff8fc6) - 1)
    end
  end
  if obj(9) then seen = true end
  if seen then return "" end
  if rx() == lastx then still = still + 1 else still = 0 end
  lastx = rx()
  if f > 160 and still > 6 then                      -- stopped: a standing punch, then a crouched one
    local ph = f % 40
    if ph < 2 then return "A" elseif ph >= 16 and ph < 36 then return (ph >= 28 and ph < 30) and "DA" or "D" end
    return "R"
  end
  return "R"
end
local play = assert(scenarios[scen], "unknown scenario " .. scen)

local out = assert(io.open("trace.txt", "w"))
local dbg = assert(io.open("start.txt", "w"))
out:write(string.format("# stage %d scenario %s difficulty %04x keep %s energy %d floor %d\n", stage, scen, diff,
  env("MAMEOBJ_KEEP", "-"), energy, floor))
local function hex(a, n)
  local w = {}
  for i = a, a + n - 1 do w[#w + 1] = string.format("%02x", mem:read_u8(i)) end
  return table.concat(w)
end

mameobj_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 10 and frames < 16) and 1 or 0) end
  if start then start:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if not t0 and frames % 60 == 0 then                -- (the start's progress, for a run that never begins)
    dbg:write(string.format("%d mode %02x stage %02x state %02x flags %02x b3ca %02x 8fb9 %02x list %d x %d\n", frames,
      mem:read_u8(0xff8000), mem:read_u8(0xffb218), mem:read_u8(0xffb240), mem:read_u8(0xffb236),
      mem:read_u8(0xffb3ca), mem:read_u8(0xff8fb9), mem:read_u16(0xffb080), mem:read_u16(0xffb238)))
  end
  -- control begins: in play ($FF8000 bit 1), the chosen map, his state 0, alive, no scripted
  -- sequence ($FFB3CA bits 0-1: the gun's draw) and the play flag $FF8FB9 bit 0
  if not t0 and frames > 100 and (mem:read_u8(0xff8000) & 2) ~= 0 and mem:read_u8(0xffb218) == stage
     and mem:read_u8(0xffb240) == 0 and (mem:read_u8(0xffb236) & 0xc0) == 0
     and (mem:read_u8(0xffb3ca) & 3) == 0 and (mem:read_u8(0xff8fb9) & 1) ~= 0 then
    t0 = frames
    if score0 then for i = 0, 3 do mem:write_u8(0xffb214 + i, tonumber(score0:sub(2 * i + 1, 2 * i + 2), 16)) end end
  end
  local held = ""
  if t0 then held = play(frames - t0) end
  for k, f in pairs(inputs) do f:set_value(held:find(k, 1, true) and 1 or 0) end
  if not t0 then return end
  local f = frames - t0
  local e = mem:read_u8(0xffb242)
  if e < floor then mem:write_u8(0xffb242, energy) end                 -- (measurement only: he stays alive)
  mem:write_u8(0xffb3c6, mem:read_u8(0xffb3c6) & 0x7f)                 -- (the gun in his hand from the start)
  if weapon > 0 and mem:read_u8(0xffb247) ~= weapon then
    mem:write_u8(0xffb247, weapon); mem:write_u8(0xffb248, 0x48)
  end
  local parts = {}
  for k = 0, OBJN - 1 do
    local b = OBJ + OBJL * k
    local t = mem:read_u8(b)
    if t ~= 0 then
      if keeping and not keep[t] then                                    -- (measurement only: the scene alone)
        mem:write_u8(b, 0)
        mem:write_u16(0xff8fc6, mem:read_u16(0xff8fc6) - 1)
      else
        parts[#parts + 1] = k .. ":" .. hex(b, OBJL)
      end
    end
  end
  local proj = {}
  for k = 0, 29 do
    local b = 0xff983c + 40 * k
    if mem:read_u8(b) ~= 0 then proj[#proj + 1] = k .. ":" .. hex(b, 40) end
  end
  local shots = {}
  for k = 0, 9 do
    local b = 0xffb286 + 16 * k
    if mem:read_u8(b) & 0x80 ~= 0 then shots[#shots + 1] = k .. ":" .. hex(b, 16) end
  end
  out:write(string.format("F %d k %d cam %d %d scr %d %d e %d held %s | P %s | G %s %s %02x %02x %02x | O %s | J %s | S %s\n",
    f, mem:read_u16(0xff800a), mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e), mem:read_u16(0xff84a2),
    mem:read_u16(0xff8932), e, held == "" and "-" or held, hex(0xffb234, 76), hex(0xffb3c6, 6), hex(0xffb214, 4),
    mem:read_u8(0xffb546), mem:read_u8(0xff8fb9), mem:read_u8(0xff9838),
    table.concat(parts, " "), table.concat(proj, " "), table.concat(shots, " ")))
  if snaps[f] then
    manager.machine.video:snapshot()
    local s = assert(io.open(string.format("spr_%05d.txt", f), "w"))
    for i = 0, 255 do
      local w0, w1, w2 = shown[4 * i] or 0, shown[4 * i + 1] or 0, shown[4 * i + 2] or 0
      if w0 & 0x8000 ~= 0 then s:write(string.format("%d %04x %04x %04x\n", i, w0, w1, w2)) end
    end
    s:close()
  end
  if f >= limit then
    out:close(); snd:close(); dbg:close()
    manager.machine:exit()
  end
end)
