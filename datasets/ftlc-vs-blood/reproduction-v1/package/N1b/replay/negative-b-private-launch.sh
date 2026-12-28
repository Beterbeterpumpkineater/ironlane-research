#!/usr/bin/bash
# Entered only by exact admitted phase inside new user+network namespace.
set -euo pipefail
D=$1;R=$2;arm=$3;case=$4
[[ "$arm" = Clang || "$arm" = Blood ]]
[[ " existing-regular existing-hardlink existing-symlink existing-fifo root-mode slot-mode root-symlink slot-symlink prewrite file-fsync dir-fsync target-appearance connection-refused " == *" $case "* && "$case" =~ ^[A-Za-z0-9-]+$ ]]
# No host network: verify private namespace relative to recorded outer inode.
[[ $(readlink /proc/self/ns/net) != "$5" ]]
[[ $(grep -E '^[[:space:]]*[A-Za-z0-9]+:' /proc/net/dev|cut -d: -f1|tr -d '[:space:]') = lo ]]
/usr/bin/ip link set lo up
[[ -z $(/usr/bin/ip route show) ]]
base=(/usr/bin/bwrap --unshare-all --share-net --die-with-parent --new-session --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib /lib64 --symlink usr/bin /bin --proc /proc --dev /dev --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --setenv LC_ALL C --size 16777216 --tmpfs /tmp --chdir /tmp)
if [[ "$case" = root-symlink ]];then base+=(--size 16777216 --tmpfs /fixture-real --symlink /fixture-real /fixture);else base+=(--size 16777216 --tmpfs /fixture);fi
exec "${base[@]}" --ro-bind "$R/apps/$arm" /candidate/app --ro-bind "$R/fixtures.json" /fixtures.json  --ro-bind "$D/networking-storage-cohort-v002-n1b-nonwire-source-v002/nonwire_qualify.py" /source/nonwire_qualify.py  --ro-bind "$D/networking-storage-cohort-v002-assembly-map-v001/runner_source.py" /source/runner_source.py  --ro-bind "$D/networking-storage-cohort-v002-runner-source-v002/negative_source.py" /source/negative_source.py  --ro-bind "$D/networking-storage-cohort-v002-harness-source-v001/server_source.py" /source/server_source.py  --ro-bind "$D/networking-storage-cohort-v002-harness-source-v001/runner_contract.py" /source/runner_contract.py  --ro-bind "$D/networking-storage-cohort-v002-candidate-source-v001/oracle_source.py" /source/oracle_source.py  /usr/bin/bash -euc 'test ! -e /dev/dri;test "$(readlink /proc/self/ns/net)" = "$1";shift;exec /usr/bin/python3 -B /source/nonwire_qualify.py "$@"' bash "$(readlink /proc/self/ns/net)" "$arm" "$case"
