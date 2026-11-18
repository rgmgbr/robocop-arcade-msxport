# tools/gate/boss.tcl: map 2's boss point in the cheat build (b6c; b5c's scene bw, b6's and b6b's steps): round 2 from
# the game's start, driven a logic tick at a time through the van's fight, its fall, the passengers' way out and the
# clear, to map 3. Sourced by gate.tcl; frames.py checks its dumps (checkframe's van model: --conv with van.npz),
# boss.py reads OUT/TAG_bs.txt.
#
# bs_go ROM MACHINE TAG SEED [EXTRA]: a fresh MACHINE with random power-on RAM, the game started at round 2; from 26 s the plan
# BS_PLAN, a step at each logic tick (tk_go): b4h's way past the upper floor's obstacles (the bar, crate 7 crouched, its
# pickup, the drum), off the upper floor onto the ledge (y 560), left off the ledges onto the lower floor (y 736), MAME's
# pilot to x 1480 (turned to a motorcycle behind him), 30 ticks still, back to x 1330, facing the van: a jump every 26
# ticks, the attack every other tick from 3 to 15 ticks into it (the cab's window) until the van falls, then straight
# shots every other tick until the clear (ED_PH 3), then nothing. The cheat build's INVULN keeps his energy; nothing is
# poked. Dumps (OUT/dumps/TAG_<tick>_<why>, at the next picture shown, gt_arm): while the van drives or lies (ED_PH 2),
# the first tick its picture is drawn (the van's job idle, vd_x set) 120 ticks or more after the last such dump (ev, 10
# at most); a passenger in his way out (VN_WO 15 and 5: wo15, wo5; the first passenger's); the clear's third tick (clr).
# OUT/TAG_bs.txt: a line at each step of the plan and every 100 ticks (the tick, the time, the step, rx, ry, energy,
# ED_PH, vn_on, st_map, flow), then "END clear <tick> map3 <tick>" (-1: not reached). The run ends 8 s after map 3 shows,
# or at BS_END s with a fault. EXTRA: a lab's set-up script, run after the run's own.
set ::BS_END 560.0                     ;# (F6: the bonus round, about 62 s, before map 3)
set ::BS_PLAN {{bar 10} {crouch 0} {take 1} {wait 24} {punch 2} {wait 30} {ry R 560} {ry L 736} {pto 1480} {idle 30}
    {back 1330} {turn} {vfight} {turn} {shoot 5000} {idle 100000}}
