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

Repaired files (edited in place, checked by hash before and after):
  TAISHAN-1  Scripts/Scene/3/scene3_group133103015.lua: the snapshot skips Taishan Mansion's water
             puzzle and unlocks the domain by itself. The repair removes that shortcut and restores
             the puzzle.

Quest fixes (BinOutput JSON, checked field by field before and after):
  GLIDE-2  BinOutput/Quest/480.json step 48002: the snapshot still has an older version that
           finishes on a cutscene the 7.0 client never plays, so the gliding exam never starts.
           Use the current definition: register the exam group on start, finish/fail on the
           exam's result notification, unregister the group afterwards.
"""
import hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ADD_FILES = [
    # Taken from the server repo's resources-extra folder (next to resources).
    {"id": "GLIDE-5", "path": "Scripts/Scene/3/scene3_group133004148.lua"},
    {
        "id": "GLIDE-6",
        "path": "Scripts/Scene/3/scene3_group133004149.lua",
        # Earlier versions of the fork's file, updated in place.
        "old_sha256": ["5cdaabced21dea73b0c06fe728ce77903b075624165fbd712f07a6bbf6bc08a6"],
    },
    {
        "id": "GLIDE-1",
        "path": "Scripts/Scene/3/scene3_group133001244.lua",
        "src": os.path.join(HERE, "resources-overlay", "Scripts", "Scene", "3", "scene3_group133001244.lua"),
        # Earlier versions of our file, updated in place.
        "old_sha256": ["5fb9cde56ba44695dd9b393486749f6ca2928dba0012bd10ea5de4bc23badd27"],
    },
]

# Scripts repaired in place: the edits turn the snapshot's copy back into a working script.
# Each edit is [start, end, text] on the snapshot text (line endings as LF); they are checked
# against the hashes of the expected original and of the result.
EDIT_FILES = [
    {
        "id": "TAISHAN-1",
        "path": "Scripts/Scene/3/scene3_group133103015.lua",
        "old_sha256": "482da759654b830ad4dc44882bddec023bd0b6a3c680c3f6eac05c709d2612e7",
        "new_sha256": "12d4d902bc9d926de3c5719b7a3600535c8ec1da92d3112df2038a4a5b51b644",
        "edits": [[122, 123, ""], [132, 133, ""], [2562, 2699, ""], [2766, 2768, "62"], [2863, 2863, "0"], [2864, 2910, "6"], [2930, 2930, "e, persistent = tru"], [3287, 3289, "S"], [3290, 3291, ""], [3292, 3294, "p"], [6397, 6399, "S"], [6400, 6401, ""], [6402, 6404, "p"], [6589, 6620, ""], [6824, 6855, ""], [7053, 7084, ""], [8423, 8958, ""], [14335, 15251, ""], [15958, 15959, ""], [15971, 15972, ""], [16076, 16077, "1"], [16187, 16188, ""], [16199, 16200, ""], [16381, 16381, " 105,"], [17849, 18213, ""], [18286, 18287, ""], [18297, 18298, ""], [18483, 18484, ""], [18588, 18589, ""], [18917, 18918, ""], [18919, 18920, ""], [19119, 19120, ""], [19276, 19277, ""], [19607, 19608, ""], [19858, 19859, ""], [19860, 19861, ""], [20051, 20052, ""], [20053, 20054, ""], [20236, 20237, ""], [20392, 20393, ""], [20589, 20590, ""], [20782, 20783, ""], [20985, 20986, ""], [21065, 21066, ""], [21320, 21321, ""], [21396, 21397, ""], [21581, 21582, ""], [21852, 21853, ""], [21854, 21855, ""], [22037, 22038, ""], [22170, 22171, ""], [22275, 22276, ""], [22557, 22558, ""], [22804, 22805, ""], [22806, 22807, ""], [22916, 22917, ""], [23012, 23013, ""], [23117, 23118, ""], [23277, 23278, ""], [23470, 23471, ""], [23679, 23680, ""], [23789, 23790, ""], [23885, 23886, ""], [23990, 23991, ""], [24150, 24151, ""], [24343, 24344, ""], [24552, 24553, ""], [24745, 24746, ""], [24855, 24856, ""], [24951, 24952, ""], [25056, 25057, ""], [25387, 25388, ""], [25389, 25390, ""], [25589, 25590, ""], [25772, 25773, ""], [26484, 26485, ""], [26486, 26487, ""], [26683, 26684, ""], [26876, 26877, ""], [27111, 27112, ""], [27174, 27175, ""], [27233, 27234, ""], [27525, 27526, ""], [27662, 27663, ""], [27767, 27768, ""], [28098, 28099, ""], [28100, 28101, ""], [28300, 28301, ""], [28381, 28381, ".000"], [28388, 28388, ".000"], [28395, 28395, "0.00"], [29012, 29013, ""], [29014, 29015, ""], [29211, 29212, ""], [29389, 29390, ""], [29689, 29690, ""], [29886, 29887, ""], [30064, 30065, ""], [30364, 30365, ""], [30561, 30562, ""], [30739, 30740, ""], [31039, 31040, ""], [31236, 31237, ""], [31393, 31394, ""], [31861, 31862, ""], [31863, 31864, ""], [31980, 31981, ""], [32097, 32098, ""], [32226, 32227, ""], [32399, 32400, ""], [32584, 32585, ""], [32875, 32876, ""], [33072, 33073, ""], [33189, 33190, ""], [33427, 33428, ""], [33558, 33559, ""], [33673, 33674, ""], [33790, 33791, ""], [34028, 34029, ""], [34157, 34158, ""], [34313, 34314, ""], [34605, 34606, ""], [34789, 34790, ""], [34944, 34945, ""], [35128, 35129, ""], [35283, 35284, ""], [35467, 35468, ""], [35736, 35737, ""], [35926, 35927, ""], [36116, 36117, ""], [36306, 36307, ""], [36494, 36495, ""], [36816, 36817, ""], [36818, 36819, ""], [36949, 36950, ""], [37066, 37067, ""], [37328, 37329, ""], [37484, 37485, ""], [37672, 37673, ""], [37994, 37995, ""], [37996, 37997, ""], [38184, 38185, ""], [38506, 38507, ""], [38508, 38509, ""], [38694, 38695, ""], [38970, 38971, ""], [39167, 39168, ""], [39364, 39365, ""], [39611, 39612, ""], [39613, 39614, ""], [39860, 39861, ""], [39862, 39863, ""], [40109, 40110, ""], [40111, 40112, ""], [40127, 42435, ""]],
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
        # Amber's two glider courses in Mondstadt (quests 42702 and 42705) are loaded on demand,
        # so their groups have to be listed in the scene block.
        "id": "GLIDE-4",
        "path": "Scripts/Scene/3/scene3_block3004.lua",
        "old": b'groups = {\n\t{ id = 133004001, ',
        "new": b'groups = {\n    { id = 133004149, area = 1, pos = { x = 2243.797, y = 258.259, z = -773.534 }, dynamic_load = false },\n    { id = 133004148, area = 1, pos = { x = 2349.575, y = 260.03, z = -700.192 }, dynamic_load = false },\n\t{ id = 133004001, ',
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
            src = add.get("src") or os.path.join(
                os.path.dirname(os.path.abspath(root)), "resources-extra", add["path"])
            with open(src, "rb") as fh:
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
            elif hashlib.sha256(have).hexdigest() in add.get("old_sha256", []):
                needed += 1
                if check:
                    print(f"NEED  {tag}: older version present")
                else:
                    write_atomic(dest, want)
                    print(f"updated {tag}")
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
    for ed in EDIT_FILES:
        dest = os.path.join(root, ed["path"])
        tag = f"{ed['id']} {ed['path']}"
        try:
            with open(dest, "rb") as fh:
                have = lf(fh.read())
        except OSError as e:
            print(f"ERROR {tag}: cannot read: {e}")
            errors += 1
            continue
        sha = hashlib.sha256(have).hexdigest()
        if sha == ed["new_sha256"]:
            print(f"ok    {tag}: already repaired")
        elif sha == ed["old_sha256"]:
            text = have.decode("utf-8")
            for start, end, new in reversed(ed["edits"]):
                text = text[:start] + new + text[end:]
            fixed = text.encode("utf-8")
            if hashlib.sha256(fixed).hexdigest() != ed["new_sha256"]:
                print(f"ERROR {tag}: the repair did not give the expected result")
                errors += 1
                continue
            needed += 1
            if check:
                print(f"NEED  {tag}: not repaired yet")
            else:
                write_atomic(dest, fixed)
                print(f"repaired {tag}")
        else:
            print(f"ERROR {tag}: neither the expected original nor the repaired version - upstream changed? check by hand")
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
