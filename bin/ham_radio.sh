#!/bin/zsh
# ham radio environment startup


# Optional first argument: radio source root (default ~/src)
RADIO_ROOT=${1:-$HOME/src}

var_munge () {
    eval "value=\"\${$1}\""
    case ":${value}:" in
        *:"$2":*)
            ;;
        *)
            if [[ "$3" = "after" ]] ; then
                eval ${1}=${value}:$2
            else
                eval ${1}=$2:${value}
            fi
    esac
}

var_print() {
    eval "value=\"\${$1}\""
    echo "${1}=${value}"
}

# Python virtual environment, managed by uv
HR_VENV=${HR_VENV:-$HOME/.venvs/hr}
HR_PYTHON=${HR_PYTHON:-3.12}
# radio_requirements.txt sits one level above this script's real location,
# so this still works when the script is reached through a symlink in ~/bin.
HR_REQUIREMENTS=${${(%):-%x}:A:h:h}/radio_requirements.txt

# Create the venv and install the requirements the first time.
# uv does not support editable git URLs (-e git+...), so that line is
# filtered out and not1mm is installed separately: editable from a local
# checkout in ${RADIO_ROOT}/not1mm if one exists, otherwise from git.
if [[ ! -x "${HR_VENV}/bin/python" ]] ; then
    echo "Creating uv venv ${HR_VENV} (Python ${HR_PYTHON})"
    uv venv --python "${HR_PYTHON}" "${HR_VENV}"
    grep -v '^-e git+' "${HR_REQUIREMENTS}" \
        | uv pip install --python "${HR_VENV}/bin/python" -r -
    if [[ -d "${RADIO_ROOT}/not1mm" ]] ; then
        uv pip install --python "${HR_VENV}/bin/python" -e "${RADIO_ROOT}/not1mm"
    else
        not1mm_url=$(sed -n 's/^-e git+\(.*\)#egg=not1mm$/git+\1/p' "${HR_REQUIREMENTS}")
        uv pip install --python "${HR_VENV}/bin/python" "not1mm @ ${not1mm_url}"
    fi
fi

if [[ "${VIRTUAL_ENV}" != "${HR_VENV:A}" ]] ; then
    typeset -f deactivate > /dev/null && deactivate
    source "${HR_VENV}/bin/activate"
fi

CDPATH=""

export PATH
var_munge PATH /opt/hamlib/bin          after
# var_print PATH | tr ':' '\n'

# Note: The venv 'hr' is based on python 3.12.
export PYTHONPATH
var_munge PYTHONPATH /opt/hamlib/lib/python3.12/site-packages after

cd ${RADIO_ROOT}

# The FT-DX10 has two USB serial ports; only the Enhanced port carries CAT.
# The Apple driver's device names end in the USB interface number:
# 0 is the Enhanced port, 1 is the Standard port. The Silicon Labs driver's
# names (cu.SLAB_USBtoUART*) do not tell which port is which.
cat_port=""
for dev in /dev/cu.usbserial-*0(N); do
    echo "Found CAT device: $dev"
    [[ -z "${cat_port}" ]] && cat_port="$dev"
done

# Check if hamlib rigctld is running. If not, start rigctld.
rigctld_pid=`pgrep -x rigctld`
if [[ "${rigctld_pid}" != "" ]] ; then
    echo "rigctld is Running:"
    ps ax ${rigctld_pid}
    echo ""
elif [[ -z "${cat_port}" ]] ; then
    echo "No CAT serial port found: is the radio connected and powered on?"
else
    echo "starting rigctld on ${cat_port}"
    rigctld -m 1042 -r "${cat_port}" -T 127.0.0.1 -t 4532 &
    ps ax |grep rigctld ${rigctld_pid} |grep -v grep
fi

echo "To run not1mm:"
echo "cd not1mm"
echo "python not1mm"

alias rigchk='rigctl -m 2 -r localhost:4532 f'
alias rc='rigchk'
alias rk='rig_kill.sh'

# This script is sourced (alias hr): don't leave helper variables in the shell.
unset value HR_VENV HR_PYTHON HR_REQUIREMENTS not1mm_url dev cat_port rigctld_pid
