-- A stage's palette for its conversion (run through `make stagepal STAGE=n`; output in
-- build/mame/stagepal<n>): starts a game with the stage byte forced (tools/mameplay.lua's tap: the
-- game's start writes 1 to $FFB218, the tap writes the stage instead), then, MAMESTAGEPAL_WAIT frames
-- after the stage is in play (the stage byte set and the mode byte's play bit), dumps the palette RAM
-- ($310000 and $314000: frame_pal.bin, frame_palx.bin, big-endian words, as tools/mameframe.lua) and
-- takes a snapshot (snap/robocop/0000.png). No input but the coin and the start: RoboCop stands at
-- the stage's start.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local want_stage = tonumber(os.getenv("MAMESTAGEPAL_STAGE") or "2")
local wait = tonumber(os.getenv("MAMESTAGEPAL_WAIT") or "120")

local function field(substrings)
  for _, port in pairs(ports) do
    for name, f in pairs(port.fields) do
      local ok = true
      for _, s in ipairs(substrings) do
        if not name:find(s, 1, true) then ok = false; break end
      end
      if ok then return f end
    end
  end
  return nil
end
local coin = field({"Coin 1"})
local start = field({"1", "Start"})

local function dump(path, base, len)
  local f = assert(io.open(path, "wb"))
  for a = base, base + len - 1, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  f:close()
end

local frames, in_play, done = 0, nil, false
-- Globals on purpose: a handler or subscription held by a local is garbage-collected.
mamestagepal_tap = mem:install_write_tap(0xffb218, 0xffb219, "stage_select", function(offset, data, mask)
  if frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then
    return (want_stage << 8) | (data & 0xff)
  end
end)

mamestagepal_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if coin then coin:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if start then start:set_value((frames >= 120 and frames < 126) and 1 or 0) end
  if done then return end
  local stage, mode = mem:read_u8(0xffb218), mem:read_u8(0xff8000)
  if not in_play and frames > 130 and stage == want_stage and (mode & 2) ~= 0 then
    in_play = frames
  end
  if in_play and frames == in_play + wait then
    manager.machine.video:snapshot()
    dump("frame_pal.bin", 0x310000, 0x800)
    dump("frame_palx.bin", 0x314000, 0x800)
    local f = assert(io.open("stagepal.txt", "w"))
    f:write(string.format("stage %d in play from frame %d, dumped at frame %d\n", want_stage, in_play, frames))
    f:close()
    done = true
    manager.machine:exit()
  end
end)
