# tools/bm3c/bu_probe.tcl (BM3c, lab only): the bombs' bursts in map 5's walk (msx/rbjob.inc dl_bu, msx/far27.asm bu_*).
# Sourced as a gate job's EXTRA (tools/gate/gate.tcl gt_scene, after gate.tcl) on the scene m5j, with an RBV 1 lab ROM:
# - bp_go T0 T1: from T0 to T1 s, a write watch on BU_P and BU_H (C076h-C07Dh: each writer's pc, the value, the slot at
#   IX), counters of rj_want, dl_build, dl_bu and each of dl_bu's decisions (bu_want's pose wanted and Z, the list's
#   room, dl_obst, bu_item's carry), bu_rec (DL_M), bu_hold, bu_load, and each logic tick's bomb slots (+0/+10/+11)
#   while one is in its burst; all into OUT/<tag>_probe.txt at T1;
# - fb_go T0 T1: bp_go, and at the first logic tick from T0 with a bomb in flight its burst started as a hit on RoboCop
#   starts it (msx/far27.asm dbm_h: +11 |= 60h; dbm_b: bit 7, +10 = 0; its y kept), so that a burst lives while the
#   walk's lists run (m5j seed 11 has none there: build/archive/m2/f10/bm3c.md); OUT/<tag>_force.txt names the slot,
#   the time, its x (+3) and y (+6), the camera.
# The far banks' labels come from the ROM's own files (ROMS/game_<rom>.<bank>.labels): the gate's L had none of FAR23's
# in these runs ("no label rj_want (far23)"), and an error inside a breakpoint's command is dropped silently.
set ::bp_n [dict create]
set ::bp_log {}
proc bp_cnt {k} { dict incr ::bp_n $k }
proc bp_lg {s} { if {[llength $::bp_log] < 3000} { lappend ::bp_log "[format %.4f [machine_info time]] $s" } }
proc bp_L {n {bank main}} {
  set f $::GT_ROMS/game_$::gt_rom[expr {$bank eq "main" ? "" : ".$bank"}].labels
  set h [open $f]; set t [read $h]; close $h
  if {![regexp -line "^$n:\\s+equ \\\$(\[0-9a-fA-F\]+)" $t -> v]} { error "bp_L: no $n in $f" }
  return [expr 0x$v]
}
proc bp_slot {k} { set a [L DBM_S$k]; return "[debug read memory $a]/[debug read memory [expr {$a+10}]]/[format %02x [debug read memory [expr {$a+11}]]]" }
proc bp_tick {} {
  set live 0; set s ""
  foreach k {0 1 2 3} { set a [L DBM_S$k]; if {[debug read memory $a] == 20 && ([debug read memory [expr {$a+11}]] & 0x80)} { incr live } ; append s " [bp_slot $k]" }
  if {$live} { bp_cnt tick_burst; bp_lg "tick$s" } else { bp_cnt tick_none }
}
proc bp_sa {} { debug read memory [L sh_a] }
proc bp_pk {a} { debug read memory $a }
proc bp_stk {o} { debug read memory [expr {([reg sp] + $o) & 0xFFFF}] }
proc bp_on {} {
  set ::bp_ids {}
  set f23 [bp_L FAR23_BANK]; set f27 [bp_L FAR27_BANK]
  lappend ::bp_ids [debug set_watchpoint write_mem {0xC076 0xC07D} {} \
    {bp_cnt "W[format %04x [reg pc]]"; bp_lg "W pc=[format %04x [reg pc]] a=[format %04x $::wp_last_address] v=[format %02x $::wp_last_value] sa=[format %02x [bp_sa]] ix=[format %04x [reg ix]] slot=[debug read memory [reg ix]]/[debug read memory [expr {[reg ix]+10}]]/[format %02x [debug read memory [expr {[reg ix]+11}]]]"}]
  lappend ::bp_ids [debug set_bp [L tk_go] $::gt_code bp_tick]
  lappend ::bp_ids [debug set_bp [bp_L rj_want far23] {} "if {\[bp_sa\] == $f23} {bp_cnt rj_want}"]
  lappend ::bp_ids [debug set_bp [bp_L dl_build far23] {} "if {\[bp_sa\] == $f23} {bp_cnt dl_build}"]
  lappend ::bp_ids [debug set_bp [bp_L dl_bu far23] {} "if {\[bp_sa\] == $f23} {bp_cnt dl_bu}"]
  # after bu_want's fx_far: D = the pose wanted, Z = no item; the burst k is the pushed BC's C (SP+2)
  set a [expr {[bp_L dbu1 far23] + 10}]
  lappend ::bp_ids [debug set_bp $a {} "if {\[bp_sa\] == $f23} {set d \[expr {\[reg de\] >> 8}\]; set z \[expr {(\[reg f\] >> 6) & 1}\]; bp_cnt want_d\$d\\_z\$z; if {\$d} {bp_lg \"want k=\[bp_stk 2\] d=\$d z=\$z bup=\[format %02x \[bp_pk 0xC076\]\]\[format %02x \[bp_pk 0xC077\]\]\[format %02x \[bp_pk 0xC078\]\]\[format %02x \[bp_pk 0xC079\]\]\"}}"]
  # DL_N >= DL_MAX (carry clear: no room)
  lappend ::bp_ids [debug set_bp [expr {[bp_L dbu1 far23] + 17}] {} "if {\[bp_sa\] == $f23} {bp_cnt room_c\[expr {\[reg f\] & 1}\]}"]
  # dl_obst's answer (NZ: another picture)
  lappend ::bp_ids [debug set_bp [expr {[bp_L dbu1 far23] + 22}] {} "if {\[bp_sa\] == $f23} {set z \[expr {(\[reg f\] >> 6) & 1}\]; bp_cnt obst_z\$z; if {!\$z} {bp_lg \"obst NZ\"}}"]
  # bu_item's answer (C: added)
  lappend ::bp_ids [debug set_bp [bp_L dbu2 far23] {} "if {\[bp_sa\] == $f23} {bp_cnt at_dbu2}"]
  lappend ::bp_ids [debug set_bp [expr {[bp_L dbu2 far23] - 3}] {} "if {\[bp_sa\] == $f23} {set c \[expr {\[reg f\] & 1}\]; bp_cnt item_c\$c; bp_lg \"item c=\$c\"}"]
  lappend ::bp_ids [debug set_bp [bp_L bu_rec far27] {} "if {\[bp_sa\] == $f27} {bp_cnt bu_rec; bp_lg \"bu_rec dlm=\[format %02x \[bp_pk [bp_L DL_M far23]]\]\"}"]
  lappend ::bp_ids [debug set_bp [bp_L bu_hold far27] {} "if {\[bp_sa\] == $f27} {bp_cnt bu_hold; bp_lg bu_hold}"]
  lappend ::bp_ids [debug set_bp [bp_L bu_load far27] {} "if {\[bp_sa\] == $f27} {bp_cnt bu_load; bp_lg bu_load}"]
}
proc bp_off {} {
  foreach id $::bp_ids { catch {debug remove_bp $id}; catch {debug remove_watchpoint $id} }
  set f [open [gt_path ${::gt_tag}_probe.txt] w]
  puts $f "counts: $::bp_n"
  foreach l $::bp_log { puts $f $l }
  close $f
}
proc bp_go {t0 t1} { after time $t0 bp_on; after time $t1 bp_off }
proc fb_go {t0 t1} { bp_go $t0 $t1; after time $t0 {set ::fb_id [debug set_bp [L tk_go] $::gt_code fb_tick]} }
proc fb_tick {} {
  foreach k {0 1 2 3} {
    set a [L DBM_S$k]; set f [debug read memory [expr {$a + 11}]]
    if {[debug read memory $a] == 20 && !($f & 0x80)} {
      debug write memory [expr {$a + 11}] [expr {$f | 0xE0}]
      debug write memory [expr {$a + 10}] 0
      set h [open [gt_path ${::gt_tag}_force.txt] w]
      puts $h "forced slot $k at [format %.4f [machine_info time]] x=[rd16 [expr {$a + 3}]] y=[rd16 [expr {$a + 6}]] cam=[W cam_x]"
      close $h
      debug remove_bp $::fb_id
      return
    }
  }
}
