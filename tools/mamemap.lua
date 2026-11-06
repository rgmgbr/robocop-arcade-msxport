-- Prints the address maps of every CPU of the running machine (MAME's own description of the board's
-- memory and I/O), then exits. Run through `make map` (output: build/mame/maps.txt).
local function handler(h)
  if h == nil then return "-" end
  local s = h.handlertype or "?"
  if h.tag and h.tag ~= "" then s = s .. " " .. h.tag end
  if h.name and h.name ~= "" then s = s .. " " .. h.name end
  return s
end

for tag, dev in pairs(manager.machine.devices) do
  local ok, spaces = pcall(function() return dev.spaces end)
  if ok and spaces then
    for sname, space in pairs(spaces) do
      local okmap, map = pcall(function() return space.map end)
      if okmap and map then
        print(string.format("== %s %s (data width %d, address width %d)", tag, sname,
          space.data_width or 0, space.address_width or 0))
        for _, e in ipairs(map.entries) do
          local extra = ""
          if e.address_mirror ~= 0 then extra = extra .. string.format(" mirror=%x", e.address_mirror) end
          if e.mask and e.mask ~= 0 then extra = extra .. string.format(" mask=%x", e.mask) end
          if e.share and e.share ~= "" then extra = extra .. " share=" .. e.share end
          if e.region and e.region ~= "" then extra = extra .. string.format(" region=%s+%x", e.region, e.region_offset or 0) end
          print(string.format("%06x-%06x  R: %s  W: %s%s", e.address_start, e.address_end,
            handler(e.read), handler(e.write), extra))
        end
      end
    end
  end
end
manager.machine:exit()
