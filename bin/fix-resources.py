#!/usr/bin/env python3
"""Apply small, exact text fixes to LunaGCR-Resources script files (data typos upstream).

    python3 bin/fix-resources.py resources            # apply
    python3 bin/fix-resources.py --check resources    # report only; exit 1 if a fix is still needed

Used by patcher.cfg after the resources are fetched. Each fix replaces one exact block of text
and first verifies that the file contains exactly the expected original text:

  - original present once  -> replaced (or, with --check, reported as needed)
  - fixed text present     -> reported as already applied, file untouched (idempotent)
  - anything else          -> error, exit 2 (upstream changed the file: re-check the fix by hand)

Files are read and written as bytes (line endings and the missing final newline are kept) via a
temp file + rename. Stdlib only. Open state 6101 is handled separately by remove-openstates.py.

Fixes:
  SB-02  Scripts/Gadget/tree.lua: `if length > 0` uses an undefined variable (the count is in
         `count`), so OnBeHurt fails with "attempt to compare nil with number" and trees never
         drop wood/fruit when hit.
  SB-23  Scripts/Scene/3/scene3_block3003.lua: group 133003791 (three unnamed interactable gadgets,
         70710332-70710334, placed exactly on Mondstadt's Statues of the Seven, always loaded)
         covers the statues with a red glow, so the statue gives no prompt and can't be used.
         The group is commented out of the block.
  GLIDE-3  Scripts/Scene/3/scene3_block3001.lua: lists the gliding exam group 133001244 (see
           GLIDE-1) as dynamic_load, so quest 48002 can register it.

Added files (copied from resources-overlay/ next to this script's repo root):
  GLIDE-1  Scripts/Scene/3/scene3_group133001244.lua: Amber's gliding exam course ("License to
           Glide", quest step 48002) is missing from the snapshot. Copied only if absent; an
           existing identical file is fine, a different one is an error.

Replaced files (taken from the server repo's resources-extra folder):
  TAISHAN-1  Scripts/Scene/3/scene3_group133103015.lua: the snapshot skips Taishan Mansion's water
             puzzle and unlocks the domain by itself. The server's copy has the working puzzle.

Quest fixes (BinOutput JSON, checked field by field before and after):
  GLIDE-2  BinOutput/Quest/480.json step 48002: the snapshot still has an older version that
           finishes on a cutscene the 7.0 client never plays, so the gliding exam never starts.
           Use the current definition: register the exam group on start, finish/fail on the
           exam's result notification, unregister the group afterwards.
"""
import hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ADD_FILES = [
    {
        "id": "GLIDE-1",
        "path": "Scripts/Scene/3/scene3_group133001244.lua",
        "src": os.path.join(HERE, "resources-overlay", "Scripts", "Scene", "3", "scene3_group133001244.lua"),
    },
]

# Scripts replaced by the server repo's corrected copy (its resources-extra folder, next to resources).
# Hashes ignore line endings.
REPLACE_FILES = [
    {
        "id": "TAISHAN-1",
        "path": "Scripts/Scene/3/scene3_group133103015.lua",
        "old_sha256": "482da759654b830ad4dc44882bddec023bd0b6a3c680c3f6eac05c709d2612e7",
    },
]

QUEST_FIXES = [
    {
        "id": "GLIDE-2",
        "path": "BinOutput/Quest/480.json",
        "sub": 48002,
        "old": {
            "finishCond": [{"type": "QUEST_CONTENT_FINISH_PLOT", "param": [48002, 0], "param_str": ""}],
            "failCond": [{"type": "QUEST_CONTENT_NOT_FINISH_PLOT", "param": [48002, 0], "param_str": ""}],
            "beginExec": [{"param": [], "param_str": ""}],
            "finishExec": [{"param": [], "param_str": ""}],
            "failExec": [{"param": [], "param_str": ""}],
        },
        "new": {
            "finishCond": [{"param": [0, 0], "param_str": "11330012441", "type": "QUEST_CONTENT_LUA_NOTIFY", "count": 1}],
            "failCond": [
                {"param": [0, 0], "param_str": "11330012442", "type": "QUEST_CONTENT_LUA_NOTIFY", "count": 1},
                {"param": [3, 170], "param_str": "QAmborFlyingAdded1", "type": "QUEST_CONTENT_LEAVE_SCENE_RANGE"},
            ],
            "beginExec": [{"type": "QUEST_EXEC_REGISTER_DYNAMIC_GROUP", "param": ["3", "133001244"]}],
            "finishExec": [{"param": ["133001244", "0"], "type": "QUEST_EXEC_UNREGISTER_DYNAMIC_GROUP"}],
            "failExec": [{"param": ["133001244", "0"], "type": "QUEST_EXEC_UNREGISTER_DYNAMIC_GROUP"}],
        },
    },
]

