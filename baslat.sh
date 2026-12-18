#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 server.py "${1:-8001}"
