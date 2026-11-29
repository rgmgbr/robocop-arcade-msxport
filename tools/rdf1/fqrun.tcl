# RDF1's walk probe (sourced in a gate job's EXTRA): RD1's feed calls (tools/rd1/rd1.tcl: pump and feed_step with
# S#2's CE, into TAG_fp.txt) and F10e2's forced flames (f10e2.tcl's fq_on, kept in SP/rdf1: the flames poked into
# eb_tab, drawn as main's sprites). rdf_go T0 T1 N MODE: the feed calls from T0 to T1 (s of the course); from T0, N
# rounds every 1.2 s: MODE 3 f10e2.tcl's rounds of three (two 24 px apart, one far), MODE 1 one flame a round (the
# same directions), MODE 0 none. fq_slots (the parked drawer's slots) is not on main: it logs nothing here.
# The paths: rd1.tcl from this script's repository; f10e2.tcl (F10e2's, not in the tree) from ::rdf_f10e2, set by the caller.
source [file join [file dirname [file dirname [file normalize [info script]]]] rd1 rd1.tcl]
if {![info exists ::rdf_f10e2]} { error "fqrun.tcl: set ::rdf_f10e2 to the path of F10e2's f10e2.tcl first" }
source $::rdf_f10e2
proc fq_slots {} { return "" }
proc rdf_go {t0 t1 n mode} {
    set ::rd_t0 [machine_info time]
    rd_on $t0 $t1
    if {$mode == 1} { set ::FQ_R {{0} {2} {4} {6} {8}} }
    if {$mode > 0} { fq_on $t0 $n }
}