proc bs_go {rom machine tag seed {extra ""}} {
    gt_begin $rom $machine $tag [list bs_run $seed $extra]
}
proc bs_run {seed extra} {
    rg_ram_random $seed
    gt_checks_on
    rg_keys {6.0 A 6.3 -}
    gt_round_at 2
    gt_skip4                            ;# (F7a: round 4, map 4, passed over: map 3 after the bonus round, as before)
    set ::bs_f [gt_open ${::gt_tag}_bs.txt]
    set ::bs_ph 0
    set ::bs_cyc 0
    set ::bs_ev 0
    set ::bs_last -1000
    set ::bs_wo 0
    set ::bs_c3 0
    set ::bs_clear -1
    set ::bs_map3 -1
    catch {unset ::bs_w}
    gt_mus_on
    gt_ticks_on 8
    debug set_bp [L tk_go] "$::gt_code && \[machine_info time\] >= 26" bs_hit
    after time $::BS_END bs_timeout
    uplevel #0 $extra
}
proc bs_vb {n} { rd [L $n far8] }
proc bs_st {k} { rd [expr {[L H_BLK] + [L SDO_ST] + $k}] }
proc bs_keys {k} { if {$::gt_nt % 2} { rg_press ${k}A } else { rg_press $k } }
proc bs_count {a1} {                ;# a step of A1 ticks: 1 at its last
    if {![info exists ::bs_w]} { set ::bs_w $a1 }
    incr ::bs_w -1
    if {$::bs_w <= 0} { unset ::bs_w; return 1 }
    return 0
}
proc bs_hit {} {
    set rx [W rx]
    set ry [W ry]
    set ph0 $::bs_ph
    lassign [lindex $::BS_PLAN $::bs_ph] what a1 a2
    switch -- $what {
        bar { if {![bs_st $a1]} { incr ::bs_ph }; bs_keys R }
        crouch { if {![bs_st $a1]} { incr ::bs_ph }; if {$rx < 784} { rg_press R } else { bs_keys D } }
        take { if {![bs_st $a1]} { incr ::bs_ph }; rg_press R }
        punch { if {![bs_st $a1]} { incr ::bs_ph }; bs_keys R }
        wait - idle { if {[bs_count $a1]} { incr ::bs_ph }; rg_press - }
        ry { if {($a1 eq "R" && $ry == $a2) || ($a1 eq "L" && $ry >= $a2)} { incr ::bs_ph }; bs_keys $a1 }
        pto {
            if {$rx >= $a1} { incr ::bs_ph }
            set k [lindex {R R R RA RA D DA DA} [expr {$::gt_nt % 8}]]
            for {set i 0} {$i < 2} {incr i} {
                set b [expr {[L sl_blk] + $i * [L SL_LEN]}]
                if {[rd $b] && [rd [expr {$b + [L en_type] - [L en_on]}]] == 5 && [rd16 [expr {$b + [L en_x] - [L en_on]}]] < $rx} {
                    set k [lindex {L L L LA LA D DA DA} [expr {$::gt_nt % 8}]]
                }
            }
            rg_press $k
        }
        back { if {$rx <= $a1} { incr ::bs_ph }; rg_press L }
        turn { incr ::bs_ph; set ::bs_cyc 0; rg_press R }
        vfight {
            if {[B ED_PH] >= 2 && [bs_vb vn_on] > 1} { incr ::bs_ph }
            set c [expr {$::bs_cyc % 26}]
            incr ::bs_cyc
            if {$c == 0} { rg_press J } elseif {$c >= 3 && $c <= 15 && $c % 2} { rg_press A } else { rg_press - }
        }
        shoot {
            if {[bs_count $a1] || [B ED_PH] >= 3} { catch {unset ::bs_w}; incr ::bs_ph }
            if {$::gt_nt % 2} { rg_press A } else { rg_press - }
        }
        default { rg_press - }
    }
    set ed [B ED_PH]
    if {$::bs_ph != $ph0 || $::gt_nt % 100 == 0} {
        puts $::bs_f "$::gt_nt [format %.3f [machine_info time]] step $::bs_ph $rx $ry [B r_energy] ed $ed van [bs_vb vn_on] map [B st_map] flow [B flow]"
    }
    if {$ed == 2 && $::bs_ev < 10 && $::gt_nt - $::bs_last >= 120 && [rd [expr {[L ED_PH] + 19}]] == 0 && [rd16 [L vd_x far8]] != 0} {
        incr ::bs_ev
        set ::bs_last $::gt_nt
        bs_dump ev
    }
    if {$ed >= 2 && [B st_map] == 2} {
        set wo [rd [L VN_WO]]
        if {($wo == 15 && $::bs_wo == 0) || ($wo == 5 && $::bs_wo == 1)} { incr ::bs_wo; bs_dump wo$wo }
    }
    if {$ed == 3 && [B st_map] == 2} {
        if {$::bs_clear < 0} { set ::bs_clear $::gt_nt }
        incr ::bs_c3
        if {$::bs_c3 == 3} { bs_dump clr }
    }
    if {[B st_map] == 3 && $::bs_map3 < 0} {
        set ::bs_map3 $::gt_nt
        puts $::bs_f "$::gt_nt [format %.3f [machine_info time]] map 3"
        after time 8 bs_end
    }
}
proc bs_dump {why} {
    set d ${::gt_tag}_[format %04d $::gt_nt]_$why
    lappend ::gt_asked $d
    gt_arm $d
}
proc bs_end {} {
    puts $::bs_f "END clear $::bs_clear map3 $::bs_map3"
    gt_must [expr {$::bs_clear >= 0}] "clear (ED_PH 3) on map 2"
    gt_must $::gt_nt "logic tick (tk_go)"
    gt_end
}
proc bs_timeout {} {
    if {$::gt_done || $::bs_map3 >= 0} return
    puts $::bs_f "END clear $::bs_clear map3 $::bs_map3"
    gt_fault "no map 3 by $::BS_END s (the clear's tick $::bs_clear)"
    gt_end
}