FIXES = [
    {
        "id": "SB-02",
        "path": "Scripts/Gadget/tree.lua",
        "old": b"    local count = #configIds\n\n    if length > 0 then\n",
        "new": b"    local count = #configIds\n\n    if count > 0 then\n",
    },
    {
        "id": "SB-23",
        "path": "Scripts/Scene/3/scene3_block3003.lua",
        "old": b"\t{ id = 133003791, ",
        "new": b"\t-- SB-23: covers the Statues of the Seven -- { id = 133003791, ",
    },
    {
        # The exam group is only loaded on demand by quest 48002, but the server looks dynamic
        # groups up through their scene block, so it has to be listed there (as dynamic_load).
        "id": "GLIDE-3",
        "path": "Scripts/Scene/3/scene3_block3001.lua",
        "old": b"\t{ id = 133001240, area = 1, pos = { x = 2048.671, y = 202.096, z = -1124.755 }, ",
        "new": b"\t{ id = 133001244, area = 3, pos = { x = 1723.400000, y = 263.249000, z = -1310.966000 }, "
               b"dynamic_load = true, is_replaceable = { value = false, version = 0, new_bin_only = true } },\n"
               b"\t{ id = 133001240, area = 1, pos = { x = 2048.671, y = 202.096, z = -1124.755 }, ",
    },
]


def lf(data):
    return data.replace(b"\r\n", b"\n")


def write_atomic(path, data):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".fixres-", dir=d)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        try:
            os.chmod(tmp, os.stat(path).st_mode & 0o7777)
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv):
    args = [a for a in argv[1:] if a != "--check"]
    check = "--check" in argv[1:]
    if len(args) != 1:
        sys.exit(f"usage: {os.path.basename(argv[0])} [--check] RESOURCES_DIR")
    root = args[0]
    if not os.path.isdir(root):
        sys.exit(f"{root}: not a directory")
    needed = errors = 0
    for fix in FIXES:
        path = os.path.join(root, fix["path"])
        tag = f"{fix['id']} {fix['path']}"
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as e:
            print(f"ERROR {tag}: cannot read: {e}")
            errors += 1
            continue
        n_old, n_new = data.count(fix["old"]), data.count(fix["new"])
        if fix["old"] in fix["new"]:
            n_old -= n_new  # an insertion keeps the original text inside the fixed text
        if n_old == 0 and n_new == 1:
            print(f"ok    {tag}: already fixed")
        elif n_old == 1 and n_new == 0:
            needed += 1
            if check:
                print(f"NEED  {tag}: fix not applied yet")
            else:
                write_atomic(path, data.replace(fix["old"], fix["new"], 1))
                print(f"fixed {tag}")
        else:
            print(f"ERROR {tag}: expected text not found exactly once "
                  f"(original x{n_old}, fixed x{n_new}) - upstream changed? check by hand")
            errors += 1
    for add in ADD_FILES:
        dest = os.path.join(root, add["path"])
        tag = f"{add['id']} {add['path']}"
        try:
            with open(add["src"], "rb") as fh:
                want = fh.read()
        except OSError as e:
            print(f"ERROR {tag}: overlay file missing: {e}")
            errors += 1
            continue
        if os.path.exists(dest):
            with open(dest, "rb") as fh:
                have = fh.read()
            if have == want:
                print(f"ok    {tag}: already present")
            else:
                print(f"ERROR {tag}: a different file already exists - upstream added it? check by hand")
                errors += 1
            continue
        needed += 1
        if check:
            print(f"NEED  {tag}: file not added yet")
        else:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            write_atomic(dest, want)
            print(f"added {tag}")
    extra = os.path.join(os.path.dirname(os.path.abspath(root)), "resources-extra")
    for rep in REPLACE_FILES:
        dest = os.path.join(root, rep["path"])
        tag = f"{rep['id']} {rep['path']}"
        try:
            with open(os.path.join(extra, rep["path"]), "rb") as fh:
                want = fh.read()
            with open(dest, "rb") as fh:
                have = fh.read()
        except OSError as e:
            print(f"ERROR {tag}: cannot read: {e}")
            errors += 1
            continue
        if lf(have) == lf(want):
            print(f"ok    {tag}: already replaced")
        elif hashlib.sha256(lf(have)).hexdigest() == rep["old_sha256"]:
            needed += 1
            if check:
                print(f"NEED  {tag}: not replaced yet")
            else:
                write_atomic(dest, want)
                print(f"replaced {tag}")
        else:
            print(f"ERROR {tag}: neither the expected original nor the fix - upstream changed? check by hand")
            errors += 1
    for qf in QUEST_FIXES:
        path = os.path.join(root, qf["path"])
        tag = f"{qf['id']} {qf['path']} step {qf['sub']}"
        try:
            with open(path, "rb") as fh:
                quest = json.loads(fh.read())
        except (OSError, ValueError) as e:
            print(f"ERROR {tag}: cannot read: {e}")
            errors += 1
            continue
        steps = [s for s in quest.get("subQuests", []) if s.get("subId") == qf["sub"]]
        if len(steps) != 1:
            print(f"ERROR {tag}: step not found exactly once - upstream changed? check by hand")
            errors += 1
            continue
        step = steps[0]
        if all(step.get(k) == v for k, v in qf["new"].items()):
            print(f"ok    {tag}: already fixed")
        elif all(step.get(k) == v for k, v in qf["old"].items()):
            needed += 1
            if check:
                print(f"NEED  {tag}: fix not applied yet")
            else:
                step.update(qf["new"])
                write_atomic(path, (json.dumps(quest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
                print(f"fixed {tag}")
        else:
            print(f"ERROR {tag}: step differs from both the expected original and the fix - check by hand")
            errors += 1
    if errors:
        return 2
    return 1 if (check and needed) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
