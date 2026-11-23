# tools/gate/vw_lab.tcl (F10c4b, lab only): a VRAM watch. Source it after gate.tcl and give a g or tr run the EXTRA
# {vw_on T0 T1 VA NL NB}: from machine time T0 to T1 the NB VRAM bytes at VA, VA+128, ... (NL lines) are read every
# 50 us and at every vdp_issue. Into TAG_vw.txt (written at T1), a line an event, the machine time and tick first:
#   V<why> (A arm, P poll, I at vdp_issue) when the bytes changed: PC, SP, the stack's top 3 words, the mapped banks
#     (sh_a and the 6000h/8000h/A000h bank registers' shadows when labelled), CE, R#32-R#46, the bytes;
#   C at vdp_issue for a command whose Y range covers the watched lines: last_cmd's SX SY DX DY NX NY CLR ARG CMD and
#     the caller (the stack's top word).
proc vw_on {t0 t1 va nl nb} {
    set ::vw_buf {}
    set ::vw_va $va
    set ::vw_nl $nl
    set ::vw_nb $nb
    set ::vw_last ""
    set ::vw_act 0
    set ::vw_y0 [expr {$va >> 7}]
    set ::vw_y1 [expr {$::vw_y0 + $nl - 1}]
    set now [machine_info time]
    lappend ::vw_buf "start [format %.5f $now] va $va lines $::vw_y0-$::vw_y1"
    after time [expr {$t0 - $now}] vw_arm
    after time [expr {$t1 - $now}] vw_disarm
}
proc vw_t {} { format %.5f [machine_info time] }
proc vw_w {a} { expr {[debug read memory $a] + 256 * [debug read memory [expr {($a + 1) & 0xFFFF}]]} }
proc vw_bytes {} {
    set h ""
    for {set k 0} {$k < $::vw_nl} {incr k} {
        binary scan [debug read_block VRAM [expr {$::vw_va + 128 * $k}] $::vw_nb] H* x
        append h $x .
    }
    return $h
}
proc vw_arm {} {
    set ::vw_act 1
    set ::vw_bp [debug set_bp [L vdp_issue] {} vw_cmd]
    vw_v A
    vw_poll
}
proc vw_v {why} {
    set h [vw_bytes]
    if {$h eq $::vw_last} { return }
    set ::vw_last $h
    set sp [reg sp]
    set st [format "%04x %04x %04x" [vw_w $sp] [vw_w [expr {$sp + 2}]] [vw_w [expr {$sp + 4}]]]
    set r {}
    for {set k 32} {$k <= 46} {incr k} { lappend r [debug read "VDP regs" $k] }
    set ce [expr {[debug read "VDP status regs" 2] & 1}]
    lappend ::vw_buf "V$why [vw_t] [W tick] pc [format %04x [reg pc]] sp [format %04x $sp] st $st sh [B sh_a] ce $ce | $r | $h"
}
proc vw_poll {} {
    if {!$::vw_act || $::gt_done} { return }
    vw_v P
    after time 0.00005 vw_poll
}
proc vw_cmd {} {
    vw_v I
    set a [L last_cmd]
    set dy [rd16 [expr {$a + 6}]]
    set ny [rd16 [expr {$a + 10}]]
    set arg [rd [expr {$a + 13}]]
    if {$ny == 0} { set ny 1024 }
    if {$arg & 8} { set lo [expr {$dy - $ny + 1}]; set hi $dy } else { set lo $dy; set hi [expr {$dy + $ny - 1}] }
    set p [expr {($::vw_va >> 15) * 256}]
    if {$hi < $p + $::vw_y0 - ($::vw_va >> 15) * 256 && 0} { return }
    set y0 [expr {(($::vw_va >> 7) & 255) + $p}]
    set y1 [expr {$y0 + $::vw_nl - 1}]
    if {$hi < $y0 || $lo > $y1} { return }
    set v {}
    foreach o {0 2 4 6 8 10} { lappend v [rd16 [expr {$a + $o}]] }
    foreach o {12 13 14} { lappend v [format %02x [rd [expr {$a + $o}]]] }
    lappend ::vw_buf "C [vw_t] [W tick] $v | caller [format %04x [vw_w [reg sp]]] sh [B sh_a]"
}
proc vw_disarm {} {
    set ::vw_act 0
    catch {debug remove_bp $::vw_bp}
    vw_v D
    gt_write ${::gt_tag}_vw.txt $::vw_buf
}
