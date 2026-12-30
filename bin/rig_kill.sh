#!/bin/zsh
# kill rigctld

# Ask rigctld to exit, so that it can close the radio's serial port.
# If it is still running after 5 seconds, force it with kill -9.
rigctld_pids=(`pgrep -x rigctld`)
if (( ${#rigctld_pids} == 0 )) ; then
    echo "rigctld is not running, not kilt"
    exit 0
fi

echo "killing rigctld:"
ps -o pid,stat,time,command -p ${(j:,:)rigctld_pids}
kill ${rigctld_pids}

for i in {1..10} ; do
    sleep 0.5
    rigctld_pids=(`pgrep -x rigctld`)
    (( ${#rigctld_pids} == 0 )) && exit 0
done

echo "rigctld is still running, using kill -9: ${rigctld_pids}"
kill -9 ${rigctld_pids}
