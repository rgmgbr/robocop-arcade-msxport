# M6c2b's fight run (after tools/m6c1/c1.tcl): the walk's right end passes the boss point; then the spawn, 150 fight
# ticks, a ride down lift 2 to its bottom and back up, the walk off it and 150 ticks more. Per tick from the boss
# point: a log line (TAG_f.txt) and the homes' write watch (TAG_ww.txt: the homes' bytes against the last tick's; a
# change with no load under way or ended is FOREIGN, any change in the scratch is FOREIGN); at the end the dumps
# (c1_save end) and TAG_DONE.
set ::f_ph wait; set ::f_k 0; set ::f_n 0; set ::f_nf 0
proc f_b {a} { debug read memory $a }
proc f_reg {l0 n x0 x1} { set b [debug read_block VRAM [expr {$l0*128}] [expr {$n*128}]]; set s ""; for {set i 0} {$i < $n} {incr i} { append s [string range $b [expr {$i*128+$x0/2}] [expr {$i*128+$x1/2}]] }; return $s }
proc f_homes {} { return [list [f_reg 512 96 48 143] [f_reg 864 48 0 205] [f_reg 512 96 144 255]] }
proc c1_freeze {} { m6_keys -; c1_log "walk done: [c1_state] tick $::m6_tick"; set ::f_ph fight }
# (M6c2b, run 3) the lab's tick hook ends with the climb: the scenario is polled every 0.02 s from the walk's end
proc c1_freeze {} { m6_keys -; c1_log "walk done: [c1_state] tick $::m6_tick"; f_start }
proc f_start {} {
    if {[debug read memory $::rg_label(ED_PH)] < 2} { after time 0.1 f_start; return }
    set ::f_ww [open [file join $::c1_out ${::m6_tag}_ww2.txt] w]; set ::f_lg [open [file join $::c1_out ${::m6_tag}_f2.txt] w]
    set ::f_prev [f_homes]; set ::f_lk [debug read memory 0xD2CF]; set ::f_lf [list [debug read memory 0xD2CC] [debug read memory 0xD2CD] [debug read memory 0xD2CE]]
    set ::f_k 0; set ::f_n 0; set ::f_nf2 0; set ::f_ph fight; set ::m6_keys "?"
    after time 0.02 f_poll
}
proc f_poll {} {
    set ph [f_b $::rg_label(ED_PH)]
    set J 0xD2CB
    set lk [f_b [expr {$J+4}]]
    set lf [list [f_b [expr {$J+1}]] [f_b [expr {$J+2}]] [f_b [expr {$J+3}]]]
    set h [f_homes]
    set load [expr {$lk != 255 || $::f_lk != 255 || $lf ne $::f_lf}]
    foreach k {0 1 2} nm {c2body page3 scratch} {
        if {[lindex $h $k] ne [lindex $::f_prev $k]} {
            set why load
            if {$k == 2 || ($k == 0 && !$load) || ($k == 1 && !$load && [f_b $J] == 0)} { set why FOREIGN; incr ::f_nf2 }
            puts $::f_ww "$::f_k $nm $why lk $::f_lk>$lk lf $::f_lf>$lf aw [f_b $J]"
        }
    }
    set ::f_prev $h; set ::f_lk $lk; set ::f_lf $lf
    set A 0xD2A8; set C 0xD2B8
    puts $::f_lg "$::f_k [format %.4f [machine_info time]] vbl [m6_b vbl_count] ph $ph cam [m6_w cam_x] [m6_w cam_y] r [m6_w rx] [m6_w ry] [m6_b r_f236] lf [m6_b lf_slot] l2 [m6_lfy 2] aw [f_b $J] lf $lf lk $lk a [peek16 $A] [f_b [expr {$A+4}]] [f_b [expr {$A+5}]] c [peek16 $C] [f_b [expr {$C+4}]] [f_b [expr {$C+5}]] [f_b [expr {$C+17}]] bhp [m6_b b_hp] blk [m6_b cam_blk] sbd [peek16 0xC892] [peek16 0xC897] fph $::f_ph"
    incr ::f_k
    if {$::f_k > 4000 && $::f_ph ne "done"} { set ::f_ph end }
    switch $::f_ph {
        fight { incr ::f_n; if {$::f_n >= 300} { set ::f_ph toL; set ::f_n 0 } }
        toL { if {[m6_b r_f236] & 0x10} { m6_keys -; set ::f_ph down; set ::f_n 0 } elseif {[m6_w rx] < 262} { m6_keys -; set ::f_ph end } else { m6_keys L } }
        down { incr ::f_n; if {[m6_lfy 2] >= 632 || $::f_n > 1500} { m6_keys -; set ::f_ph up; set ::f_n 0 } else { m6_keys D } }
        up { incr ::f_n; if {([m6_lfy 2] <= 488 && $::f_n > 50) || $::f_n > 1500} { m6_keys -; set ::f_ph off; set ::f_n 0 } else { m6_keys U } }
        off { incr ::f_n; if {[m6_w rx] >= 360 || $::f_n > 600} { m6_keys -; set ::f_ph after; set ::f_n 0 } else { m6_keys R } }
        after { incr ::f_n; if {$::f_n >= 600} { set ::f_ph end } }
        end { set ::f_ph done; close $::f_ww; close $::f_lg; c1_save end; set f [open [file join $::c1_out ${::m6_tag}_DONE2] w]; puts $f "foreign $::f_nf2 polls $::f_k"; close $f; return }
    }
    after time 0.02 f_poll
}
