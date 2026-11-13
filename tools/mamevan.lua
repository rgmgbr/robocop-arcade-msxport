-- Map 2's boss, the van (type $0C), traced in MAME tick by tick (tools/vanlog.py reads the log).
-- The map is forced by the stage tap of tools/mameplay.lua and walked from its start by a bot (right,
-- left down the staircase, a shot every 8 frames, a jump when stuck), so the boss point comes as in a
-- normal walk. From the boss point ($FFB3D1) a fight script by VAN_MODE takes over.
-- Measurement only: RoboCop's energy is written back to 56 every tick (his loss is logged first).
--
-- One line a LOGIC tick to ticks.txt. The play loop ($3616) waits two VBLs (wait_vbl2, which counts
-- $FF800A), then runs the tasks (prot_task_sequencer $3EEE) unless the last sprite list is still
-- waiting for its VBL ($FF8006): a turn whose work outlasted its two frames is followed by a turn
-- without tasks. A tick here is a turn whose tasks ran (the sequencer's handshake write of 1 to
-- DPRAM[1], $180003); a turn without tasks is logged as "X turn frame ms" and is no tick.
--   T tick frame held ms | R=$FFB234-$FFB27F | C=camx camy lock b540 fb9 | G=$FFB3C6-$FFB3D1
--   | B=$FFB758-$FFB76F | H=b550 b578 b579 b235 b54f | SC=$FFB214-17 TM=$FF8FB6-B9 EN=his energy
--   before the write-back RND=$FF8008 as the tick's tasks saw it (the van's coin, $1D534)
--   | O=slot:72 bytes ... | P=slot:40 bytes ... | S=slot:16 bytes ...
--   (ms = the emulated time of the turn's end, in milliseconds)
-- sound.txt: every request ($FF8DD5, with the writer's PC), every latch write ($30C014) and every
-- latch read of the sound CPU ($3000), with the tick. snaps.txt: snapshot index, tick, frame, label
-- (MAME numbers its snapshots 0000, 0001, ... in snap/robocop/). spr_<n>.bin: the sprite list on
-- screen (the copy of $FFC000 at the last DMA) and pal_<n>.bin (palette RAM) at each snapshot.
--
-- Env:
--   VAN_MODE     fight (default: a jump and one straight shot at the window every VAN_PERIOD ticks,
--                then the passengers) | idle (stand at VAN_X, no attack) | stand (at VAN_X, straight
--                shots from the ground, no jump) | touch (walk into the van) | punch (walk into it
--                mashing attack) | riders (shoot up-right at the roof, then as fight) | walls (left
--                until the van comes, the fight, right through the stopped van for 150 ticks)
--   VAN_X        his x in the fight (default 1330)
--   VAN_WEAPON   1-3: that weapon, 48 rounds, from the boss point
--   VAN_DIFF     easy (default, as the project's other runs) | normal | hard | hardest
--   VAN_TICKS    the limit in ticks after the boss point (default 2500)
--   VAN_PERIOD   ticks between two jump shots (default 48)
--   VAN_SNAPEVERY  a snapshot every n ticks of the fight besides the events (default 0: none)
--   VAN_KEEP     1: the passengers are left alone (fight mode stops shooting at the van's energy 0)
--   VAN_CLEAN    1: the arena's other enemies are removed from the boss point until the van comes
--                (the map's last records: gunmen up high, the thrower on its ledge, ...)
--   VAN_MORTAL   1: his energy is no longer written back from the boss point, and a coin and the
--                start button are pressed every 2 s (a life lost in the fight, then the continue)
-- The run ends 60 ticks into the next round (or at VAN_TICKS); between the rounds it takes a
-- picture every 12 frames (no task runs there).
-- Run (one MAME a folder, MAMEENV and MAMEHEADLESS as in the Makefile):
--   cd <folder> && SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy VAN_MODE=fight mame -noreadconfig \
--     -video none -sound none -keyboardprovider none -mouseprovider none -joystickprovider none \
--     -uifontprovider none -skip_gameinfo -rompath <repo>/arcade -nothrottle -seconds_to_run 400 \
--     -autoboot_script <repo>/tools/mamevan.lua robocop
local cpu = manager.machine.devices[":maincpu"]
local mem = cpu.spaces["program"]
local ports = manager.machine.ioport.ports
local function dip(name, value)
  local f = ports[":DSW"].fields[name]
  if f then f.user_value = value end
end
local DIFF = {easy = 0x0800, normal = 0x0c00, hard = 0x0400, hardest = 0x0000}
local diff = os.getenv("VAN_DIFF") or "easy"
dip("Player Energy", 0x0000)                 -- Very High (as tools/mameplay.lua)
dip("Difficulty", DIFF[diff] or 0x0800)
local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
                A = field("P1 Attack"), J = field("P1 Jump")}
local coin, start = field("Coin 1"), field("1 Player Start")
local mode = os.getenv("VAN_MODE") or "fight"
local standx = tonumber(os.getenv("VAN_X") or "1330")
local weapon = tonumber(os.getenv("VAN_WEAPON") or "")
local limit = tonumber(os.getenv("VAN_TICKS") or "2500")
local period = tonumber(os.getenv("VAN_PERIOD") or "48")
local snapevery = tonumber(os.getenv("VAN_SNAPEVERY") or "0")
local keep = os.getenv("VAN_KEEP") == "1"
local clean = os.getenv("VAN_CLEAN") == "1"
local mortal = os.getenv("VAN_MORTAL") == "1"
local WANT = 2

local frames, t0 = 0, nil          -- machine frames; the frame control began
st7_frame = nil                    -- the frame the end's state 7 was seen
local tick, tick0 = 0, nil         -- logic ticks; the tick of the boss point
local held = ""

-- (globals: a tap or a subscription held by a local is garbage-collected)
van_stage = mem:install_write_tap(0xffb218, 0xffb219, "van_stage", function(offset, data, mask)
  if frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
    return (WANT << 8) | (data & 0xff)
  end
end)

local shown = {}
van_dma = mem:install_write_tap(0x30c012, 0x30c013, "van_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)

local snd = assert(io.open("sound.txt", "w"))
snd:write("# tick frame kind value [pc] (req = $FF8DD5 written, cmd = the latch $30C014, rd = the sound CPU reads $3000)\n")
van_req = mem:install_write_tap(0xff8dd4, 0xff8dd5, "van_req", function(offset, data, mask)
  if t0 and (mask & 0x00ff) ~= 0 then
    snd:write(string.format("%d %d req %02x pc %06x\n", tick, frames, data & 0xff, cpu.state["PC"].value))
  end
end)
van_cmd = mem:install_write_tap(0x30c014, 0x30c015, "van_cmd", function(offset, data, mask)
  if t0 and (mask & 0x00ff) ~= 0 then
    snd:write(string.format("%d %d cmd %02x t %.6f\n", tick, frames, data & 0xff, manager.machine.time:as_double()))
  end
end)
local amem = manager.machine.devices[":audiocpu"].spaces["program"]
van_rd = amem:install_read_tap(0x3000, 0x3000, "van_rd", function(offset, data, mask)
  if t0 then
    snd:write(string.format("%d %d rd %02x t %.6f\n", tick, frames, data & 0xff, manager.machine.time:as_double()))
  end
end)

local snaplog = assert(io.open("snaps.txt", "w"))
snaplog:write("# index tick frame label (snap/robocop/<index>.png; spr_<index>.bin, pal_<index>.bin)\n")
local nsnap = 0
local pending = {}                 -- labels asked this tick: taken at the next machine frame
local function snap(label) pending[#pending + 1] = label end
local function take(label)
  manager.machine.video:snapshot()
  snaplog:write(string.format("%04d %d %d %s\n", nsnap, tick, frames, label))
  local f = assert(io.open(string.format("spr_%04d.bin", nsnap), "wb"))
  for i = 0, 0x3ff do f:write(string.pack(">I2", shown[i] or 0)) end
  f:close()
  f = assert(io.open(string.format("pal_%04d.bin", nsnap), "wb"))
  for a = 0x310000, 0x3107fe, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  for a = 0x314000, 0x3147fe, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  f:close()
  nsnap = nsnap + 1
end

local function hex(from, to)
  local w = {}
  for a = from, to do w[#w + 1] = string.format("%02x", mem:read_u8(a)) end
  return table.concat(w)
end

-- the van and what the fight script needs, read from the object table
local function scan()
  local van, targets = nil, {}
  for k = 0, 29 do
    local b = 0xff8fc8 + 0x48 * k
    local t = mem:read_u8(b)
    if t == 0x0c then
      van = {b = b, x = mem:read_u16(b + 2), y = mem:read_u16(b + 6), e = mem:read_u8(b + 0x17),
             f3b = mem:read_u8(b + 0x3b), flash = mem:read_u8(b + 0x2b), door = mem:read_u8(b + 0x39),
             n = mem:read_u8(b + 0x47), age = mem:read_u16(b + 0x24)}
    elseif t ~= 0 and t ~= 0x0e and t ~= 0x1e then
      targets[#targets + 1] = {b = b, t = t, v = mem:read_u8(b + 1), x = mem:read_u16(b + 2), y = mem:read_u16(b + 6),
        dying = mem:read_u8(b + 0x16), hit = mem:read_u8(b + 0x27), b23 = mem:read_u8(b + 0x23)}
    end
  end
  return van, targets
end

local out = assert(io.open("ticks.txt", "w"))
out:write(string.format("# mode %s x %d weapon %s difficulty %s period %d\n", mode, standx, tostring(weapon), diff, period))
local last = {}                    -- last tick's values, for the event snapshots
local done = false
local function finish()
  if done then return end
  done = true
  out:close(); snd:close(); snaplog:close()
  manager.machine:exit()
end

local ran, rnd = false, 0           -- rnd: $FF8008 as this tick's tasks see it (the van's coin, $1D534)
van_seq = mem:install_write_tap(0x180002, 0x180003, "van_seq", function(offset, data, mask)
  if (mask & 0x00ff) ~= 0 and (data & 0xff) == 1 then ran = true; rnd = mem:read_u16(0xff8008) end
end)
local turn = 0
van_tick = mem:install_write_tap(0xff800a, 0xff800b, "van_tick", function(offset, data, mask)
  turn = turn + 1
  if not ran then
    if t0 and not done then out:write(string.format("X %d %d %.3f\n", turn, frames, manager.machine.time:as_double() * 1000)) end
    return
  end
  ran = false
  tick = tick + 1
  if not t0 or done then return end
  local en = mem:read_u8(0xffb242)
  local parts, projs, shots = {}, {}, {}
  for k = 0, 29 do
    local b = 0xff8fc8 + 0x48 * k
    if mem:read_u8(b) ~= 0 then parts[#parts + 1] = k .. ":" .. hex(b, b + 0x47) end
  end
  for k = 0, 29 do
    local b = 0xff983c + 40 * k
    if mem:read_u8(b) ~= 0 then projs[#projs + 1] = k .. ":" .. hex(b, b + 39) end
  end
  for k = 0, 9 do
    local b = 0xffb286 + 16 * k
    if mem:read_u8(b) & 0x80 ~= 0 then shots[#shots + 1] = k .. ":" .. hex(b, b + 15) end
  end
  out:write(string.format("T %d %d %s %.3f | R=%s | C=%d %d %x %x %02x | G=%s | B=%s | H=%d %d %d %d %d | SC=%s TM=%s EN=%d RND=%04x | O=%s | P=%s | S=%s\n",
    tick, frames, held == "" and "-" or held, manager.machine.time:as_double() * 1000, hex(0xffb234, 0xffb27f),
    mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e), mem:read_u8(0xff8fa9), mem:read_u8(0xffb540), mem:read_u8(0xff8fb9),
    hex(0xffb3c6, 0xffb3d1), hex(0xffb758, 0xffb76f),
    mem:read_u16(0xffb550), mem:read_u8(0xffb578), mem:read_u8(0xffb579), mem:read_u8(0xffb235), mem:read_u8(0xffb54f),
    hex(0xffb214, 0xffb217), hex(0xff8fb6, 0xff8fb9), en, rnd,
    table.concat(parts, " "), table.concat(projs, " "), table.concat(shots, " ")))
  if en ~= 0x38 and mem:read_u8(0xffb235) == 0 and not (mortal and tick0) then mem:write_u8(0xffb242, 0x38) end

  -- the events worth a picture
  local van = scan()
  local cur = {d1 = mem:read_u8(0xffb3d1), cd = mem:read_u8(0xffb3cd), st = mem:read_u8(0xffb235),
               n = mem:read_u8(0xffb76f), g = mem:read_u8(0xffb76d), np = #projs}
  if cur.d1 == 1 and last.d1 == 0 then tick0 = tick; snap("boss_point") end
  if clean and tick0 and tick - tick0 <= 62 then
    -- (measurement only: the arena's other enemies and their grenades go, as obj_after removes an
    -- object: the type cleared, the count one less; the scenery $0A/$0B stays)
    for k = 0, 29 do
      local b = 0xff8fc8 + 0x48 * k
      local t = mem:read_u8(b)
      if t ~= 0 and t ~= 0x0a and t ~= 0x0b and t ~= 0x0e then
        mem:write_u16(b, 0)
        mem:write_u16(0xff8fc6, mem:read_u16(0xff8fc6) - 1)
      end
    end
  end
  if tick0 then
    if cur.cd ~= last.cd then snap("b3cd_" .. cur.cd) end
    if cur.st ~= last.st then snap("state_" .. cur.st) end
    if cur.n ~= last.n then snap("passenger_" .. cur.n); last.pn = tick end
    if last.pn and (tick - last.pn == 8 or tick - last.pn == 17 or tick - last.pn == 24) then
      snap("passenger_" .. cur.n .. "_plus" .. (tick - last.pn))
    end
    if cur.g ~= last.g and (cur.g >> 4) ~= 0 then snap("gun_fire") end
    if cur.g ~= last.g and last.g and (last.g >> 4) ~= 0 and (cur.g >> 4) == 0 then snap("gun_after") end
    if van then
      if not last.van then snap("van_spawn"); last.vt = tick end
      if last.vt and (tick - last.vt == 8 or tick - last.vt == 20 or tick - last.vt == 36 or tick - last.vt == 60) then
        snap("van_in_" .. (tick - last.vt))
      end
      if van.flash ~= 0 and (last.flash or 0) == 0 then snap("hit_flash_e" .. van.e); last.ft = tick end
      if last.ft and tick - last.ft == 1 then snap("hit_flash_plus1") end
      if last.ft and tick - last.ft == 2 then snap("hit_flash_plus2") end
      if van.f3b ~= last.f3b then snap(string.format("van_3b_%02x", van.f3b)); last.bt = tick end
      if last.bt and (tick - last.bt == 3 or tick - last.bt == 6 or tick - last.bt == 9) then
        snap(string.format("van_3b_%02x_plus%d", van.f3b, tick - last.bt))
      end
      if van.door ~= last.door then snap("door_" .. van.door) end
      last.flash, last.f3b, last.door = van.flash, van.f3b, van.door
    end
    last.van = van ~= nil
    if snapevery > 0 and (tick - tick0) % snapevery == 0 then snap("every") end
    if cur.st >= 3 and last.clear == nil and mem:read_u16(0xffb53a) == 0xa0 then last.clear = tick; snap("stage_clear_text") end
    if last.clear and (tick - last.clear == 40 or tick - last.clear == 120) then snap("stage_clear_plus" .. (tick - last.clear)) end
    if cur.st == 7 and last.st7 == nil then last.st7 = tick; st7_frame = frames end
    if tick - tick0 >= limit or (last.st7 and tick - last.st7 >= 60) then finish() end
  end
  last.d1, last.cd, last.st, last.n, last.g, last.np = cur.d1, cur.cd, cur.st, cur.n, cur.g, cur.np
end)

-- the walk to the boss point (the night's R1 walker)
local lastkey, stuck, jumpleft = 0, 0, 0
local function walker(f, x, y)
  local h = "R"
  if y >= 501 and y <= 700 then h = "L" end
  if f % 8 < 2 then h = h .. "A" end
  local key = x * 4096 + y
  if key ~= lastkey then lastkey = key; stuck = 0 else stuck = stuck + 1 end
  if stuck > 50 then jumpleft = 6; stuck = 0 end
  if jumpleft > 0 then h = h:gsub("A", "") .. "J"; jumpleft = jumpleft - 1 end
  return h
end

-- the fight scripts; ft = ticks since the boss point
local jumpat, shotat, walls_t = nil, nil, nil
local settled = false
local function go_to(x, target)        -- walk to target; once there, stay unless 24 px off (a turn moves him 2)
  if settled and math.abs(x - target) <= 24 then return "" end
  settled = false
  if x < target - 3 then return "R" end
  if x > target + 3 then return "L" end
  settled = true
  return ""
end
local function fighter(ft, x, y)
  local van, targets = scan()
  local facing_left = mem:read_u8(0xffb245) >= 4
  if weapon and mem:read_u8(0xffb247) ~= weapon then
    mem:write_u8(0xffb247, weapon)
    mem:write_u8(0xffb248, 0x48)
  end
  if mode == "idle" then
    local h = go_to(x, standx)
    if h == "" and facing_left and tick % 16 == 0 then h = "R" end
    return h
  end
  if mode == "stand" then              -- stand at VAN_X facing right, a straight shot every 8 ticks, no jump
    local h = go_to(x, standx)
    if h ~= "" then return h end
    if facing_left then return "R" end
    return (tick % 8 < 2) and "A" or ""
  end
  if mode == "touch" or mode == "punch" then
    if not van or van.age < 40 then return go_to(x, standx) end
    if van.f3b & 0x10 ~= 0 then return go_to(x, standx) end
    local h = "R"
    if mode == "punch" and tick % 4 < 2 then h = "RA" end
    return h
  end
  if mode == "walls" then
    -- the camera's lock and the edges: left until the van comes, then the fight; once the van has
    -- stopped, right through it for 150 ticks, then the fight again
    if not van then return "L" end
    if (van.f3b & 0x04) ~= 0 then
      walls_t = walls_t or tick
      if tick - walls_t < 150 then return "R" end
    end
  end
  -- fight and riders
  if not van then return go_to(x, standx) end
  local alive = van.e > 0 and (van.f3b & 0x10) == 0
  if alive then
    if mode == "riders" then
      local riders = 0
      for _, o in ipairs(targets) do
        if o.t == 0x01 and o.v == 5 and o.dying == 0 then riders = riders + 1 end
      end
      if riders > 0 then
        -- an up-right shot from (x + 28, y - 60) by (+8.5, -11.25) a tick passes the riders' boxes
        -- (y 595-655) 45-88 px ahead; 98-108 px left of the van's x it misses the window's box
        local d = van.x - x
        if d >= 98 and d <= 110 and mem:read_u8(0xffb240) == 0 then
          return (tick % 8 < 2) and "URA" or ((tick % 8 < 4) and "UR" or "")
        end
        if d > 110 then return "R" end
        return "L"
      end
    end
    -- a jump every `period` ticks, one shot when he is 10 px up or more
    local h = go_to(x, standx)
    if h ~= "" and mem:read_u8(0xffb240) == 0 then return h end
    if van.age < 30 then return (facing_left and tick % 16 == 0) and "R" or "" end
    if mem:read_u8(0xffb240) == 0 then
      if facing_left then return "R" end
      if not jumpat or tick - jumpat >= period then jumpat = tick; shotat = nil end
      if tick - jumpat < 2 then return "J" end
      return ""
    elseif mem:read_u8(0xffb240) == 1 then
      if not shotat and y <= 726 then shotat = tick end
      if shotat and tick - shotat < 2 then return "A" end
      return ""
    end
    return ""
  end
  if keep then return go_to(x, standx) end
  -- the passengers: face the nearest one that can be hit, a shot every 6 frames
  local best, bd = nil, 9999
  for _, o in ipairs(targets) do
    if o.dying == 0 and (o.hit & 0x0b) ~= 0 and (o.b23 & 2) ~= 0 and math.abs(o.y - y) < 40 then
      local d = math.abs(o.x - x)
      if d < bd then best, bd = o, d end
    end
  end
  if best then
    local left = best.x < x
    if left ~= facing_left then return left and "L" or "R" end
    return (frames % 6 < 3) and "A" or ""
  end
  local h = go_to(x, standx)
  if h == "" and facing_left then h = "R" end
  return h
end

van_frame = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if done then return end
  local again = mortal and tick0 ~= nil      -- a coin and the start button every 2 s: the continue
  if coin then coin:set_value(((frames >= 10 and frames < 16) or (again and frames % 120 < 6)) and 1 or 0) end
  if start then start:set_value(((frames >= 60 and frames < 66) or (again and frames % 120 >= 40 and frames % 120 < 46)) and 1 or 0) end
  if not t0 and frames > 130 and mem:read_u8(0xffb218) == WANT and (mem:read_u8(0xff8000) & 2) ~= 0
     and mem:read_u8(0xffb240) == 0 and (mem:read_u8(0xffb236) & 0x80) == 0 then
    t0 = frames
    last.d1, last.cd, last.st, last.n, last.g = 0, 0, 0, mem:read_u8(0xffb76f), mem:read_u8(0xffb76d)
    out:write(string.format("# control from machine frame %d, tick %d; $30C004 = %02x\n", frames, tick, mem:read_u8(0x30c004)))
  end
  held = ""
  if t0 then
    local x, y = mem:read_u16(0xffb238), mem:read_u16(0xffb23c)
    if not tick0 then
      held = walker(frames - t0, x, y)
    elseif mem:read_u8(0xffb235) == 0 then
      held = fighter(tick - tick0, x, y)
    end
    -- between the rounds no task runs (the shutter, the round's text, the award): a picture every 12 frames
    if st7_frame and frames > st7_frame and frames - st7_frame <= 372 and (frames - st7_frame) % 12 == 0 then
      pending[#pending + 1] = "state7_frame_plus" .. (frames - st7_frame) .. "_score_" .. hex(0xffb214, 0xffb217)
    end
    if #pending > 0 then take(table.concat(pending, "+")) end
    pending = {}
    if frames - t0 > 60000 then finish() end
  end
  for k, fl in pairs(inputs) do fl:set_value(held:find(k, 1, true) and 1 or 0) end
end)
