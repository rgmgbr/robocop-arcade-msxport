# tools/gate/probes.tcl: the gate's probes. Sourced by gate.tcl.
#   p1_go   the police car's light at map 1's start: what its row loop reads and writes (light.py)
#   hp_on   the V9938's holds: every pass of `tick` and of tk_go over a window (holds.py)
#   vp_on   the VDP's command state every 4 ms over a window (a page build seen from the VDP's side)
#   st_on   where the Z80 is while the VDP has work waiting and stands idle, every 1 ms
#   ps_on   the profile's sampler (tools/msxprof.py): the PC, the banks, the VDP's state, every DT s
#   wt_go   the three watchers of every run seen to fire (a positive control: they are silent otherwise)
#   fr_go   the front with no key: the title and the attract cycle dumped at fixed seconds (front.py)
# hp_on, vp_on and st_on are a scene's EXTRA script (gt_scene): the same run, one more log.

# wt_go ROM MACHINE TAG: the checks' watchers proved alive, on a Z80 machine (the turbo R's S1990
# spaces the R800's VDP accesses itself). At 30 s (33.1 s with the holds: map 1 in play, the display and the sprites on) a
# routine put in RAM at MAPRAM takes the CPU: with the sound bank mapped (BANK_8000) it reads the first
# address of the MSX Pico+ rule; with the interrupts on it writes a port 99h pair; then, with them
# off, it writes VRAM 1,920 times back to back (12 T-states apart: a few of each hundred come before
# the VDP has taken the one before) and stops. Each watcher must have counted: too fast (::rg_tf), the
# VDP audit (a pair from that RAM) and the Pico+ watch (::gt_pico). The result line carries
# "watchers=tf:<n>,audit:<n>,pico:<n>"; a watcher that saw nothing is a fault. The run counts for no
# check of its own (checks=none).
proc wt_go {rom machine tag} {
    gt_begin $rom $machine $tag wt_run
}
proc wt_run {} {
    rg_ram_random 1
    gt_checks_on
    rg_keys {6.0 A 6.3 -}
    after time [gt_mv 0 30] wt_take
    after time [gt_mv 0 30.3] wt_end
}
proc wt_take {} {
    set ::wt_at [L MAPRAM]
    set bank [L BANK_8000]
    set pico [lindex $::GT_PICO 0]
    # di / ld a,SND_BANK / ld (BANK_8000),a / ld a,(pico) / ei / out (99h),a twice / di / ld b,32 /
    # loop: out (98h),a x 60 / djnz loop / jr $
    set code [list 0xF3 0x3E [L SND_BANK] 0x32 [expr {$bank & 255}] [expr {$bank >> 8}] 0x3A [expr {$pico & 255}] [expr {$pico >> 8}] 0xFB 0xD3 0x99 0xD3 0x99 0xF3 0x06 32]
    for {set i 0} {$i < 60} {incr i} { lappend code 0xD3 0x98 }
    lappend code 0x10 [expr {256 - 2 * 60 - 2}] 0x18 0xFE
    set a $::wt_at
    foreach b $code { debug write memory $a $b; incr a }
    set ::wt_end_at $a
    reg pc $::wt_at
}
proc wt_end {} {
    set audit 0
    foreach k [array names ::rg_va] {
        if {[regexp {^pair,([0-9a-f]+)} $k -> pc] && [expr 0x$pc] >= $::wt_at && [expr 0x$pc] < $::wt_end_at} { incr audit $::rg_va($k) }
    }
    gt_must $::rg_tf "VRAM access counted as too fast"
    gt_must $audit "port 99h pair seen by the VDP audit"
    gt_must $::gt_pico "read seen by the MSX Pico+ watch"
    set ::gt_checks none
    gt_end "watchers=tf:$::rg_tf,audit:$audit,pico:$::gt_pico"
}

# fr_go ROM MACHINE TAG SEED END DUMPS [STILL]: the front from power-on, no key ever (the title, the
# attract cycle: frozen by the user's order), the checks on, a dump at each second of DUMPS (at that
# exact emulated time: the front never passes vh_applied) into OUT/dumps/TAG_<s>.*, to END s. front.py
# compares them byte for byte with the reference's (STILL: the seconds whose whole picture it compares).
proc fr_go {rom machine tag seed end dumps {still {}}} {
    gt_begin $rom $machine $tag [list fr_run $seed $end $dumps]
}
proc fr_run {seed end dumps} {
    rg_ram_random $seed
    gt_checks_on
    foreach t $dumps {
        set name [gt_dump_name $::gt_tag $t]
        lappend ::gt_asked $name
        after time $t [list fr_dump $name]
    }
    after time $end {gt_end "front"}
}
proc fr_dump {name} {
    rg_dump [file join $::GT_OUT dumps $name]
    lappend ::gt_dumped "$name [format %.3f [machine_info time]] map [B st_map] round [B st_round] flow [B flow]"
}

