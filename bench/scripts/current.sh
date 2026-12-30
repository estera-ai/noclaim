#!/bin/bash
# Small first run on current models, straight against the providers. See direct.py.
exec python3 "$(dirname "$0")/direct.py" scan "$@"
