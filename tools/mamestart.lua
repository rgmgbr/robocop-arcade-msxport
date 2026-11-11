-- A game's start in MAME (make startlog): a coin, the start button, then a snapshot every
-- MAMESTART_EVERY frames for MAMESTART_SPAN frames, and every sound command the 68000 sends (the
-- latch at $30C014) and every change of the mode byte $FF8000 and the stage $FFB218, a frame each,
-- into start.txt. With MAMESTART_DIE=1 RoboCop's energy is set to 0 after the start (his deaths,
-- the lives and the game over); MAMESTART_AT shifts the snapshots to that many frames after the start.
-- MAMESTART_NOCOIN=1: no coin and no start (the attract mode), MAMESTART_AT then counts from power-on.
-- MAMESTART_FRAMES=a,b,...: snapshots at those frames from power-on only (in order), then exit.
-- Run headless from build/mame/start (the Makefile's MAMEENV and MAMEHEADLESS).
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports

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
end

local coin = field({"Coin 1"})
local start = field({"1", "Start"})
local every = tonumber(os.getenv("MAMESTART_EVERY") or "2")
local span = tonumber(os.getenv("MAMESTART_SPAN") or "600")
local at = tonumber(os.getenv("MAMESTART_AT") or "0")
local die = os.getenv("MAMESTART_DIE") == "1"
local nocoin = os.getenv("MAMESTART_NOCOIN") == "1"
local dieat = tonumber(os.getenv("MAMESTART_DIEAT") or os.getenv("MAMESTART_AT") or "0")  -- (DIE: from then)
local COIN_AT, START_AT = 200, 260
local frames = {}
for f in (os.getenv("MAMESTART_FRAMES") or ""):gmatch("%d+") do frames[#frames + 1] = tonumber(f) end
local cancel = tonumber(os.getenv("MAMESTART_CANCEL") or "-1")   -- attack + jump held there (4 frames)
local attack, jump = field({"P1", "Attack"}), field({"P1", "Jump"})
if nocoin then COIN_AT, START_AT = -100, 0 end

local log = assert(io.open("start.txt", "w"))
local frame = 0
mamestart_tap = mem:install_write_tap(0x30c014, 0x30c015, "snd", function(offset, data, mask)
  log:write(string.format("%d sound %02x\n", frame, data & 0xff))
end)
local last_mode, last_stage = -1, -1
mamestart_sub = emu.add_machine_frame_notifier(function()
  frame = frame + 1
  if frame == COIN_AT then coin:set_value(1) end
  if frame == COIN_AT + 4 then coin:clear_value() end
  if frame == START_AT then start:set_value(1) end
  if frame == START_AT + 4 then start:clear_value() end
  if frame == cancel then attack:set_value(1); jump:set_value(1) end
  if frame == cancel + 4 then attack:clear_value(); jump:clear_value() end
  local mode = mem:read_u8(0xff8000)
  local stage = mem:read_u8(0xffb218)
  if mode ~= last_mode or stage ~= last_stage then
    log:write(string.format("%d mode %02x stage %02x\n", frame, mode, stage))
    last_mode, last_stage = mode, stage
  end
  if die and frame > START_AT + dieat and (frame % 60) == 0 then
    mem:write_u8(0xffb242, 0)
  end
  if #frames > 0 then
    for _, f in ipairs(frames) do
      if frame == f then manager.machine.video:snapshot() end
    end
    if frame >= frames[#frames] then
      log:close()
      manager.machine:exit()
    end
    return
  end
  local f0 = START_AT + at
  if frame >= f0 and frame < f0 + span and ((frame - f0) % every) == 0 then
    manager.machine.video:snapshot()
  end
  if frame >= f0 + span then
    log:close()
    manager.machine:exit()
  end
end)
