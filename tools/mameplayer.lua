-- RoboCop's record under scripted inputs (run through `make playerlog`; output build/mame/player).
-- Starts a game (DIPs as tools/mameplay.lua: energy very high, difficulty easy), then plays the
-- timeline below from the first frame the player's state machine runs (state $FFB240 = 0 with his
-- sprite list filled after the stage's intro walk). Every machine frame it writes one line to
-- player.txt: the frame, the inputs held, the record $FFB234-$FFB27F (hex), the camera
-- $FF8F78-$FF8F7F and the player's sprite list ($FFB080: count, then 8-byte entries).
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local function dip(name, value)
  local f = ports[":DSW"].fields[name]
  if f then f.user_value = value end
end
dip("Player Energy", 0x0000)
dip("Difficulty", 0x0800)

local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
                A = field("P1 Attack"), J = field("P1 Jump")}
local coin, start = field("Coin 1"), field("1 Player Start")

-- The timeline, in machine frames from the moment control begins: {length, inputs}.
local long = os.getenv("MAMEPLAYER_LONG") == "1"
local gun = os.getenv("MAMEPLAYER_GUN") == "1"
local weapon = tonumber(os.getenv("MAMEPLAYER_WEAPON") or "")   -- GUN: this weapon instead (1-3)
local clear02 = tonumber(os.getenv("MAMEPLAYER_CLEAR02") or "")  -- OBJS: the frame the type $02 objects go
local snaps = {}    -- MAMEPLAYER_SNAP: frames (from control, comma-separated) to snapshot (snap/robocop/)
for f in (os.getenv("MAMEPLAYER_SNAP") or ""):gmatch("%d+") do snaps[tonumber(f)] = true end
local objs = os.getenv("MAMEPLAYER_OBJS") == "1"   -- walk the stage, log the object table ($48 bytes
                                                     -- each) and the shown sprite list's other entries
local timeline = (long or gun or objs) and {} or {
  {60, ""}, {120, "R"}, {30, ""}, {60, "L"}, {30, ""}, {40, "D"}, {30, "DA"}, {20, ""},
  {4, "J"}, {60, ""}, {4, "RJ"}, {50, "R"}, {30, ""}, {4, "LJ"}, {50, "L"}, {30, ""},
  {30, "A"}, {30, "UA"}, {30, "URA"}, {30, "RA"}, {30, ""}, {30, "ULA"}, {30, "LA"}, {30, "DLA"},
  {30, "DRA"}, {20, ""}, {200, "RA"}, {60, ""},
}
if gun then  -- the gun given at once (a measurement): shoot in each direction
  timeline = {{60, ""},
    {6, "A"}, {30, ""}, {6, "UA"}, {30, "U"}, {6, "URA"}, {30, "UR"}, {6, "LA"}, {30, "L"},
    {6, "ULA"}, {30, "UL"}, {30, "R"}, {6, "DA"}, {30, "D"}, {6, "DLA"}, {30, "DL"}, {20, "R"},
    {4, "J"}, {8, ""}, {6, "A"}, {40, ""}, {4, "J"}, {8, "U"}, {6, "UA"}, {40, ""}, {60, ""}}
end
local low = os.getenv("MAMEPLAYER_LOW") == "1"     -- OBJS: a crouched shot after each one (it
                                                     -- punches the lower crate: past the crates)
