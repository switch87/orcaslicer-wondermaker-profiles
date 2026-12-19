# WonderMaker profiles for OrcaSlicer on Linux

WonderMaker's own slicer, [Wonderprint-Orca](https://github.com/Wondermaker/Wonderprint-Orca),
ships a far more complete set of printer, process and filament profiles for the
WonderMaker ZR, ZR Ultra and ZR Ultra S than the set inside OrcaSlicer itself.
But it only comes as a Windows or macOS installer, and the profiles are not in
its source tree on GitHub.

This repository holds that profile set, taken unchanged from the Wonderprint-Orca
2.3.2 installer, plus a few refinements for the ZR Ultra S. An install script
puts it into a normal OrcaSlicer on any Linux distribution: distribution package,
AppImage or Flatpak. It only patches profiles, not OrcaSlicer itself.

Tested with OrcaSlicer 2.5.4 (the official AppImage).

## Install

1. Install OrcaSlicer the usual way for your distribution. Start it once, pick
   your WonderMaker printer in the setup wizard, then **close OrcaSlicer**.
2. Get this repository:

   ```sh
   git clone https://github.com/switch87/orcaslicer-wondermaker-profiles.git
   cd orcaslicer-wondermaker-profiles
   ```

   (or download it as a ZIP from GitHub and unpack it)
3. Run the install script as your own user, not as root:

   ```sh
   ./install.sh
   ```

4. Start OrcaSlicer. The WonderMaker printers, filaments and processes now come
   from this set.

The script finds OrcaSlicer's data directory by itself:

| How OrcaSlicer is installed | Data directory |
|---|---|
| Distribution package, AppImage, own build | `~/.config/OrcaSlicer` |
| Flatpak | `~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer` (also the older `io.github.softfever.OrcaSlicer`) |

If you start OrcaSlicer with `--datadir`, pass the same directory:
`./install.sh --datadir /path/to/datadir`.

Before it changes anything, the script saves the WonderMaker profiles that were
there in `<data directory>/wondermaker-profiles-backup/<date>`. Your own
presets (`user/`) are never touched.

### How it works

OrcaSlicer keeps a copy of every printer vendor you use in `<data directory>/system/`,
and replaces it only when the copy it ships is newer (by the `version` in
`WonderMaker.json`). The script copies this set there with the highest version of
your OrcaSlicer release series (`02.05.99.99` for OrcaSlicer 2.5.x) and removes
`WonderMaker.opc`, OrcaSlicer's compiled cache of the old set. At the next start
OrcaSlicer reads the new set and builds its cache again.

## After an OrcaSlicer update

Within one release series (2.5.0, 2.5.4, ...) nothing is needed. After an update
to a new series (for example 2.5 to 2.6) OrcaSlicer brings back its own
WonderMaker profiles: close OrcaSlicer and run `./install.sh` again.

## Uninstall

```sh
./install.sh --uninstall
```

OrcaSlicer puts its own WonderMaker profiles back at the next start.

## What is refined

The refinements come from printing the same part in ASA on a WonderMaker ZR
Ultra S and on a Bambu Lab H2S. The H2S top surface was clearly better although
the top surface settings themselves (pattern, speed, acceleration, line width,
number of top layers) were the same. The differences were in the filament and in
the solid layer under the top skin.

### ASA on the ZR Ultra S

There is now one parent profile for ASA on the ZR Ultra S,
**WonderMaker ASA @WonderMaker ZR Ultra S**, and the nozzle profiles (0.2, 0.4,
0.6, 0.8) inherit from it:

| Setting | Wonderprint | Now |
|---|---|---|
| Nozzle temperature (also first layer) | 255-270 °C | 260 °C |
| Max part cooling fan | 35 % | 80 % |
| Flow ratio | 0.93 | 0.95 (0.6 and 0.8 nozzle keep their own 0.92) |
| Chamber heating | not on every nozzle | 60 °C on all |

**Adding another ASA, for example SUNLU ASA:** select *WonderMaker ASA
@WonderMaker ZR Ultra S* (or one of its nozzle profiles), change what is specific
to that filament (temperature range, flow, density, cost, ...) and save it under
a new name (the save icon next to the filament, *Save as*). Your new preset
inherits from the ZR Ultra S ASA profile, so it gets the refinements, and every
later refinement of this set as well, for everything you did not change yourself.

**PolyLite ASA** keeps Polymaker's own temperature and flow, but cools like the
other ASA profiles (max fan 80 %).

### Processes for the ZR Ultra and ZR Ultra S

In every process profile for these printers (all layer heights and nozzles):

| Setting | Wonderprint | Now |
|---|---|---|
| Internal solid infill pattern | rectilinear | monotonic |
| Minimum width of top surface | 200 % or default | 300 % |

Monotonic solid infill gives an even base under the top layer; with 300 %,
narrow strips no longer get their own top pattern.

Nothing else differs from the Wonderprint-Orca set. The changes are made by
`tools/refine.py`, which checks that no other setting of any profile changes.

## MKme's PLA and PETG presets

Eric (MKme) published his tuned PLA and PETG presets for the ZR Ultra S in
[MKme/WonderMaker-ZR-Ultra-S](https://github.com/MKme/WonderMaker-ZR-Ultra-S).
His overrides are included here as four system profiles, with his name and the
source link in each profile's description:

| Profile | Based on |
|---|---|
| **WonderMaker PLA Basic - MKme (Eric) @WonderMaker ZR Ultra S** | WonderMaker PLA Basic @WonderMaker ZR Ultra S |
| **WonderMaker PETG Basic - MKme (Eric) @WonderMaker ZR Ultra S** | WonderMaker PETG Basic @WonderMaker ZR Ultra S |
| **0.20mm Standard - MKme (Eric) @WonderMaker ZR Ultra** | 0.20mm Standard @WonderMaker ZR Ultra |
| **0.20mm Standard PETG - MKme (Eric) @WonderMaker ZR Ultra** | 0.20mm Standard @WonderMaker ZR Ultra |

For PLA: flow ratio 0.92, 215 °C first layer and 210 °C after, pressure advance
0.024, minimum fan speed 80 %, minimum speed 10 mm/s and textured plate 65/60 °C.
For PETG: flow ratio 0.86, pressure advance 0.024, overhang fan 100 %, fan stop
and start frequency off, minimum speed 5 mm/s and SuperTack first layer 75 °C.
The PLA process uses 100 % sparse infill and the PETG process 10 % with reduced
bridge speeds and flow, thicker internal bridges off and lower top-surface
speed; both use lower accelerations and no brim. The full values are in the
four profile files and in `tools/refine.py`.

MKme's repository has no license file, so his preset files are not copied.
`tools/refine.py` recreates his setting overrides as new profiles inheriting
from the newer per-printer profiles in this set.

## Updating from a newer Wonderprint-Orca release

Take `resources/profiles/WonderMaker.json` and `resources/profiles/WonderMaker/`
from the new installer (with 7-Zip:
`7z x Wonderprint-Orca_Windows_Installer_*.exe resources/profiles/WonderMaker.json 'resources/profiles/WonderMaker/*'`),
replace `profiles/` with them and run:

```sh
python3 tools/refine.py profiles
```

## License

The profiles come from OrcaSlicer and Wonderprint-Orca and are, like them,
licensed under the GNU Affero General Public License v3.0 (see `LICENSE`).
The install script and `tools/refine.py` are under the same license.

WonderMaker, Wonderprint-Orca, OrcaSlicer, Bambu Lab and Polymaker are names of
their respective owners; this project is not affiliated with any of them.
