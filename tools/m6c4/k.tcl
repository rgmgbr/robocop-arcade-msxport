# M6c4 (tools/m6c4/k.tcl): after M6c3d's phases (the spawn's dumps, the fight's polls, the Expert's ride), the fight to
# the clear: RoboCop fires at $2C, then at $2A (the INVULN cheat build), a dump at every shown picture until the clear
# (ED_PH 3), a line a poll in TAG_k.txt (energies, deaths, the fight's bytes, the score); then the clear's sequence
# logged for 3,000 polls (60 s), and TAG_DONE.
proc k_log {s} { puts $::k_f $s; flush $::k_f }
catch {rename k_poll0 {}}; rename f_poll k_poll0
proc f_poll {} {
    if {$::f_ph eq "end" && ![info exists ::k_go]} {
        set ::k_go 1; set ::f_ph kill; set ::k_n 0
        set ::c2_dense 1; set ::c2_cap [expr {$::c2_nd + 6000}]
        set ::k_f [open [file join $::c1_out ${::m6_tag}_k.txt] w]
        c1_log "kill from: [c1_state] [c2_state]"
    }
    if {$::f_ph eq "kill"} { k_step }
    k_poll0
}
proc k_step {} {
    incr ::k_n
    set ph [f_b $::rg_label(ED_PH)]
    set ahp [f_b 0xD2B4]; set adie [f_b 0xD2B6]; set chp [f_b 0xD2C4]; set cdie [f_b 0xD2C6]
    binary scan [debug read_block memory 0xD2DE 9] cu* e6l
    binary scan [debug read_block memory $::rg_label(score) 4] H* sch
    k_log "$::k_n [format %.4f [machine_info time]] ph $ph a $ahp $adie [f_w 0xD2A8] [f_b 0xD2AC] [f_b 0xD2AD] c $chp $cdie [f_w 0xD2B8] [f_b 0xD2BC] [f_b 0xD2BD] e6 $e6l sc $sch en [m6_b r_energy] bhp [m6_b b_hp] bon [m6_b b_on] trun [m6_b t_run] r [m6_w rx] [m6_w ry] st [m6_b r_state] rd [m6_b st_round] map [m6_b st_map] ex [f_b 0xD676] d0 [f_w 0xD306] [f_b 0xD30A] d1 [f_w 0xD30C] [f_b 0xD310] sl [f_b $::rg_label(sl_blk)] [f_b [expr {$::rg_label(sl_blk) + $::rg_label(SL_LEN)}]] vbl [m6_b vbl_count]"
    if {$ph >= 3 || $::k_n > 40000} {
        if {![info exists ::k_clr]} { set ::k_clr $::k_n; set ::c2_dense 0; m6_keys -; c1_log "clear: ph $ph [c1_state] [c2_state]" }
        if {$::k_n - $::k_clr > 3000} { c1_log "after clear: round [m6_b st_round] map [m6_b st_map] [c1_state]"; close $::k_f; set ::f_ph end }
        return
    }
    if {$chp > 0 && $cdie == 0} { set tx [f_w 0xD2B8] } elseif {$ahp > 0 && $adie == 0} { set tx [f_w 0xD2A8] } else { m6_keys -; return }
    set d [expr {$tx - [m6_w rx]}]
    set dir [expr {$d < 0 ? "L" : "R"}]
    set k ""
    if {abs($d) > 112 || ($::k_n % 120) < 8} { set k $dir }
    if {($::k_n % 12) < 6} { append k A }
    if {$k eq ""} { set k - }
    m6_keys $k
}
