#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/../files/payouts/." .
cp -R "$(dirname "$0")/../overlays/unparsed-fees/." .
