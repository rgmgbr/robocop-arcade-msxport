# M6c2c's fight run (sourced after tools/m6c1/c1.tcl, in place of tools/m6c2b/s3.tcl). From the boss point a dump at
# every shown tick (vh_applied: TAG_dNNNN, a line each in TAG_dl.txt) for ::c2_n1 ticks: the fade, the ring's fill, the
# spawn and the first 12 strides. With ::c2_ride: after ::c2_fight polls of the fight, the walk to lift 2, a ride down to
# its bottom and back up, the walk off it, with a dump at every shown tick from the grab to 80 ticks after the walk off.
# Per poll (0.02 s) a log line (TAG_f.txt) and the homes' write watch (TAG_ww.txt): $2C's body home changed with no
# load of it, page 3's homes changed while B6_SUS was 1 with no load of them, the scratch changed with no job (ex_job 0
# at both polls, the pictures drawn unchanged): FOREIGN. TAG_DONE at the end. Every phase is capped.
set ::f_ph wait; set ::c2_dense 0; set ::c2_nd 0; set ::c2_cap 0
proc f_b {a} { debug read memory $a }
proc f_w {a} { expr {[debug read memory $a] | ([debug read memory [expr {$a+1}]] << 8)} }
proc f_reg {l0 n x0 x1} { set b [debug read_block VRAM [expr {$l0*128}] [expr {$n*128}]]; set s ""; for {set i 0} {$i < $n} {incr i} { append s [string range $b [expr {$i*128+$x0/2}] [expr {$i*128+$x1/2}]] }; return $s }
proc f_homes {} { return [list [f_reg 512 96 48 143] [f_reg 864 48 0 205] [f_reg 512 96 144 255]] }
proc c2_state {} {
    set J 0xD2CB; set K 0xD306
    return "ex [f_b 0xD676] jr [f_b 0xD319] sus [f_b 0xD318] aw [f_b $J] lf [f_b [expr {$J+1}]] [f_b [expr {$J+2}]] [f_b [expr {$J+3}]] lk [f_b [expr {$J+4}]] d0 [f_w $K] [f_w [expr {$K+2}]] [f_b [expr {$K+4}]] d1 [f_w [expr {$K+6}]] [f_w [expr {$K+8}]] [f_b [expr {$K+10}]] [f_b [expr {$K+11}]] a [f_w 0xD2A8] [f_b 0xD2AC] [f_b 0xD2AD] [f_b 0xD2B6] c [f_w 0xD2B8] [f_b 0xD2BC] [f_b 0xD2BD] [f_b 0xD2C9] [f_b 0xD2C6] col [f_b 0xE003] [f_b 0xE004] cj [f_b 0xE008] dr [m6_b dr0] [m6_b dr1] rjch [f_b 0xE0FE] edj [f_b [expr {$::rg_label(ED_PH)+6}]] sbd [f_w 0xC892] [f_w 0xC894] [f_w 0xC897] [f_w 0xC899] ph6 [f_b $::rg_label(ED_PH)]"
}
proc c2_arm {} { catch {debug remove_bp $::c2_bp}; set ::c2_bp [debug set_bp $::rg_label(vh_applied) {[peek 0x4010] == 82} c2_shown] }
proc c2_shown {} {
    if {!$::c2_dense} return
    incr ::c2_nd
    rg_dump [file join $::c1_out [format "%s_d%04d" $::m6_tag $::c2_nd]]
    puts $::c2_dl "$::c2_nd [format %.4f [machine_info time]] tick $::m6_tick ph $::f_ph cam [m6_w cam_x] [m6_w cam_y] r [m6_w rx] [m6_w ry] [m6_b r_f236] l2 [m6_lfy 2] [c2_state]"
    if {$::c2_nd >= $::c2_cap} { set ::c2_dense 0 }
}
rename c1_walk c1_walk0
proc c1_walk {} { c1_walk0; c2_pre }
proc c2_pre {} {
    if {[f_b $::rg_label(ED_PH)] >= 1} {
        set ::c2_dl [open [file join $::c1_out ${::m6_tag}_dl.txt] w]
        set ::c2_dense 1; set ::c2_cap $::c2_n1; c2_arm; c1_log "boss point: [c1_state] [c2_state]"; return
    }
    after time 0.05 c2_pre
}
proc c1_freeze {} { m6_keys -; c1_log "walk done: [c1_state] tick $::m6_tick"; f_start }
proc f_start {} {
    if {[f_b $::rg_label(ED_PH)] < 2} { after time 0.1 f_start; return }
    set ::f_ww [open [file join $::c1_out ${::m6_tag}_ww.txt] w]; set ::f_lg [open [file join $::c1_out ${::m6_tag}_f.txt] w]
    set ::f_prev [f_homes]; set ::f_st [c2_state]; set ::f_k 0; set ::f_n 0; set ::f_nf 0; set ::f_ph fight
    after time 0.02 f_poll
}
proc f_poll {} {
    set J 0xD2CB
    set st [c2_state]; set h [f_homes]
    set lk [f_b [expr {$J+4}]]; set olk [lindex $::f_st 11]
    set lf [lrange $st 7 9]; set olf [lrange $::f_st 7 9]
    set sus [lindex $st 5]; set osus [lindex $::f_st 5]
    foreach k {0 1 2} nm {c2body page3 scratch} {
        if {[lindex $h $k] ne [lindex $::f_prev $k]} {
            set why ok
            if {$k == 0 && $lk != 1 && $olk != 1 && [lindex $lf 1] == [lindex $olf 1]} { set why FOREIGN }
            if {$k == 1 && $sus == 1 && $osus == 1 && $lk != 0 && $lk != 2 && $olk != 0 && $olk != 2 && [lindex $lf 0] == [lindex $olf 0] && [lindex $lf 2] == [lindex $olf 2]} { set why FOREIGN }
            if {$k == 2 && [lindex $st 1] == 0 && [lindex $::f_st 1] == 0 && [lrange $st 13 22] eq [lrange $::f_st 13 22]} { set why FOREIGN }
            if {$why eq "FOREIGN"} { incr ::f_nf }
            puts $::f_ww "$::f_k $nm $why | $::f_st | $st"
        }
    }
    set ::f_prev $h; set ::f_st $st
    puts $::f_lg "$::f_k [format %.4f [machine_info time]] tick $::m6_tick ph $::f_ph cam [m6_w cam_x] [m6_w cam_y] r [m6_w rx] [m6_w ry] [m6_b r_f236] lf [m6_b lf_slot] l2 [m6_lfy 2] $st"
    incr ::f_k; incr ::f_n
    if {$::f_k > 20000 && $::f_ph ne "done"} { set ::f_ph end }
    switch $::f_ph {
        fight { if {$::f_n >= $::c2_fight && !$::c2_dense} { set ::f_n 0; set ::f_ph [expr {$::c2_ride ? "toL" : "end"}] } }
        toL { if {[m6_b r_f236] & 0x10} { m6_keys -; set ::f_ph down; set ::f_n 0; set ::c2_dense 1; set ::c2_cap [expr {$::c2_nd + 3000}]; c1_log "grab: [c1_state] [c2_state]" } elseif {[m6_w rx] < 262 || $::f_n > 3000} { m6_keys -; c1_log "no grab: [c1_state]"; set ::f_ph end } else { m6_keys L } }
        down { if {[m6_lfy 2] >= 632 || $::f_n > 1500} { m6_keys -; set ::f_ph up; set ::f_n 0; c1_log "bottom: [c1_state] [c2_state]" } else { m6_keys D } }
        up { if {([m6_lfy 2] <= 488 && $::f_n > 50) || $::f_n > 1500} { m6_keys -; set ::f_ph off; set ::f_n 0; c1_log "top: [c1_state] [c2_state]" } else { m6_keys U } }
        off { if {[m6_w rx] >= 360 || $::f_n > 600} { m6_keys -; set ::f_ph after; set ::f_n 0; set ::c2_cap [expr {$::c2_nd + 80}]; c1_log "off: [c1_state] [c2_state]" } else { m6_keys R } }
        after { if {$::f_n >= 600 && !$::c2_dense} { set ::f_ph end } }
        end { set ::f_ph done; set ::c2_dense 0; catch {debug remove_bp $::c2_bp}; close $::f_ww; close $::f_lg; close $::c2_dl; c1_save end; set f [open [file join $::c1_out ${::m6_tag}_DONE] w]; puts $f "foreign $::f_nf polls $::f_k dumps $::c2_nd"; close $f; return }
    }
    after time 0.02 f_poll
}
