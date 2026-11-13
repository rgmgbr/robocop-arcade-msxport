-- The refuter's tracer: map 2 (or any round) reached BY PLAY, with the machine's own DIP switches,
-- driven through MAME's input ports, a trace line every logic tick. It shares no code with
-- tools/mamewalk.lua, mametick.lua, mameobjtrace.lua or mamevan.lua: it exists to check their numbers
-- (build/archive/m2/arcade/refute_run.md), so the round is not set by a tap, the keys are not fed
-- by a tap, and a tick is counted three ways (below).
--
-- The game. A coin at frame 60 and the start at 120. The rounds before REFUTE_ROUND are played by a
-- bot through the input ports (right, right + attack, crouch + attack by pass), his energy and the
-- clock written back (the only pokes before the round; none of them touches an enemy). The round
-- under test begins when the game itself gets there.
--
-- Ticks. A pass of the play loop begins when wait_vbl2 ($17E8) counts it in $FF800A (a write tap,
-- the PC inside wait_vbl2). Whether the pass's tasks ran is taken three ways, all logged:
--   a  the opcode fetches of task_19's first word ($473C, the objects' task) during the pass
--   b  the same for task_07 ($27BC, the spawner)
--   r  the play loop's test of $FF8006 (the read at PC $3644) read 0
-- A line is written at the start of the pass after one whose tasks ran (a > 0): the state after
-- that tick. tools/refute.py also checks every object's own age (+$24) against the lines.
--
-- Keys. The pilot (REFUTE_PILOT, a Lua file returning a table of scenes; REFUTE_SCENE names one) is
-- a coroutine: api.step(keys) holds KEYS (letters of U D L R A J) and returns the state after the
-- next tick. The keys go to the P1 input fields at once and MAME latches them at the next frame, so
-- the game reads them one pass later than the line they were decided on (the `j` of the line shows
-- what the tick really read: $FF8DD0 / $FF8DD1).
--
-- Environment:
--   REFUTE_ROUND    the round under test, 1-9 (default 2 = map 2)
--   REFUTE_PILOT, REFUTE_SCENE   the scenes file and the scene's name (default: no key)
--   REFUTE_TICKS    the trace's length in ticks (default 3000); it also ends with the round
--   REFUTE_DIFF     easy, normal, hard, hardest: the DIP "Difficulty" set; unset: not touched
--   REFUTE_PENERGY  low, medium, high, veryhigh: the DIP "Player Energy" set; unset: not touched
--   REFUTE_ENERGY   none (default): his energy is his own in the round; keep: written back to its
--                   maximum after each line; floor: back to 30 whenever it is under 14 (each line
--                   shows the value before the write)
--   REFUTE_CLOCK    keep: a minute more whenever the clock is under 1:00
--   REFUTE_SNAPAT   "t,t,...": snapshots of those ticks (snap/tNNNNN.png), REFUTE_SNAPEVERY N
--   REFUTE_FRAMES   N: frames.txt, a line a frame, from the end state 4 of the round before to
--                   tick N, and from the round's own end state 4 to REFUTE_AFTER frames after its
--                   play loop's last pass (default 500); a snapshot every REFUTE_FRAMESNAP frames
--                   (default 6; snap/fNNNNNN.png)
--   REFUTE_CONTINUE 1: a coin and the start button when the play loop has stopped for 90 frames
--                   inside the round (the continue screen)
--   REFUTE_ARG      free text for the scene (api.arg)
-- Output (the current directory): trace.txt, sound.txt, frames.txt, snap/, and the run's log.
local machine = manager.machine
local cpu = machine.devices[":maincpu"]
local mem = cpu.spaces["program"]
local scr = machine.screens[":screen"]
local ports = machine.ioport.ports

local function env(name, default)
  local v = os.getenv("REFUTE_" .. name)
  if v == nil or v == "" then return default end
  return v
end

local round = tonumber(env("ROUND", "2"))
local max_ticks = tonumber(env("TICKS", "3000"))
local energy_mode = env("ENERGY", "none")
local clock_keep = env("CLOCK", "") == "keep"
local snap_every = tonumber(env("SNAPEVERY", "0"))
local snap_at = {}
for t in env("SNAPAT", ""):gmatch("%d+") do snap_at[tonumber(t)] = true end
local frames_to = tonumber(env("FRAMES", "-1"))
local frame_snap = tonumber(env("FRAMESNAP", "6"))
local after = tonumber(env("AFTER", "500"))
local want_continue = env("CONTINUE", "") == "1"

