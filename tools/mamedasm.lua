-- Listings of the code that REA cannot decode (docs/ARCADE_ANALYSIS.md, "Tools"): MAME's own
-- disassemblers through its debugger. Needs -debug (with -debugger none). Run through `make dasm`.
-- sub.dasm: the HuC6280 PROM, seen at logical $FE00 after reset (MPR7 = 0): a boot loader.
-- subram.dasm: the program the 68000 uploads through the dual-port RAM, which the loader copies
--   to the HuC6280's RAM at logical $2202 (0x3F0 bytes); listed once the game has booted.
-- audio.dasm: the R65C02 program at $8000 (REA's 6502 is NMOS only).
-- main_<start>.dasm: with MAMEDASM_MAIN="start,length start,length ..." (hex), those ranges of the 68000's
--   program, for the code Ghidra holds no function for (the bonus round's jump-table targets: step F6).
local dbg = manager.machine.debugger
dbg:command("dasm sub.dasm,fe00,200,1,:sub")
dbg:command("dasm audio.dasm,8000,8000,1,:audiocpu")
for s, l in (os.getenv("MAMEDASM_MAIN") or ""):gmatch("(%x+),(%x+)") do
  dbg:command("dasm main_" .. s .. ".dasm," .. s .. "," .. l .. ",1,:maincpu")
end
local frames = 0
mamedasm_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  if frames == 300 then
    dbg:command("dasm subram.dasm,2202,3f0,1,:sub")
    for _, line in ipairs(dbg.consolelog) do print(line) end
    manager.machine:exit()
  end
end)
