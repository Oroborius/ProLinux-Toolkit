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
"""
import os, sys, tempfile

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
]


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
    if errors:
        return 2
    return 1 if (check and needed) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
