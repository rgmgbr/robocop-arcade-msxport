# RDF1's walk probe (sourced in a gate job's EXTRA): RD1's feed calls (tools/rd1/rd1.tcl: pump and feed_step with
# S#2's CE, into TAG_fp.txt) and F10e2's forced flames (f10e2.tcl's fq_on, kept in SP/rdf1: the flames poked into
# eb_tab, drawn as main's sprites). rdf_go T0 T1 N MODE: the feed calls from T0 to T1 (s of the course); from T0, N
# rounds every 1.2 s: MODE 3 f10e2.tcl's rounds of three (two 24 px apart, one far), MODE 1 one flame a round (the
# same directions), MODE 0 none. fq_slots (the parked drawer's slots) is not on main: it logs nothing here.
source {/private/tmp/claude-501/-Users-rodrigogarcia-Library-Mobile-Documents-com-apple-CloudDocs-Projects-VSCode-Projects-msxports/7b14b162-83e2-4077-bca6-1d4010268986/scratchpad/rca-f10f/tools/rd1/rd1.tcl}
source {/private/tmp/claude-501/-Users-rodrigogarcia-Library-Mobile-Documents-com-apple-CloudDocs-Projects-VSCode-Projects-msxports/7b14b162-83e2-4077-bca6-1d4010268986/scratchpad/rdf1/f10e2.tcl}
proc fq_slots {} { return "" }
proc rdf_go {t0 t1 n mode} {
    set ::rd_t0 [machine_info time]
    rd_on $t0 $t1
    if {$mode == 1} { set ::FQ_R {{0} {2} {4} {6} {8}} }
    if {$mode > 0} { fq_on $t0 $n }
}
