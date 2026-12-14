#!/usr/bin/env bash
# Build the serial GNU model with the local Linux compiler and package its runtime.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R "$repo/ED" "$work/"
cd "$work/ED/build"
sed -e 's|hdf5/openmpi|hdf5/serial|g' -e 's/^F_COMP=.*/F_COMP=gfortran/' \
    -e 's/^C_COMP=.*/C_COMP=gcc/' -e 's/-O3 /-O1 -fallow-argument-mismatch /g' \
    make/include.mk.docker.gnu > make/include.mk.fla
MAKEFLAGS="-j${JOBS:-4}" ./install.sh -k E -g -p fla
root="$work/root"
mkdir -p "$root"/{bin,usr/bin,tmp,dev,proc,sys,etc,home}
chmod 1777 "$root/tmp"
cp ed_2.2-opt "$root/usr/bin/ed2"
cp /bin/bash "$root/bin/"
ln -s bash "$root/bin/sh"
for exe in "$root/usr/bin/ed2" /bin/bash; do
    while read -r lib; do
        cp -L --parents "$lib" "$root/"
    done < <(ldd "$exe" | awk '/=> \// {print $3} /^[[:space:]]*\/.*ld-linux/ {print $1}')
done
image="$work/ed2-fla.sif"
apptainer build "$image" "$root"
install -m 755 "$image" "$repo/containers/.ed2-fla.sif.$$"
mv "$repo/containers/.ed2-fla.sif.$$" "$repo/containers/ed2-fla.sif"
