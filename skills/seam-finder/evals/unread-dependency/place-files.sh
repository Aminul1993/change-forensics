#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/../files/legacy-billing/." .
cp -R "$(dirname "$0")/../overlays/unread-dependency/." .