# p1_go ROM MACHINE TAG SEED: map 1 from power-on, the game started and RoboCop standing, to 26 s, with
# the checks. At each pass of the light's row loop (props.asm anu5) a line into TAG_light.txt: the time,
# the bank at A000h (sha), the phase, HL (the row's source), DE (its VRAM address A13-A0), an_hi
# (A16-A14), B (the rows left) and the AN_NB bytes the CPU sees at HL. Dumps at 20.5, 21.5, 22.5, 24 s
# (test92's seconds, moved by the holds: 23.6, 24.6, 25.6, 27.1 s; the end 29.1 s).
proc p1_go {rom machine tag seed} {
    gt_begin $rom $machine $tag [list p1_run $seed]
}
proc p1_run {seed} {
    rg_ram_random $seed
    gt_checks_on
    rg_keys {6.0 A 6.3 -}
    set ::p1_f [gt_open ${::gt_tag}_light.txt]
    set ::p1_n 0
    debug set_bp [L anu5] $::gt_code p1_hit
    foreach t [gt_mv 0 20.5 21.5 22.5 24.0] { gt_dump_shown $t [gt_dump_name $::gt_tag $t] }
    after time [gt_mv 0 26] {gt_must $::p1_n "pass of the light's loop (anu5)"; gt_end "light=$::p1_n"}
}
proc p1_hit {} {
    incr ::p1_n
    set hl [reg hl]
    set bytes {}
    for {set i 0} {$i < [L AN_NB]} {incr i} { lappend bytes [format %02x [rd [expr {($hl + $i) & 0xFFFF}]]] }
    puts $::p1_f "[format %.4f [machine_info time]] sha [B sh_a] ph [B an_phase] hl [format %04x $hl] de [format %04x [reg de]] hi [B an_hi] b [expr {[reg bc] >> 8}] bytes $bytes"
}

# hp_on T0 T1: over [T0, T1) s a line at each pass of `tick` (a picture's first tick, or a V9938 hold:
# "T time vbl <count> b_state <the page build> fo_busy <the field objects' job> cam <x> map <st_map> flow
# <flow>") and at each tk_go (a logic tick: "G time vbl <count>") into TAG_hold.txt. A T without a G
# after it is a held pass (cam_ready38: the page the camera needs is not built; no logic, no picture).
proc hp_on {t0 t1} {
    set ::hp_buf {}
    after time $t0 hp_arm
    after time $t1 hp_disarm
}
proc hp_arm {} {
    set ::hp_bps [list [debug set_bp [L tick] $::gt_code hp_tick] [debug set_bp [L tk_go] $::gt_code hp_go]]
}
proc hp_tick {} {
    lappend ::hp_buf "T [format %.4f [machine_info time]] vbl [B vbl_count] b_state [B b_state] fo_busy [B fo_busy] cam [W cam_x] map [B st_map] flow [B flow]"
}
proc hp_go {} {
    lappend ::hp_buf "G [format %.4f [machine_info time]] vbl [B vbl_count]"
}
proc hp_disarm {} {
    foreach id $::hp_bps { catch {debug remove_bp $id} }
    gt_write ${::gt_tag}_hold.txt $::hp_buf
}

# vp_on T0 T1: every 4 ms of emulated time over [T0, T1) a line into TAG_vp.txt: the time, the VBL
# count, b_state, cj_row (the column job's next row), the VDP's command bit (S#2 CE) and its command
# registers (R#46 the command, SX, SY, DX, DY, NX, NY), fo_busy and the camera's x.
proc vp_on {t0 t1} {
    set ::vp_buf {}
    set ::vp_t1 $t1
    after time $t0 vp_sample
}
proc vp_w {r} { expr {[vdpreg $r] | ([vdpreg [expr {$r + 1}]] << 8)} }
proc vp_sample {} {
    if {[machine_info time] >= $::vp_t1} { gt_write ${::gt_tag}_vp.txt $::vp_buf; return }
    set ce [expr {[debug read "VDP status regs" 2] & 1}]
    lappend ::vp_buf "[format %.4f [machine_info time]] vbl [B vbl_count] b [B b_state] cj [B cj_row] ce $ce cmd [format %02x [vdpreg 46]] sx [vp_w 32] sy [vp_w 34] dx [vp_w 36] dy [vp_w 38] nx [vp_w 40] ny [vp_w 42] fo [B fo_busy] cam [W cam_x]"
    after time 0.004 vp_sample
}