-- The DIP switches: touched only when asked
local DIFF = {easy = 0x0800, normal = 0x0c00, hard = 0x0400, hardest = 0x0000}
local PENERGY = {low = 0x0100, medium = 0x0300, high = 0x0200, veryhigh = 0x0000}
local dsw = ports[":DSW"]
if env("DIFF", nil) then dsw.fields["Difficulty"].user_value = assert(DIFF[env("DIFF", "")], "REFUTE_DIFF") end
if env("PENERGY", nil) then dsw.fields["Player Energy"].user_value = assert(PENERGY[env("PENERGY", "")], "REFUTE_PENERGY") end

local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
  error("no input field " .. name)
end
local coin, start = field("Coin 1"), field("1 Player Start")
local KEYS = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
              A = field("P1 Attack"), J = field("P1 Jump")}
local held = ""
local function set_keys(keys)
  held = keys or ""
  for k, f in pairs(KEYS) do f:set_value(held:find(k, 1, true) and 1 or 0) end
end

local function s16(v) if v >= 0x8000 then return v - 0x10000 end return v end
local function s32(v) if v >= 0x80000000 then return v - 0x100000000 end return v end
local function hexs(s) return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end)) end
local function hexr(a, n) return hexs(mem:read_range(a, a + n - 1, 8)) end

local OBJ, OBJ_N, OBJ_LEN = 0xff8fc8, 30, 0x48
local PRJ, PRJ_N, PRJ_LEN = 0xff983c, 30, 0x28
local SHOT, SHOT_N, SHOT_LEN = 0xffb286, 10, 0x10
local SOLID, SOLID_N, SOLID_LEN = 0xffb3d6, 10, 0x16

-- State
local frames = 0
local tick                 -- the round's logic tick (nil before line 0)
local passes, lags = 0, 0
local in_round = false
local n19, n07, n3eee, ready0 = 0, 0, 0, nil
local pcs = {}             -- the PCs seen at the $FF800A write tap (the log shows them)
local snd_line, snd_frame = {}, {}
local last_req = {v = -1, pc = 0}
local events = {}
local snap_pending
local finish, finished = nil, false
local pre_frames, post_frames = false, false
local post_left
local last_pass_frame = 0
local cont_step, cont_frame = 0, 0
local bot_pass = 0
local pilot_co, pilot_keys = nil, ""
local snaps_asked = {}
local notes = {}

local trace = assert(io.open("trace.txt", "w"))
local sound = assert(io.open("sound.txt", "w"))
local framelog = (frames_to >= 0) and assert(io.open("frames.txt", "w")) or nil
sound:write("# frame tick cmd pc: every write to the sound latch $30C014; pc = the PC at the request's write to $FF8DD5\n",
  "# (the latch's own PC when no request matches); tick = the line the command belongs to (-1 before line 0)\n")
if framelog then
  framelog:write("# frame tick end($FFB235) round($FFB21D) map score clock v1waits tune_step($FF9D08) b3ca nobj snap sounds\n")
end

local function read_objs()
  local list = {}
  for k = 0, OBJ_N - 1 do
    local b = OBJ + OBJ_LEN * k
    local t = mem:read_u8(b)
    if t ~= 0 then
      list[#list + 1] = {slot = k, type = t, variant = mem:read_u8(b + 1),
        x = s16(mem:read_u16(b + 2)), y = s16(mem:read_u16(b + 6)),
        fx = s32(mem:read_u32(b + 2)) / 65536, fy = s32(mem:read_u32(b + 6)) / 65536,
        vx = s32(mem:read_u32(b + 0xa)) / 65536, vy = s32(mem:read_u32(b + 0xe)) / 65536,
        frame = mem:read_u8(b + 0x12), pal = mem:read_u8(b + 0x13), face = mem:read_u8(b + 0x14),
        dying = mem:read_u8(b + 0x16), energy = mem:read_u8(b + 0x17), act = mem:read_u8(b + 0x18),
        tmr = mem:read_u16(b + 0x1a), gun = mem:read_u8(b + 0x1e), b23 = mem:read_u8(b + 0x23),
        age = mem:read_u16(b + 0x24), hit = mem:read_u8(b + 0x27), list = mem:read_u8(b + 0x28),
        drawn = mem:read_u8(b + 0x29), flash = mem:read_u8(b + 0x2b), air = mem:read_u8(b + 0x2c),
        st = mem:read_u8(b + 0x38), base = b}
    end
  end
  return list
