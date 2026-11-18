-- The shooting bonus round (round 3) for the MSX port (step F6; run through `make bonus`, output in
-- build/mame/bonus<BOT>). A game is started with the stage byte forced to $FF at player_init
-- (tools/mamestagepal.lua's tap), so stage_setup runs the bonus mode at once; the round is played with no
-- input (MAMEBONUS_BOT=0: 0 % hits) or by a bot (1: the crosshair onto the nearest hittable target's box,
-- read through bonus_target_boxes $1794C as bonus_target_at does, the attack pressed every other frame
-- while locked). Writes:
-- - snapshots (snap/robocop/NNNN.png): at each state or sub-state change (+2 frames), every 300 frames of
--   the shooting, at the first hits (+1 and +6 frames), every 16 frames after the round's end ($FFB235);
--   bonus.txt lists them ("snap N frame F why");
-- - at MAMEBONUS_PAL frames after the bonus mode's start: the palette RAM (frame_pal.bin, frame_palx.bin,
--   big-endian words, as tools/mameframe.lua) and, on the frame the next sprite DMA shows with the sprite
--   RAM zeroed, a sprite-less snapshot ("bg");
-- - bonus.txt: a line a frame from the bonus mode's start: the frame, state $FFB4C0, sub-state $FFB4C2,
--   TIME $FFB4D0, the tick $FFB4BE, HITS $FFB4C8, hits $FFB4CC, presented $FFB4CE, the percent $FFB4D2, the
--   points $FFB4D4, energy $FFB242 and maximum $FFB243, the score $FFB222, the crosshair, the lock $FFB4EE,
--   the random byte $FF8008, the joystick bits, then each live slot as slot:family.frame.facing@x,y.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local bot = tonumber(os.getenv("MAMEBONUS_BOT") or "0")
local pal_at = tonumber(os.getenv("MAMEBONUS_PAL") or "1200")

local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
  error("no input field " .. name)
end
local coin, start = field("Coin 1"), field("1 Player Start")

local function dump(path, base, len)
  local f = assert(io.open(path, "wb"))
  for a = base, base + len - 1, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  f:close()
end

local log = assert(io.open("bonus.txt", "w"))
local frames, b0, nsnap, cur_bits = 0, nil, 0, 0
local last_state, last_hits, hit_snaps, end_at = -1, 0, 0, nil
local hide, bg_at = false, nil
local function snap(why)
  manager.machine.video:snapshot()
  log:write(string.format("snap %d frame %d %s\n", nsnap, frames, why))
  nsnap = nsnap + 1
end
local pending = {}
local function snap_at(f, why) pending[#pending + 1] = {f, why} end

-- the stage byte: 1 at the game's start becomes $FF (a bonus round)
mamebonus_tap = mem:install_write_tap(0xffb218, 0xffb219, "stage_select", function(offset, data, mask)
  if frames > 40 and b0 == nil and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
    return (0xff << 8) | (data & 0xff)
  end
end)
-- the joystick byte $30C001 (active low; bits 0-5 up, down, left, right, attack, jump)
mamebonus_in = mem:install_read_tap(0x30c000, 0x30c001, "bonus_in", function(offset, data, mask)
  if (mask & 0x00ff) ~= 0 then return (data & 0xffc0) | (~cur_bits & 0x3f) end
end)
-- the sprite DMA: the sprite RAM zeroed once for the sprite-less snapshot
mamebonus_dma = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  if hide then
    for a = 0xffc000, 0xffc7fe, 2 do mem:write_u16(a, 0) end
    hide = false
    bg_at = frames + 1
  end
end)

local function box(facing, fam, frame)
  local t = mem:read_u32(0x1794c + 4 * facing)
  t = mem:read_u32(t + 4 * fam)
  t = mem:read_u32(t + 4 * frame)
  return mem:read_i16(t), mem:read_i16(t + 2), mem:read_u16(t + 8), mem:read_u16(t)
end

