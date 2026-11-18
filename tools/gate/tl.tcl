# tools/gate/tl.tcl: the raster timing log: when every VDP access that can change the picture lands
# (the HUD's split, the VBL's writes). Sourced by gate.tcl; the analysers are split.py, immscan.py,
# gap3.py, idelay.py and r800cmp.py.
#
# tl_go N FILE: from now, N frames (counted by the VBL's IRQ rise) into FILE, a line a frame, after a header
#   "# start R1=<v>"        R#1 as it is when the log begins (immscan.py: the display bit before the first
#                           R#1 write the log sees; b6k);
#   "V <t> M<map> [T1]"     first: the VBL IRQ's rise (display line 212, tick 202 in openMSX 21) and the
#                           map then (st_map: the gates check which map the log is of); T1 while the texts
#                           between the rounds hold their palette (tl_tx_on: palseq.py accepts their colours
#                           in entries 13 and 14 then, and only then);
#   "H@t/<pc>/<iff>/<b8>/<ba>"  an FH IRQ's rise: the CPU's PC and IFF1 there, the banks the main program
#                           has at 8000h and A000h (sh_8, sh_a, hex);
#   "R<reg>=<val>@t"        a register written through port 99h or 9Bh (not R#14, R#15, R#17 nor the
#                           command registers R#32 on);
#   "P<entry>=<rb>,<g>@t"   a palette entry committed (its second byte through port 9Ah);
#   "S<s>/<pc>@t"           a read of status register s (R#15 as the writes left it; "?" before the first
#                           one seen) at the IN's PC; openMSX gives a read watchpoint no value;
#   "w@t", "W@t"            the next two port 99h writes after such a read (a pair's first byte and its
#                           register byte): the gap the Hotbit's 21/29 us rule is about;
#   "s<n>"                  at the frame's end: the S#2 reads made outside the interrupt routines' RAM
#                           (ISR_RAM to ERAM: the main program's polls of the command bit), only counted.
# t in VDP ticks (21,477,270 Hz; 1,368 a line) since the machine's start. The file is opened once and
# closed by tl_end (after N frames, or by gt_end).
proc tl_t {} { expr {wide([machine_info time] * 21477270.0 + 0.5)} }
proc tl_go {n file} {
    if {[info exists ::tl_f]} { catch {close $::tl_f} }
    set ::tl_f [open $file w]
    puts $::tl_f "# start R1=[debug read {VDP regs} 1]"
    set ::tl_n $n
    set ::tl_latch 0
    set ::tl_b1 0
    set ::tl_ind 0
    set ::tl_ai 1
    set ::tl_pidx 0
    set ::tl_phalf 0
    set ::tl_prb 0
    set ::tl_r15 "?"
    set ::tl_rp 0
    set ::tl_s2 0
    set ::tl_a8 [L sh_8]
    set ::tl_aa [L sh_a]
    set ::tl_isr0 [L ISR_RAM]
    set ::tl_isr1 [L ERAM]
    set ::tl_map [L st_map]
    set ::tl_ids {}
    set ::tl_wps {}
    lappend ::tl_ids [debug probe set_bp VDP.IRQhorizontal {[debug probe read VDP.IRQhorizontal] == 1} tl_h]
    lappend ::tl_ids [debug probe set_bp VDP.IRQvertical {[debug probe read VDP.IRQvertical] == 1} tl_v]
    lappend ::tl_wps [debug set_watchpoint write_io 0x99 {} tl_w99]
    lappend ::tl_wps [debug set_watchpoint read_io 0x99 {} tl_r99]
    lappend ::tl_wps [debug set_watchpoint write_io 0x9A {} tl_w9a]
    lappend ::tl_wps [debug set_watchpoint write_io 0x9B {} tl_w9b]
}
# tl_tx_on: the texts' window, followed from the run's start (a log may begin inside a text: the next
# round's intro of a run started at round 3 or 5): opened where msx/rtext.asm's x_rt_stage (the clear's
# text, pal_base on TXT_BUF with RT_W and RT_R) or x_rt_intro (the next round's intro, RT_W in PAL_RAM) is
# entered, closed by msx/far4.asm's x_tx_off (the map's own palette again, shown from the next VBL: that
# VBL is still the window's, 2). A build without them (before b6g) has no window.
set ::tl_tx 0
proc tl_tx_on {} {
    set ::tl_tx 0
    if {![info exists ::gt_lab(far7,x_rt_stage)] || ![info exists ::gt_lab(far4,x_tx_off)]} return
    set f7 "\[debug read memory [L sh_a]\] == $::gt_lab(main,FAR7_BANK)"
    debug set_bp [L x_rt_stage far7] $f7 {set ::tl_tx 1}
    debug set_bp [L x_rt_intro far7] $f7 {set ::tl_tx 1}
    debug set_bp [L x_tx_off far4] "\[debug read memory [L sh_a]\] == $::gt_lab(main,FAR4_BANK)" {if {$::tl_tx} { set ::tl_tx 2 }}
}
proc tl_h {} {
    puts -nonewline $::tl_f " H@[tl_t]/[format %04x [reg pc]]/[expr {[reg iff] & 1}]/[format %02x [debug read memory $::tl_a8]]/[format %02x [debug read memory $::tl_aa]]"
}
proc tl_v {} {
    if {$::tl_s2} { puts -nonewline $::tl_f " s$::tl_s2"; set ::tl_s2 0 }
    puts $::tl_f ""
    puts -nonewline $::tl_f "V [tl_t] M[debug read memory $::tl_map]"
    if {$::tl_tx} {
        puts -nonewline $::tl_f " T1"
        if {$::tl_tx == 2} { set ::tl_tx 0 }
    }
    incr ::tl_n -1
    if {$::tl_n == 0} { after time 0 tl_end }
}
# (tl_end out of the probe's own callback: removing the probe that is running crashed openMSX 22, SIGSEGV
# at the log's last frame, on cf2's turbo R map 2 run three times out of three; tl_v counts on below 0
# until the timer has run, and tl_end runs once)
# a register write: R#15 (the status register the next read takes), R#16 (the palette's pointer) and
# R#17 (port 9Bh's register) are followed, not logged
proc tl_reg {r v} {
    if {$r == 15} { set ::tl_r15 [expr {$v & 15}] }
    if {$r == 16} { set ::tl_pidx [expr {$v & 15}]; set ::tl_phalf 0 }
    if {$r == 17} { set ::tl_ind [expr {$v & 63}]; set ::tl_ai [expr {($v & 128) == 0}]; return }
    if {$r == 14 || $r == 15 || $r >= 32} { return }
    puts -nonewline $::tl_f " R$r=$v@[tl_t]"
}
proc tl_r99 {} {
    set ::tl_latch 0
    set pc [reg pc]
    if {$::tl_r15 == 2 && ($pc < $::tl_isr0 || $pc >= $::tl_isr1)} {
        incr ::tl_s2
        set ::tl_rp 0
        return
    }
    puts -nonewline $::tl_f " S$::tl_r15/[format %04x $pc]@[tl_t]"
    set ::tl_rp 1
}
proc tl_w99 {} {
    set v $::wp_last_value
    if {$::tl_rp == 1} {
        puts -nonewline $::tl_f " w@[tl_t]"
        set ::tl_rp 2
    } elseif {$::tl_rp == 2} {
        puts -nonewline $::tl_f " W@[tl_t]"
        set ::tl_rp 0
    }
    if {$::tl_latch == 0} {
        set ::tl_latch 1
        set ::tl_b1 $v
    } else {
        set ::tl_latch 0
        if {$v & 0x80} { tl_reg [expr {$v & 63}] $::tl_b1 }
    }
}
proc tl_w9b {} {
    set r $::tl_ind
    if {$::tl_ai} { set ::tl_ind [expr {($r + 1) & 63}] }
    if {$r != 17} { tl_reg $r $::wp_last_value }
}
proc tl_w9a {} {
    set v $::wp_last_value
    if {$::tl_phalf == 0} {
        set ::tl_phalf 1
        set ::tl_prb $v
    } else {
        set ::tl_phalf 0
        puts -nonewline $::tl_f " P$::tl_pidx=$::tl_prb,$v@[tl_t]"
        set ::tl_pidx [expr {($::tl_pidx + 1) & 15}]
    }
}
proc tl_end {} {
    if {[info exists ::tl_ids]} { foreach id $::tl_ids { catch {debug probe remove_bp $id} } }
    if {[info exists ::tl_wps]} { foreach id $::tl_wps { catch {debug remove_watchpoint $id} } }
    set ::tl_ids {}
    set ::tl_wps {}
    if {[info exists ::tl_f]} {
        catch {puts $::tl_f ""}
        catch {close $::tl_f}
        unset -nocomplain ::tl_f
    }
}
