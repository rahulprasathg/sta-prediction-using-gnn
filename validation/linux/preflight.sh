#!/usr/bin/env bash
set -euo pipefail
output="${1:-/workspace/outputs/linux_validation_environment}"
mkdir -p "$output"
for tool in openroad sta yosys; do
  command -v "$tool"
done
test -r "$FYP_LIBERTY"
openroad -version > "$output/openroad-version.txt"
sta -version > "$output/opensta-version.txt"
yosys -V > "$output/yosys-version.txt"
git -C /opt/orfs rev-parse HEAD > "$output/orfs-commit.txt"
git -C /opt/opensta rev-parse HEAD > "$output/opensta-commit.txt"
git -C /opt/orfs submodule status --recursive > "$output/submodules.txt"
dpkg-query -W > "$output/system-packages.tsv"
sha256sum "$FYP_LIBERTY" > "$output/liberty.sha256"
printf '%s\n' 'PASS: EDA binaries and Nangate45 library are accessible.'
