# tools/gate/bv.tcl (F8a5, lab only): item D's VDP projectiles (msx/pvdp.asm) in a window. Source it after
# gate.tcl and give a tr run the EXTRA {bv_on T0 T1 VA} (T1 before the replay's end: the log is written then).
# Into TAG_bv.txt, a line an event (the emulated time first):
#   P (x_pv_pic: the picture) tick cam_x pv_due pv_sh pv_eb | the slots (x word, line, kind; FFh none) | eb_tab's
#     first bytes of each bullet;
#   J (x_pv_run: the job), F (x_pv_fix: the repair);
#   C (vdp_issue: any command) SX SY DX DY NX NY CLR ARG CMD, D when FAR4 is mapped at A000h (D's own);
#   V (at any event, the VRAM bytes VA.. changed: 5 bytes on each of 3 lines) their bytes.
proc bv_on {t0 t1 {va 22913}} {
    set ::bv_buf {}
    set ::bv_va $va
    set ::bv_vl ""
    after time $t0 bv_arm
    after time $t1 bv_disarm
}
proc bv_arm {} {
    set c "\[debug read memory [L sh_a]\] == $::gt_lab(main,FAR4_BANK)"
    set ::bv_bps {}
    foreach {lab cmd} {x_pv_pic bv_pic x_pv_run {bv_ev J} x_pv_fix {bv_ev F}} {
        lappend ::bv_bps [debug set_bp [L $lab far4] $c $cmd]
    }
    lappend ::bv_bps [debug set_bp [L vdp_issue] {} bv_cmd]
    set ::bv_on 1
    bv_v
}
proc bv_t {} { format %.5f [machine_info time] }
proc bv_ev {e} { bv_v; lappend ::bv_buf "$e [bv_t]" }
proc bv_pic {} {
    bv_v
    set s ""
    set a [L pv_slot]
    for {set k 0} {$k < 9} {incr k} {
        set b [expr {$a + 4 * $k}]
        append s " [format %04x [rd16 $b]],[rd [expr {$b + 2}]],[rd [expr {$b + 3}]]"
    }
    set e ""
    set a [L eb_tab]
    for {set k 0} {$k < 6} {incr k} {
        set b [expr {$a + 16 * $k}]
        append e " [rd $b]/[rd16 [expr {$b + 3}]]/[rd16 [expr {$b + 6}]]"
    }
    lappend ::bv_buf "P [bv_t] [W tick] [W cam_x] [B pv_due] [B pv_sh] [B pv_eb] |$s |$e"
}
proc bv_cmd {} {
    bv_v
    set a [L last_cmd]
    set v {}
    foreach o {0 2 4 6 8 10} { lappend v [rd16 [expr {$a + $o}]] }
    foreach o {12 13 14} { lappend v [format %02x [rd [expr {$a + $o}]]] }
    set d [expr {[debug read memory [L sh_a]] == $::gt_lab(main,FAR4_BANK) ? "D" : ""}]
    lappend ::bv_buf "C [bv_t] $v $d"
}
proc bv_v {} {
    set h ""
    foreach o {0 128 256} {
        binary scan [debug read_block VRAM [expr {$::bv_va + $o}] 5] H* x
        append h $x .
    }
    if {$h ne $::bv_vl} { lappend ::bv_buf "V [bv_t] $h"; set ::bv_vl $h }
}
proc bv_disarm {} {
    set ::bv_on 0
    foreach id $::bv_bps { catch {debug remove_bp $id} }
    gt_write ${::gt_tag}_bv.txt $::bv_buf
}
