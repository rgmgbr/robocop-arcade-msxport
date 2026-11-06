-- Captures one game frame for the MSX prototypes (run through `make frame`; output in build/mame/frame):
-- at frame MAMEFRAME_AT, a snapshot (snap/robocop/0000.png) and dumps of the palette RAM ($310000 and
-- $314000: frame_pal.bin, frame_palx.bin) and of the sprite list the frame shows (the copy of $FFC000 taken at the last DMA: frame_spr.bin), all
-- big-endian words. Then it hides the sprites at the game's next sprite DMA (a write tap on $30C012
-- zeroes the sprite RAM before the copy) and takes a second snapshot (0001.png: the tile and text
-- layers only) on the frame that DMA shows.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local at = tonumber(os.getenv("MAMEFRAME_AT") or "3000")
local frames, hide, hidden_at = 0, false, nil

local function dump(path, base, len)
  local f = assert(io.open(path, "wb"))
  for a = base, base + len - 1, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  f:close()
end

-- The sprite list the screen shows is the one copied at the last DMA: keep a copy of it.
local shown = {}
local function keep()
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end

-- Globals on purpose: a handler or subscription held by a local is garbage-collected.
mameframe_tap = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  if not hide and frames < at then keep() end
  if hide then
    for a = 0xffc000, 0xffc7fe, 2 do mem:write_u16(a, 0) end
    hide = false
    hidden_at = frames
  end
end)

mameframe_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if frames == at then
    manager.machine.video:snapshot()
    dump("frame_pal.bin", 0x310000, 0x800)
    dump("frame_palx.bin", 0x314000, 0x800)
    local f = assert(io.open("frame_spr.bin", "wb"))
    for i = 0, 0x3ff do f:write(string.pack(">I2", shown[i] or 0)) end
    f:close()
    hide = true
  elseif hidden_at and frames == hidden_at + 1 then
    manager.machine.video:snapshot()
    manager.machine:exit()
  end
end)
