# M6b2: the VDP's time per job on map 6's climb, an overlay sourced after the map 6 lab (m6lab6.tcl, m6b1ovr.tcl,
# m6b3c_ovr.tcl: build/m6b2/scripts, with the driver drv_m.tcl). tools/m6b2/vdptick.py sums the log per tick and job,
# vdpan.py per issuer, vramuse.py maps pages 2-3's lines the commands read and write. At vi_go (msx/vdp.asm: the OUTI
# of R#46, a command starts): the time, the bank at A000h and 8000h, ED_PH+6, cmd_own, six stack words and last_cmd's
# 15 bytes; then CE (S#2 bit 0) polled every 20 us of emulated time until it reads 0 (the end; a new issue first ends
# the last one at its time). Ticks (tk_go) marked with the time. Lines to OUT/TAG_vdp.txt.
set ::vp_on 0
set ::vp_pend 0
set ::vp_aid ""
set ::vp_n 0
proc vp_w {a} { expr {[debug read memory $a] | ([debug read memory [expr {$a+1}]] << 8)} }
proc vp_bank {a} { if {$::vp_rb eq ""} { return - }; return [debug read $::vp_rb $a] }
proc vp_issue {} {
    set t [format %.7f [machine_info time]]
    if {$::vp_pend} { after cancel $::vp_aid; puts $::vp_fh "E $t o" }
    set sp [reg sp]
    set st {}
    for {set i 0} {$i < 6} {incr i} { lappend st [format %04x [vp_w [expr {$sp + 2*$i}]]] }
    set c {}
    for {set i 0} {$i < 15} {incr i} { lappend c [format %02x [debug read memory [expr {$::rg_label(last_cmd) + $i}]]] }
    puts $::vp_fh "I $t [vp_bank 0xA000] [vp_bank 0x8000] [debug read memory [expr {$::rg_label(ED_PH) + 6}]] [debug read memory $::rg_label(cmd_own)] $st | $c"
    set ::vp_pend 1
    incr ::vp_n
    set ::vp_aid [after time 0.00002 vp_poll]
}
proc vp_poll {} {
    if {[debug read {VDP status regs} 2] & 1} { set ::vp_aid [after time 0.00002 vp_poll]; return }
    set ::vp_pend 0
    puts $::vp_fh "E [format %.7f [machine_info time]]"
}
rename m6_tick vp_tick0
proc m6_tick {} {
    if {!$::vp_on} {
        set ::vp_on 1
        set ::vp_rb ""
        set l [lsearch -all -inline [debug list] "*romblocks*"]
        set g [lsearch -inline $l "*game*"]
        if {$g ne ""} { set ::vp_rb $g } elseif {[llength $l]} { set ::vp_rb [lindex $l 0] }
        set ::vp_fh [open [file join $::m6_out ${::m6_tag}_vdp.txt] w]
        puts $::vp_fh "# romblocks: {$::vp_rb} of {$l}"
        set ::vp_bp [debug set_bp $::rg_label(vi_go) {} vp_issue]
    }
    puts $::vp_fh "T [format %.7f [machine_info time]] [expr {$::m6_tick + 1}] [m6_w cam_y] [m6_w ry] [m6_b r_f236] [m6_b st_map]"
    vp_tick0
}
rename m6_end vp_end0
proc m6_end {} {
    if {$::m6_done} return
    catch {debug remove_bp $::vp_bp}
    catch {after cancel $::vp_aid}
    if {$::vp_on} { puts $::vp_fh "# end: issues $::vp_n"; close $::vp_fh }
    vp_end0
}
