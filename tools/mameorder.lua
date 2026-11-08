-- The shown sprite list's order (run through `make order`; output build/mame/order/order.txt):
-- starts a game as tools/mameplayer.lua, gives RoboCop the gun at once, walks right firing, and
-- on every frame whose shown list ($FFC000 at the last DMA) holds one of his shots (cells $15E-$160)
-- writes the frame and each shown entry's index, cell code and palette. MXC06 draws the list
-- backwards (MAME's robocop): lower indices end on top. A measurement for the MSX sprite order.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {R = field("P1 Right"), A = field("P1 Attack")}
local coin, start = field("Coin 1"), field("1 Player Start")
local shown = {}
mameorder_tap = mem:install_write_tap(0x30c012, 0x30c013, "sprite_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)
local out = assert(io.open("order.txt", "w"))
local frames, t0, found = 0, nil, 0
mameorder_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 10 and frames < 16) and 1 or 0) end
  if start then start:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if not t0 and frames > 100 and mem:read_u8(0xffb240) == 0 and mem:read_u16(0xffb080) > 0
     and mem:read_u8(0xffb218) == 1 and (mem:read_u8(0xffb236) & 0x80) == 0 then
    t0 = frames
  end
  local held = ""
  if t0 then
    mem:write_u8(0xffb242, 0x38)
    mem:write_u8(0xffb3c6, mem:read_u8(0xffb3c6) & 0x7f)
    local p = (frames - t0) % 12
    held = (p < 4) and "RA" or "R"
  end
  for k, f in pairs(inputs) do f:set_value(held:find(k, 1, true) and 1 or 0) end
  if t0 and found < 40 then
    local has, parts = false, {}
    for i = 0, 255 do
      local w0, w1, w2 = shown[4 * i] or 0, shown[4 * i + 1] or 0, shown[4 * i + 2] or 0
      if w0 & 0x8000 ~= 0 then
        local code = w1 & 0x1fff
        if code >= 0x15e and code <= 0x160 then has = true end
        parts[#parts + 1] = string.format("%d:%03x/p%x", i, code, w2 >> 12)
      end
    end
    if has then
      found = found + 1
      out:write(string.format("%d %s\n", frames - t0, table.concat(parts, " ")))
      out:flush()
    end
  end
  if found >= 40 then manager.machine:exit() end
end)
