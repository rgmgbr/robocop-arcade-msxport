# RD1's walk probe (sourced in a gate job's EXTRA): from T0 to T1 (s of the course) every call of pump and
# feed_step with the VDP's CE bit (S#2 bit 0), into TAG_fp.txt; times relative to ::rd_t0 (the job's start).
proc rd_now {} { format %.5f [expr {[machine_info time] - $::rd_t0}] }
proc rd_on {t0 t1} {
    set ::rd_fp {}
    after time $t0 [list rd_arm [expr {$t1 - $t0}]]
}
proc rd_arm {len} {
    set ::rd_b1 [debug set_bp [L pump] {} {lappend ::rd_fp "p [rd_now] [expr {[debug read {VDP status regs} 2] & 1}]"}]
    set ::rd_b2 [debug set_bp [L feed_step] {} {lappend ::rd_fp "f [rd_now] [expr {[debug read {VDP status regs} 2] & 1}]"}]
    after time $len rd_end
}
proc rd_end {} {
    debug remove_bp $::rd_b1
    debug remove_bp $::rd_b2
    gt_write ${::gt_tag}_fp.txt $::rd_fp
}
