# tools/gate/spd.tcl (SPD1, 2026-11-28): a sampling profile over a gate run, by the frame's phase.
# Source it after gate.tcl; give `sp_on T DT` as a tr or g job's EXTRA (with `gt_ticks_on 8` for the ticks' and
# pictures' logs). From emulated second T to the run's end, every DT s of emulated time (between two instructions),
# OUT/TAG_prof.txt gets a line:
#   PC sh_a sh_8 TIME CE MARK ED_PH 0 TICK
# PC in hex; sh_a/sh_8 the banks the main program has at A000h/8000h; CE the VDP's S#2 bit 0 (a command running, read
# through the debuggable, no side effect); MARK the frame's phase (msx/game.asm main): 3 wait_tick (with cad_set),
# 1 tick and tk_go (the logic, with the feed_step calls it makes), 2 picture (RoboCop's composition, the sprites,
# the pieces' mask, the HUD, show_set), 0 before the first; TICK the logic ticks so far (tr.tcl's tr_n: the same
# number on a record and its replays). tools/msxprof.py reads the first eight fields (--mark); tools/spdprof.py
# splits a tick range by part. Sampling costs no emulated time.
proc sp_on {t dt} { set ::sp_id [after time $t [list sp_go $dt]] }
proc sp_go {dt} {
    set ::sp_f [gt_open ${::gt_tag}_prof.txt]
    set ::sp_mark 0
    set ::sp_run 1
    set ::sp_a [L sh_a]
    set ::sp_8 [L sh_8]
    set ::sp_ed [L ED_PH]
    set ::sp_ce 1
    if {[catch {debug read "VDP status regs" 2}]} { set ::sp_ce 0 }
    set ::sp_bp {}
    lappend ::sp_bp [debug set_bp [L wait_tick] 1 {set ::sp_mark 3}]
    lappend ::sp_bp [debug set_bp [L tick] 1 {set ::sp_mark 1}]
    lappend ::sp_bp [debug set_bp [L picture] 1 {set ::sp_mark 2}]
    sp_tick $dt
}
proc sp_tick {dt} {
    if {!$::sp_run} { return }
    set ce [expr {$::sp_ce ? ([debug read "VDP status regs" 2] & 1) : 0}]
    set n [expr {[info exists ::tr_n] ? $::tr_n : $::gt_nt}]
    puts $::sp_f "[format %04x [reg pc]] [debug read memory $::sp_a] [debug read memory $::sp_8] [format %.5f [machine_info time]] $ce $::sp_mark [debug read memory $::sp_ed] 0 $n"
    set ::sp_id [after time $dt [list sp_tick $dt]]
}
proc sp_off {} {
    if {![info exists ::sp_run]} { return }
    set ::sp_run 0
    catch {after cancel $::sp_id}
    if {[info exists ::sp_bp]} { foreach b $::sp_bp { catch {debug remove_bp $b} } }
    set ::sp_bp {}
}
# gt_end stops the sampler first (its file is one of gt_open's, closed by gt_close)
if {[info commands gt_end0] eq ""} {
    rename gt_end gt_end0
    proc gt_end {{note ""}} { sp_off; gt_end0 $note }
}
# the courses: MAP -> {scene round end}: maps 6 and 7 (rounds 8 and 9), 4, 3 and 1 (the user's mapas 8, 9, 4, 5, 1)
set ::SP_COURSES {6 {m4t 8 100} 7 {m4t 9 100} 4 {m4t 4 90} 3 {m3t 5 80} 1 {m1 0 130}}
# sp_jobs MODE ROM MACHINE L [REC_ROM_PREFIX]: the profile jobs, rec (tags L_rN) or play (L_pN replaying e_rN)
proc sp_jobs {mode rom machine l {maps {6 7 4 3 1}} {rec e_r} {suffix ""}} {
    set j {}
    set seed [expr {$l eq "e" ? 5 : 6}]
    foreach map $maps {
        lassign [dict get $::SP_COURSES $map] scene round end
        set x [list gt_ticks_on 8 \; sp_on 9 0.001]
        set kd {100 200 300 400 500}
        if {$mode eq "rec"} {
            lappend j [list tr $rom $machine ${l}_r$map$suffix $scene $seed $end rec "" $round {} $kd [join $x " "]]
        } else {
            lappend j [list tr $rom $machine ${l}_p$map$suffix $scene $seed $end play $rec$map $round {} $kd [join $x " "]]
        }
    }
    return $j
}