# st_on T0 T1: the starving VDP: every 1 ms over [T0, T1), when a cut command waits (cmd_left or
# cmd_redo set) or the column job runs (cj_row under CJ_END) and the VDP is idle (S#2 CE 0): the time,
# the PC and the ROM banks at 8000h and A000h (SND_AT, FAR_AT) into TAG_st.txt; its first line counts
# the samples with such work pending and those of them with the VDP busy.
proc st_on {t0 t1} {
    set ::st_buf {}
    set ::st_n 0
    set ::st_busy 0
    set ::st_t1 $t1
    set ::st_dbg [gt_romdbg]
    after time $t0 st_sample
}
proc st_sample {} {
    if {[machine_info time] >= $::st_t1} {
        gt_write ${::gt_tag}_st.txt [concat [list "# pending $::st_n busy $::st_busy"] $::st_buf]
        return
    }
    if {[W cmd_left] | [B cmd_redo] | ([B cj_row] < [L CJ_END])} {
        incr ::st_n
        if {[debug read "VDP status regs" 2] & 1} {
            incr ::st_busy
        } else {
            lappend ::st_buf "[format %.4f [machine_info time]] [format %04x [reg pc]] [debug read $::st_dbg [L SND_AT]] [debug read $::st_dbg [L FAR_AT]]"
        }
    }
    after time 0.001 st_sample
}

# ps_on T0 DT MARK: the profile's sampler (tools/msxprof.py), from T0 s every DT s to the run's end: a line into
# TAG_ps.txt: the PC, the banks mapped at A000h and 8000h (the mapper's, not the shadows), the time, the VDP's
# CE bit (S#2 bit 0), the value of the command MARK (a window: a walk's plan step), ED_PH and the VDP's pending
# work (st_on's test: cmd_left, cmd_redo or a page build's rows left). A run's whole time, a window per MARK.
proc ps_on {t0 dt mark} {
    set ::ps_dt $dt
    set ::ps_mark $mark
    set ::ps_f [gt_open ${::gt_tag}_ps.txt]
    set ::ps_dbg [gt_romdbg]
    after time $t0 ps_tick
}
proc ps_tick {} {
    if {$::gt_done} return
    set p [expr {([W cmd_left] | [B cmd_redo] | ([B cj_row] < [L CJ_END])) ? 1 : 0}]
    if {[catch {puts $::ps_f "[format %04x [reg pc]] [debug read $::ps_dbg [L FAR_AT]] [debug read $::ps_dbg [L SND_AT]]\
 [format %.4f [machine_info time]] [expr {[debug read {VDP status regs} 2] & 1}] [uplevel #0 $::ps_mark] [B ED_PH] $p"}]} return
    after time $::ps_dt ps_tick
}

# cd_on T0 T1 (F7u): the cadence's log, a line each pass of main (msx/game.asm) from T0 to T1 s into TAG_cd.txt:
# the time, the VBLs the pass took (cad_set's A), the ticks planned (tk_left after x_cad_set), the ticks run,
# the burst's end (P the plan run out, M tk_more's cut, F the flow, H tick held: no tick, no picture),
# tk_x, b_state, cam_step and the camera's place in the shown page (cam_x - d_base, a byte) at the end.
# tools/gate/cadlog.py reads it.
proc cd_on {t0 t1} {
    set ::cd_buf {}
    set ::cd_pl 0
    set ::cd_why H
    set ::cd_ran 0
    set ::cd_st "0 0 0 0"
    set c "$::gt_code && \[machine_info time\] >= $t0"
    debug set_bp [L cad_set] $c cd_set
    debug set_bp [L tick] $c cd_tick
    debug set_bp [L mn_pic] $c cd_pic
    after time $t1 { gt_write ${::gt_tag}_cd.txt $::cd_buf }
}
proc cd_set {} {
    lappend ::cd_buf "[format %.4f [machine_info time]] [reg a] $::cd_pl $::cd_ran $::cd_why $::cd_st"
    set ::cd_ran 0
    set ::cd_why H
    set ::cd_pl 0
}
proc cd_tick {} {
    set ::cd_pl [B tk_left]
    set ::cd_st "[B tk_x] [B b_state] [B cam_step] [expr {([W cam_x] - [W d_base]) & 255}]"
}
proc cd_pic {} {
    if {[B flow]} { set ::cd_why F } elseif {[B tk_left] == 0} { set ::cd_why P } else { set ::cd_why M }
    set ::cd_ran [expr {$::cd_pl - [B tk_left] + ($::cd_why eq "F")}]
    set ::cd_st "[B tk_x] [B b_state] [B cam_step] [expr {([W cam_x] - [W d_base]) & 255}]"
}
