# tools/gate/b5_lab.tcl (F10d2, lab only; F10d3: the picture's state, b5_pic): map 5's boss fight, in lab 83's cheat build (map 5's
# st_bbank FAR26: tools/mkrom.py; his energy kept full on map 5, as tools/gate/crane_lab.tcl's idle mode: the cheat
# build is a byte over the fixed code on main). Sourced after gate.tcl; given as a tr job's extra on the scene m5j (round 7,
# walk1's keys to the arena and on). b5_on KILL FORCE: from the boss's spawn (ED_PH 2), at its KILL-th tick its energy
# is set to 1 (the next hit kills it), at its FORCE-th tick to 0 if it still lives (both logged).
# OUT/TAG_lab.txt: a line a tick from the boss point (ED_PH 1) to map 6's first tick + 20: the tick, the time, the
# map, ED_PH, the ticks since T, the boss's x, frame, facing, action, energy, death pair, ticks since gone, the ENEMY
# bar (on, energy), the clock (t_run), cam_x, cam_blk, entry 10 in PAL_RAM's grade 1, his x, y, energy; "boom" lines
# at each call of ex_spawn in the fight; "snd" lines for the sounds asked in the fight.
proc b5_on {kill force} {
    set ::b5_kill $kill
    set ::b5_force $force
    set ::b5_f [gt_open ${::gt_tag}_lab.txt]
    set ::b5_t0 -1
    set ::b5_m6 -1
    set ::b5_o [expr {[L tc_slot] + 448}]
    debug set_bp [L tk_go] $::gt_code b5_tick
    debug set_bp [L ex_spawn] "\[debug read memory [L st_map]\] == 5 && \[debug read memory [L ED_PH]\] >= 2" \
        {puts $::b5_f "boom $::tr_n [reg hl] [reg de]"}
    debug set_bp [L sfx] "\[debug read memory [L st_map]\] == 5 && \[debug read memory [L ED_PH]\] >= 2" \
        {puts $::b5_f "snd $::tr_n [format %02X [reg a]]"}
}
proc b5_tick {} {
    if {$::gt_done} { return }
    set n $::tr_n
    set ph [B ED_PH]
    set m [B st_map]
    if {$m == 6 && $::b5_m6 < 0} { set ::b5_m6 $n }
    if {$m == 5} { debug write memory [L r_energy] [L ENERGY] }
    if {$m != 5 && $m != 6} { return }
    if {$m == 5 && $ph == 0} { return }
    if {$::b5_m6 >= 0 && $n > $::b5_m6 + 20} { return }
    set o $::b5_o
    if {$m == 5 && $ph >= 2 && $::b5_t0 < 0} { set ::b5_t0 $n }
    if {$m == 5 && $::b5_t0 >= 0 && [rd [expr {$o + 59}]] == 0} {
        set k [expr {$n - $::b5_t0}]
        if {$k == $::b5_kill && [rd [expr {$o + 15}]] > 1} {
            debug write memory [expr {$o + 15}] 1
            puts $::b5_f "poke $n energy 1"
        }
        if {$k == $::b5_force && [rd [expr {$o + 15}]] > 0} {
            debug write memory [expr {$o + 15}] 0
            puts $::b5_f "poke $n energy 0 (forced)"
        }
    }
    set p [expr {[L PAL_RAM] + 32 + 20}]
    puts $::b5_f "$n [format %.3f [machine_info time]] m$m ph $ph T [rd16 [expr {[L ED_PH] + 3}]] b5 [rd16 $o] f[rd [expr {$o + 4}]]\
 face[rd [expr {$o + 5}]] act[rd [expr {$o + 6}]] hp [rd [expr {$o + 15}]] die [rd [expr {$o + 59}]] gt [rd [expr {$o + 20}]]\
 bar [B b_on],[B b_hp] clock [B t_run] cam [W cam_x] blk [B cam_blk] e10 [format %02X%02X [rd $p] [rd [expr {$p + 1}]]]\
 r [W rx],[W ry] e [B r_energy][b5_pic]"
}
# (F10d3) the picture's state: the set-up's step, ex_job, vf_on, the page shown, the records of pages 0 and 1
# (x, body, facing, flash), the facings held by bodies 1-8, the body loading
proc b5_pic {} {
    set j [expr {[L tc_slot] + 384}]
    set r {}
    foreach k {0 5} { lappend r "[rd16 [expr {$j + $k}]]/[rd [expr {$j + $k + 2}]]/[rd [expr {$j + $k + 3}]]/[rd [expr {$j + $k + 4}]]" }
    set lf {}
    for {set k 0} {$k < 8} {incr k} { append lf [format %X [expr {[rd [expr {$j + 25 + $k}]] & 15}]] }
    return " | set [rd [expr {$j + 20}]] job [B ex_job] vf [B vf_on] pg [B d_page] rec [join $r { }] lf $lf lb [rd [expr {$j + 33}]]"
}
