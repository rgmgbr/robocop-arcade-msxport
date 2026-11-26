# M6c1's lab (sourced after M6S2i's map 6 lab: m6lab6.tcl and its overrides; set ::c1_dir, the folder of
# tools/m6c1/cmdlab6.py's gen outputs, and ::c1_out first). The climb to 7F as M6S2i ran it (seed 7, cap 1, the cheat
# route), then: RoboCop walks left to x <= 400 and back to x >= 600 (the camera's range at the fight, the V9958's ring
# filled over the arena), a dump of the state (VRAM, VDP registers, palette, RAM C000h-FFFFh), then the game is frozen
# (DI at D000h) and the command lab runs: the robots' real frames into VRAM, each command issued when CE is 0,
# `machine_info time` at each issue and end (TAG_lt.txt), and a dump after it (the preview). TAG_c1done.txt at the end.
rename m6_end m6_end0
proc m6_end {} {
    if {$::m6_done} return
    m6_end0
    after time 0.2 c1_walk
}
proc c1_log {s} {
    set f [open [file join $::c1_out ${::m6_tag}_c1.txt] a]
    puts $f "[format %.2f [machine_info time]] $s"
    close $f
}
proc c1_state {} { return "rx [m6_w rx] ry [m6_w ry] cam [m6_w cam_x] [m6_w cam_y]" }
proc c1_walk {} {
    set ::c1_ph L
    set ::c1_t0 [machine_info time]
    set ::c1_cmin 99999
    set ::c1_cmax -1
    c1_log "walk from: [c1_state]"
    c1_step
}
proc c1_step {} {
    catch {debug write memory $::rg_label(r_energy) $::m6_e0}
    set rx [m6_w rx]
    set cx [m6_w cam_x]
    if {$cx < $::c1_cmin} { set ::c1_cmin $cx }
    if {$cx > $::c1_cmax} { set ::c1_cmax $cx }
    set dt [expr {[machine_info time] - $::c1_t0}]
    if {$::c1_ph eq "L"} {
        if {$rx <= 400 || $dt > 30} { set ::c1_ph R; c1_log "left end: [c1_state]" } else { m6_keys L }
    }
    if {$::c1_ph eq "R"} {
        if {$rx >= 600 || $dt > 60} {
            m6_keys -
            c1_log "right end: [c1_state]; cam_x seen $::c1_cmin-$::c1_cmax"
            after time 1.0 c1_freeze
            return
        }
        m6_keys R
    }
    after time 0.1 c1_step
}
proc c1_save {tag} {
    foreach {n d a l} [list vram VRAM 0 0x20000 regs {VDP regs} 0 64 pal {VDP palette} 0 32 ram memory 0xC000 0x4000] {
        set f [open [file join $::c1_out ${::m6_tag}_${tag}_$n.bin] wb]
        puts -nonewline $f [debug read_block $d $a $l]
        close $f
    }
}
proc c1_freeze {} {
    set r ""
    foreach k {1 2 8 9 23 25 26 27} { append r " R$k [debug read {VDP regs} $k]" }
    c1_log "freeze: [c1_state];$r"
    set o ""
    foreach n {FF_LIVE FF_PEAK ED_PH st_bbank lf_slot dr0 dr1 v_eby r_f236} {
        if {[info exists ::rg_label($n)]} { append o " $n [debug read memory $::rg_label($n)]" }
    }
    for {set k 0} {$k < 6} {incr k} { append o " lift$k [m6_lfy $k]/[m6_lf $k 0]" }
    c1_log "objects:$o"
    c1_save pre
    source [file join $::c1_dir lab_vram.tcl]
    set f [open [file join $::c1_dir lab.bin] rb]
    debug write_block memory 0xD000 [read $f]
    close $f
    set ::c1_ev {}
    set ::c1_b1 [debug set_bp $::c1_mark {} {lappend ::c1_ev "m [machine_info time]"}]
    set ::c1_b2 [debug set_bp $::c1_iss {} {lappend ::c1_ev "i [machine_info time]"}]
    set ::c1_b3 [debug set_bp $::c1_done {} c1_end]
    reg pc 0xD000
}
proc c1_end {} {
    lappend ::c1_ev "d [machine_info time]"
    foreach b {c1_b1 c1_b2 c1_b3} { catch {debug remove_bp [set ::$b]} }
    set f [open [file join $::c1_out ${::m6_tag}_lt.txt] w]
    puts $f [join $::c1_ev "\n"]
    close $f
    c1_save post
    c1_log "lab done: [llength $::c1_ev] events"
    set f [open [file join $::c1_out ${::m6_tag}_c1done.txt] w]
    puts $f done
    close $f
}
