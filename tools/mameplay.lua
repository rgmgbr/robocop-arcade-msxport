-- A scripted player that plays through the stages, measuring the scene density (run through
-- `make play`; output in build/mame/play). DIPs: Player Energy Very High, Difficulty Easy,
-- continue allowed. Inputs: hold right, rapid fire, aim up now and then, jump now and then; a coin
-- and a start every few seconds keep the game going (continues).
-- Every frame in play (RoboCop's palette 0 on screen) it reads the stage ($FFB218), the mode byte ($FF8000), the collision list's
-- object count ($FF983B, sent to the HuC6280 as DPRAM[$11]) and the sprite list on screen (the copy
-- taken at the last sprite DMA, $30C012). It writes one line a second to play.csv and a summary by
-- stage to summary.txt; it snapshots each stage's start and its densest frames.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local limit = tonumber(os.getenv("MAMEPLAY_FRAMES") or "138000")

local function field(substrings)
  for _, port in pairs(ports) do
    for name, f in pairs(port.fields) do
      local ok = true
      for _, s in ipairs(substrings) do
        if not name:find(s, 1, true) then ok = false; break end
      end
      if ok then return f, name end
    end
  end
  return nil, nil
end

local log = assert(io.open("fields.txt", "w"))
for tag, port in pairs(ports) do
  for name, f in pairs(port.fields) do log:write(tag, "\t", name, "\n") end
end
log:close()

local function dip(name, value)
  local f = ports[":DSW"].fields[name]
  if f then f.user_value = value end
end
dip("Player Energy", 0x0000)   -- Very High
dip("Difficulty", 0x0800)      -- Easy
dip("Allow Continue", 0x1000)  -- Yes

local coin = field({"Coin 1"})
local start = field({"1", "Start"})
local right = field({"P1", "Right"})
local up = field({"P1", "Up"})
local attack = field({"Attack"})
local jump = field({"Jump"})

-- Stage select (MAMEPLAY_STAGE): the game's start writes 1 to the stage byte $FFB218 (player_init);
-- a write tap replaces every such write after the start button (a new game after a game over
-- writes 1 again; a stage change never does) with the chosen stage.
local want_stage = tonumber(os.getenv("MAMEPLAY_STAGE") or "0")
local stage_forced = false
local frames = 0
if want_stage > 0 then
  mameplay_stage_tap = mem:install_write_tap(0xffb218, 0xffb219, "stage_select", function(offset, data, mask)
    if frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
      stage_forced = true
      return (want_stage << 8) | (data & 0xff)
    end
  end)
end

-- the sprite list on screen: the copy of $FFC000 taken at the last DMA
local shown = {}
mameplay_tap = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)

local function sprites()
  local per_line, pal_line = {}, {}
  local entries, cells = 0, 0
  local robo = false
  local offs = 0
  while offs < 256 do
    local w0 = shown[offs * 4] or 0
    if w0 & 0x8000 == 0 then
      offs = offs + 1
    else
      local w2 = shown[offs * 4 + 2] or 0
      local h = 1 << ((w0 >> 11) & 3)
      local wd = 1 << ((w0 >> 9) & 3)
      local sx, sy = w2 & 0x1ff, w0 & 0x1ff
      if sx >= 256 then sx = sx - 512 end
      if sy >= 256 then sy = sy - 512 end
      sx, sy = 240 - sx, 240 - sy
      local pal = w2 >> 12
      if pal == 0 then robo = true end
      entries = entries + 1
      for c = 0, wd - 1 do
        for r = 0, h - 1 do
          local x, y = sx - 16 * c, sy - 16 * r
          if x > -16 and x < 256 and y > -8 and y < 248 then
            cells = cells + 1
            for l = math.max(y, 8), math.min(y + 15, 247) do
              per_line[l] = (per_line[l] or 0) + 1
              local pl = pal_line[l]
              if not pl then pl = {}; pal_line[l] = pl end
              pl[pal] = (pl[pal] or 0) + 1
            end
          end
        end
      end
      offs = offs + wd
    end
  end
  local most, over8 = 0, 0
  local over_pal = {}
  for l, n in pairs(per_line) do
    if n > most then most = n end
    if n > 8 then
      over8 = over8 + 1
      for p, k in pairs(pal_line[l]) do over_pal[p] = (over_pal[p] or 0) + k end
    end
  end
  return entries, cells, most, over8, over_pal, robo
end

-- per-stage statistics
local st = {}
local function stage_stats(s)
  if not st[s] then
    st[s] = {frames = 0, obj_max = 0, obj_sum = 0, cells_max = 0, cells_sum = 0, line_max = 0,
             over_frames = 0, over_pal = {}, snaps = 0, best = 0, hist = {}}
  end
  return st[s]
end

local csv = assert(io.open("play.csv", "w"))
csv:write("second,stage,mode,objects_max,entries_max,cells_max,line_max,over8_lines_max\n")
local sec = {obj = 0, ent = 0, cells = 0, line = 0, over = 0}
local last_stage = -1
snap_count = 0      -- snapshots taken so far (MAME numbers them 0000, 0001, ...)
dense_snap = {}     -- "dump file, snapshot index" of each densest-frame snapshot