end
local function read_solids()
  local list = {}
  for k = 0, SOLID_N - 1 do
    local b = SOLID + SOLID_LEN * k
    if mem:read_u8(b) ~= 0 then
      list[#list + 1] = {slot = k, flags = mem:read_u8(b), type = mem:read_u8(b + 1),
        x = s16(mem:read_u16(b + 2)), y = s16(mem:read_u16(b + 6)), timer = mem:read_u16(b + 0x10)}
    end
  end
  return list
end
local function read_state()
  local s = {}
  s.tick, s.frame = tick, frames
  s.cam_x, s.cam_y = mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e)
  s.x, s.y = s16(mem:read_u16(0xffb238)), s16(mem:read_u16(0xffb23c))
  s.state, s.flags = mem:read_u8(0xffb240), mem:read_u8(0xffb236)
  s.energy, s.energy_max = mem:read_u8(0xffb242), mem:read_u8(0xffb243)
  s.dir, s.aim = mem:read_u8(0xffb244), mem:read_u8(0xffb245)
  s.weapon, s.ammo, s.shots = mem:read_u8(0xffb247), mem:read_u8(0xffb248), mem:read_u8(0xffb249)
  s.hits, s.push, s.script = mem:read_u8(0xffb3c6), mem:read_u8(0xffb3c7), mem:read_u8(0xffb3ca)
  s.joy, s.joy_new = mem:read_u8(0xff8dd0), mem:read_u8(0xff8dd1)
  s.endst, s.dead = mem:read_u8(0xffb235), mem:read_u8(0xffb234)
  s.boss_seq, s.boss_point = mem:read_u8(0xffb3cd), mem:read_u8(0xffb3d1)
  s.score, s.clock = mem:read_u32(0xffb214), mem:read_u16(0xff8fb6)
  s.map, s.round = mem:read_u8(0xffb218), mem:read_u8(0xffb21d)
  s.objs, s.solids = read_objs(), read_solids()
  s.nshots = 0
  for k = 0, SHOT_N - 1 do
    if mem:read_u8(SHOT + SHOT_LEN * k) & 0x80 ~= 0 then s.nshots = s.nshots + 1 end
  end
  return s
end

local function header()
  local f = dsw.fields
  trace:write(string.format("# tools/mamerefute.lua: round %d reached by play; scene %s; DIP port :DSW reads %04x (Difficulty field %04x, Player Energy field %04x%s%s); $30C004 reads %04x\n",
    round, env("SCENE", "none"), dsw:read(), f["Difficulty"].user_value, f["Player Energy"].user_value,
    env("DIFF", nil) and ", Difficulty SET" or ", not touched", env("PENERGY", nil) and ", Player Energy SET" or "",
    mem:read_u16(0x30c004)))
  trace:write(string.format("# line 0 at frame %d; map $FFB218 = %d, round $FFB21D = %d, story $FFB21E = %d; energy poke %s; clock %s\n",
    frames, mem:read_u8(0xffb218), mem:read_u8(0xffb21d), mem:read_u8(0xffb21e), energy_mode, clock_keep and "kept" or "its own"))
  trace:write("# the PCs of the $FF800A write tap so far: ")
  for pc, n in pairs(pcs) do trace:write(string.format("%06x x%d ", pc, n)) end
  trace:write("\n# T tick f frame p pass lg lag-passes a task_19-fetches b task_07-fetches q $3EEE-fetches r $FF8006-read-0 k keys-held j $FF8DD0 $FF8DD1\n",
    "# | G cam x y lk $FF8FA9 $FFB540 pt score ck clock.$FF8FB8.$FF8FB9 sp spawn-pointer-$FF8DCC no $FF8FC6 np $FF983A ia $FF800A i8 $FF8008\n",
    "#     sy $FF84A2 $FF8932 (the layers' y scroll) sk $FFB546 (shake) vc $FFB552 (voice count) pr $FF9838 (pairs) tn $FF9D08 eb $FFB578 $FFB579 $FFB550\n",
    "# | R $FFB234-$FFB27F | B $FFB3C0-$FFB3D5 | V $FFB540-$FFB57F | W $FFB750-$FFB77F\n",
    "# | O objects slot:72 bytes | P projectiles slot:40 bytes | H his shots slot:16 bytes | C solids slot:22 bytes\n",
    "# | S sounds cmd@pc | E object-table events (+slot:type.variant/pc, -slot:type/pc, ~slot:old>new/pc; obj_spawn adds the record's address)\n")
