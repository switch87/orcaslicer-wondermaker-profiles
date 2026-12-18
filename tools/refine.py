#!/usr/bin/env python3
"""Apply the ZR Ultra S refinements to a WonderMaker profile set.

Run it on an unmodified Wonderprint-Orca profile set (profiles/ in this repo,
or resources/profiles/ from a newer Wonderprint installer):

    python3 tools/refine.py profiles

What it changes, and why, is described in README.md ("What is refined").
Every change is checked by resolving the inheritance chain before and after:
the script stops if any other setting of any profile would change.
"""
import json
import os
import sys

ULTRA_S_ASA = "WonderMaker ASA @WonderMaker ZR Ultra S"
ULTRA_S_ASA_NOZZLES = [ULTRA_S_ASA + " %s nozzle" % n for n in ("0.2", "0.4", "0.6", "0.8")]
POLYLITE_ULTRA_S = ["PolyLite ASA @WonderMaker ZR Ultra S"] + [
    "PolyLite ASA @WonderMaker ZR Ultra S %s nozzle" % n for n in ("0.2", "0.6", "0.8")
]

# ASA on the ZR Ultra S, compared side by side with a Bambu Lab H2S that printed
# a visibly better top surface with the same layer, pattern, speed and accel.
ASA_REFINEMENT = {
    "filament_flow_ratio": ["0.95"],
    "nozzle_temperature": ["260"],
    "nozzle_temperature_initial_layer": ["260"],
    "fan_max_speed": ["80"],
    "activate_chamber_temp_control": ["1"],
    "chamber_temperatures": ["60"],
}
# nozzle sizes that keep their own flow ratio (Wonderprint tuned them lower)
OWN_FLOW = ("0.6", "0.8")

PROCESS_REFINEMENT = {
    "internal_solid_infill_pattern": "monotonic",
    "min_width_top_surface": "300%",
}


class Profile:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            raw = f.read()
        self.crlf = b"\r\n" in raw
        text = raw.decode("utf-8").replace("\r\n", "\n")
        self.trailing_nl = text.endswith("\n")
        self.indent = "\t" if '\n\t"' in text else (" " * (len(text.split("\n")[1]) - len(text.split("\n")[1].lstrip(" "))) or "    ")
        self.data = json.loads(text)
        self.dirty = False

    def set(self, key, value, after="instantiation"):
        if self.data.get(key) == value:
            return
        if key in self.data:
            self.data[key] = value
        else:
            out = {}
            for k, v in self.data.items():
                out[k] = v
                if k == after:
                    out[key] = value
            if key not in out:
                out[key] = value
            self.data = out
        self.dirty = True

    def drop(self, key):
        if key in self.data:
            del self.data[key]
            self.dirty = True

    def save(self):
        if not self.dirty:
            return
        text = json.dumps(self.data, indent=self.indent, ensure_ascii=False)
        if self.trailing_nl:
            text += "\n"
        if self.crlf:
            text = text.replace("\n", "\r\n")
        with open(self.path, "wb") as f:
            f.write(text.encode("utf-8"))


def load_all(root):
    profiles = {}
    for kind in ("filament", "process", "machine"):
        for dirpath, _, files in os.walk(os.path.join(root, "WonderMaker", kind)):
            for name in files:
                if name.endswith(".json"):
                    p = Profile(os.path.join(dirpath, name))
                    profiles[p.data["name"]] = p
    return profiles


def resolve(profiles, name):
    chain = []
    while name in profiles:
        chain.append(profiles[name].data)
        name = profiles[name].data.get("inherits")
    out = {}
    for d in reversed(chain):
        out.update(d)
    for k in ("inherits", "name", "setting_id", "instantiation", "from"):
        out.pop(k, None)
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "profiles"
    profiles = load_all(root)
    before = {n: resolve(profiles, n) for n in profiles}

    # 1. one parent for ASA on the ZR Ultra S, carrying the refinement
    parent = profiles[ULTRA_S_ASA]
    for k, v in ASA_REFINEMENT.items():
        parent.set(k, v)

    # 2. the nozzle variants inherit from it; keep only what is nozzle specific
    for name in ULTRA_S_ASA_NOZZLES:
        p = profiles[name]
        p.set("inherits", ULTRA_S_ASA)
        for k in ASA_REFINEMENT:
            if k == "filament_flow_ratio" and any(" %s nozzle" % n in name for n in OWN_FLOW):
                continue
            p.drop(k)
        # settings the new parent sets but the old parent chain gave differently
        # stay as they were: pin them in the child
        new = resolve(profiles, name)
        for k, v in before[name].items():
            if k in ASA_REFINEMENT or k == "compatible_printers":
                continue
            if new.get(k) != v:
                p.set(k, v, after="inherits")

    # 3. other ASA brands on the ZR Ultra S keep their own temperature and flow,
    #    but cool like the refined profile
    for name in POLYLITE_ULTRA_S:
        profiles[name].set("fan_max_speed", ASA_REFINEMENT["fan_max_speed"])

    # 4. every process for the ZR Ultra and ZR Ultra S
    ultra_processes = [
        p for p in profiles.values()
        if "/process/" in p.path.replace(os.sep, "/")
        and any("ZR Ultra" in c for c in p.data.get("compatible_printers", []))
    ]
    for p in ultra_processes:
        for k, v in PROCESS_REFINEMENT.items():
            p.set(k, v)

    # check: nothing changed except what is listed above
    allowed = {}
    for name in [ULTRA_S_ASA] + ULTRA_S_ASA_NOZZLES:
        keys = set(ASA_REFINEMENT)
        if any(" %s nozzle" % n in name for n in OWN_FLOW):
            keys.discard("filament_flow_ratio")
        allowed[name] = keys
    for name in POLYLITE_ULTRA_S:
        allowed[name] = {"fan_max_speed"}
    for p in ultra_processes:
        allowed[p.data["name"]] = set(PROCESS_REFINEMENT)

    errors = []
    for name in profiles:
        after = resolve(profiles, name)
        for k in set(before[name]) | set(after):
            if before[name].get(k) != after.get(k) and k not in allowed.get(name, ()):
                errors.append("%s: %s %r -> %r" % (name, k, before[name].get(k), after.get(k)))
    if errors:
        sys.exit("unexpected changes, nothing written:\n  " + "\n  ".join(errors))

    changed = [p for p in profiles.values() if p.dirty]
    for p in changed:
        p.save()
    for name in sorted(allowed):
        a = resolve(profiles, name)
        print("%-55s %s" % (name, {k: a.get(k) for k in sorted(allowed[name])}))
    print("%d files changed" % len(changed))


if __name__ == "__main__":
    main()
