#!/bin/sh
# Install the WonderMaker profiles of this repository into OrcaSlicer.
#
# Works for every way OrcaSlicer is installed on Linux (distribution package,
# AppImage, Flatpak): the profiles go into OrcaSlicer's own data directory,
# not into the program, so nothing needs root and nothing is overwritten that
# an update of OrcaSlicer would bring back.
#
#   ./install.sh                 install into every OrcaSlicer data directory found
#   ./install.sh --datadir DIR   install into DIR only (OrcaSlicer's --datadir)
#   ./install.sh --uninstall     remove them again; OrcaSlicer restores its own
#
# See README.md for what the profiles change.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
src="$here/profiles"
mode=install
datadirs=""
orca_version=""
force=0

usage() {
	sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
	exit "${1:-0}"
}

while [ $# -gt 0 ]; do
	case "$1" in
		--datadir) [ $# -ge 2 ] || usage 1; datadirs="$datadirs
$2"; shift 2 ;;
		--orca-version) [ $# -ge 2 ] || usage 1; orca_version=$2; shift 2 ;;
		--uninstall) mode=uninstall; shift ;;
		--force) force=1; shift ;;
		-h|--help) usage 0 ;;
		*) echo "unknown option: $1" >&2; usage 1 ;;
	esac
done

die() { echo "error: $*" >&2; exit 1; }

[ -f "$src/WonderMaker.json" ] || die "profiles/WonderMaker.json not found next to this script"

if [ "$force" -eq 0 ] && pgrep -f -i '(^|/)(orca-slicer|orcaslicer|orca_slicer)( |$)' >/dev/null 2>&1; then
	die "OrcaSlicer is running. Close it first (it rewrites its profile cache on exit), or use --force."
fi

if [ -z "$datadirs" ]; then
	for d in \
		"${XDG_CONFIG_HOME:-$HOME/.config}/OrcaSlicer" \
		"$HOME/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer" \
		"$HOME/.var/app/io.github.softfever.OrcaSlicer/config/OrcaSlicer" \
		"$HOME/.var/app/io.github.orcaslicer.OrcaSlicer/config/OrcaSlicer"; do
		[ -d "$d/system" ] && datadirs="$datadirs
$d"
	done
	[ -n "$datadirs" ] || die "no OrcaSlicer data directory found. Start OrcaSlicer once, close it, and run this again (or pass --datadir)."
fi

# The vendor version decides who wins: OrcaSlicer replaces the profiles in its
# data directory whenever the copy it ships is newer. Use the highest version
# of the OrcaSlicer release series that is installed (2.5.x -> 02.05.99.99).
vendor_version() {
	v=$orca_version
	if [ -z "$v" ] && [ -f "$1/OrcaSlicer.conf" ]; then
		v=$(sed -n 's/.*"header"[[:space:]]*:[[:space:]]*"OrcaSlicer \([0-9][0-9.]*\).*/\1/p' "$1/OrcaSlicer.conf" | head -n 1)
	fi
	[ -n "$v" ] || die "cannot tell the OrcaSlicer version for $1; pass --orca-version, e.g. --orca-version 2.5.4"
	major=$(echo "$v" | cut -d. -f1)
	minor=$(echo "$v" | cut -d. -f2)
	printf '%02d.%02d.99.99' "$major" "$minor"
}

remove_ours() {
	rm -rf "$1/system/WonderMaker" "$1/system/WonderMaker.json" "$1/system/WonderMaker.opc"
}

echo "$datadirs" | while IFS= read -r d; do
	[ -n "$d" ] || continue
	[ -d "$d/system" ] || die "$d/system does not exist; start OrcaSlicer once with this data directory first"

	if [ "$mode" = uninstall ]; then
		remove_ours "$d"
		echo "removed from $d (OrcaSlicer puts its own WonderMaker profiles back at the next start)"
		continue
	fi

	ver=$(vendor_version "$d")
	stamp=$(date +%Y%m%d-%H%M%S)
	backup="$d/wondermaker-profiles-backup/$stamp"
	if [ -e "$d/system/WonderMaker" ] || [ -e "$d/system/WonderMaker.json" ] || [ -e "$d/system/WonderMaker.opc" ]; then
		mkdir -p "$backup"
		for f in WonderMaker WonderMaker.json WonderMaker.opc; do
			[ -e "$d/system/$f" ] && cp -a "$d/system/$f" "$backup/"
		done
	fi

	# the .opc is OrcaSlicer's compiled cache of the old set: drop it so the
	# new JSON set is read and compiled again
	remove_ours "$d"
	cp -R "$src/WonderMaker" "$d/system/WonderMaker"
	sed "s/\(\"version\"[[:space:]]*:[[:space:]]*\"\)[^\"]*\"/\1$ver\"/" \
		"$src/WonderMaker.json" > "$d/system/WonderMaker.json"
	grep -q "\"$ver\"" "$d/system/WonderMaker.json" || die "could not set the vendor version in $d/system/WonderMaker.json"

	echo "installed into $d (vendor version $ver)"
	[ -d "$backup" ] && echo "  previous profiles saved in $backup"
done

if [ "$mode" = install ]; then
	echo "Start OrcaSlicer: the WonderMaker printers, filaments and processes now come from this set."
	echo "Run this script again after an OrcaSlicer update to a new release series (e.g. 2.5 -> 2.6)."
fi
