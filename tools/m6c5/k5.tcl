# M6c5 (tools/m6c5/k5.tcl, sourced after tools/m6c4/k.tcl): M6c4's fight through the clear into the ending.
# - The dumps stay dense from the clear (ED_PH 3) until fg_next (st_round leaves 8, or st_map leaves 6), capped at
#   2,000 dumps; then 3,000 polls are logged, as k.tcl does.
# - Each poll's line in TAG_k.txt adds VN_WO (tc_slot + 267), the two enemy slots' first 8 bytes, the count of
#   x_b6_wo's runs (msx/enemies.asm en_step's van path on map 6: FAR20 mapped at its address) and x_rb_rl6's calls,
#   st_round, st_map and front_mode.
# - TAG_rl.txt: each x_rb_rl6 entry (FAR23 mapped), its poll and B6_SUS, to name page 3's writers.
# The run's c2.tcl is tools/m6c2c/c2.tcl with two edits (tools/m6c5/mkc2x.sh): the poll cap ::c5_cap instead of
# 20,000, and the PC and A000h's bank at each write-watch line's head.
set ::k5_wo 0; set ::k5_rl 0; catch {unset ::k5_fg}
catch {close $::k5_f}; catch {unset ::k5_f}
proc k5_wo {} { incr ::k5_wo }
proc k5_rl {} {
    incr ::k5_rl
    if {![info exists ::k5_f]} { set ::k5_f [open [file join $::c1_out ${::m6_tag}_rl.txt] w] }
    set k [expr {[info exists ::f_k] ? $::f_k : -1}]
    puts $::k5_f "rl $::k5_rl poll $k sus [debug read memory 0xd318] aw [debug read memory 0xd2cb] t [format %.4f [machine_info time]]"
    flush $::k5_f
}
# (the breakpoints are set at the fight's start, f_start: rg_fresh's machine switch would drop them)
proc k5_arm {} {
    catch {debug remove_bp $::k5_bw}; catch {debug remove_bp $::k5_br}
    set ::k5_bw [debug set_bp 0xa412 {[debug read memory 0xf241] == 62} k5_wo]
    set ::k5_br [debug set_bp 0xb698 {[debug read memory 0xf241] == 233} k5_rl]
}
catch {rename k5_fs0 {}}
rename f_start k5_fs0
proc f_start {} { k5_fs0; k5_arm }
proc k5_hex {a} { binary scan [debug read_block memory $a 8] H* h; return $h }
proc k_log {s} {
    puts $::k_f "$s vw [debug read memory 0xd20b] s0 [k5_hex 0xe225] s1 [k5_hex 0xe24e] wo $::k5_wo rl $::k5_rl rd [debug read memory 0xe2db] map [debug read memory 0xe2da] fm [debug read memory 0xc13c]"
    flush $::k_f
}
catch {rename k_step4 {}}
rename k_step k_step4
proc k_step {} {
    k_step4
    if {![info exists ::k_clr]} return
    set rd [debug read memory 0xe2db]; set mp [debug read memory 0xe2da]
    if {![info exists ::k5_fg]} {
        if {$rd != 8 || $mp != 6} {
            set ::k5_fg $::k_n; set ::c2_dense 0
            c1_log "fg_next: poll $::k_n round $rd map $mp fm [debug read memory 0xc13c] dumps $::c2_nd"
        } elseif {!$::c2_dense} {
            set ::c2_dense 1; set ::c2_cap [expr {$::c2_nd + 2000}]
        }
    }
}
