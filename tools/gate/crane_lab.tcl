# tools/gate/crane_lab.tcl (F8c2, lab only): a lab start at map 3's boss, as the dossier's MAME run longboss (m3cap.lua BC_CAM=1536,256 BC_ROBO=1700,480
# BC_SPAWN=f0a0: record 110 of the list at $E650, BC_IDLE=1). Sourced after gate.tcl; given as a tr job's extra on the
# scene m3f, round 5.
#   cr_on MODE [RX RY CY CX SP]: at v_init (FAR2) on map 3, once: RoboCop's start (st_rx0, st_ry0) and the camera's y
#   (st_cy0); at v58_start / v38_start the camera's x (cam_x = CX, a multiple of 16) and the start's columns from CX / 16
#   (col_now's and v58_target's A moved by CX / 16 while they run), then at hud_init the ring's range (col_lo, col_hi:
#   the V9958) or the pages' bases (d_base, b_base: the V9938) as v58_start / v38_start leave them for cam_x 0, moved
#   by CX; the spawner's index (sp_idx) at tick 1. MODE idle: no key and his energy kept full (MAME's longboss);
#   fight: punch / fire A every 2nd tick from the crane's first tick (no energy kept: the game's own course).
#   OUT/TAG_lab.txt: a line a tick (his place, state, energy, lives, the crane's state).
#   cr_vdp K0 K1: S#2's CE sampled every 0.25 ms of emulated time from tick K0 to tick K1, by tick: OUT/TAG_vdp.txt
#   ("<tick> <busy samples> <samples>").
proc cr_w16 {n v} { debug write memory [L $n] [expr {$v & 255}]; debug write memory [expr {[L $n] + 1}] [expr {($v >> 8) & 255}] }
proc cr_on {mode {rx 1700} {ry 480} {cy 256} {cx 1280} {sp 110}} {
    set ::cr_mode $mode
    set ::cr_st [list $rx $ry $cy $cx $sp]
    set ::cr_f [gt_open ${::gt_tag}_lab.txt]
    set ::cr_t0 -1
    set ::cr_cbp {}
    set ::cr_vk0 -1
    catch { gt_labfile [file join $::GT_ROMS game_$::gt_rom] far25 }
    set c2 "\[debug read memory [L sh_a]\] == [L FAR2_BANK]"
    set ::cr_bp [debug set_bp [L v_init far2] "$c2 && \[debug read memory [L st_map]\] == 3" cr_start]
    set ::cr_bp2 [debug set_bp [L v58_start far2] "$c2 && \[debug read memory [L st_map]\] == 3" cr_cols]
    set ::cr_bp3 [debug set_bp [L v38_start far2] "$c2 && \[debug read memory [L st_map]\] == 3" cr_cols]
    set ::cr_bp4 [debug set_bp [L hud_init far2] "$c2 && \[debug read memory [L st_map]\] == 3" cr_ring]
    debug set_bp [L tk_go] $::gt_code cr_tick
}
proc cr_start {} {
    debug remove_bp $::cr_bp
    lassign $::cr_st rx ry cy cx sp
    cr_w16 st_rx0 $rx
    cr_w16 st_ry0 $ry
    cr_w16 st_cy0 $cy
    puts $::cr_f "start $rx $ry cam $cx,$cy sp_idx $sp (at tick 1) machine_time [format %.3f [machine_info time]]"
}
proc cr_cols {} {
    debug remove_bp $::cr_bp2
    debug remove_bp $::cr_bp3
    set cx [lindex $::cr_st 3]
    cr_w16 cam_x $cx
    set d [expr {$cx / 16}]
    foreach lab {col_now v58_target} {
        lappend ::cr_cbp [debug set_bp [L $lab] {} "reg A \[expr {(\[reg A\] + $d) & 255}\]"]
    }
}
proc cr_ring {} {
    debug remove_bp $::cr_bp4
    foreach b $::cr_cbp { debug remove_bp $b }
    set ::cr_cbp {}
    set cx [lindex $::cr_st 3]
    set d [expr {$cx / 16}]
    if {[B is9958]} {
        # (F8c4) col_hi two columns short: the start's last two columns (16 and 17 of the ring, drawn by col_now with
        # A moved) came out black (colour 1) at a start of 1024 (lab1's x_walk: x 8-31 of every picture at 1280); the
        # scroll then draws them itself, as it draws every column past the start's in a game from cam_x 0
        debug write memory [L col_lo] [expr {[B col_lo] + $d}]
        debug write memory [L col_hi] [expr {[B col_hi] + $d - 2}]
    } else {
        cr_w16 d_base [expr {[W d_base] + $cx}]
        cr_w16 b_base [expr {[W b_base] + $cx}]
    }
    puts $::cr_f "ring cam_x [W cam_x] col_lo [B col_lo] col_hi [B col_hi] d_base [W d_base] b_base [W b_base] is9958 [B is9958]"
}
proc cr_tick {} {
    if {$::gt_done} { return }
    set n $::tr_n
    if {$n == 1} { debug write memory [L sp_idx] [lindex $::cr_st 4] }
    if {$n == $::cr_vk0} { after time 0.0001 cr_vs }
    set vn [expr {[L tc_slot] + 64}]
    set ph [B ED_PH]
    set on [rd $vn]
    if {$ph >= 2 && $::cr_t0 < 0} { set ::cr_t0 $n }
    set keys -
    if {$::cr_mode eq "idle"} {
        if {[B st_map] == 3} { debug write memory [L r_energy] [L ENERGY] }
    } elseif {$::cr_mode eq "fight" && $::cr_t0 >= 0 && $n % 2 == 0} {
        set keys A
    }
    rg_press $keys
    set w {}
    foreach o {2 4 11 30 32 21 17} { lappend w [rd16 [expr {$vn + $o}]] }
    lassign $w cx cvx age bx by ang dt
    puts $::cr_f "$n [format %.4f [machine_info time]] m[B st_map] f[B flow] cam [W cam_x],[W cam_y] r [W rx],[W ry] st [B r_state] e [B r_energy] l [B lives] ph $ph T [rd16 [expr {[L ED_PH] + 3}]] set [rd [expr {[L ED_PH] + 5}]] on $on age $age cab $cx vx $cvx hp [rd [expr {$vn + 13}]] fl [rd [expr {$vn + 14}]] ball [rd [expr {$vn + 20}]] $bx,$by r [rd [expr {$vn + 25}]] ang $ang dt $dt de [rd [expr {$vn + 19}]] pg [B d_page] sp [B sp_idx] k $keys"
}
proc cr_vdp {k0 k1} {
    set ::cr_vf [gt_open ${::gt_tag}_vdp.txt]
    set ::cr_vk0 $k0
    set ::cr_vk1 $k1
    set ::cr_vbusy 0
    set ::cr_vn 0
    set ::cr_vlast -1
}
proc cr_vs {} {
    if {$::tr_n > $::cr_vk1 || $::gt_done} { catch {close $::cr_vf}; return }
    set n $::tr_n
    if {$n != $::cr_vlast} {
        if {$::cr_vlast >= 0} { puts $::cr_vf "$::cr_vlast $::cr_vbusy $::cr_vn" }
        set ::cr_vlast $n
        set ::cr_vbusy 0
        set ::cr_vn 0
    }
    incr ::cr_vn
    if {[debug read "VDP status regs" 2] & 1} { incr ::cr_vbusy }
    after time 0.00025 cr_vs
}
