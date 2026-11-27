# LOOK3's courses (gate.tcl's runs, w13.tcl's helpers). l5: round 7 (map 5) on the cheat build, RoboCop walking right
# with fire, a dump every L5_EVERY ticks while the slot up high holds the trooper $08, every 24th otherwise, for L5_END s.
# vr: round R from its start, a dump at each tick of TICKS (the same ticks for main's ROM and LOOK3's: VRAM compared).
set ::L5_END 150.0
proc l5_go {rom machine tag seed every} {
    set ::L5_EVERY $every
    gt_begin $rom $machine $tag [list l5_run $seed]
}
proc l5_run {seed} {
    rg_ram_random $seed
    gt_checks_on
    rg_keys {6.0 A 6.3 -}
    gt_round_at 7
    set ::l5_n 0; set ::l5_last -1000; set ::l5_seen 0
    set ::l5_f [gt_open ${::gt_tag}_l5.txt]
    gt_ticks_on 8
    debug set_bp [L tk_go] "$::gt_code && \[machine_info time\] >= 20" l5_hit
    after time $::L5_END l5_end
}
proc l5_t08 {} {
    set b [expr {[L sl_blk] + [L SL_LEN] - [L en_on]}]
    expr {[peek [expr {$b + [L en_on]}]] && [peek [expr {$b + [L en_type]}]] == 8}
}
proc l5_hit {} {
    if {[B st_map] != 5 || [B flow] != 0} return
    incr ::l5_n
    set t8 [l5_t08]
    if {$t8} { incr ::l5_seen }
    rg_press [lindex {R RA R URA UR URA} [expr {$::l5_n % 6}]]
    if {[array size ::gt_bps] == 0 && $::l5_n - $::l5_last >= ($t8 ? $::L5_EVERY : 24)} {
        set ::l5_last $::l5_n
        set d ${::gt_tag}_[format %05d $::gt_nt]_[expr {$t8 ? "t" : "p"}]
        lappend ::gt_asked $d
        gt_arm $d
    }
    if {$::l5_n % 50 == 0} { puts $::l5_f "$::gt_nt [format %.2f [machine_info time]] rx [W rx] e[B r_energy] slot1 [w13_slot 1]"; flush $::l5_f }
}
proc l5_end {} {
    if {$::gt_done} return
    puts $::l5_f "END n $::l5_n seen $::l5_seen"; close $::l5_f
    gt_end
}
proc vr_go {rom machine tag seed round ticks} {
    set ::VR_TICKS $ticks
    gt_begin $rom $machine $tag [list vr_run $seed $round]
}
proc vr_run {seed round} {
    rg_ram_random $seed
    gt_checks_on
    rg_keys {6.0 A 6.3 -}
    gt_round_at $round
    set ::vr_n 0
    gt_ticks_on 8
    debug set_bp [L tk_go] "$::gt_code && \[machine_info time\] >= 20" vr_hit
    after time 240 {if {!$::gt_done} {gt_fault "vr timeout"; gt_end}}
}
proc vr_hit {} {
    if {[B flow] != 0 || $::vr_n < 0} return
    incr ::vr_n
    rg_press [lindex {R RA R R} [expr {$::vr_n % 4}]]
    if {[lsearch $::VR_TICKS $::vr_n] >= 0} {
        set d ${::gt_tag}_v[format %04d $::vr_n]
        lappend ::gt_asked $d
        gt_arm $d
    }
    if {$::vr_n > [lindex $::VR_TICKS end]} { set ::vr_n -1; after time 0.5 {if {!$::gt_done} {gt_end}} }
}
# a chain of {proc args...} jobs, one after the other; DONE written at the end
proc l3_chain {jobs done} {
    set ::l3_q $jobs; set ::l3_done $done; set ::gt_done 1
    l3_next
}
proc l3_next {} {
    if {!$::gt_done} { after realtime 1 l3_next; return }
    if {[llength $::l3_q] == 0} { set f [open $::l3_done w]; puts $f done; close $f; return }
    set j [lindex $::l3_q 0]; set ::l3_q [lrange $::l3_q 1 end]
    {*}$j
    after realtime 2 l3_next
}
