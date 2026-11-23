# tools/gate/steer.tcl (F8a3): a lab controller for courses the time-scripted scenes never take (map 3's upper stair
# flights). Sourced after gate.tcl; given as a tr job's extra ({st_on PLAN}) in MODE rec on the scene m3f, so that
# the keys it presses are the record's (tr_joy logs what read_input took): the course is then replayed on any
# machine with MODE play, with real inputs and no teleport.
#   PLAN: a list of phases {KEYS CONDITION [ALTS]}: KEYS held (with A, the attack, every 8th tick) while the
#   CONDITION, a Tcl expr on $x and $y (RoboCop's rx, ry), is false; then the next phase. A course standing still for
#   120 ticks takes the phase's next alternative keys for 40 ticks (ALTS in turn; none given: the mirrored keys, L and
#   R swapped), then its phase's again (a camera lock's wave, a flight that turns the other way, a step to jump).
#   OUT/TAG_steer.txt: the phases met and the place every 10 ticks.
proc st_on {plan} {
    set ::st_plan $plan
    set ::st_i 0
    set ::st_xy {}
    set ::st_still 0
    set ::st_flip 0
    set ::st_alt 0
    set ::st_keys {}
    set ::st_f [gt_open ${::gt_tag}_steer.txt]
    debug set_bp [L tk_go] $::gt_code st_tick
}
proc st_tick {} {
    if {$::gt_done || [B st_map] ni {3 4}} { return }      ;# (F8b4: map 4 as well, scene m4f)
    set x [W rx]
    set y [W ry]
    set n $::tr_n
    while {$::st_i < [llength $::st_plan] - 1} {
        lassign [lindex $::st_plan $::st_i] keys cond
        if {![expr $cond]} { break }
        incr ::st_i
        puts $::st_f "$n phase $::st_i at $x,$y"
    }
    set keys [lindex $::st_plan $::st_i 0]
    if {"$x,$y" eq $::st_xy} { incr ::st_still } else { set ::st_still 0; set ::st_xy "$x,$y" }
    if {$::st_still >= 120 && !$::st_flip} {
        set alts [lindex $::st_plan $::st_i 2]
        if {![llength $alts]} { set alts [list [string map {L R R L} $keys]] }
        set ::st_keys [lindex $alts [expr {$::st_alt % [llength $alts]}]]
        incr ::st_alt
        set ::st_flip 40
        set ::st_still 0
        puts $::st_f "$n still at $x,$y: $::st_keys"
    }
    if {$::st_flip} { incr ::st_flip -1; set keys $::st_keys }
    if {$n % 8 == 0} { append keys A }
    rg_press $keys
    if {$n % 10 == 0} { puts $::st_f "$n $x $y [B r_state] $keys" }
}