local function bot_keys()
  if mem:read_u16(0xffb4c0) ~= 1 then return 0 end
  local cx, cy = mem:read_u16(0xffb4f0), mem:read_u16(0xffb4f4)
  local best, tx, ty = nil, 0, 0
  for i = 0, 14 do
    local a = 0xff8fc6 + 40 * i
    local f = mem:read_u8(a)
    local fam = mem:read_u16(a + 10)
    if (f & 0x80) ~= 0 and (f & 0x30) == 0 and fam < 3 then
      local dx, dy, unhit, first = box((f & 0x40) ~= 0 and 1 or 0, fam, mem:read_u16(a + 12))
      if first ~= 0x5555 and unhit == 0 then
        local x, y = mem:read_u16(a + 2) + dx, mem:read_u16(a + 6) + dy
        local d = math.abs(x - cx) + math.abs(y - cy)
        if not best or d < best then best, tx, ty = d, x, y end
      end
    end
  end
  if not best then return 0 end
  local b = 0
  if tx > cx + 1 then b = b | 8 elseif tx < cx - 1 then b = b | 4 end
  if ty > cy + 1 then b = b | 2 elseif ty < cy - 1 then b = b | 1 end
  if (mem:read_u8(0xffb4ee) & 1) ~= 0 and (frames & 1) == 0 then b = b | 16 end
  return b
end

mamebonus_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if start then start:set_value((frames >= 120 and frames < 126) and 1 or 0) end
  for i = #pending, 1, -1 do
    if pending[i][1] == frames then snap(pending[i][2]); table.remove(pending, i) end
  end
  if bg_at == frames then snap("bg (no sprites)") end
  if not b0 then
    if frames > 130 and (mem:read_u8(0xff8000) & 0x10) ~= 0 then b0 = frames end
    return
  end
  local st, sub = mem:read_u16(0xffb4c0), mem:read_u16(0xffb4c2)
  local key = st * 16 + sub
  if key ~= last_state then
    snap_at(frames + 2, string.format("state %d.%d", st, sub))
    last_state = key
  end
  if st == 1 and (frames - b0) % 300 == 0 then snap_at(frames + 1, "play") end
  local hits = mem:read_u16(0xffb4cc)
  if hits ~= last_hits then
    if hit_snaps < 3 then
      snap_at(frames + 1, "hit " .. hits); snap_at(frames + 6, "hit+6 " .. hits)
      hit_snaps = hit_snaps + 1
    end
    last_hits = hits
  end
  if frames == b0 + pal_at then
    dump("frame_pal.bin", 0x310000, 0x800)
    dump("frame_palx.bin", 0x314000, 0x800)
    hide = true
  end
  if not end_at and mem:read_u8(0xffb235) ~= 0 then end_at = frames end
  if end_at and (frames - end_at) % 16 == 0 then snap("after the round") end
  local slots = {}
  for i = 0, 14 do
    local a = 0xff8fc6 + 40 * i
    local f = mem:read_u8(a)
    if (f & 0x80) ~= 0 then
      slots[#slots + 1] = string.format("%d:%d.%d.%d@%d,%d", i, mem:read_u16(a + 10), mem:read_u16(a + 12),
        (f & 0x40) ~= 0 and 1 or 0, mem:read_u16(a + 2), mem:read_u16(a + 6))
    end
  end
  log:write(string.format("f %d s %d.%d t %d k %d H %02X h %d p %d pc %X pt %d e %d m %d sc %08X x %d y %d L %X r %d j %X %s\n",
    frames - b0, st, sub, mem:read_i16(0xffb4d0), mem:read_u16(0xffb4be), mem:read_u8(0xffb4c9), hits,
    mem:read_u16(0xffb4ce), mem:read_u16(0xffb4d2), mem:read_u16(0xffb4d4), mem:read_u8(0xffb242),
    mem:read_u8(0xffb243), mem:read_u32(0xffb222), mem:read_u16(0xffb4f0), mem:read_u16(0xffb4f4),
    mem:read_u8(0xffb4ee), mem:read_u8(0xff8008), cur_bits, table.concat(slots, " ")))
  cur_bits = bot == 1 and bot_keys() or 0
  if (end_at and frames > end_at + 200) or frames > b0 + 3900 then
    log:close()
    manager.machine:exit()
  end
end)
