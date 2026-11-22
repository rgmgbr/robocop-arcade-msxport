# tools/gate/pk.tcl (F8a4, lab only): the pieces' masks' work a picture. Source it after gate.tcl and give a tr run
# the EXTRA {pk_on T0 T1} (T1 before the replay's end: the log is written then). tools/gate/pkstat.py sums it.
# pk_on T0 T1 (F8a4, lab only): the masks' work a picture over [T0, T1) s into TAG_pk.txt. A line a picture:
# "P <time> <spr_base> <cam_y> <t view> <t robo> <t blk1> <t blk2> (us from x_pc_mask) | events", the events:
# R/B (RoboCop / a block re-masked: its place changed; old x y -> new x y; c = after pq_clr: a new
# composition or picture), K (a block's cuts or a new picture: pqb_redo), O (pq_own run, the pool).
# D: a set's picture dropped (pqk_drop); N<pic>: a block's new picture (pqb_new, bit 15 mirrored); R/B also log
# :<r_comp>/<set_comp 0>,<set_comp 1>.
proc pk_on {t0 t1} {
    set ::pk_buf {}
    set ::pk_line ""
    after time $t0 pk_arm
    after time $t1 pk_disarm
}
proc pk_arm {} {
    set c "\[debug read memory [L sh_a]\] == $::gt_lab(main,FAR7_BANK)"
    set ::pk_bps {}
    foreach {lab cmd} {x_pc_mask pk_pic tpa_view {pk_t v} tpa_robo {pk_t r} tpa_blk1 {pk_t b1} tpa_blk2 {pk_t b2}
                       pqr2 {pk_place R 1} pqb_put {pk_place B 3} pqb_redo {pk_ev K} pq_clr {set ::pk_clr 1} pq_own pk_own pqk_drop {pk_ev D} pqb_new {pk_ev N[rd16 [expr {[reg iy] + 1}]]}} {
        lappend ::pk_bps [debug set_bp [L $lab far7] $c $cmd]
    }
}
proc pk_pic {} {
    if {$::pk_line ne ""} { lappend ::pk_buf $::pk_line }
    set ::pk_t0 [machine_info time]
    set ::pk_clr 0
    set ::pk_line "P [format %.5f $::pk_t0] [W spr_base] [W cam_y] |"
}
proc pk_t {n} { append ::pk_line " $n=[format %.0f [expr {([machine_info time] - $::pk_t0) * 1e6}]]" }
proc pk_ev {e} { append ::pk_line " $e" }
proc pk_place {e o} {
    set ix [reg ix]
    set ox [expr {[rd [expr {$ix + $o}]] | ([rd [expr {$ix + $o + 1}]] << 8)}]
    set oy [rd [expr {$ix + $o + 2}]]
    set hl [reg hl]
    append ::pk_line " $e$ox,$oy>$hl,[reg b][expr {$::pk_clr ? {c} : {}}]:[B r_comp]/[rd [L set_comp]],[rd [expr {[L set_comp] + 1}]]"
    set ::pk_clr 0
}
proc pk_own {} { append ::pk_line " O[rd [expr {[L PAL_RAM] + [L SDR_PC] + [L PC_POOL]}]]" }
proc pk_disarm {} {
    foreach id $::pk_bps { catch {debug remove_bp $id} }
    if {$::pk_line ne ""} { lappend ::pk_buf $::pk_line }
    gt_write ${::gt_tag}_pk.txt $::pk_buf
}
