-- A map walked tick by tick, with everything its ordinary objects touch (the truth sheet of map 2's
-- ordinary types, build/archive/m2/arcade/types_map2_truth.md; tools/ticktrace.py reads the trace).
-- tools/mameobjtrace.lua plays named scenes for single types; this one walks a whole map and also logs
-- the solids (crates, pickups), the score and the sound requests on each line.
--
-- A game is started in the chosen map (the stage tap of tools/mameplay.lua). From the first frame
-- RoboCop is in play (his x set, the clock running) a walker or a timeline drives him and one line a
-- machine frame goes to trace.txt:
--
--   <frame> <tick> <held> | <camera x y> | <x y state energy weapon ammo shots $FFB236 $FFB3C6 $FFB3C7
--   $FFB54F $FFB3CA> | <score, 8 BCD digits> | <objects k:72 bytes> | <solids k:22 bytes> |
--   <enemy projectiles k:40 bytes> | <his shots k:16 bytes> | <sound requests pc:code>
--
-- <tick> counts task_19's executions ($473C, the objects' task: a read tap on its first word): the
-- logic ticks. $FF800A, the wait's counter, also advances in main-loop turns that run no task (measured
-- on map 2: three turns for two ticks while the game is busy), so it is not used. A frame whose tick did
-- not change ran no logic: the reader keeps each tick's last line. His energy is rewritten every frame
-- (a measurement aid); the value logged is the one before the rewrite.
--
-- Run by hand with the Makefile's MAMEENV and MAMEHEADLESS, in a folder of its own, with
-- -seconds_to_run. Environment:
--   MAMETICK_MAP     the map ($FFB218), default 2
--   MAMETICK_FRAMES  frames played from control, default 4000
--   MAMETICK_DIFF    the DIP "Difficulty" word (hex: 0800 Easy, 0c00 Normal, 0400 Hard, 0000 Hardest),
--                    default 0c00 (the machine's default)
--   MAMETICK_SCRIPT  "len:inputs,len:inputs,..." (inputs of U D L R A J): a timeline used instead of
--                    the walker
--   MAMETICK_BANDS   "ymin-ymax:inputs;...": the walker's inputs while RoboCop's y is in a band (it
--                    holds R otherwise); map 2 needs 500-700:L (the way down is to the left)
--   MAMETICK_FIRE    the walker presses attack 4 frames in every n (default 12; 0 never)
--   MAMETICK_LOW     1: a crouched attack (D + A, 4 frames) after each one: his punches reach the
--                    lower crates
--   MAMETICK_STOPX   the walker stands still from this x on, MAMETICK_STOPIN its inputs there
--   MAMETICK_GUN     1: the gun at once ($FFB3C6 bit 7 cleared every frame)
--   MAMETICK_WEAPON  n: that weapon at control's start, with MAMETICK_AMMO BCD rounds (hex, default
--                    30: what a pickup gives)
--   MAMETICK_NOFULL  1: his energy is not rewritten
--   MAMETICK_SNAP    frames (from control) to snapshot
--   MAMETICK_POKE    "frame:addr:byte,...": RAM bytes written at those frames (hex address and byte)
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local cpu = manager.machine.devices[":maincpu"]
local ports = manager.machine.ioport.ports
local function dip(name, value)
  local f = ports[":DSW"].fields[name]
  if f then f.user_value = value end
end
dip("Player Energy", 0x0000)
dip("Difficulty", tonumber(os.getenv("MAMETICK_DIFF") or "0c00", 16))
local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
                A = field("P1 Attack"), J = field("P1 Jump")}
