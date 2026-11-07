-- Who writes a memory range, by program counter (run through `make who`): during frames
-- MAMEWHO_FROM..MAMEWHO_TO, every write to MAMEWHO_START..MAMEWHO_END (hex) is charged to the
-- 68000's PC; prints, per PC, the writes, the lowest and highest address written and a sample value.
-- MAMEWHO_STRIDE (hex) keeps only the writes at MAMEWHO_START + n x STRIDE (a table's first field).
-- MAMEWHO_PLAY=1 plays a game (coin, start, right and fire) instead of watching the attract mode.
local cpu = manager.machine.devices[":maincpu"]
local mem = cpu.spaces["program"]
local from = tonumber(os.getenv("MAMEWHO_FROM") or "2400")
local to = tonumber(os.getenv("MAMEWHO_TO") or "2700")
local lo = tonumber(os.getenv("MAMEWHO_START") or "24a000", 16)
local hi = tonumber(os.getenv("MAMEWHO_END") or "24a7ff", 16)
local stride = tonumber(os.getenv("MAMEWHO_STRIDE") or "0", 16)  -- only writes at START + n x STRIDE
local play = os.getenv("MAMEWHO_PLAY") == "1"   -- a coin, start, then walk right and fire
local ports = manager.machine.ioport.ports
local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local coin, start = field("Coin 1"), field("1 Player Start")
local right, attack = field("P1 Right"), field("P1 Attack")
local frames, on, by_pc = 0, false, {}
-- Globals on purpose: a handler or subscription held by a local is garbage-collected.
mamewho_tap = mem:install_write_tap(lo, hi, "who", function(offset, data, mask)
  if not on then return end
  if stride > 0 and ((offset - lo) % stride) ~= 0 then return end
  local pc = cpu.state["PC"].value
  local e = by_pc[pc]
  if not e then e = {n = 0, lo = offset, hi = offset, v = data}; by_pc[pc] = e end
  e.n = e.n + 1
  if offset < e.lo then e.lo = offset end
  if offset > e.hi then e.hi = offset end
end)
mamewho_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if play then
    coin:set_value((frames >= 10 and frames < 16) and 1 or 0)
    start:set_value((frames >= 60 and frames < 66) and 1 or 0)
    right:set_value(frames > 400 and (frames % 200) < 150 and 1 or 0)
    attack:set_value(frames > 400 and (frames % 12) < 4 and 1 or 0)
  end
  on = frames >= from and frames < to
  if frames == to then
    local list = {}
    for pc, e in pairs(by_pc) do list[#list + 1] = {pc, e} end
    table.sort(list, function(a, b) return a[2].n > b[2].n end)
    print(string.format("writes to %06x-%06x, frames %d-%d", lo, hi, from, to))
    for i = 1, math.min(#list, 15) do
      local pc, e = list[i][1], list[i][2]
      print(string.format("pc %06x  %6d writes  %06x-%06x  sample %04x", pc, e.n, e.lo, e.hi, e.v))
    end
    manager.machine:exit()
  end
end)
