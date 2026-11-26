# M6c3's additions to tools/m6c2c/c2.tcl and tools/m6c2e/c2e.tcl (sourced after them; set ::c3_nsw, ::c3_bnd, ::c3_b6m,
# ::c3_far20 first). With ::c3_nsw > 0: after the fight's first polls, that many camera sweeps across the arena (RoboCop
# walks to x <= 400 and back to x >= 600, a dump at every shown picture), then the ride as c2.tcl runs it. The beam probe,
# from the spawn on: the VBLs' and the line interrupts' times (openMSX's probes VDP.IRQvertical, VDP.IRQhorizontal: "V t",
# "H t") and each band onto a page shown (msx/boss6.asm b6_bnd, FAR20 mapped): its time, ring line (DY), lines, width,
# the R#23 shown (cur_r23), S#2, b_state, and its end, CE polled every 50 us of emulated time, a stop and its redo
# followed (cmd_redo), into TAG_beam.txt (tools/m6c3/beam.py judges them).
catch {rename f_poll0 {}}; catch {rename f_start0 {}}; catch {close $::c3_bf}; catch {unset ::c3_bf}
foreach line [split [debug probe list_bp] "\n"] { if {[regexp {^(pp#\d+)} $line -> id]} { catch {debug probe remove_bp $id} } }
set ::c3_sw 0; set ::c3_bn 0
rename f_poll f_poll0
proc f_poll {} {
    if {$::c3_nsw > 0 && $::f_ph eq "fight" && $::f_n + 1 >= $::c2_fight && !$::c2_dense && $::c3_sw == 0} {
        set ::c3_sw 1; set ::f_ph swL; set ::f_n 0; set ::c2_dense 1; set ::c2_cap [expr {$::c2_nd + 2500}]
        c1_log "sweeps from: [c1_state] [c2_state]"
    }
    switch $::f_ph {
        swL { catch {debug write memory $::rg_label(r_energy) $::m6_e0}
              if {[m6_w rx] <= 400 || $::f_n > 1200} { m6_keys -; set ::f_ph swR; set ::f_n 0; c1_log "sweep $::c3_sw left end: [c1_state]" } else { m6_keys L } }
        swR { catch {debug write memory $::rg_label(r_energy) $::m6_e0}
              if {[m6_w rx] >= 600 || $::f_n > 1200} { m6_keys -; c1_log "sweep $::c3_sw right end: [c1_state]"; set ::f_n 0
                  if {$::c3_sw >= $::c3_nsw} { set ::c2_dense 0; set ::f_ph fight2 } else { incr ::c3_sw; set ::f_ph swL } } else { m6_keys R } }
        fight2 { if {$::f_n >= 50} { set ::f_n 0; set ::f_ph [expr {$::c2_ride ? "toL" : "end"}] } }
    }
    f_poll0
}
rename f_start f_start0
proc f_start {} {
    if {[f_b $::rg_label(ED_PH)] >= 2 && ![info exists ::c3_bf]} {
        set ::c3_bf [open [file join $::c1_out ${::m6_tag}_beam.txt] w]
        set ::c3_ids [list [debug probe set_bp VDP.IRQvertical {[debug probe read VDP.IRQvertical] == 1} {puts $::c3_bf "V [format %.7f [machine_info time]]"}] \
                           [debug probe set_bp VDP.IRQhorizontal {[debug probe read VDP.IRQhorizontal] == 1} {puts $::c3_bf "H [format %.7f [machine_info time]]"}]]
        if {[info exists ::c3_cond]} { set ::c3_bb [debug set_bp $::c3_bnd $::c3_cond c3_band] } elseif {$::c3_far20 >= 0} { set ::c3_bb [debug set_bp $::c3_bnd "\[debug read memory $::rg_label(sh_a)\] == $::c3_far20" c3_band] } else { set ::c3_bb [debug set_bp $::c3_bnd {} c3_band] }
    }
    f_start0
}
proc c3_band {} {
    set t [machine_info time]; set m $::c3_b6m
    set rec "B [format %.7f $t] dy [f_w [expr {$m+6}]] ny [f_b [expr {$m+10}]] nx [f_b [expr {$m+8}]] r23 [f_b $::rg_label(cur_r23)] s2 [debug read {VDP status regs} 2] bs [f_b $::rg_label(b_state)]"
    incr ::c3_bn
    after time 0.00005 [list c3_ce $rec $t 1 0]
}
proc c3_ce {rec t0 st ns} {
    set s2 [debug read {VDP status regs} 2]; set t [machine_info time]
    if {$st == 1} {
        if {$s2 & 1} { set st 2 } elseif {$t - $t0 > 0.003} { puts $::c3_bf "$rec end [format %.7f $t] nostart $ns"; return }
    } elseif {!($s2 & 1)} {
        if {[f_b $::rg_label(cmd_redo)]} { incr ns; set st 1; set t0 $t } else { puts $::c3_bf "$rec end [format %.7f $t] stops $ns"; return }
    }
    after time 0.00005 [list c3_ce $rec $t0 $st $ns]
}
proc c3_close {} { catch {debug remove_bp $::c3_bb}; foreach i $::c3_ids { catch {debug probe remove_bp $i} }; catch {close $::c3_bf} }