end

local function log_line()
  local o, p, h, c = {}, {}, {}, {}
  for k = 0, OBJ_N - 1 do
    local b = OBJ + OBJ_LEN * k
    if mem:read_u8(b) ~= 0 then o[#o + 1] = k .. ":" .. hexr(b, OBJ_LEN) end
  end
  for k = 0, PRJ_N - 1 do
    local b = PRJ + PRJ_LEN * k
    if mem:read_u8(b) ~= 0 then p[#p + 1] = k .. ":" .. hexr(b, PRJ_LEN) end
  end
  for k = 0, SHOT_N - 1 do
    local b = SHOT + SHOT_LEN * k
    if mem:read_u8(b) ~= 0 then h[#h + 1] = k .. ":" .. hexr(b, SHOT_LEN) end
  end
  for k = 0, SOLID_N - 1 do
    local b = SOLID + SOLID_LEN * k
    if mem:read_range(b, b + SOLID_LEN - 1, 8) ~= string.rep("\0", SOLID_LEN) then c[#c + 1] = k .. ":" .. hexr(b, SOLID_LEN) end
  end
  trace:write(string.format("T %d f %d p %d lg %d a %d b %d q %d r %s k %s j %02x %02x",
    tick, frames, passes, lags, n19, n07, n3eee, tostring(ready0), held == "" and "-" or held,
    mem:read_u8(0xff8dd0), mem:read_u8(0xff8dd1)),
    string.format(" | G cam %d %d lk %02x %02x pt %08x ck %04x.%d.%x sp %06x no %d np %d ia %04x i8 %04x sy %d %d sk %d vc %d pr %d tn %d eb %d %d %d",
    mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e), mem:read_u8(0xff8fa9), mem:read_u8(0xffb540), mem:read_u32(0xffb214),
    mem:read_u16(0xff8fb6), mem:read_u8(0xff8fb8), mem:read_u8(0xff8fb9), mem:read_u32(0xff8dcc), mem:read_u16(0xff8fc6),
    mem:read_u16(0xff983a), mem:read_u16(0xff800a), mem:read_u16(0xff8008), mem:read_u16(0xff84a2), mem:read_u16(0xff8932),
    mem:read_u8(0xffb546), mem:read_u8(0xffb552), mem:read_u8(0xff9838), mem:read_u16(0xff9d08), mem:read_u8(0xffb578),
    mem:read_u8(0xffb579), mem:read_u8(0xffb550)),
    " | R ", hexr(0xffb234, 0x4c), " | B ", hexr(0xffb3c0, 0x16), " | V ", hexr(0xffb540, 0x40), " | W ", hexr(0xffb750, 0x30),
    " | O ", table.concat(o, " "), " | P ", table.concat(p, " "), " | H ", table.concat(h, " "), " | C ", table.concat(c, " "),
    " | S ", table.concat(snd_line, " "), " | E ", table.concat(events, " "),
    (#notes > 0) and (" | N " .. table.concat(notes, "; ")) or "", "\n")
  snd_line, events, notes, lags = {}, {}, {}, 0
end

-- The pilot
local api = {arg = env("ARG", "")}
function api.step(keys) return coroutine.yield(keys or "") end
function api.hold(keys, n)
  local s
  for _ = 1, n do s = coroutine.yield(keys or "") end
  return s
end
function api.snap(s) snaps_asked[#snaps_asked + 1] = true end
function api.note(text)
  notes[#notes + 1] = text
  print(string.format("refute: tick %s: %s", tostring(tick), text))
end
function api.poke8(a, v) mem:write_u8(a, v) end
function api.peek8(a) return mem:read_u8(a) end
function api.peek16(a) return mem:read_u16(a) end
api.mem = mem
local scene
if env("PILOT", nil) then
  local scenes = assert(loadfile(env("PILOT", nil)))()
  scene = assert(scenes[env("SCENE", "")], "REFUTE_SCENE: no such scene")
end

local function end_run(why)
  if not finish then finish = why end
end

local function close_all()
  if finished then return end
  finished = true
  trace:write("# end: " .. tostring(finish) .. string.format(" at frame %d; %d lines, %d passes\n", frames, (tick or -1) + 1, passes))
  trace:close()
  sound:close()
  if framelog then framelog:close() end
  set_keys("")
  print("refute: " .. tostring(finish))
end

-- A pass of the play loop begins
local function play_pass()
  last_pass_frame = frames
  if (mem:read_u8(0xff8000) & 2) == 0 then set_keys("") return end     -- the attract's demo
  local rnd = mem:read_u8(0xffb21d) + 1
  if rnd < round then
    -- the rounds before: the bot, his energy and the clock kept
    bot_pass = bot_pass + 1
    local ph = bot_pass % 8
    local keys = (ph < 4) and "R" or ((ph < 6) and "RA" or "DA")
    local endst = mem:read_u8(0xffb235)
    if endst ~= 0 then keys = "" end
    if rnd == round - 1 and endst >= 4 and not pre_frames then
      pre_frames = true
      print(string.format("refute: round %d's end state 4 at frame %d", rnd, frames))
    end
    set_keys(keys)
    mem:write_u8(0xffb242, mem:read_u8(0xffb243))
    if mem:read_u16(0xff8fb6) < 0x0100 then mem:write_u16(0xff8fb6, 0x0159) end
    n19, n07, n3eee, ready0 = 0, 0, 0, nil
    return
  end
  if rnd > round then
    set_keys("")
    if tick and not post_left then post_left = after end
    return
  end
  -- the round under test
  in_round = true
  local new_line = false
  if not tick then
    tick, new_line = 0, true
    set_keys("")
    header()
    print(string.format("refute: round %d (map %d): line 0 at frame %d", round, mem:read_u8(0xffb218), frames))
    if scene then pilot_co = coroutine.create(function() scene(api, read_state()) return "END" end) end
  elseif n19 > 0 then
    tick, new_line = tick + 1, true
  else
    lags = lags + 1
  end
  passes = passes + 1
  if new_line then
    log_line()
    local e, emax = mem:read_u8(0xffb242), mem:read_u8(0xffb243)
    if energy_mode == "keep" then mem:write_u8(0xffb242, emax)
    elseif energy_mode == "floor" and e < 14 and e > 0 then mem:write_u8(0xffb242, 30) end
    if clock_keep and mem:read_u16(0xff8fb6) < 0x0100 and (mem:read_u8(0xff8fb9) & 1) ~= 0 then
      mem:write_u16(0xff8fb6, mem:read_u16(0xff8fb6) + 0x0100)
    end
    if (snap_every > 0 and tick % snap_every == 0) or snap_at[tick] then snap_pending = string.format("t%05d", tick) end
    if mem:read_u8(0xffb235) >= 4 and not post_frames then post_frames = true end
    if tick >= max_ticks then
      set_keys("")
      end_run("the tick limit")
    elseif pilot_co then
      if mem:read_u8(0xffb235) ~= 0 then
        set_keys("")                                   -- the round's end states: hands off
      else
        local ok, keys = coroutine.resume(pilot_co, read_state())
        if not ok then error("pilot: " .. tostring(keys)) end
        if keys == "END" or coroutine.status(pilot_co) == "dead" then
          set_keys("")
          end_run("the scene's end")
        else
          set_keys(keys)
        end
        if #snaps_asked > 0 then
          snap_pending = string.format("t%05d", tick)
          snaps_asked = {}
        end
      end
    end
  end
  n19, n07, n3eee, ready0 = 0, 0, 0, nil
end

-- Globals on purpose: a tap or a subscription held by a local is garbage-collected.
local v1_waits = 0
mamerefute_pass = mem:install_write_tap(0xff800a, 0xff800b, "refute_pass", function(offset, data, mask)
  local pc = cpu.state["PC"].value
  pcs[pc] = (pcs[pc] or 0) + 1
  if pc >= 0x17e8 and pc <= 0x1810 then play_pass()
  elseif pc >= 0x17c0 and pc < 0x17e8 then v1_waits = v1_waits + 1 end
end)
mamerefute_t19 = mem:install_read_tap(0x473c, 0x473d, "refute_t19", function(offset, data, mask) n19 = n19 + 1 end)
mamerefute_t07 = mem:install_read_tap(0x27bc, 0x27bd, "refute_t07", function(offset, data, mask) n07 = n07 + 1 end)
mamerefute_seq = mem:install_read_tap(0x3eee, 0x3eef, "refute_seq", function(offset, data, mask) n3eee = n3eee + 1 end)
mamerefute_ready = mem:install_read_tap(0xff8006, 0xff8007, "refute_ready", function(offset, data, mask)
  if cpu.state["PC"].value == 0x3644 then ready0 = (data == 0) and 1 or 0 end
end)

-- The object table's events: a slot's type byte written
mamerefute_obj = mem:install_write_tap(OBJ, OBJ + OBJ_N * OBJ_LEN - 1, "refute_obj", function(offset, data, mask)
  local rel = offset - OBJ
  if rel % OBJ_LEN ~= 0 or (mask & 0xff00) == 0 or not tick then return end
  local old, new = mem:read_u8(offset), (data >> 8) & 0xff
  if old == new then return end
  local slot, pc = rel // OBJ_LEN, cpu.state["PC"].value
  if old == 0 then
    local extra = ""
    if pc >= 0x2822 and pc <= 0x28c0 then extra = string.format("/rec%06x", cpu.state["A0"].value) end
    events[#events + 1] = string.format("+%d:%02x.%d/%06x%s", slot, new, data & 0xff, pc, extra)
  elseif new == 0 then
    events[#events + 1] = string.format("-%d:%02x/%06x", slot, old, pc)
  else
    events[#events + 1] = string.format("~%d:%02x>%02x/%06x", slot, old, new, pc)
  end
end)

-- The sound: the request ($FF8DD5, its writer's PC) and the latch ($30C014)
mamerefute_req = mem:install_write_tap(0xff8dd4, 0xff8dd5, "refute_req", function(offset, data, mask)
  if (mask & 0x00ff) ~= 0 then last_req.v, last_req.pc = data & 0xff, cpu.state["PC"].value end
end)
mamerefute_snd = mem:install_write_tap(0x30c014, 0x30c015, "refute_snd", function(offset, data, mask)
  if (mask & 0x00ff) == 0 then return end
  local v = data & 0xff
  local pc = (last_req.v == v) and last_req.pc or cpu.state["PC"].value
  sound:write(string.format("%d %d %02x %06x\n", frames, tick and (tick + 1) or -1, v, pc))
  if tick then snd_line[#snd_line + 1] = string.format("%02x@%x", v, pc) end
  snd_frame[#snd_frame + 1] = string.format("%02x", v)
end)

mamerefute_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  local c, st = (frames >= 60 and frames < 66), (frames >= 120 and frames < 126)
  -- the continue screen: the play loop stopped inside the round
  if want_continue and in_round and not finish and tick and frames - last_pass_frame > 90 and cont_step == 0
     and mem:read_u8(0xffb21d) + 1 == round then
    cont_step, cont_frame = 1, frames
    print(string.format("refute: no pass for 90 frames at frame %d (tick %d): a coin and the start", frames, tick))
  end
  if cont_step == 1 then
    local d = frames - cont_frame
    if d < 6 then c = true elseif d >= 40 and d < 46 then st = true elseif d >= 46 then cont_step = 0 end
  end
  coin:set_value(c and 1 or 0)
  start:set_value(st and 1 or 0)
  if finished then return end
  if snap_pending then
    scr:snapshot(snap_pending .. ".png")
    snap_pending = nil
  end
  if framelog and ((pre_frames and (not tick or tick <= frames_to)) or post_frames) then
    local name = "="
    if frame_snap > 0 and frames % frame_snap == 0 then
      name = string.format("f%06d", frames)
      scr:snapshot(name .. ".png")
    end
    framelog:write(string.format("%d %d %d %d %d %08x %04x %d %d %02x %d %s %s\n", frames, tick or -1, mem:read_u8(0xffb235),
      mem:read_u8(0xffb21d), mem:read_u8(0xffb218), mem:read_u32(0xffb214), mem:read_u16(0xff8fb6), v1_waits,
      mem:read_u16(0xff9d08), mem:read_u8(0xffb3ca), mem:read_u16(0xff8fc6), name, table.concat(snd_frame, ",")))
  end
  snd_frame = {}
  if post_left then
    post_left = post_left - 1
    if post_left <= 0 then end_run("the round's end and " .. after .. " frames") end
  end
  if finish or frames > 600000 then
    finish = finish or "the frame limit"
    close_all()
    machine:exit()
  end
end)
