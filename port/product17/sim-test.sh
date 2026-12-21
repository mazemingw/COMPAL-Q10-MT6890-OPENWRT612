#!/bin/bash
set -eu
cd /home/ma/q10-kernel612/port/product17
# Execute only sample(), with the hardware readiness gate replaced by fixtures.
eval "$(sed -n '/^sample(){/,/^}/p' q10-sim-watch |sed -e '/\/sys\/kernel/d' -e '/mipc_wan_cli/d' -e 's/q10-cell-cli/mockcli/g')"
mockcli(){
 case "$1 ${2-}" in
  '--at_cmd AT+CPIN?') printf '%s\r\n' "$cp";;
  '--sim_get_state ' ) echo "MIPC_SIM_STATE_$state";;
  '--show_sim_status ') echo "MIPC_SIM_STATUS_$mockapp";;
 esac
}
test_sample(){
 cp=$1;state=$2;mockapp=$3
 v=$(sample || true)
 test "$v" = "$4" || { echo "unexpected $v / $4";exit 1; }
}
test_sample '+CME ERROR: 10' EMPTY NOT_INSERT absent
test_sample '+CME ERROR: 100' EMPTY UNKNOWN ''
test_sample '+CME ERROR: 10' EMPTY BUSY ''
test_sample 'AT response:+CPIN: READY' ACTIVE COMPLETE_READY ready_no_id
test_sample '' ACTIVE COMPLETE_READY ready_no_id
test_sample '' UNKNOWN UNKNOWN ''
test_sample '+CPIN: SIM PIN' ACTIVE SIM_PIN locked
test_sample '+CPIN: SIM PUK' ACTIVE SIM_PUK locked
test_sample '+CME ERROR: 10' ACTIVE READY ready_no_id
echo SIM_SAMPLE_OK