local coin, start = field("Coin 1"), field("1 Player Start")
local want = tonumber(os.getenv("MAMETICK_MAP") or "2")
local limit = tonumber(os.getenv("MAMETICK_FRAMES") or "4000")
local fire = tonumber(os.getenv("MAMETICK_FIRE") or "12")
local low = os.getenv("MAMETICK_LOW") == "1"
local stopx = tonumber(os.getenv("MAMETICK_STOPX") or "")
local stopin = os.getenv("MAMETICK_STOPIN") or ""
local gun = os.getenv("MAMETICK_GUN") == "1"
local weapon = tonumber(os.getenv("MAMETICK_WEAPON") or "")
local ammo = tonumber(os.getenv("MAMETICK_AMMO") or "30", 16)
local nofull = os.getenv("MAMETICK_NOFULL") == "1"
local snaps = {}
for f in (os.getenv("MAMETICK_SNAP") or ""):gmatch("%d+") do snaps[tonumber(f)] = true end
local pokes = {}
for f, a, b in (os.getenv("MAMETICK_POKE") or ""):gmatch("(%d+):(%x+):(%x+)") do
  pokes[#pokes + 1] = {tonumber(f), tonumber(a, 16), tonumber(b, 16)}
end
local script = {}
for len, inp in (os.getenv("MAMETICK_SCRIPT") or ""):gmatch("(%d+):(%a*)") do
  script[#script + 1] = {tonumber(len), inp}
end
local bands = {}
for a, b, inp in (os.getenv("MAMETICK_BANDS") or ""):gmatch("(%d+)-(%d+):(%a+)") do
  bands[#bands + 1] = {tonumber(a), tonumber(b), inp}
end
local frames, t0 = 0, nil
-- (globals: a tap or a notifier held by a local is garbage-collected)
mametick_stage_tap = mem:install_write_tap(0xffb218, 0xffb219, "mametick_stage", function(offset, data, mask)
  if frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
    return (want << 8) | (data & 0xff)
  end
end)
local ltick = 0
mametick_t19_tap = mem:install_read_tap(0x473c, 0x473d, "mametick_t19", function(offset, data, mask)
  ltick = ltick + 1
end)
local sounds = {}
mametick_snd_tap = mem:install_write_tap(0xff8dd4, 0xff8dd5, "mametick_snd", function(offset, data, mask)
  if (mask & 0x00ff) == 0 then return end
  sounds[#sounds + 1] = string.format("%x:%02x", cpu.state["PC"].value, data & 0xff)
end)
local out = assert(io.open("trace.txt", "w"))
out:write("# f tick held | camx camy | x y st en wp am sh b236 b3c6 b3c7 b54f b3ca | score | objs | solids | proj | shots | snd\n")
local function hexrange(a, n)
  local w = {}
  for i = a, a + n - 1 do w[#w + 1] = string.format("%02x", mem:read_u8(i)) end
  return table.concat(w)
end
local step, left, lastkey, stuck, jumpleft = 1, nil, 0, 0, 0
mametick_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 10 and frames < 16) and 1 or 0) end
  if start then start:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if not t0 and frames > 130 and mem:read_u8(0xffb218) == want and (mem:read_u8(0xff8000) & 2) ~= 0
     and mem:read_u8(0xffb240) == 0 and (mem:read_u8(0xffb236) & 0x80) == 0 and mem:read_u16(0xffb238) >= 256
     and (mem:read_u8(0xff8fb9) & 1) ~= 0 then
    t0 = frames
    ltick = 0
    out:write(string.format("# control from machine frame %d, map %d, DSW %04x\n", frames, want,
      ports[":DSW"]:read()))
    if weapon then
      mem:write_u8(0xffb247, weapon)
      mem:write_u8(0xffb248, ammo)
    end
  end
  local held = ""
  if t0 then
    local f = frames - t0
    local x, y = mem:read_u16(0xffb238), mem:read_u16(0xffb23c)
    if #script > 0 then
      if not left then left = script[1][1] end
      if step <= #script then
        held = script[step][2]
        left = left - 1
        if left == 0 then step = step + 1; left = script[step] and script[step][1] end
      end
    else
      held = "R"
      for _, b in ipairs(bands) do
        if y >= b[1] and y <= b[2] then held = b[3] end
      end
      local stopped = stopx and x >= stopx
      if stopped then held = stopin end
      if fire > 0 then
        local ph = f % (low and (fire + 4) or fire)
        if ph < 4 then held = held .. "A" elseif low and ph >= fire then held = "DA" end
      end
      if not stopped then      -- stuck for 90 frames: a jump
        local key = x * 4096 + y
        if key ~= lastkey then lastkey = key; stuck = 0 else stuck = stuck + 1 end
        if stuck > 90 then jumpleft = 6; stuck = 0 end
        if jumpleft > 0 then held = held:gsub("A", ""):gsub("D", "") .. "J"; jumpleft = jumpleft - 1 end
      end
    end
    for _, p in ipairs(pokes) do
      if p[1] == f then mem:write_u8(p[2], p[3]) end
    end
    local en = mem:read_u8(0xffb242)
    if not nofull then mem:write_u8(0xffb242, 0x38) end   -- (measurement only: his energy kept full)
    if gun then mem:write_u8(0xffb3c6, mem:read_u8(0xffb3c6) & 0x7f) end   -- (measurement only)
    if mem:read_u16(0xff8fb6) < 0x0100 then mem:write_u16(0xff8fb6, 0x0300) end   -- (measurement only: the clock)
    local objs = {}
    for k = 0, 29 do
      local b = 0xff8fc8 + 0x48 * k
      if mem:read_u8(b) ~= 0 then objs[#objs + 1] = k .. ":" .. hexrange(b, 0x48) end
    end
    local sol = {}
    for k = 0, 9 do
      local b = 0xffb3d6 + 0x16 * k
      if mem:read_u8(b) & 0x80 ~= 0 then sol[#sol + 1] = k .. ":" .. hexrange(b, 0x16) end
    end
    local prj = {}
    for k = 0, 19 do
      local b = 0xff983c + 0x28 * k
      if mem:read_u8(b) ~= 0 then prj[#prj + 1] = k .. ":" .. hexrange(b, 0x28) end
    end
    local sh = {}
    for k = 0, 9 do
      local b = 0xffb286 + 16 * k
      if mem:read_u8(b) & 0x80 ~= 0 then sh[#sh + 1] = k .. ":" .. hexrange(b, 16) end
    end
    out:write(string.format("%d %d %s | %d %d | %d %d %d %d %d %02x %d %02x %02x %02x %02x %02x | %08x | %s | %s | %s | %s | %s\n",
      f, ltick, held == "" and "-" or held, mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e),
      x, y, mem:read_u8(0xffb240), en, mem:read_u8(0xffb247), mem:read_u8(0xffb248), mem:read_u8(0xffb249),
      mem:read_u8(0xffb236), mem:read_u8(0xffb3c6), mem:read_u8(0xffb3c7), mem:read_u8(0xffb54f),
      mem:read_u8(0xffb3ca), mem:read_u32(0xffb214),
      table.concat(objs, " "), table.concat(sol, " "), table.concat(prj, " "), table.concat(sh, " "),
      table.concat(sounds, " ")))
    sounds = {}
    if snaps[f] then manager.machine.video:snapshot() end
    if f >= limit or mem:read_u8(0xffb235) == 7 then out:close(); manager.machine:exit() end
  else
    sounds = {}
  end
  for k, fl in pairs(inputs) do fl:set_value(held:find(k, 1, true) and 1 or 0) end
end)
