# tools/gate/cheat.tcl: the cheat build's chain (make rom TAG=n CHEAT=1 INVULN=1: F5 the next map, the
# energy never runs out). Sourced by gate.tcl; cheat.py reads the log, frames.py checks the dumps.
#
# ch_go ROM MACHINE TAG SEED: a fresh MACHINE with random power-on RAM, the game started, then by what
# the game shows (the front's length differs by machine; polled every 0.1 s):
#   1  map 1 in play: a walk right with attacks for 12 s (hits), the clock set to 0:03 at +2 s (the
#      time out must not kill), a dump at +8 s, F5 tapped at +12 s;
#   2  map 2 in play: a walk for 6 s, a dump at +3 s, F5 held from +7 s for 7 s (through the shutter:
#      it must skip one map only), F5 tapped again 3 s after its release and a round change's longer
#      texts later (GT_H2): now in the bonus round (F6), which it ends;
#   3  the bonus round still on: F5 again every 3 s; map 4 in play (F7a: round 4): a dump at +1.5 s, F5 tapped 2.2 s
#      later;
#   3.7 map 3 in play: F5 tapped 2.2 s later (as before the bonus);
#   3.9 (F9) round 6, the second bonus round, must come (a fault if map 5 comes first): F5 every 3 s from 3 s
#      after it came;
#   4  map 5 in play (round 7): a walk for 5 s, a dump at +3 s, F5 tapped at +7 s;
#   4.7 (M6a2) map 6 in play (round 8): a walk for 5 s, a dump at +3 s, F5 tapped at +7 s (the last map: the title);
#   4.9 (F12a) map 7 in play (round 9), in a build with map 7 (M7_ON=1: its map blob's label M7_BANK): the same
#      (M6a5) only in a build with map 6 (M6_ON=1, known by its blob B6C's label B6C_BANK): without it the
#      chain goes from map 5 to the title, as before M6a2;
#   5  the title for 4 s: the attack key (a new game). (INT2) The title is st_map 0 held for 4 s with front_mode not 4:
#      st_map passes 0 before the ending (ROOM1's x_ch race), and the ending's qualifying score brings F13b's
#      name entry (front_mode 4, st_map 0), which the chain lets run out (its TIME) instead of pressing in it;
#   6  map 1 in play again: a dump at +3 s, the end at +6 s.
# OUT/TAG_cheat.txt: a state line every 0.25 s (the round, the map, flow, his energy, lives and state,
# the clock, ck_arm, ED-209's phase, r_hurt, demo, mus_q, t_run, the accesses too fast so far) and
# "<time> NOTE <text>" at each step and key. Dumps: OUT/dumps/TAG_m1, _m2, _m4, _m5, _m6, _m1b; and at each round's
# PLAYER 1 READY? (x_st_open's start + 0.6 s, at the next VBL's end, iv_shpal: the play field's colours
# written, as lines 0-199 show them; map 2's look) TAG_rdy1, _rdy2, ...: tools/gate/texts.py compares
# them with the first one, map 1's.
proc ch_go {rom machine tag seed} {
    gt_begin $rom $machine $tag [list ch_run $seed]
}
proc ch_run {seed} {
    rg_ram_random $seed
    set ::gt_checks tf
    gt_tf_on
    rg_keys {6.0 A 6.3 -}
    set ::ch_f [gt_open ${::gt_tag}_cheat.txt]
    set ::ch_step 1
    set ::ch_end 400.0
    set ::ch_rn 0
    debug set_bp [L x_st_open far2] "\[debug read memory [L sh_a]\] == [L FAR2_BANK]" ch_rdy
    after time 1.0 ch_log
    after time 1.0 ch_poll
}
proc ch_rdy {} {
    set n [incr ::ch_rn]
    lappend ::gt_asked ${::gt_tag}_rdy$n
    after time 0.6 [list ch_rdy_arm ${::gt_tag}_rdy$n]
}
proc ch_rdy_arm {name} {
    set ::ch_rbp [debug set_bp [L iv_shpal] $::gt_code [list ch_rdy_dump $name]]
}
proc ch_rdy_dump {name} {
    debug remove_bp $::ch_rbp
    rg_dump [file join $::GT_OUT dumps $name]
    lappend ::gt_dumped "$name [format %.3f [machine_info time]] map [B st_map] round [B st_round] flow [B flow]"
    ch_note "READY? dump $name map [B st_map]"
}
proc ch_state {} {
    return "[format %.2f [machine_info time]] round [B st_round] map [B st_map] flow [B flow] energy [B r_energy] lives [B lives] state [B r_state] time [format %x [B t_min]]:[format %02x [B t_sec]] arm [B ck_arm] ed [B ED_PH] hurt [B r_hurt] demo [B demo] musq [B mus_q] run [B t_run] tf $::rg_tf"
}
proc ch_log {} {
    puts $::ch_f [ch_state]
    if {[machine_info time] < $::ch_end} { after time 0.25 ch_log; return }
    puts $::ch_f "END [ch_state]"
    if {$::ch_step != 7} { gt_fault "the chain ended at step $::ch_step" }
    gt_end "step=$::ch_step"
}
proc ch_note {text} { puts $::ch_f "[format %.2f [machine_info time]] NOTE $text" }
# F5 is the keyboard matrix's row 7, bit 1: held from T1 to T2 s from now
proc ch_f5 {t1 t2} {
    after time $t1 {keymatrixdown 7 0x02; ch_note "F5 down"}
    after time $t2 {keymatrixup 7 0x02; ch_note "F5 up"}
}
# a walk right from now, the attack key every 0.4 s
proc ch_walk {secs} {
    set k {}
    for {set t 0.05} {$t < $secs} {set t [expr {$t + 0.4}]} { lappend k $t R [expr {$t + 0.2}] RA }
    rg_keys [concat $k [list $secs -]]
}
# map M is in play: his 3 lives set, the clock running, no end asked
proc ch_inplay {m} { expr {[B st_map] == $m && [B lives] == 3 && [B flow] == 0 && [B t_run] == 1} }
proc ch_poll {} {
    set now [machine_info time]
    switch -- $::ch_step {
        1 { if {[ch_inplay 1]} {
                ch_note "map 1 in play"; set ::ch_step 1.5
                ch_walk 12.0
                after time 2.0 {debug write memory [L t_min] 0; debug write memory [L t_sec] 3; ch_note "clock 0:03"}
                gt_dump_shown 8.0 ${::gt_tag}_m1
                ch_f5 12.0 12.15
                after time 12.1 {set ::ch_step 2}
            } }
        2 { if {[ch_inplay 2]} {
                ch_note "map 2 in play"; set ::ch_step 2.5
                ch_walk 6.0
                gt_dump_shown 3.0 ${::gt_tag}_m2
                ch_f5 7.0 14.0
                after time [expr {17.0 + $::GT_H2}] {ch_note "F5 again"; ch_f5 0.0 0.15; set ::ch_tb [expr {[machine_info time] + 3.0}]; set ::ch_step 3}
            } }
        3 { if {[B st_map] == 255 && $now >= $::ch_tb} {
                ch_note "the bonus round: F5"; ch_f5 0.0 0.15; set ::ch_tb [expr {$now + 3.0}]
            } elseif {[ch_inplay 4]} {
                ch_note "map 4 in play"; set ::ch_step 3.5
                gt_dump_shown 1.5 ${::gt_tag}_m4
                after time 2.2 {ch_note "F5 on map 4"; ch_f5 0.0 0.15; set ::ch_step 3.7}
            } }
        3.7 { if {[ch_inplay 3]} {
                ch_note "map 3 in play"; set ::ch_step 3.8
                after time 2.2 {ch_note "F5 on map 3"; ch_f5 0.0 0.15; set ::ch_step 3.9}
            } }
        3.9 { if {[B st_map] == 255 && [B st_round] == 6} {
                ch_note "round 6: the bonus round"; set ::ch_tb [expr {$now + 3.0}]; set ::ch_step 4
            } elseif {[ch_inplay 5]} {
                gt_fault "round 6 passed over: map 5 after map 3"; set ::ch_step 4
            } }
        4 { if {[B st_map] == 255 && $now >= $::ch_tb} {
                ch_note "the bonus round: F5"; ch_f5 0.0 0.15; set ::ch_tb [expr {$now + 3.0}]
            } elseif {[ch_inplay 5]} {
                ch_note "map 5 in play"; set ::ch_step 4.5
                ch_walk 5.0
                gt_dump_shown 3.0 ${::gt_tag}_m5
                ch_f5 7.0 7.15
                after time 7.1 {if {[info exists ::rg_label(B6C_BANK)]} {set ::ch_step 4.7} else {set ::ch_step 5; set ::ch_t0 -1}}
            } }
        4.7 { if {[ch_inplay 6]} {
                ch_note "map 6 in play"; set ::ch_step 4.8
                ch_walk 5.0
                gt_dump_shown 3.0 ${::gt_tag}_m6
                ch_f5 7.0 7.15
                after time 7.1 {if {[info exists ::rg_label(M7_BANK)]} {set ::ch_step 4.9} else {set ::ch_step 5; set ::ch_t0 -1}}
            } }
        4.9 { if {[ch_inplay 7]} {
                ch_note "map 7 in play"; set ::ch_step 4.95
                ch_walk 5.0
                gt_dump_shown 3.0 ${::gt_tag}_m7
                ch_f5 7.0 7.15
                after time 7.1 {set ::ch_step 5; set ::ch_t0 -1}
            } }
        5 { if {[B st_map] == 0 && [B front_mode] != 4} {
                if {$::ch_t0 < 0} { set ::ch_t0 $now; ch_note "the title" }
                if {$now - $::ch_t0 >= 4.0} { rg_keys {0.05 A 0.35 -}; ch_note "A"; set ::ch_step 6 }
            } elseif {$::ch_t0 >= 0} { set ::ch_t0 -1; ch_note "not the title yet: st_map [B st_map], front_mode [B front_mode]" } }
        6 { if {[ch_inplay 1]} {
                ch_note "map 1 in play again"; set ::ch_step 7
                gt_dump_shown 3.0 ${::gt_tag}_m1b
                set ::ch_end [expr {$now + 6.0}]
            } }
    }
    if {$::ch_step == 7} { return }
    if {$now >= 300} { ch_note "TIMEOUT at step $::ch_step"; set ::ch_end $now; return }
    after time 0.1 ch_poll
}
