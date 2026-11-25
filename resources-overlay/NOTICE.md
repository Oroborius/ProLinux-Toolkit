# resources-overlay

Files here are added to the server's `resources/` by `bin/fix-resources.py` when they are missing
from the pinned LunaGCR-Resources snapshot. They are copied byte-for-byte; if a different file
already exists at the destination, the fix stops with an error instead of overwriting it.

| File | Source | License |
|---|---|---|
| `Scripts/Scene/3/scene3_group133001244.lua` | [MeChen618/AstaPS-Resource](https://github.com/MeChen618/AstaPS-Resource) @ `6cfecfb5` | MIT, Copyright (c) 2026 Asta |

`scene3_group133001244.lua` is the gliding exam course for Amber's "License to Glide"
(quest 480, step 48002): six markers and a 60-second challenge that reports the result to the
quest. It is loaded by the quest itself (see the quest fix in `bin/fix-resources.py`).
