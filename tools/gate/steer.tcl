# tools/gate/steer.tcl (F8a3; F8c6: sourced by gate.tcl, its procs sr_*): a controller for courses the time-scripted
# scenes never take (map 3's stair flights, map 4's sniper's drop). Given as a tr job's extra in MODE rec on the
# scenes m3f and m4f, so that the keys it presses are the record's (tr_joy logs what read_input took): the course is
# then replayed on any machine with MODE play, with real inputs and no teleport.
#   sr_on PLAN: a list of phases {KEYS CONDITION [ALTS]}: KEYS held (with A, the attack, every 8th tick) while the
#   CONDITION, a Tcl expr on $x and $y (RoboCop's rx, ry), is false; then the next phase. A course standing still for
#   120 ticks takes the phase's next alternative keys for 40 ticks (ALTS in turn; none given: the mirrored keys, L and
#   R swapped), then its phase's again (a camera lock's wave, a flight that turns the other way, a step to jump).
#   sr_on RULES rules (F8c6): a list of rules {KEYS CONDITION}, read again every tick: the first whose CONDITION
#   (a Tcl expr on $x, $y, $s his state r_state, and $k the keys the rules gave the tick before) holds gives
#   the keys. A knock-back off a flight then finds its
#   rule again, where a list of phases went on with the next one (F8b5's course: knocked off the second flight at
#   tick 420, stuck at (301, 880)). Standing still for 30 ticks with a direction held, by turns: crouched with the attack every 2nd tick
#   for 40 ticks (a crate or a drum in his way: the street at x 1315, the sixth run), the other way with the attack
#   every 2nd tick for 40 (a camera lock's enemy behind him: $15 at (680, 751), him held at (802, 752), the fifth run),
#   the keys with J for 6 ticks (MAME's walk34.lua).
#   In both, KEYS with F: the attack every 2nd tick (the F dropped); his state 3 (held by $13): every 2nd tick too.
#   OUT/TAG_steer.txt: the phases or rules met and the place every 10 ticks.
proc sr_on {plan {kind phases}} {
    set ::sr_plan $plan
    set ::sr_kind $kind
    set ::sr_i 0
    set ::sr_xy {}
    set ::sr_still 0
    set ::sr_flip 0
    set ::sr_alt 0
    set ::sr_keys {}
    set ::sr_last {}
    set ::sr_f [gt_open ${::gt_tag}_steer.txt]
    debug set_bp [L tk_go] $::gt_code sr_tick
}
proc sr_tick {} {
    if {$::gt_done || [B st_map] ni {3 4}} { return }      ;# (F8b4: map 4 as well, scene m4f)
    set x [W rx]
    set y [W ry]
    set s [B r_state]
    set n $::tr_n
    if {$::sr_kind eq "rules"} {
        set k $::sr_last
        set i 0
        foreach r $::sr_plan {
            if {[expr [lindex $r 1]]} { break }
            incr i
        }
        if {$i >= [llength $::sr_plan]} { set i [expr {[llength $::sr_plan] - 1}] }
        if {$i != $::sr_i} { set ::sr_i $i; puts $::sr_f "$n rule $i at $x,$y state $s" }
        set keys [lindex $::sr_plan $i 0]
        set ::sr_last $keys
    } else {
        while {$::sr_i < [llength $::sr_plan] - 1} {
            lassign [lindex $::sr_plan $::sr_i] keys cond
            if {![expr $cond]} { break }
            incr ::sr_i
            puts $::sr_f "$n phase $::sr_i at $x,$y"
        }
        set keys [lindex $::sr_plan $::sr_i 0]
    }
    if {"$x,$y" eq $::sr_xy} { incr ::sr_still } else { set ::sr_still 0; set ::sr_xy "$x,$y" }
    if {$::sr_kind eq "rules"} {
        if {$::sr_still >= 30 && !$::sr_flip && [regexp {[LRUD]} $keys]} {
            switch [expr {$::sr_alt % 3}] {
                0 { set ::sr_keys DF; set ::sr_flip 40 }
                1 { set ::sr_keys "[string map {L R R L} [string map {U {} D {}} $keys]]F"; set ::sr_flip 40 }
                2 { set ::sr_keys "${keys}J"; set ::sr_flip 6 }
            }
            incr ::sr_alt
            set ::sr_still 0
            puts $::sr_f "$n still at $x,$y: $::sr_keys"
        }
        if {$::sr_flip} { incr ::sr_flip -1; set keys $::sr_keys }
    } else {
        if {$::sr_still >= 120 && !$::sr_flip} {
            set alts [lindex $::sr_plan $::sr_i 2]
            if {![llength $alts]} { set alts [list [string map {L R R L} $keys]] }
            set ::sr_keys [lindex $alts [expr {$::sr_alt % [llength $alts]}]]
            incr ::sr_alt
            set ::sr_flip 40
            set ::sr_still 0
            puts $::sr_f "$n still at $x,$y: $::sr_keys"
        }
        if {$::sr_flip} { incr ::sr_flip -1; set keys $::sr_keys }
    }
    set fast [expr {[string first F $keys] >= 0 || $s == 3}]
    set keys [string map {F ""} $keys]
    if {$n % ($fast ? 2 : 8) == 0} { append keys A }
    rg_press $keys
    if {$n % 10 == 0} { puts $::sr_f "$n $x $y $s [B st_map] [B ED_PH] $keys" }
}

