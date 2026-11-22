#!/usr/bin/env python3
"""Remove open states by id from an OpenStateConfigData.json (LunaGCR-Resources ExcelBinOutput).

    python3 bin/remove-openstates.py resources/ExcelBinOutput/OpenStateConfigData.json 6101

Used by patcher.cfg for the Miliastra fix: open state 6101 (systemOpenUiId 31, gated on quest
35802) is removed from the server's resources. Idempotent: ids that are already gone are reported and the file is left untouched. The file is
rewritten with 2-space indentation (the resources' own style) via a temp file + rename.
Stdlib only.
"""
import json, os, sys, tempfile


def main(argv):
    if len(argv) < 3:
        sys.exit(f"usage: {os.path.basename(argv[0])} OpenStateConfigData.json ID [ID ...]")
    path = argv[1]
    try:
        ids = {int(x) for x in argv[2:]}
    except ValueError:
        sys.exit("ids must be integers")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        sys.exit(f"{path}: expected a JSON list of open states")
    keep = [e for e in data if not (isinstance(e, dict) and e.get("id") in ids)]
    removed = sorted({e["id"] for e in data if isinstance(e, dict) and e.get("id") in ids})
    absent = sorted(ids - set(removed))
    if absent:
        print(f"{path}: not present (already removed?): {', '.join(map(str, absent))}")
    if not removed:
        return 0
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".openstates-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(keep, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    print(f"{path}: removed open state(s) {', '.join(map(str, removed))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
