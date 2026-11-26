# M6d1 (tools/m6d1/k6d.tcl, sourced after tools/m6c5/k5.tcl): two probes.
# - TAG_t.txt: a line a game tick (tk_go) from ED_PH 2 until fg_next: the tick, the time, ED_PH, RoboCop's x and y,
#   cam_x and cam_y, and the robots' records (B6O, 35 bytes: tools/gate/boss6lab.py's REC) in hex, for boss6sim fed
#   with the port's hits (tools/m6d1/b6hits.py).
# - TAG_rl.txt: k5_rl's line plus the homes (b6_lf) and the load (b6_lk) at each x_rb_rl6 entry.
set ::d1_t 0; catch {close $::d1_f}; catch {unset ::d1_f}; set ::d1_n 0
proc d1_tick {} {
    incr ::d1_t
    set ph [debug read memory $::rg_label(ED_PH)]
    if {$ph < 2} return
    if {[debug read memory 0xe2db] != 8 || [debug read memory 0xe2da] != 6} {
        if {[info exists ::d1_f]} { close $::d1_f; unset ::d1_f; catch {debug remove_bp $::d1_bp} }
        return
    }
    if {![info exists ::d1_f]} { set ::d1_f [open [file join $::c1_out ${::m6_tag}_t.txt] w] }
    binary scan [debug read_block memory 0xD2A8 35] H* h
    puts $::d1_f "T $::d1_t [format %.4f [machine_info time]] ph $ph r [m6_w rx] [m6_w ry] cam [m6_w cam_x] [m6_w cam_y] $h"
    if {[incr ::d1_n] % 50 == 0} { flush $::d1_f }
}
catch {rename d1_c2arm0 {}}
rename c2_arm d1_c2arm0
proc c2_arm {} { d1_c2arm0; catch {debug remove_bp $::d1_bp}; set ::d1_bp [debug set_bp $::rg_label(tk_go) {} d1_tick] }
proc k5_rl {} {
    incr ::k5_rl
    if {![info exists ::k5_f]} { set ::k5_f [open [file join $::c1_out ${::m6_tag}_rl.txt] w] }
    set k [expr {[info exists ::f_k] ? $::f_k : -1}]
    puts $::k5_f "rl $::k5_rl poll $k sus [debug read memory 0xd318] aw [debug read memory 0xd2cb] lf [debug read memory 0xd2cc] [debug read memory 0xd2cd] [debug read memory 0xd2ce] lk [debug read memory 0xd2cf] t [format %.4f [machine_info time]]"
    flush $::k5_f
}
