-- Scene measurements of the original for the feasibility study (run through `make scene`).
-- Formats from MAME 0.289's sources (docs/ARCADE_ANALYSIS.md, "Video formats"):
--   sprite RAM $FFC000: 256 entries of 4 words. w0: b15 on, b14 flip y, b13 flip x, b12-11 height
--   (1/2/4/8 cells), b10-9 width (1/2/4/8 entries), b8-0 y; w1: code; w2: b15-12 palette, b11 flash,
--   b8-0 x. Cell (column c, row r) sits at x = 240 - x - 16c, y = 240 - y - 16r (raw lines 8..247
--   visible).
--   BAC06 tile maps (word: b15-12 palette, b11-0 tile): text 8x8 at $244000 (4096 words),
--   tiles1 at $24A000 and tiles2 at $24D000 (1024 words each); scroll registers at +$10.
-- Every frame from MAMESCENE_FROM to MAMESCENE_TO; one summary line every MAMESCENE_STEP frames:
-- the most colours on screen, sprite entries, sprite cells, sprite cells on one line, lines with
-- more than 8 cells, the fastest scroll of each tile layer (pixels per frame), the palettes used.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local scr = manager.machine.screens[":screen"]
local from = tonumber(os.getenv("MAMESCENE_FROM") or "2300")
local to = tonumber(os.getenv("MAMESCENE_TO") or "4300")
local step = tonumber(os.getenv("MAMESCENE_STEP") or "114")

-- last scroll values written to each tile generator (x, y)
local scroll = {[0] = {0, 0}, [1] = {0, 0}, [2] = {0, 0}}
local bases = {[0] = 0x240010, [1] = 0x246010, [2] = 0x24c010}
mamescene_taps = {}
for g = 0, 2 do
  mamescene_taps[g] = mem:install_write_tap(bases[g], bases[g] + 3, "scroll" .. g,
    function(offset, data, mask) scroll[g][((offset - bases[g]) // 2) + 1] = data end)
end
local ctrl = {}
mamescene_ctrl = mem:install_write_tap(0x240000, 0x24c007, "ctrl", function(offset, data, mask)
  local rel = offset & 0xffff
  if rel < 8 or (rel >= 0x6000 and rel < 0x6008) or (rel >= 0xc000 and rel < 0xc008) then
    ctrl[offset] = data
  end
end)

local tiles_seen = {[0] = {}, [1] = {}, [2] = {}}
local cells_seen, cells_seen_n = {}, 0
local tiles_seen_n = {[0] = 0, [1] = 0, [2] = 0}
local w = {}
local function reset_window()
  w = {colours = 0, entries = 0, cells = 0, line = 0, over8 = 0, sx = {0, 0, 0}, sy = {0, 0, 0},
       pal_spr = {}, pal_t1 = {}, pal_t2 = {}}
end
reset_window()
local last = {[0] = nil, [1] = nil, [2] = nil}
local frames = 0

local function count_colours()
  local s = scr:pixels()
  local seen, n = {}, 0
  for i = 1, #s, 4 do
    local k = s:sub(i, i + 3)
    if not seen[k] then seen[k] = true; n = n + 1 end
  end
  return n
end

local function sprites()
  local per_line = {}
  local entries, cells = 0, 0
  local offs = 0
  while offs < 256 do
    local base = 0xffc000 + offs * 8
    local w0 = mem:read_u16(base)
    if w0 & 0x8000 == 0 then
      offs = offs + 1
    else
      local w2 = mem:read_u16(base + 4)
      local h = 1 << ((w0 >> 11) & 3)
      local wd = 1 << ((w0 >> 9) & 3)
      local sx, sy = w2 & 0x1ff, w0 & 0x1ff
      if sx >= 256 then sx = sx - 512 end
      if sy >= 256 then sy = sy - 512 end
      sx, sy = 240 - sx, 240 - sy
      w.pal_spr[w2 >> 12] = true
      entries = entries + 1
      for c = 0, wd - 1 do
        local code = mem:read_u16(0xffc000 + (offs + c) * 8 + 2) & 0x1fff
        for r = 0, h - 1 do
          local x, y = sx - 16 * c, sy - 16 * r
          if x > -16 and x < 256 and y > -8 and y < 248 then
            cells = cells + 1
            local cc = (code & ~(h - 1)) + r
            if not cells_seen[cc] then cells_seen[cc] = true; cells_seen_n = cells_seen_n + 1 end
            for l = math.max(y, 8), math.min(y + 15, 247) do
              per_line[l] = (per_line[l] or 0) + 1
            end
          end
        end
      end
      offs = offs + wd
    end
  end
  local most, over8 = 0, 0
  for _, n in pairs(per_line) do
    if n > most then most = n end
    if n > 8 then over8 = over8 + 1 end
  end
  return entries, cells, most, over8
end

local function tilemaps()
  local maps = {[0] = {0x244000, 4096}, [1] = {0x24a000, 1024}, [2] = {0x24d000, 1024}}
  for g = 0, 2 do
    local base, n = maps[g][1], maps[g][2]
    for i = 0, n - 1 do
      local v = mem:read_u16(base + 2 * i)
      local t = v & 0xfff
      if not tiles_seen[g][t] then tiles_seen[g][t] = true; tiles_seen_n[g] = tiles_seen_n[g] + 1 end
      if g == 1 then w.pal_t1[v >> 12] = true elseif g == 2 then w.pal_t2[v >> 12] = true end
    end
  end
end

local function keys(t)
  local n = 0
  for _ in pairs(t) do n = n + 1 end
  return n
end

print("frame  colours  entries  cells  cells/line  lines>8  scroll px/frame (text, tiles1, tiles2)  palettes (spr, t1, t2)")
mamescene_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if frames < from then return end
  if frames % 2 == 0 then
    local c = count_colours()
    if c > w.colours then w.colours = c end
  end
  local e, c, l, o = sprites()
  if e > w.entries then w.entries = e end
  if c > w.cells then w.cells = c end
  if l > w.line then w.line = l end
  if o > w.over8 then w.over8 = o end
  if frames % 8 == 0 then tilemaps() end
  for g = 0, 2 do
    local x, y = scroll[g][1], scroll[g][2]
    if last[g] then
      local dx = math.abs(((x - last[g][1] + 0x200) & 0x3ff) - 0x200)
      local dy = math.abs(((y - last[g][2] + 0x200) & 0x3ff) - 0x200)
      if dx > w.sx[g + 1] then w.sx[g + 1] = dx end
      if dy > w.sy[g + 1] then w.sy[g + 1] = dy end
    end
    last[g] = {x, y}
  end
  if frames % step == 0 then
    print(string.format("%5d  %4d     %3d      %3d     %3d        %3d     x %d,%d,%d  y %d,%d,%d          %d, %d, %d",
      frames, w.colours, w.entries, w.cells, w.line, w.over8, w.sx[1], w.sx[2], w.sx[3],
      w.sy[1], w.sy[2], w.sy[3], keys(w.pal_spr), keys(w.pal_t1), keys(w.pal_t2)))
    reset_window()
  end
  if frames >= to then
    print(string.format("unique tile codes seen: text %d, tiles1 %d, tiles2 %d; unique sprite cells: %d",
      tiles_seen_n[0], tiles_seen_n[1], tiles_seen_n[2], cells_seen_n))
    local regs = {}
    for a, v in pairs(ctrl) do regs[#regs + 1] = string.format("%06x=%04x", a, v) end
    table.sort(regs)
    print("control registers (last write): " .. table.concat(regs, " "))
    manager.machine:exit()
  end
end)
