-- Traces the MC68000 for MAMETRACE_FRAMES frames from frame MAMETRACE_FROM (MAME's debugger trace;
-- needs -debug -debugger none; "noloop": MAME condenses loops by default). Output: trace68k.txt in MAME's working directory (build/mame).
-- Aggregated by tools/traceprof.py. Run through `make profile`.
local dbg = manager.machine.debugger
local from = tonumber(os.getenv("MAMETRACE_FROM") or "3000")
local n = tonumber(os.getenv("MAMETRACE_FRAMES") or "57")
local frames = 0
mametrace_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if frames == from then dbg:command("trace trace68k.txt,:maincpu,noloop") end
  if frames == from + n then
    dbg:command("trace off,:maincpu")
    manager.machine:exit()
  end
end)