# SR_M3 (F8c6): map 3 from its start (384, 992) to the crane's death, as MAME's walk34.lua (build/archive/w1/maps34)
# climbs it, its places from the ground cells (tools/ground.py, build/conv/stage3.gnd): the floors 992, 880, 752, 624
# and 496 (480 past x 1312); the flights "/" 1 (x 608-703 to 880), "\\" 1 (foot x 432 at 880 to 752), "\\" 2 (foot x 432
# at 752 to 624), "/" 3 (down from x 704 at 624, off its end onto 752 right of the wall at x 512-527), "\\" 4 (foot x
# 944 at 752 to 624 right of the wall at x 752-783), "\\" 5 (foot x 1200 at 624 to 496); then right to x 1696-1712 on
# the street, where he stands (x 1688-1720; the ball's blows move him) and fires every 2nd tick (the crane lab's fight: tools/gate/crane_lab.tcl) till the
# crane is dead. Rules: floors before flights, each floor's part by x; a floor is its exact y (a flight's top cell
# leaves him 3 px under it till the climb's keys snap him onto the floor: L there held him at (716, 883), F8c6's first run). A flight's foot is
# taken walking into it from past its bottom cell: from the left he walks 8 px past that cell first (UL at x 425, inside
# the bottom cell of "\\" 2, walked on under it: the second run), then turns ($k: no turning back on the
# way to the foot, the third run's 438/440 at 880). "/" 3 is left from its top cell (x 720-735 at 624): DL at
# x 713 only crouched (the fourth run); "\\" 5's top leaves him at y 500 till UL takes him to 496 (R held
# him at (1076, 500), the sixth run).
set ::SR_M3 {
    {F   {$y <= 496 && $x >= 1688 && $x <= 1720}}
    {RF  {$y <= 496 && $x >= 1600 && $x < 1688}}
    {R   {$y <= 496 && $x < 1688}}
    {LF  {$y <= 496}}
    {R   {$y == 624 && $x >= 784 && ($x < 1168 || ($x < 1208 && $k eq "R"))}}
    {UL  {$y == 624 && $x >= 784 && $x <= 1236}}
    {L   {$y == 624 && $x > 1236}}
    {R   {$y == 624 && ($x < 712 || ($x < 724 && $k eq "R"))}}
    {DL  {$y == 624}}
    {R   {$y == 752 && $x >= 520 && ($x < 912 || ($x < 952 && $k eq "R"))}}
    {UL  {$y == 752 && $x >= 520 && $x <= 980}}
    {L   {$y == 752 && $x > 980}}
    {R   {$y == 752 && ($x < 400 || ($x < 440 && $k eq "R"))}}
    {LU  {$y == 752}}
    {R   {$y == 880 && ($x < 400 || ($x < 440 && $k eq "R"))}}
    {LU  {$y == 880 && $x <= 462}}
    {L   {$y == 880}}
    {UL  {$y > 496 && $y < 624 && $x >= 1040}}
    {UL  {$y > 624 && $y < 752 && $x >= 790}}
    {DL  {$y > 624 && $y < 752 && $x >= 600}}
    {LU  {$y > 624 && $y < 880 && $x < 600}}
    {RU  {$y > 880}}
    {R   {1}}
}
