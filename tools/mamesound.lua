-- Every sound command alone (docs/SOUND_PLAN.md): the 68000's own commands are blocked (the latch
-- gets $50, which the sound CPU's NMI handler ignores) and the script sends its list's commands
-- itself, one after another, each after $01 (all sounds off) and half a second of silence, and logs
-- the sound CPU's chip writes to sound.txt like tools/mameplayer.lua with MAMEPLAYER_SOUND=1, with
-- the sequencer's tick: the driver's IRQ (YM3812 timer 1, re-armed by register 4 = $80) adds the
-- tempo ($04:$03) to a 16-bit accumulator ($02:$01) and its carry is a tick ($8342); counted here
-- from the 6502's zero page at each re-arm, before the handler adds.
-- MAMESOUND_LIST: "cmd[+cmd2/us]:seconds[:mask],..." (hex commands, decimal seconds; mask, hex: the
-- YM3812 channels allowed to key on, bit n channel n, the others silenced: one voice of a tune alone).
-- A pair, cmd+cmd2/us, is two commands in one frame as the 68000 sends them: cmd2 us microseconds
-- after cmd (his punch's $3F and a thug's cry, docs/SOUND_PLAN.md: the arcade's own mix of both).
-- Lines: time tick chip offset data; "cmd" lines are the commands sent (offset 1: a pair's second).
local list = os.getenv("MAMESOUND_LIST") or "33:10"
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local amem = manager.machine.devices[":audiocpu"].spaces["program"]
local log = assert(io.open("sound.txt", "w"))
log:write("# time tick chip offset data (opn = YM2203, opl = YM3812, oki = MSM6295, cmd = sent)\n")

local steps = {}
for item in string.gmatch(list, "[^,]+") do
  local c, c2, us, s, m = string.match(item, "^(%x+)%+?(%x*)/?(%d*):(%d+):?(%x*)$")
  steps[#steps + 1] = {cmd = tonumber(c, 16), secs = tonumber(s), mask = (m ~= "") and tonumber(m, 16) or 0x1ff,
    cmd2 = (c2 ~= "") and tonumber(c2, 16) or nil, gap = (us ~= "") and tonumber(us) * 1e-6 or 0}
end
local voices = 0x1ff

local inject = false
local ticks = 0
local reg = {opn = 0, opl = 0}
mamesound_taps = {}
mamesound_taps[1] = mem:install_write_tap(0x30c014, 0x30c015, "snd_block", function(offset, data, mask)
  if inject or (mask & 0x00ff) == 0 then return end
  return (data & 0xff00) | 0x50
end)
local function tap(from, to, name)
  mamesound_taps[#mamesound_taps + 1] = amem:install_write_tap(from, to, "snd_" .. name,
    function(offset, data, mask)
      local off = offset - from
      if name ~= "oki" then
        if off == 0 then
          reg[name] = data & 0xff
        elseif name == "opl" and reg.opl == 4 and (data & 0xff) == 0x80 then
          local acc = amem:read_u8(0x01) | (amem:read_u8(0x02) << 8)
          local tempo = amem:read_u8(0x03) | (amem:read_u8(0x04) << 8)
          if acc + tempo > 0xffff then ticks = ticks + 1 end
          return
        elseif name == "opl" and (reg.opl == 2 or reg.opl == 4) then
          return
        end
        if name == "opl" and reg.opl >= 0xb0 and reg.opl <= 0xb8 and (voices >> (reg.opl - 0xb0)) & 1 == 0 then
          log:write(string.format("%.6f %d %s %x %02x\n", manager.machine.time:as_double(), ticks, name, off,
            data & 0xff))
          return data & 0xdf
        end
      end
      log:write(string.format("%.6f %d %s %x %02x\n", manager.machine.time:as_double(), ticks, name, off,
        data & 0xff))
    end)
end
tap(0x0800, 0x0801, "opn")
tap(0x1000, 0x1001, "opl")
tap(0x3800, 0x3800, "oki")

local function send(cmd, second)
  log:write(string.format("%.6f %d cmd %d %02x\n", manager.machine.time:as_double(), ticks, second or 0, cmd))
  inject = true
  mem:write_u16(0x30c014, cmd)
  inject = false
end

local k, phase, due = 0, 0, 3.0       -- (3 s for the boot: the sound CPU's init)
mamesound_frame = emu.add_machine_frame_notifier(function()
  local now = manager.machine.time:as_double()
  if now < due then return end
  if phase == 0 then
    k = k + 1
    if k > #steps then
      log:close()
      manager.machine:exit()
      return
    end
    send(0x01)
    phase, due = 1, now + 0.5
  else
    voices = steps[k].mask
    send(steps[k].cmd)
    if steps[k].cmd2 then                -- (a pair: the second command from a coroutine, resumed by
      local c2, gap = steps[k].cmd2, steps[k].gap    -- MAME's scheduler after the gap; the 6502's NMI
      mamesound_pair = coroutine.create(function()   -- has read the first from the latch by then, as
        emu.wait(gap)                                -- in the arcade)
        send(c2, 1)
      end)
      assert(coroutine.resume(mamesound_pair))
    end
    phase, due = 0, now + steps[k].secs
  end
end)