if objs then  -- through the stage: right, firing every 12 frames, energy kept full
  for i = 1, 400 do
    timeline[#timeline + 1] = {8, "R"}
    timeline[#timeline + 1] = {4, "RA"}
    if low then timeline[#timeline + 1] = {4, "DA"} end
  end
end
local objlog = objs and assert(io.open("objects.txt", "w"))
if long then  -- walk right for a minute, firing every 20 frames and jumping now and then
  for i = 1, 180 do
    timeline[#timeline + 1] = {16, (i % 9 == 0) and "RJ" or "R"}
    timeline[#timeline + 1] = {4, "RA"}
  end
end
local frames, t0, step, left = 0, nil, 1, nil
-- MAMEPLAYER_WATCH: byte addresses (hex, comma-separated) whose writes are logged to watch.txt when
-- the value changes: the frame (from control), the address, the new value and the writer's PC
local watch = os.getenv("MAMEPLAYER_WATCH") or ""
local cpu = manager.machine.devices[":maincpu"]
local watchlog = (watch ~= "") and assert(io.open("watch.txt", "w"))
local watched, last = {}, {}
mameplayer_watch = {}   -- (globals: a tap held by a local is garbage-collected)
for a in watch:gmatch("%x+") do watched[tonumber(a, 16)] = true end
for addr in pairs(watched) do
  local w = addr & ~1
  mameplayer_watch[#mameplayer_watch + 1] = mem:install_write_tap(w, w + 1, string.format("watch%06x", addr),
    function(offset, data, mask)
      for _, b in ipairs({offset, offset + 1}) do
        local lane = (b == offset) and 0xff00 or 0x00ff
        if watched[b] and (mask & lane) ~= 0 then
          local v = (b == offset) and ((data >> 8) & 0xff) or (data & 0xff)
          if last[b] ~= v then
            last[b] = v
            watchlog:write(string.format("%d %06x %02x pc %06x\n", frames - (t0 or frames), b, v,
              cpu.state["PC"].value))
          end
        end
      end
    end)
end
-- MAMEPLAYER_SOUND=1: every write of the sound CPU to its chips (YM2203 at $0800-$0801, YM3812 at
-- $1000-$1001, the OKI MSM6295 at $3800) and every sound command the 68000 sends (the latch at
-- $30C014), to sound.txt: the emulated time in seconds, the machine frame, the chip, the offset, the
-- byte (docs/SOUND_PLAN.md).
-- MAMEPLAYER_MUTE=fx silences the effects' chips (the YM2203: no FM key on, SSG volumes 0; the OKI:
-- every write a stop), MAMEPLAYER_MUTE=music the music's (the YM3812: no key on), for references of
-- each part alone (make audio MUTE=...); the capture keeps the bytes the CPU wrote.
local soundlog = (os.getenv("MAMEPLAYER_SOUND") == "1") and assert(io.open("sound.txt", "w"))
local mute = os.getenv("MAMEPLAYER_MUTE") or ""
local mute_fx, mute_music = mute == "fx", mute == "music"
mameplayer_sound = {}
if soundlog or mute_fx or mute_music then
  if soundlog then
    soundlog:write("# time frame chip offset data (opn = YM2203, opl = YM3812, oki = MSM6295, cmd = the 68000's)\n")
  end
  local amem = manager.machine.devices[":audiocpu"].spaces["program"]
  local reg = {opn = 0, opl = 0}
  local function tap(space, from, to, name)
    mameplayer_sound[#mameplayer_sound + 1] = space:install_write_tap(from, to, "snd_" .. name,
      function(offset, data, mask)
        if name == "cmd" and (mask & 0x00ff) == 0 then return end
        local off = offset - from
        if soundlog then
          soundlog:write(string.format("%.6f %d %s %x %02x\n", manager.machine.time:as_double(), frames, name,
            off, data & 0xff))
        end
        if name == "oki" then
          if mute_fx then return 0x78 end
        elseif name ~= "cmd" then
          if off == 0 then reg[name] = data & 0xff return end
          local r = reg[name]
          if name == "opn" and mute_fx then
            if r == 0x28 then return data & 0x0f end
            if r >= 8 and r <= 10 then return 0 end
          elseif name == "opl" and mute_music and r >= 0xb0 and r <= 0xb8 then
            return data & 0xdf
          end
        end
      end)
  end
  tap(amem, 0x0800, 0x0801, "opn")
  tap(amem, 0x1000, 0x1001, "opl")
  tap(amem, 0x3800, 0x3800, "oki")
  tap(mem, 0x30c014, 0x30c015, "cmd")
  if soundlog then              -- each request ($FF8DD5, then $199A queues it) with the writer's PC: "req"
    local cpu = manager.machine.devices[":maincpu"]
    mameplayer_sound[#mameplayer_sound + 1] = mem:install_write_tap(0xff8dd4, 0xff8dd5, "snd_req",
      function(offset, data, mask)
        if (mask & 0x00ff) == 0 then return end
        soundlog:write(string.format("%.6f %d req %x %02x\n", manager.machine.time:as_double(), frames,
          cpu.state["PC"].value, data & 0xff))
      end)
  end
end
local shown = {}
mameplayer_tap = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)
local out = assert(io.open("player.txt", "w"))
out:write("# frame inputs | $FFB234-$FFB27F | camera $FF8F78-7F | player list $FFB080\n")

mameplayer_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 10 and frames < 16) and 1 or 0) end
  if start then start:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  local held = ""
  if not t0 and frames > 100 and mem:read_u8(0xffb240) == 0 and mem:read_u16(0xffb080) > 0
     and mem:read_u8(0xffb218) == 1 and (mem:read_u8(0xffb236) & 0x80) == 0 then
    t0 = frames
    left = timeline[1][1]
  end
  if t0 and step <= #timeline then
    held = timeline[step][2]
    left = left - 1
    if left == 0 then
      step = step + 1
      if step <= #timeline then left = timeline[step][1] end
    end
  end
  for k, f in pairs(inputs) do f:set_value(held:find(k, 1, true) and 1 or 0) end
  if t0 and snaps[frames - t0] then manager.machine.video:snapshot() end
  if objs and t0 then
    mem:write_u8(0xffb242, 0x38)  -- (measurement only: his energy kept full)
    if clear02 and frames - t0 == clear02 then  -- (measurement only: the gunmen up high moved far left
      for k = 0, 29 do                          -- of the camera: obj_after removes them as its own)
        local b = 0xff8fc8 + 0x48 * k
        if mem:read_u8(b) == 0x02 then mem:write_u16(b + 2, 0x0040) end
      end
    end
    if frames % 4 == 0 then
      local n = mem:read_u16(0xff8fc6)
      local parts = {}
      for k = 0, 39 do
        local b = 0xff8fc8 + 0x48 * k
        if mem:read_u8(b) ~= 0 then
          local w = {}
          for a = b, b + 0x47 do w[#w + 1] = string.format("%02x", mem:read_u8(a)) end
          parts[#parts + 1] = k .. ":" .. table.concat(w)
        end
      end
      local others = {}   -- the shown sprite list's entries other than RoboCop's and his flash's
      for i = 0, 255 do
        local w0, w1, w2 = shown[4 * i] or 0, shown[4 * i + 1] or 0, shown[4 * i + 2] or 0
        if w0 & 0x8000 ~= 0 and w2 >> 12 ~= 0 and w2 >> 12 ~= 4 then
          others[#others + 1] = string.format("%04x:%04x:%04x", w0, w1, w2)
        end
      end
      objlog:write(string.format("%d cam %d %d robo %d %d b3ca %02x b3c6 %02x n %d | %s | spr %s\n", frames - t0,
        mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e), mem:read_u16(0xffb238), mem:read_u16(0xffb23c),
        mem:read_u8(0xffb3ca), mem:read_u8(0xffb3c6), n, table.concat(parts, " "), table.concat(others, " ")))
    end
  end
  if gun and t0 then  -- (measurement only: his energy kept full, the gun given at once)
    mem:write_u8(0xffb242, 0x38)
    mem:write_u8(0xffb3c6, mem:read_u8(0xffb3c6) & 0x7f)
    if weapon and mem:read_u8(0xffb247) ~= weapon then   -- MAMEPLAYER_WEAPON: that weapon, 48 shots
      mem:write_u8(0xffb247, weapon)
      mem:write_u8(0xffb248, 0x48)
    end
  end
  if t0 then
    local rec = {}
    for a = 0xffb234, 0xffb27f do rec[#rec + 1] = string.format("%02x", mem:read_u8(a)) end
    local cam = {}
    for a = 0xffb3c6, 0xffb3cb do cam[#cam + 1] = string.format("%02x", mem:read_u8(a)) end
    local shots = {}
    for k = 0, 9 do
      local b = 0xffb286 + 16 * k
      if mem:read_u8(b) & 0x80 ~= 0 then
        local w = {}
        for a = b, b + 15 do w[#w + 1] = string.format("%02x", mem:read_u8(a)) end
        shots[#shots + 1] = k .. ":" .. table.concat(w)
      end
    end
    for a = 0xff8f78, 0xff8f7f do cam[#cam + 1] = string.format("%02x", mem:read_u8(a)) end
    local list = {}
    for i = 0, 255 do
      local w0, w1, w2 = shown[4 * i] or 0, shown[4 * i + 1] or 0, shown[4 * i + 2] or 0
      if w0 & 0x8000 ~= 0 and (w2 >> 12 == 0 or w2 >> 12 == 4) then
        list[#list + 1] = string.format("%04x:%04x:%04x", w0, w1, w2)
      end
    end
    local n = #list
    out:write(string.format("%d %s | %s | %s | %d %s | %s\n", frames - t0, held == "" and "-" or held,
      table.concat(rec), table.concat(cam), n, table.concat(list, " "), table.concat(shots, " ")))
  end
  if (t0 and step > #timeline) or frames > 20000 then
    out:close()
    if objlog then objlog:close() end
    if watchlog then watchlog:close() end
    if soundlog then soundlog:close() end
    manager.machine:exit()
  end
end)
