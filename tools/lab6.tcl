# tools/lab6.tcl: LAB 6 (msx/lab6.asm) in openMSX, through MSX-AI's msx_local_cmd. Source
# tools/openmsx_game.tcl first, then
#   lab6_run MACHINE ROM OUT SEED
# runs ROM on a freshly powered MACHINE (random power-on RAM from SEED), unthrottled, and writes:
#   OUT_live.*  rg_dump and OUT_live.vars (C800h-C8FFh) in setting 3 (SW S176 D0 R0), running, after
#               120 frames
#   OUT_res.*   rg_dump when the results page shows, with OUT.stats (E000h-E9FFh: the probe's counts,
#               the settings' counters), OUT.vars and last OUT.done (VRAM accesses too fast: the count,
#               the first PCs)
#   lab6_seq ROM {MACHINE OUT SEED} ...  the same on each machine in turn
# tools/lab6res.py reads them. Addresses: set_i C804h, n_vbl C828h, irq_en C82Ah, res_shown C839h
# (msx/lab6.asm).
proc lab6_run {machine rom out seed} {
    set ::lab6_out $out
    set ::lab6_live 0
    rg_fresh $machine $rom [list lab6_go $seed]
}
proc lab6_seq {rom args} {
    set ::lab6_rom $rom
    set ::lab6_rest [lrange $args 1 end]
    lassign [lindex $args 0] m out seed
    lab6_run $m $rom $out $seed
}
proc lab6_go {seed} {
    rg_ram_random $seed
    rg_too_fast
    after time 1 lab6_poll
}
proc lab6_poll {} {
    if {!$::lab6_live && [peek 0xC804] == 2 && [peek 0xC82A] == 1 && [peek16 0xC828] > 120} {
        set ::lab6_live 1
        rg_dump ${::lab6_out}_live
        rg_write ${::lab6_out}_live.vars [debug read_block memory 0xC800 0x100]
    }
    if {[peek 0xC839] == 1} {
        rg_dump ${::lab6_out}_res
        rg_write ${::lab6_out}.stats [debug read_block memory 0xE000 0xA00]
        rg_write ${::lab6_out}.vars [debug read_block memory 0xC800 0x100]
        set f [open ${::lab6_out}.done w]
        puts $f "too_fast $::rg_tf $::rg_tf_pc time [machine_info time]"
        close $f
        if {[info exists ::lab6_rest] && [llength $::lab6_rest]} {
            after realtime 0.5 [list lab6_seq $::lab6_rom {*}$::lab6_rest]
        }
        return
    }
    after time 0.5 lab6_poll
}