mameplay_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  -- inputs
  local t = frames % 600
  if coin then coin:set_value((frames % 600 >= 10 and frames % 600 < 16) and 1 or 0) end
  if start then start:set_value((frames % 600 >= 40 and frames % 600 < 46) and 1 or 0) end
  if right then right:set_value((t % 200 < 170) and 1 or 0) end
  if up then up:set_value((t >= 300 and t < 345) and 1 or 0) end
  if attack then attack:set_value((frames % 6 < 3) and 1 or 0) end
  if jump then jump:set_value((t >= 500 and t < 506) and 1 or 0) end

  local stage, mode = mem:read_u8(0xffb218), mem:read_u8(0xff8000)
  local objects = mem:read_u8(0xff983b)
  local e, c, l, o, op, robo = sprites()
  if stage >= 1 and stage <= 6 and robo then  -- in play: RoboCop (palette 0) on screen
    local s = stage_stats(stage)
    s.frames = s.frames + 1
    s.obj_sum = s.obj_sum + objects
    if objects > s.obj_max then s.obj_max = objects end
    s.hist[objects] = (s.hist[objects] or 0) + 1
    s.cells_sum = s.cells_sum + c
    if c > s.cells_max then s.cells_max = c end
    if l > s.line_max then s.line_max = l end
    if o > 0 then s.over_frames = s.over_frames + 1 end
    for p, k in pairs(op) do s.over_pal[p] = (s.over_pal[p] or 0) + k end
    if stage ~= last_stage and c > 0 then
      manager.machine.video:snapshot()
      snap_count = snap_count + 1
      last_stage = stage
    elseif c >= s.best + 6 and c > 0 and s.snaps < 4 and frames % 2 == 0 then
      s.best = c
      s.snaps = s.snaps + 1
      manager.machine.video:snapshot()
      dumps = (dumps or 0) + 1
      local f = assert(io.open(string.format("dense_%d_%d.bin", stage, s.snaps), "wb"))
      for i = 0, 0x3ff do f:write(string.pack(">I2", shown[i] or 0)) end
      f:close()
      dense_snap[#dense_snap + 1] = string.format("dense_%d_%d.bin %d", stage, s.snaps, snap_count)
      snap_count = snap_count + 1
    end
  end
  if objects > sec.obj then sec.obj = objects end
  if e > sec.ent then sec.ent = e end
  if c > sec.cells then sec.cells = c end
  if l > sec.line then sec.line = l end
  if o > sec.over then sec.over = o end
  if frames % 57 == 0 then
    csv:write(string.format("%d,%d,%d,%d,%d,%d,%d,%d\n", frames // 57, stage, mode, sec.obj, sec.ent,
      sec.cells, sec.line, sec.over))
    sec = {obj = 0, ent = 0, cells = 0, line = 0, over = 0}
  end
  if frames >= limit or (stage >= 7 and stage < 0x80) then
    csv:close()
    local idx = assert(io.open("dense.txt", "w"))
    for _, line in ipairs(dense_snap) do idx:write(line, "\n") end
    idx:close()
    local out = assert(io.open("summary.txt", "w"))
    out:write(string.format("stage forced: %s\n", tostring(stage_forced)))
    out:write(string.format("frames run: %d; inputs: coin %s, start %s, right %s, up %s, attack %s, jump %s\n",
      frames, tostring(coin ~= nil), tostring(start ~= nil), tostring(right ~= nil), tostring(up ~= nil),
      tostring(attack ~= nil), tostring(jump ~= nil)))
    out:write("stage  seconds  objects max/mean  cells max/mean  cells-on-a-line max  frames with a line >8  over-8 cells by palette\n")
    for s = 1, 6 do
      local x = st[s]
      if x then
        local pals = {}
        for p, k in pairs(x.over_pal) do pals[#pals + 1] = string.format("%d:%d", p, k) end
        table.sort(pals)
        out:write(string.format("%5d  %7.0f  %3d / %5.1f      %3d / %5.1f    %3d                  %5.1f %%             %s\n",
          s, x.frames / 57.44, x.obj_max, x.obj_sum / x.frames, x.cells_max, x.cells_sum / x.frames,
          x.line_max, 100 * x.over_frames / x.frames, table.concat(pals, " ")))
        local h = {}
        for n, k in pairs(x.hist) do h[#h + 1] = {n, k} end
        table.sort(h, function(a, b) return a[1] < b[1] end)
        local parts = {}
        for _, v in ipairs(h) do parts[#parts + 1] = string.format("%d:%.1f%%", v[1], 100 * v[2] / x.frames) end
        out:write("       objects histogram (count:share of frames) " .. table.concat(parts, " ") .. "\n")
      end
    end
    out:close()
    manager.machine:exit()
  end
end)
