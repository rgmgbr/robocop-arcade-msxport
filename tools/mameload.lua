-- Measures the MC68000's load from the game's own frame wait (docs/ARCADE_ANALYSIS.md):
-- 0x17BA/0x17E8 spin on "addq.w #1,$FF8008; cmpi.w #n,$FF8004; bcs" (50 cycles a turn) until the
-- VBL interrupt has counted n frames in $FF8004; each wait ends with "addq.w #1,$FF800A".
-- Every MAMELOAD_STEP frames it prints: the mode byte $FF8000, logic frames (FF800A steps) per
-- VBL, the idle share (wait turns x 50 cycles over the CPU's cycles) and the most hardware sprite
-- entries the game sent in one frame ($FF8002, written by 0x1816). Exits after MAMELOAD_FRAMES.
local cpu = manager.machine.devices[":maincpu"]
local mem = cpu.spaces["program"]
local step = tonumber(os.getenv("MAMELOAD_STEP") or "114")
local limit = tonumber(os.getenv("MAMELOAD_FRAMES") or "6900")
local cycles_per_frame = 10000000 / 57.444853

local reads = 0
-- Globals on purpose: a handler or subscription held by a local is garbage-collected.
mameload_tap = mem:install_read_tap(0xff8004, 0xff8005, "frame_wait", function(offset, data, mask)
  reads = reads + 1
end)

local frames, logic, sprites_max = 0, 0, 0
local last_logic = mem:read_u16(0xff800a)
print("frame  mode  logic/VBL  idle%  sprites(max)")
mameload_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  local l = mem:read_u16(0xff800a)
  logic = logic + ((l - last_logic) & 0xffff)
  last_logic = l
  local s = mem:read_u16(0xff8002)
  if s > sprites_max then sprites_max = s end
  if frames % step == 0 then
    -- reads of $FF8004 = wait turns + one per VBL (the interrupt's addq) + one per wait (its clr)
    local turns = reads - step - logic
    print(string.format("%5d  %02x    %5.2f     %5.1f   %3d", frames, mem:read_u8(0xff8000),
      logic / step, 100 * turns * 50 / (step * cycles_per_frame), sprites_max))
    reads, logic, sprites_max = 0, 0, 0
  end
  if frames >= limit then manager.machine:exit() end
end)
