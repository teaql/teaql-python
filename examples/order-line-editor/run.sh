#!/bin/sh
set -eu
demo=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$demo/../trace-chain/standard-order/python-lib-core${PYTHONPATH:+:$PYTHONPATH}"
exec "${PYTHON:-python3}" "$demo/demo.py" "$@"
