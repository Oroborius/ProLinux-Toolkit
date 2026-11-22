# LunaGC-Renewed (7.0) — server bug hunt

Date: 2026-11-18. The review itself was read-only. Fixes made afterwards are listed under "Changes made" below.

**Sources**

- The old `logs/server.log`. It covers about 10 server starts from Nov 16 to 18, including the full debug-packet session from 22:28 on Nov 17 to 00:09 on Nov 18.
- The current launcher log.
- A Windows user's server log.
- The cleaned debug session excerpt. It is part of the same session, so its counts are not added on top.
- `logs/mongod.log*`.
- The source code.

Help-menu and command-level issues are left out; for those, see `COMMANDS.md`.

**How to read this:** each bug starts with a plain sentence saying what you'd notice in the game. The technical details follow. Severity is one of four levels:

- **crash:** the server or the client breaks.
- **blocks progress:** a puzzle, quest or feature can't be completed.
- **annoying:** something works wrongly but there's a workaround.
- **cosmetic:** log noise, or a visual glitch only.

## Changes made (2026-11-18)

This section is written to be read aloud. The server source was changed and compiled, but the running server was not touched. The new code only takes effect after the server jar is rebuilt and the server is restarted.

- **Gadget scripts (SB-01).** Objects driven by a "controller" script, such as the moving archery targets, now know which scene and group they belong to, so their scripts can break, open or change things again. After the script runs, the server puts back whatever was set before, so scripts that run inside other scripts are not disturbed. Two helper functions that used to crash when nothing was set now simply report "nothing set".
- **Trees (SB-02).** The typo in the tree script is fixed by a small repair script in the ProLinux repo, `bin/fix-resources.py`. It changes `length` to `count`, does nothing if the fix is already there, and stops with an error if the file has changed upstream. The resources repo itself is not edited. Trees need this fix and the SB-01 fix together.
- **Wish banners (SB-06).** The server now remembers which banners it last showed you. If the banners rotate while the wish screen is open and you then wish, that wish is cancelled, nothing is spent, and a chat message tells you to reopen the wish screen. This happens only once per change; if you wish again anyway, it uses the new banner. Banners whose content did not change, like the standard banner, are not affected. The banner command works as before.
- **Database saves (SB-07).** Saves of the same thing now happen strictly one after another, so they can no longer collide. Different things still save in parallel. Failed saves are now written to the server log instead of disappearing. Deleting an item, mail, quest or friendship waits for that object's pending saves. On shutdown, the server waits up to 10 more seconds for queued saves.
- **Stopping the server (SB-08).** `Server.sh stop` now asks the server to stop and waits for it to finish saving, for up to a minute, before it stops the database. This applies to both the local copy and the ProLinux copy. The launcher already did this in the right order.
- **Co-op and empty scenes (SB-11).** Places that assumed there is always a first player in the scene now check first. The "monster summoned" notice now goes to everyone in the scene, not only to the first player.
- **Language warning (SB-15).** This is not a code bug. The config says just "en" with no country. Fix it in the config by setting the language to `en_US`.
- **Talk log noise (SB-19).** The NPC conversation trace lines moved from warning level to debug level. Real problems are still logged as warnings.
- **Shared puzzle scripts (SB-03).** No code change. Setting `fastRequire` to false looks safe; see the recommendation below.
- **Not done:** SB-04, SB-05, SB-09, SB-10 and SB-12 need the 7.0 message numbers, so they stay open.

**SB-03 recommendation:** try `fastRequire: false`, test one shared-script puzzle (the Sea Lamp parkour console in group 133001080), and keep it if nothing new shows up in the log.

- Every one of the 5,062 `require` lines uses the plain form the inliner expects. All 356 shared scripts it names exist, none of them has a top-level `return`, and the most local variables in one combined file is 84 (Lua allows 200).
- Server start-up time does not change, because groups are compiled when a scene area is first loaded, not at start-up.
- The cost is a bit more compile work: each group that uses a shared script compiles its own copy of it, about 8 KB of Lua for a typical group and 178 KB at most. You may notice a small hitch the first time you enter an area. Scene grids are already cached on disk, so you won't notice it on scenes you have visited before.
- After switching, watch for `Loading script ... failed` or `Could not find script at path Common/...` in the log.

---

## Summary table

| ID | Title | Severity | Confidence | Needs missing protos? | Status |
|----|-------|----------|------------|-----------------------|--------|
| SB-01 | Gadget "controller" scripts can't touch the world (moving targets, trees, etc.) | blocks progress | High | No | Fixed in source |
| SB-02 | `tree.lua` typo: hitting trees never drops wood | annoying | High | No | Fix script (fix-resources.py) |
| SB-03 | Shared Lua scripts can't see a group's `defs` with `fastRequire=true` | blocks progress (some puzzles/events) | Medium | No | Open: config test (fastRequire false) |
| SB-04 | Wish "History" and "Details" buttons do nothing (URLs never sent) | annoying | High (cause), Medium (fix) | Field numbers need checking | Open: needs protos |
| SB-05 | Epitomized Path choice / Fate Points not shown on the wish screen | annoying | Medium | Field numbers need checking | Open: needs protos |
| SB-06 | Banner rotation reuses banner IDs, so a pull during a swap can hit a different banner | annoying | Medium (not observed) | No | Fixed in source |
| SB-07 | Database saves race each other; some saves are silently lost | annoying | High (mechanism), Medium (impact) | No | Fixed in source |
| SB-08 | `Server.sh stop` shuts MongoDB down before the server has finished saving | annoying | Medium-High | No | Fixed (Server.sh, both copies) |
| SB-09 | "Unfreeze domain entrance" message is never sent | blocks progress (some domain entrances) | Medium | Yes (no 7.0 opcode) | Open: needs protos |
| SB-10 | Hexenzirkel team-bonus message is never sent | cosmetic | Low-Medium | Yes (no 7.0 opcode) | Open: needs protos |
| SB-11 | Several systems assume only one player is in the scene (co-op risks) | annoying | Medium (not observed) | No | Fixed in source |
| SB-12 | Nine more unknown client opcodes beyond the Miliastra ones | annoying | Low (impact), High (unhandled) | Yes | Open: needs protos |
| SB-13 | Client exceptions while handling server packets, plus ability desync reports | annoying | Low | Probably | Open |
| SB-14 | One corrupt-looking packet on every login | cosmetic | Medium | No | Open |
| SB-15 | "Failed to load language file: en-.json" on every start | cosmetic | High | No | Config fix (config_set) |
| SB-16 | `/html/handbook.html` missing, so the web handbook is empty | cosmetic | High | No | Open |
| SB-17 | Seven missing group scripts, so a few enemies can't be tracked in the handbook | cosmetic | High | No | Open |
| SB-18 | Unimplemented script calls: cutscene camera pans skipped, log spam | annoying | High | No | Open |
| SB-19 | Leftover debug logging at WARN level in TalkManager | cosmetic | High | No | Fixed in source |
| SB-20 | Java 25 and MongoDB startup warnings | cosmetic | High | No | Open |
| SB-21 | Unhandled combat entry types are logged as noise (they are still forwarded) | cosmetic | High | No | Open |
| SB-22 | Logging in while the server is still starting wiped all of that player's quests | data loss | High (seen live) | No | Fixed in source |
| SB-23 | Red glow on Mondstadt's Statues of the Seven, statue can't be used | blocks progress | High (tested live) | No | Fixed (fix-resources.py) |
| SB-24 | "Object reference not set" popup about a second after entering the world | annoying | Medium | Yes | Open |
| SB-25 | Story quests can add characters past 4 party members | annoying | High (seen live) | No | Open |
| SB-26 | "The given key '3' was not present" popup (at login, and at a Statue of the Seven) | annoying | Medium | Yes | Open |
| SB-27 | Control type (keyboard / gamepad) is not remembered between logins | annoying | High | No | Client setting (auto-switch) |
| SB-28 | Collected Oculi come back after a relog (one-off pickups respawn) | annoying | High (seen live) | No | Fixed in source |
| SB-29 | "Internal Server Error" toast when the server refuses a client SetOpenStateReq | annoying | Medium | No | Logging added |
| SB-30 | `ArgumentNullException` popup on the Artifacts/Gadgets tab, then broken input | blocks progress | High (tested live) | No | Fixed (CmdId 25355 at login) |
| SB-31 | Player saves fail with ConcurrentModificationException (lost saves) | data loss | High (friend's log) | No | Fixed in source |
| SB-32 | Locked door "Unlock" prompt does nothing, no feedback | blocks progress | Medium | No | Logging added |
| SB-33 | Destroying weapons/artifacts does nothing (7.0 layout of DestroyMaterialReq) | blocks progress | High (tested live) | No | Fixed |
| SB-34 | Radiant Spincrystals stay on the ground after pickup | annoying | High | No | Fixed in source |
| SB-35 | Pickups from chests / plants feel slow | annoying | Low | ? | Open |
| SB-37 | Shop items never show "Sold Out" (limit itself is enforced) | cosmetic | Medium | Yes | Open |
| SB-38 | Opening the alchemy (crafting) table freezes all input (same as the Miliastra outfit screen) | blocks progress | High (seen live) | Yes | Open |
| SB-39 | Forge queue never loads (ForgeGetQueueDataReq had no 7.0 CmdId) | blocks progress | High (tested live) | No | Fixed (21098) |
| SB-40 | Forge: no "obtained" popup, Claim All does nothing | annoying | High (seen live) | No | Fixed in source (25566) |
| SB-41 | Bag shows "Inventory capacity N/0" (per-store limits not sent) | cosmetic | High (tested live) | No | Fixed |
| SB-42 | One failing logout step skipped the logout save | data loss | High (seen live) | No | Fixed in source |

**Already fixed** (for completeness):

- Region NPE on login (`os_usa` region name).
- Pickup / gather / interact replies (`GadgetInteractRsp`).
- Miliastra open state 6101.
- Shop-batch and beyond-social opcode rebinds.
- Account `autoCreate` default.
- Account-create password message.

**Known, still open** (not repeated below):

- The Miliastra Wonderland outfit screen locks (opcodes 9491/22759/8997/28423).
- Requests without replies: `AvatarChangeAnimHashReq`, `SceneAvatarStaminaStepReq`, `SeeMonsterReq`, `GetPlayerMutelistReq`, `ReadPrivateChatReq` and `AnecdoteGetDataReq`. There are no proto classes for their replies.
- A client-side NullReferenceException in `SECTR_VirtualPatternObj` at world load.

**Checked and found clean:**

- **"Error while handling packet":** in all logs this appeared only twice, both for the known region NPE (PlayerLoginReq, Nov 17 at 02:19 and 02:26).
- **Unanswered requests:** no new ones beyond the known list. Three looked unanswered at first (`GetRegionSearchReq`, `GetPlayerHomeCompInfoReq`, `GetFurnitureCurModuleArrangeCountReq`), but no Rsp opcode exists for any of them. They are answered with a Notify by design.
- **Underscore names:** names like `_GetWidgetQuickSlotListReq` and `_UiSettingInputTypeNotify` in the log are only display-name collisions. There are 13 opcode numbers with two names in `PacketOpcodes.java`, and none of them is bound by two handlers. The replies are sent.

---

## Details

### SB-01 — Gadget controller scripts can't touch the world
**What you see:** some objects that should react when you hit them do nothing. In the logs this shows up with the moving archery targets: you shoot the target, it doesn't break, and the puzzle can't be finished. Any object whose behaviour comes from a "controller" script and needs to change something else in the world is affected.

**Status:** Fixed in source. Controller scripts now get the gadget's scene and group, and the earlier context is put back afterwards. Needs a server rebuild.

- **Severity:** blocks progress (individual puzzles). **Confidence:** High. **Protos:** not needed.
- **Evidence:** `logs/server.log`, Nov 17 20:25:49, gadget 70380002 (`SceneObj_Gear_Platform_MovingTarget`, controller `Scripts/Gadget/Gear_MovingTarget.lua`).
  ```
  [LUA] call function failed in gadget 70380002 with OnBeHurt 1 0,true
  LuaError: script:7 vm error: java.lang.NullPointerException: Cannot invoke
  "SceneScriptManager.getScene()" because the return value of "ScriptLib.getSceneScriptManager()" is null
    at EntityController.callControllerScriptFunc(EntityController.java:85)
    at EntityController.onBeHurt(EntityController.java:23) ... Scene.handleAttack(Scene.java:985)
  ```
  Line 7 of that script is `ScriptLib.KillEntityByConfigId(...)`.
- **Cause:**
  - `scripts/data/controller/EntityController.java:79` (`callControllerScriptFunc`) only calls `setCurrentEntity(entity)`. It never sets the scene script manager or the current group on the ScriptLib thread-locals, and it never clears anything afterwards.
  - Most ScriptLib functions use those values. `getSceneScriptManager()` is used 95 times in `ScriptLib.java` and `currentGroup.get()` about 23 times; examples are `KillEntityByConfigId` at `ScriptLib.java:917` and `SetGadgetStateByConfigId` at `:1163`.
  - A second problem: `ScriptLib.getCurrentGroup()` (`ScriptLib.java:97`) and `getCurrentEntity()` (`:113`) use `Optional.of(...)`, which throws on null. So guards like `if (currentGroup.isEmpty())` at `ScriptLib.java:1764` can never work; they throw first.
  - The thread-locals are also not cleaned up everywhere. `ActionServerLuaCall.java:25-26` sets the scene manager and the current entity and never removes them. So a controller running on a logic thread that last ran an ability Lua call would act on that old, possibly wrong, scene instead of failing. That matters for co-op or multiple scenes.
- **Scope:** 115 of the 117 gadget controller scripts define `OnBeHurt`, `OnDie`, `OnTimer` or `OnClientExecuteReq`. About 24 of them call scene or group functions (`SetGadgetStateByConfigId`, `KillEntityByConfigId`, group variables, `CreateGadget`, and so on), so all of those will fail the same way.
- **Fix (small, about 20 lines):**
  - In `EntityController.callControllerScriptFunc`, set the scene's script manager (`entity.getScene().getScriptManager()`; this is the Lombok getter on `Scene.java:83`) and the group (`scriptManager.getGroupById(entity.getGroupId())`) before calling.
  - Clear all three thread-locals in a `finally` block.
  - Do the same clean-up in `ActionServerLuaCall`.
  - Change `Optional.of` to `Optional.ofNullable` in `getCurrentGroup` and `getCurrentEntity`.

### SB-02 — Trees never drop wood when hit
**What you see:** hitting or attacking a tree to knock wood or fruit off does nothing.

**Status:** Fix script. `bin/fix-resources.py` in the ProLinux repo changes `length` to `count`; the resources repo itself is not edited.

- **Severity:** annoying (you can still gather wood in other ways). **Confidence:** High. **Protos:** not needed.
- **Evidence:** `logs/server.log`, Nov 17 23:48:11, 2 times, gadget 70290001 (`SceneObj_Environment_WoodenMaterial_AppleTree`):
  ```
  [LUA] call function failed in gadget 70290001 with OnBeHurt 8 0,true
  LuaError: script:5 attempt to compare nil with number
  ```
- **Cause:** a typo in the data script `resources/Scripts/Gadget/tree.lua`. It sets `local count = #configIds` and then tests `if length > 0`, and `length` is never defined.
- **Fix:**
  - Change `length` to `count`. This is a one-word data edit.
  - **It is not enough on its own.** The next line calls `SetGadgetStateByConfigId`, which hits SB-01. Both bugs need fixing before trees work.

### SB-03 — Shared Lua scripts can't see a group's `defs` (`fastRequire`)
**What you see:** some puzzles, event consoles and challenges whose logic comes from a shared script never start or never finish. In the logs, the 3.4 "Sea Lamp parkour" console never gets its start option.

**Status:** Open. No code change; try `fastRequire: false` (see the recommendation in "Changes made").

- **Severity:** blocks progress (for the affected puzzles or events). **Confidence:** Medium. The mechanism is confirmed for one group; how widespread it is has not been observed.
- **Evidence:** `logs/server.log`, Nov 17 23:37:25 and 23:38:34, 2 times:
  ```
  [LUA] call trigger failed in group 133001080 with action_gadget_create,...
  LuaError: script:115 attempt to index ? (a nil value)   stack: script:115: in function <script:113>
  ```
  - Group `Scene/3/scene3_group133001080.lua` declares `local defs = ...` and ends with `require "V3_4/Activity_SeaLampParkour"`.
  - In `Common/V3_4/Activity_SeaLampParkour.lua`, `action_gadget_create` starts at line 113, and line 115 is `if defs.starter_gadget ~= evt.param1`.
  - So the shared script was compiled as its own chunk, and `defs` (a `local` in the group file) is invisible to it, so it is nil.
- **Cause:**
  - `config.json` has `"fastRequire": true`. With that setting, `ScriptLoader.getScript` compiles the group file directly and `require` runs the shared file later as a separate chunk in the same globals (`ScriptLoader.java:134-155`), so a group's chunk-local variables are not visible.
  - With `fastRequire=false`, the loader pastes the shared script into the group's source (`ScriptLoader.java:253-275`), and the locals become visible.
  - About 2,225 group files combine `local defs` with a `require`, and 176 shared scripts read `defs.`. That is why this could affect many puzzles; most just weren't triggered in the logged sessions.
- **Fix:**
  - Try setting `"fastRequire": false` in `server/config.json` and restart. This is a config change only, with no rebuild. Expect slightly slower and more memory-hungry group loading.
  - Then re-test a puzzle that uses a shared script.
  - Is the switch safe? All 4,555 group `require` lines use the exact `require "X"` form the inliner expects, and no `Scripts/Common` file has its own `require`, so the inliner should handle everything. It still skips a missing file without logging, so test before keeping the change.
  - 2,225 is an upper bound. Only 2 such errors were seen over hours of play.
  - The code fix, if wanted, is to make `require` evaluate in the group's own scope. That is harder, so prefer the config switch.

### SB-04 — Wish "History" and "Details" buttons do nothing
**What you see:** on the wish (gacha) screen, pressing the history or details buttons does nothing; the web page never opens.

**Status:** Open. Needs the 7.0 proto field numbers.

- **Severity:** annoying. **Confidence:** High that the cause is right. Medium for the fix, because the proto field numbers are unverified. **Protos:** the needed fields exist in the generated proto, but their 7.0 wire numbers should be checked.
- **Evidence:**
  - The client reported 2 errors after button presses on the wish screen, during the `GetGachaInfoReq` traffic, Nov 18 00:09:
    ```
    UriFormatException: Invalid URI: The format of the URI could not be determined.
      at MiHoYo.SDK.MiHoYoSDKWebView.Load(String url) ... UnityEngine.UI.Button.Press()
    ```
  - `game/gacha/GachaBanner.java:195-216` builds the `record` and `details` URLs but never puts them in the message. `setGachaRecordUrl`, `setGachaProbUrl` and the `...Oversea` variants are never called anywhere in `src/main/java` (the same is true upstream). So the client receives an empty URL.
- **Fix (small):**
  - Add `.setGachaRecordUrl(record).setGachaProbUrl(details)`, and the oversea versions (fields 759/1263), since the global client probably reads those.
  - First, check against a 7.0 proto dump that fields 10/12/759/1263 really are the URL strings. A wrong field number could break the whole wish screen.
  - The pages behind those URLs exist: the `/gacha` and `/gacha/details` routes are in `GachaHandler.java:159-160`, and their templates `defaults/data/gacha/records.html` and `details.html` are inside the jar.
  - The in-game web view may not render under Wine at all. Test on this machine before relying on the fix.

### SB-05 — Epitomized Path (weapon banner) choice not shown
**What you see:** on the weapon banner, the weapon you picked with Epitomized Path and your Fate Point count are not shown when you reopen the wish screen.

**Status:** Open. Needs the 7.0 proto field numbers.

- **Severity:** annoying. **Confidence:** Medium. **Protos:** the fields exist, but their numbers are unverified.
- **Evidence:**
  - `GachaBanner.java:245-248`: when the banner has Epitomized Path, the code only re-sets `leftGachaTimes`, with the comment "GachaInfo in 7.0 has no wish_* fields under any recoverable name".
  - The generated `GachaInfoOuterClass` does have `wish_item_id` (2006), `wish_progress` (1671) and `wish_max_progress` (1366).
  - Upstream Grasscutter fills those three fields. The pull reply (`PacketDoGachaRsp.java:41`) and the choice reply (`PacketGachaWishRsp`) do send them.
- **Fix:** fill the three fields from `player.getGachaInfo().getBannerInfo(this)`, after checking the field numbers against a 7.0 dump. About 5 lines.

### SB-06 — Banner rotation reuses banner IDs
**What you see:** if the rotating banners switch while the wish screen is open (every 5 minutes), your pull can land on the new banner's featured character, not the one you were looking at.

**Status:** Fixed in source. The first pull on a banner that changed since the wish screen was opened is refused (retcode 1403, plus a chat message), and nothing is spent.

- **Severity:** annoying. **Confidence:** Medium. This comes from reading the code and data; it has not been observed in the logs. **Protos:** not needed.
- **Evidence:**
  - Rotation is on: "found 92 banner set(s) in data/Banners, 300 second(s) each".
  - 39 of the first 40 banner files sampled reuse `scheduleId` values 1/2/3/4/803.
  - `GachaSystem.doPulls` (`GachaSystem.java:596`) looks the banner up by `scheduleId` only. After a swap, the same ID points to a different banner, and nothing checks it against what the client was shown.
- **Fix:**
  - Give each banner set its own scheduleIds, for example `frameIndex*100 + n`, at load time.
  - Or refuse a pull with a stale `scheduleId` by checking `gachaType` or the banner's begin and end time.
  - Small.

### SB-07 — Database saves race each other, so some saves are silently lost
**What you see:** usually nothing. Occasionally, something you just did (a puzzle or chest state, quest progress, a new character or item) may not be saved and could come back after a restart.

**Status:** Fixed in source. Saves of the same object now run one after another, and failed saves are logged.

- **Severity:** annoying (it can lose progress). **Confidence:** High that saves fail. Medium for what the player actually notices.
- **Evidence:** `logs/mongod.log*` contains 92 `"Plan executor error" ... E11000 duplicate key` failures on save (update/upsert):

  | Collection | Count | First seen | Last seen |
  |------------|------:|------------|-----------|
  | group_instances | 78 | Nov 17 02:37 | Nov 17 23:38 |
  | quests | 6 | Nov 17 02:36 | Nov 17 20:17 |
  | avatars | 4 | Nov 17 22:36 | Nov 17 22:40 |
  | items | 2 | Nov 17 22:00 | Nov 17 22:38 |
  | accounts | 2 | Nov 17 02:18 | Nov 17 02:48 |

  None of them appear in `server.log`.
- **Cause:**
  - `database/DatabaseHelper.java:33` runs all saves (`saveGameAsync` and `saveAccountAsync`) on a pool of 6 threads, with no ordering per object.
  - When two saves of the same new document run at once, MongoDB rejects the second upsert.
  - Since `submit()` discards the returned Future, the exception is never logged and that save is simply lost.
  - The same design can also write an older snapshot after a newer one (inference, medium).
  - `SceneGroupInstance.save()` (`game/world/SceneGroupInstance.java:63`) saves on every group register and unregister, which explains why `group_instances` dominates.
- **Fix:**
  - Use a single-thread executor, or a per-object serial queue.
  - Log failures, for example by wrapping the task in try/catch with a logger.
  - Small to medium effort.

### SB-08 — Stopping the server can lose the last bit of progress
**What you see:** after `Server.sh stop` (or anything that uses it) while you're logged in, your most recent progress may be missing next time.

**Status:** Fixed in both copies of `Server.sh`. The launcher already stopped things in the right order.

- **Severity:** annoying (it can lose progress). **Confidence:** Medium-High. **Protos:** not needed.
- **Evidence:**
  - Both logged stops end with `Exception in monitor thread while connecting to server 127.0.0.1:27018 ... MongoNodeIsRecoveringException ... InterruptedAtShutdown` (Nov 17 23:32:27 and Nov 18 03:17:18). That means the Java server was still running when MongoDB shut down.
  - `Server.sh stop()` (lines 60-71) sends `kill` to the Java process and then immediately runs `mongod --shutdown`, without waiting.
  - Meanwhile, the server's shutdown hook (`Grasscutter.onShutdown` → `GameServer.onServerShutdown`, `GameServer.java:399-413`) logs players out, saves worlds, sleeps 1 second, and then waits up to 5 seconds for the database thread pool.
  - No periodic autosave turned up in a search of the source, so saving on logout and shutdown is what keeps your progress.
- **Fix:** in `Server.sh stop()`, wait for the Java PID to exit (for example `while kill -0 $pid; do sleep 0.5; done`, with a timeout of about 15 seconds) before stopping mongod. This is a shell-only change. Check what the launcher does too.

### SB-09 — "Unfreeze domain entrance" message is never sent
**What you see:** some domain entrances that should unlock after you finish a local puzzle or quest step may stay greyed out or locked on the map.

**Status:** Open. Needs the 7.0 opcode.

- **Severity:** blocks progress (for the specific group-limited domains). **Confidence:** Medium. The message is definitely not sent; the visible effect has not been seen in-game. **Protos:** yes. 7.0 has no known CmdId for `UnfreezeGroupLimitNotify`.
- **Evidence:**
  - `PacketUnfreezeGroupLimitNotify has no 7.0 CmdId, so it is not being sent. opcode=-48`: 5 times in the old log, and also in the current launcher log (03:40:13).
  - It is sent from `Player.unfreezeUnlockedScenePoints` (`Player.java:1667`) on login or scene entry, and from `ScriptLib.UnfreezeGroupLimit` (`ScriptLib.java:1540`, `:1577`).
- **Fix:** find the 7.0 opcode and field numbers (needs a proto or opcode dump). Once known, it's a one-line opcode change plus a field check.
- **Side note (co-op):** `ScriptLib.java:1540` sends only to `getPlayers().get(0)` and throws if the scene is empty. See SB-11.

### SB-10 — Hexenzirkel team-bonus message is never sent
**What you see:** possibly nothing, or the Hexenzirkel (witch) team bonus indicator isn't shown or updated when you change your team.

**Status:** Open. Needs the 7.0 opcode.

- **Severity:** cosmetic. **Confidence:** Low-Medium on what you actually see. **Protos:** yes (no 7.0 CmdId).
- **Evidence:**
  - `PacketTeamHexenzirkelChangeNotify has no 7.0 CmdId, so it is not being sent. opcode=-4`: 5 times in the old log, and in the current log (03:40:11).
  - It is sent from `TeamManager.java:386`, right after `SGV_HexenzirkelLevel`, which does go out.
  - The packet body itself is hand-encoded with guessed field numbers (`PacketTeamHexenzirkelChangeNotify.java:16-18`).
- **Fix:** needs the 7.0 opcode and fields. Until then this is harmless, because the server global value is sent.

### SB-11 — Some systems assume only one player is in the scene (co-op)
**What you see in co-op:** guests may not see a monster's summons linked correctly; Spiral Abyss and challenge logic follows only the host; and in a rare case, a monster spawning in an empty scene could throw an error.

**Status:** Fixed in source. Empty-scene guards added, and the summon notice now goes to everyone in the scene.

- **Severity:** annoying (one edge case can throw an error). **Confidence:** Medium. This comes from reading the code; it was not observed, because no co-op sessions are in the logs. **Protos:** not needed.
- **Places that use `scene.getPlayers().get(0)`:**
  - `game/ability/actions/ActionSummon.java:53`: `MonsterSummonTagNotify` goes to the first player only.
  - `game/entity/EntityMonster.java:453`: Abyss HP scaling reads the first player's tower manager. Called while a monster is being created, it throws `IndexOutOfBoundsException` if the scene has no players (for example during unload or a group refresh as the last player leaves).
  - `game/dungeons/challenge/WorldChallenge.java:93`, `game/dungeons/DungeonManager.java:101` and `:397`: tower start and end use the first player only.
  - `scripts/ScriptLib.java:1540`: `UnfreezeGroupLimit` (see SB-09).
- **Fix:**
  - Broadcast to the scene (`scene.broadcastPacket`), or use the world host.
  - Guard against an empty player list.
  - Small for each place.

### SB-12 — Nine more unknown client opcodes
**What you see:** unknown. The game sends these and the server ignores them. A few of them may be requests that are waiting for a reply.

**Status:** Open. Needs the 7.0 opcodes.

- **Severity:** annoying (best guess). **Confidence:** High that they are unhandled; Low on the impact. **Protos:** yes.
- **Evidence:** `RECV: UNKNOWN (n)` counts from the full debug session, excluding the known Miliastra 9491/22759/8997/28423:

  | Opcode | Count | When it appears |
  |--------|------:|-----------------|
  | 26587 | 12 | Right before `ClientAbilityInitFinishNotify`; also next to `DoGachaReq` |
  | 21870 | 9 | Same burst as 26587 (after world or avatar load) |
  | 2819 | 6 | At login, after `PullRecentChatRsp` |
  | 26114 | 6 | In a combat burst (Nov 17 23:47), right after 25798 |
  | 25248 | 2 | At login, after `TowerAllDataRsp` |
  | 26079 | 2 | At login, after `TowerAllDataRsp` |
  | 24410 | 2 | At login, after `GetMapAreaRsp` |
  | 9980 | 2 | In combat |
  | 25798 | 1 | In combat, before 26114 |

  Notify-like bursts (26587/21870/26114) are probably harmless. One-shot login requests (2819, 25248, 26079, 24410) are the likeliest to be requests the client waits on.
- **Fix:** identify them with a 7.0 opcode dump and add handlers or empty replies. Effort depends on the protos.

### SB-13 — Client errors while processing server packets, and ability desync
**What you see:** usually nothing obvious. It may cause odd character ability behaviour, for example passive effects or buffs not showing, or a brief hitch.

**Status:** Open.

- **Severity:** annoying. **Confidence:** Low; the exact packet is not identified. **Protos:** probably needed.
- **Evidence:** these are client crash or error reports that the client uploaded to the server (in `server.log`, under `Body:`):
  - `KeyNotFoundException: The given key '3' was not present in the dictionary`: 4 times, twice per login (22:29 and 23:36).
  - `ArgumentOutOfRangeException ... Parameter name: index`: 2 times.
  - Both errors happen inside the client's packet-dispatch stack, so a server packet carries an index or key the client doesn't have.
  - `[AbilityInstErrorFalse]`: 136 times, for avatars 10000037/34/23/32 and others. `[AbilityInstErrorTrue]`: 4 times. `[ABILITY HASH] can't find str from hash`: 20 times (3569351747, 2926583487, 1756759334). This means the server is sending ability names or hashes the 7.0 client doesn't know.
- **Fix:**
  - Capture the packets around one login and diff the ability entries against the 7.0 client's config.
  - Look for stale ability names in `resources/BinOutput`, or an ability-index desync in `AbilityManager`.
  - Effort is unknown.

### SB-14 — One corrupt-looking packet on every login
**What you see:** nothing; the client recovers.

**Status:** Open.

- **Severity:** cosmetic. **Confidence:** Medium.
- **Evidence:** the client reports `udpPacket.deserialize error. status:PACKET_HEAD_MAGIC_ERROR, CmdID:0, scene:0` once per login (Nov 17 22:29:22 and 23:36:27), right around `PlayerLoginRsp`.
- **Cause and fix:** most likely one packet is encrypted with the old key just as the session key switches over. Grasscutter has done this for a long time. Fixing it is low priority, and the effort is unknown.

### SB-15 — "Failed to load language file: en-.json"
**What you see:** a warning on every start. The server falls back to English, so nothing breaks.

**Status:** Config fix. Not a code bug; set the language to `en_US` with config_set.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:** about 11 times in the old log, and 2 times in the current log.
- **Cause:** `config.json` has `"language": "en"`, with no country. `Utils.java:300` builds `language-country`, which gives `en-`.
- **Fix:** set `"language": "en_US"` in `config.json`. Config only.

### SB-16 — Handbook page missing
**What you see:** the server's web handbook page is empty. This also shows on the Windows user's server.

**Status:** Open.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:** the page is `/documentation/handbook`. `Failed to read resource: /html/handbook.html` appears on every start (10 times in the old log, 2 in the current log, 2 in the Windows log). There is an NPE inside, at `FileUtils.readResource` (`FileUtils.java:291`) ← `HandbookHandler.java:28`.
- **Cause:** only `src/main/resources/html/handbook_auth.html` exists. `handbook.html` is produced by the separate handbook web build, which was not run when the jar was built.
- **Fix:** build the handbook into the jar, or ignore it. Also, `HandbookHandler` should check for null instead of relying on the caught NPE. Effort: small.

### SB-17 — Seven missing group scripts
**What you see:** in the Adventurer Handbook's enemy list, "Navigate" or tracking doesn't work for a few enemies.

**Status:** Open.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:**
  - `Could not find script at path` for the following groups, printed together each time the handbook enemy list is opened (right before `GetInvestigationMonsterRsp`), and still in the current log:
    - `Scene/3/scene3_group133708120`
    - `Scene/3/scene3_group133706025`
    - `Scene/3/scene3_group133508471`
    - `Scene/3/scene3_group133316274`
    - `Scene/3/scene3_group133101465`
    - `Scene/51/scene51_group610305074`
    - `Scene/51/scene51_group610203029`
  - The files are indeed absent from `resources/Scripts/Scene`.
- **Fix:** add those group scripts from a newer resource dump, or skip them quietly. Data only.

### SB-18 — Unimplemented script functions
**Status:** Open.

**What you see:**

- Some quest cutscenes don't do their camera pan to the point of interest.
- The "fly in the wind" tutorial hint may not appear.
- The server log gets flooded during some content.

- **Severity:** annoying. **Confidence:** High.
- **Evidence:**

  | Message | Count | Note |
  |---------|------:|------|
  | `Call unimplemented ClearPlayerEyePoint` | 59 | All between 22:54:58 and 22:57:16 |
  | `Call unimplemented MarkPlayerAction` | 10 | |
  | `Call unimplemented BeginCameraSceneLook` | 4 | The skipped camera pans |
  | `Call unchecked ShowClientGuide` | 1 | The "fly in the wind" hint |
  | `Call improperly implemented RefreshGroup` | 6 | Groups 220020001, 220009007, 133003447, 133003184 |
  | `Group 133001225 suite 1 not found` | 1 | |
  | `failed to create entity with group 133003090 and config 472` | 1 | |
  | `trying to cancel a timer that's not active` | about 30 | Harmless |

- **Fix:**
  - `BeginCameraSceneLook` needs `BeginCameraSceneLookNotify`, which may need its proto.
  - Move the "unimplemented" messages to DEBUG level so they stop flooding.
  - Effort: trivial for the log level; small to medium for the camera.

### SB-19 — Debug logging left on in TalkManager
**What you see:** nothing in the game. Every NPC conversation prints 4-5 WARN lines to the server console.

**Status:** Fixed in source. The trace lines are now DEBUG; real failures stay WARN.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:**
  - `game/talk/TalkManager.java:40-110` logs `triggerTalkAction`, `talkData`, `npc entity lookup` and `finishExec` at WARN level. The old log has 28, 26, 28 and 48 of these lines.
  - The many `finishExec ... TALK_EXEC_NONE ... params=[, , ]` lines are **not** lost actions. Talks 35404, 31141 and 35216 really do have empty exec entries in `TalkExcelConfigData.json`.
  - `entityClass=null` means the NPC is client-side only. That is normal, and the talk still proceeds.
- **Fix:** change these to `debug`. Trivial.

### SB-20 — Java 25 and MongoDB startup warnings
**What you see:** a block of warnings at startup. Nothing is broken today.

**Status:** Open.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:**
  - Every start prints `sun.misc.Unsafe::objectFieldOffset will be removed` (Netty), `System::load called by com.sun.jna.Native ... Restricted methods will be blocked in a future release`, and `Unable to create a system terminal, creating a dumb terminal`. This happens on the Windows user's machine too.
  - MongoDB warns about the following:
    - Access control is not enabled. That's fine, because it's bound to 127.0.0.1.
    - The `glibc rseq` / tcmalloc performance setting (suggests `GLIBC_TUNABLES=glibc.pthread.rseq=0`).
    - The swappiness and THP sysfs settings.
    - A low open-file soft limit.
  - One `Detected unclean shutdown`, Nov 17 03:54. See SB-08.
- **Fix:**
  - Add `--enable-native-access=ALL-UNNAMED` to the java command line. A future Java release may otherwise *block* JNA, which the console uses.
  - Optionally set `GLIBC_TUNABLES=glibc.pthread.rseq=0` for mongod.

### SB-21 — Unhandled combat entry types are only log noise
**What you see:** nothing. The server log fills up with "UnhandledCombatType" debug lines during fights.

**Status:** Open.

- **Severity:** cosmetic. **Confidence:** High.
- **Evidence:**
  - About 900 `UnhandledCombatType` DEBUG lines in the debug session: SPECIAL_MOTION_INFO (19), STEER_MOTION_INFO (9), SET_ATTACK_TARGET (4), FACE_TO_DIR (3) and MONSTER_DO_BLINK (12).
  - `HandlerCombatInvocationsNotify.java:205-211`: unknown types still fall through to `getCombatInvokeHandler().addEntry(...)`, so they are still **forwarded to other players**. Co-op is not affected.
- **Fix:** lower the level or drop the message. Trivial.

---

### SB-22 — Logging in during server startup wiped the player's quests
**What you see:** after a server restart the game reconnects by itself, then either offers the
new-character opening or, on the next login, replays the intro (prologue) because every quest
record is gone. Characters, items, wishes, Adventure Rank and unlocked areas are kept.

**Status:** Fixed in source (2026-11-18 evening). Found live: the quest records of the test account
were lost and could not be restored (no backup held them).

- **Severity:** data loss. **Confidence:** High (log and database confirm it).
- **Cause, in two parts:**
  1. The game port is opened when `GameServer` is constructed, before `ResourceLoader.loadAll()`.
     A client that reconnects in those seconds (here at 21:25:17, "Done!" came at 21:25:23) logs in
     against half-loaded game data: every avatar is skipped as unknown, so the account looks new
     (`DoSetPlayerBornDataNotify`).
  2. `QuestManager.loadFromDatabase()` **deleted** every saved main quest whose quest data it could
     not find. With the quest data not loaded yet, that was all of them.
- **Fix:**
  1. `GameServer.ready` is set at the end of `start()`. `HandlerGetPlayerTokenReq` refuses logins
     until then ("Login refused: the server is still starting"), and the client just retries.
  2. The quest loader no longer deletes: a quest without quest data is skipped, logged, and kept in
     the database.
- **Launcher note:** "server up" is reported when the HTTP dispatch answers, about 10–20 s
  before the game server takes logins. Wait for `Done!` in the log.

---

### SB-23 — Red glow on the Statues of the Seven blocks them
**What you see:** a red glow rising from the Statue of the Seven at Windrise. Walking up to it shows
no prompt, so it can't be activated.

**Status:** Fixed (2026-11-18), tested live: with the group removed, the statue could be activated.

- **Cause:** group `133003791` in `scene3_block3003.lua` is always loaded. It holds three unnamed,
  interactable gadgets (70710332, 70710333, 70710334) placed exactly on three Mondstadt statues.
  They have no name in the text maps (probably leftovers of a time-limited event), and they sit on
  top of the statue.
- **Fix:** `bin/fix-resources.py` comments that group out of the block (SB-23 entry). It is a
  resource change only, and the client patch hashes are unchanged.

### SB-24 — "Object reference not set" popup after entering the world
**What you see:** an error box (`LMHMALEOFEB.NKIGNMOALCG … Object reference not set to an
instance of an object`) about a second after loading into the world. Confirm closes it, and the
game plays on.

**Status:** Open.

- It happens in the client's packet handling, while the server sends the login burst
  (SceneEntityAppearNotify ×~200, ServerGlobalValueChangeNotify, WorktopOptionNotify, …).
- It was seen once in ~23 logins on 2026-11-17, and on every login after the quest restore on
  2026-11-18. That points at an entity of the current quest state.
- **Next step:** log the entity ids of the login burst and compare a login that shows the popup
  with one that does not.

### SB-25 — Quests can push the party past four members
**What you see:** after quests 306/307 were finished with `quest finish`, Amber and Kaeya were
added to an already full team (6 members). Removing them while one of them was the active
character left the player unable to move until a relog.

**Status:** Open (the team was repaired with `team @UID remove 5-6` plus a relog).

- **Fix idea:** the quest exec that adds an avatar to the team should skip it (or replace the last
  slot) when the team is full. `team remove` should not remove the active character without
  switching away from it first.

---

### SB-26 — "The given key '3' was not present in the dictionary" popup
**What you see:** an error box with `KeyNotFoundException … KGCKOFPFBLA.ONHJPPLHOGA`. It usually
appears only in the client log, but on 2026-11-18 23:03 it popped up while standing at the Statue of
the Seven at (1929.7, 196.8, -1266.0), right after the statue's quest chain was rebuilt. Confirm
closes it, and the statue keeps working.

**Status:** Open. It was seen 8 times on 2026-11-17 too (before any quest repair), so the repair
did not cause it.

- It happens in the client's handling of a server packet (the same dispatcher as SB-24). Candidates
  are a per-scene or per-city map (key 3 = scene 3 or city 3) that the client expects the server
  to fill. Needs the 7.0 field names.

### SB-27 — Control type (keyboard / gamepad) is forgotten on every login
**What you see:** every login starts on keyboard + mouse, so you have to switch to Gamepad in
Settings again.

**Status:** Resolved on the client: turn on the input auto-switch option in Settings → Controls. The
client picks Keyboard at launch (it reports `UiSettingInputTypeNotify` field 9 = 1 on its own about
10 s after login; 1 = Keyboard, 2 = Gamepad) and never asks the server, so there is nothing for the
server to send back.

- The client does not store this setting locally (it is not in `GENERAL_DATA` in the registry). It
  reports it with `UiSettingInputTypeNotify` (4200), which `HandlerUiSettingInputTypeNotify`
  ignores, and the server never sends it back at login.
- **Fix:** store the value on the player and send it back in the login data. The 7.0 field that
  carries it is not known yet (the server's protos only have the `ClientInputType` enum).

### SB-28 — Collected Oculi come back after a relog
**What you see:** an Anemoculus picked up earlier is back on the next login, and it can be picked
up again (a duplicate item).

**Status:** Fixed in source (2026-11-18).

- The pickup is saved correctly (the group instance lists the config id as dead).
- `SceneScriptManager.getGadgetsInGroupSuite` only skipped a dead one-off gadget when it was also
  marked `persistent`. Oculi (and about 390 other one-off gather points in scene 3) have
  `isOneoff = true` and a `point_type` but no `persistent` flag, so they respawned on every group
  load.
- **Fix:** a dead one-off gadget with a `point_type` (a gather point) is not spawned again. Other
  one-off gadgets are unchanged (puzzle objects that are meant to reset).

### SB-29 — "Internal Server Error" after talking to Paimon
**What you see:** a red "Internal Server Error" at the top of the screen. Seen right after the
Paimon talk 30904 (which finishes quest 31101 and unlocks the Adventurers' Guild).

**Status:** Logging added (2026-11-18). The cause is not known yet.

- Note: the error **popups** (SB-24/26/30) appear because the server runs with `-debugall`, which
  sets `showexception` in the client custom config (`RegionHandler`, `GameConstants.DEBUG`).
  Without debug mode the same errors only go to the client log.
- The client sent `SetOpenStateReq`, and `PlayerProgressManager.setOpenStateFromClient` answered
  `RET_FAIL` (unknown open state, not client-settable, or conditions not met). The client shows
  that as "Internal Server Error".
- The refusal is now logged with the open state id and the reason, so the next one can be fixed
  directly.

### SB-30 — ArgumentNullException in the Artifacts tab
**What you see:** an error box (`ArgumentNullException … Dictionary..ctor … APINGPNFCFC.CIIHCJGBFCO`)
when you switch to the Artifacts tab and hover over an artifact (2026-11-18 23:31, a 1-star
Traveling Doctor's Pocket Watch marked "New").

**Status:** Fixed (2026-11-19), tested live. The bag only creates this dictionary when the client
receives CmdId **25355** (an item-data notify the server never sent). The server now sends an empty
25355 after `PlayerStoreNotify` at login, and the popup and the input lock-up are gone. The 3613 handler
(empty `TakeMaterialDeleteReturnRsp`) stays: it is correct, but it was not the cause.

- The client builds a dictionary from a null map inside a coroutine with a callback, so it was
  probably waiting for data that never came.
- At the same second the client sent the unknown opcodes **21870** and **26587** (SB-12), which go
  unanswered. These two are probably requests behind the avatar/artifact screens, not notifies.
- No HTTP request was made, so the web-based "Artifact Recommendations" is not the cause.
- **Fix:** needs the 7.0 names of 21870/26587, so the server can send the expected (even empty)
  response.

### SB-31 — Player saves fail with ConcurrentModificationException
**What you see:** nothing in the game. On a restart, recent progress can be missing. The server
log shows `[Database] Failed to write (save/delete) Player (id 10001)` with
`java.util.ConcurrentModificationException` in Morphia's `CollectionCodec.encode` (7 times in the
friend's log on 2026-11-19: at login, and when opening the wish screen).

**Status:** Fixed in source (2026-11-18).

- Saves are encoded on the save lanes while the game thread keeps changing the same `Player`, so a
  list changing mid-encode aborts that save. The race existed before SB-07; SB-07's error logging
  made it visible.
- **Fix:** `DatabaseHelper.queueSave` retries a save up to 5 times (25-125 ms back-off) on
  `ConcurrentModificationException` before it logs the failure.

### SB-32 — Locked door: "Unlock" does nothing
**What you see:** a door with an "Unlock" prompt and a key icon. Pressing it does nothing, with no
message about what is missing.

**Status:** Logging added (2026-11-18).

- The client sends `GadgetInteractReq` (11 times in a row in the log), but the server never answers.
  `EntityGadget.onInteract` silently returns when the gadget has no content handler or interaction
  is disabled.
- The ignored interaction is now logged with gadget id, config id, group and state, so the door can
  be identified and handled. Unhandled opcodes are now logged with a hex + wire-layout sample (max
  20 per opcode), as evidence for identifying 7.0 opcodes (SB-12).

### SB-33 — Destroying weapons does nothing
**What you see:** Destroy → Confirm on spare weapons. The game accepts it, but the weapons stay.
With a full weapon storage (2000), wishing is then blocked with no way out.

**Status:** Fixed (2026-11-19), tested live: 12 weapons destroyed in one request.

- The 7.0 client sends the list as field **11**, each entry as `{count = 2, guid = 14}`. Observed
  bytes: `5a 0a | 10 01 | 70 <guid varint>`, where the guid follows the server's `uid << 32 | n`
  scheme. The generated proto expects `{material_list = 3: guid = 6, count = 4}`, so the server
  parsed 0 items and still answered "done".
- **Fix:** `HandlerDestroyMaterialReq` reads the 7.0 layout when the generated one yields nothing.
  `destroyMaterial` treats a missing count on a weapon/artifact as 1, and logs every refused item
  (no such item / locked or equipped).
- Lesson for other handlers: 7.0 renumbered fields inside messages too, not only CmdIds.

### SB-34 — Radiant Spincrystals stay on the ground
**What you see:** a golden ring on the ground. Pressing pick-up does nothing, and it stays there.

**Status:** Fixed in source (2026-11-19).

- The spincrystal gadget (70217013, `SceneObj_Area_Common_Property_Ani_Prop_BGM_01`, type Chest) has a
  `chest_drop_id` of 2192xxxx. `DropSystem.handleChestDrop(int, …)` only looked in the excel drop
  table, where these ids do not exist, so it fell back to the legacy chest handlers. There was
  "Could not found the handler of this type of Chests …", and no `GadgetInteractRsp` was sent.
- The drops are in `resources/Server/DropTableExcelConfigData.json` (39 rows, e.g. 21920001 →
  item 141001 "Radiant Spincrystal 1", historyLimit 1).
- **Fix:** `handleChestDrop` falls back to the server drop table.

### SB-37 — Shop never shows "Sold Out"
Buying past a limit is refused correctly, but the shop UI never marks the item as sold out. This is
probably the bought count in a field the 7.0 client does not read (as with SB-33). It is cosmetic.

### SB-38 — Alchemy table freezes input
**What you see:** the Craft screen opens with every button prompt shown as "?", and no input
works. The game has to be force-closed. This is the same symptom as the Miliastra outfit screen.

**Status:** Open.

- The server answers both `NpcTalkReq` (2026-11-19 01:06:41/44). After that the client sends
  nothing at all (no known or unknown opcode), and its log shows no exception up to the force
  close.
- So the screen does not wait for a reply. It chokes on data it already has, most likely data
  sent at login whose 7.0 layout differs (as with SB-33). Needs the 7.0 shapes of the
  crafting/combine data.

### SB-39 / SB-40 — Forge
- Opening the forge sends an **empty** request, **21098**: only right after the forge talk 6141701,
  every time (3 times on 2026-11-19), never at login. `ForgeGetQueueDataReq` (empty; handler
  present, CmdId was `-77 // no 7.0 entry`) is now 21098. The queue loads and forging works (tested).
- "Claim All" sends an empty **25566** (4 presses, 4 packets). It is now `TakeAllForgeOutputReq`:
  it claims every finished queue and answers with an empty `_TakeAllForgeOutputRsp` (21083).
- Claimed items were added without an `ActionReason`, so there was no `ItemAddHintNotify` popup.
  They now use `ActionReason.ForgeOutput`.

### SB-41 — "Inventory capacity 81/0"
`StoreWeightLimitNotify` never set the unnamed 7.0 fields 2, 3 and 6 (the per-store count limits in
older protos). They are now set to the configured limits. Tested: the bag tabs show "/2000".

### SB-42 — Logout save skipped by an earlier failing step
`Player.onLogout` ran its steps in one try block, so an exception while leaving the world (seen
2026-11-19 01:54 after the jar was rebuilt under the running server) skipped `save()`. Each step
is now isolated and logged, and the saves always run.

### Repair note — quest records rebuilt after SB-22 (2026-11-18)
Quest progress was rebuilt with the console: `quest finish` for main quests 351–358, 360, 306 and
307, and sub-quests 30800/30801. `team remove 5-6` undid the SB-25 party overflow. Missing chain
469 (the first-Anemoculus quest, which the statue scripts check through 46901) was rebuilt with
`quest add 46904`, plus `quest finish 46902` (statue already at level 2). After that, the statue
prompt came back.

**Lesson:** after a quest repair, sweep the quest data for sub-quests whose accept conditions are
already met but which are missing. Some (like 46904) are only accepted on an event that never
fires again.

---

## Suggested order of work
1. **SB-01 and SB-02** together (ScriptLib context in `EntityController`, plus fix `tree.lua`). This needs a rebuild, and it unblocks puzzles.
2. **SB-03**: try `fastRequire: false`. This is config only, so test it first.
3. **SB-08**: change `Server.sh stop` to wait for Java. Shell only.
4. **SB-07**: serialize database saves and log failures.
5. **SB-04 and SB-05**: wish URLs and Epitomized fields, after checking the field numbers.
6. **SB-15 and SB-19**: trivial clean-ups (config `en_US`, log levels).
7. **SB-09, SB-10 and SB-12**: blocked on a 7.0 opcode and proto dump.

---

## In-game test — 2026-11-18, 06:51–06:57 (Linux, your account, server rebuilt with all fixes above)

**What was tested and how it went:**

| Check | Result |
|---|---|
| Server starts on the new build (jar with all fixes, tree.lua fix applied, language `en_US`) | ✅ Started cleanly; the `en-.json` language warning is gone |
| New console `help` | ✅ Grouped, aligned list, one line per command, no raw tabs |
| Log in (UID 10001) and enter the world | ✅ Your save loaded (Ganyu, Noelle, Xiangling, Bennett), "Welcome to LunaGC Renewed 7.0.0" in chat |
| Walking and attacking | ✅ Normal |
| Wish screen (F3) | ✅ Opens with 5 banners from the rotation |
| **SB-06 banner-rotation guard** — pressed *Wish ×1* on Chiori's banner right after the server rotated to Hu Tao's | ✅ **Pull refused** (`Refused pull by 10001 on scheduleId 4: the banners rotated since the wish screen was opened`), the screen refreshed to the new banner, and your Intertwined Fates stayed at 249 — nothing was spent |
| Server errors during the session | ✅ None besides the 7 known missing group scripts (SB-17) and the two known "no 7.0 CmdId" notices (SB-10) |

**Not tested in-game yet** (they need a specific spot in the world; I couldn't steer there reliably without seeing the screen live):
- SB-01 moving archery target / other gadget puzzles
- SB-02 hitting a tree for wood (the script fix itself was verified on the file)
- SB-03 `fastRequire: false` (Sea Lamp console) — still not switched on
- SB-07 save ordering under load and SB-08 the new `Server.sh stop` order with a player online

The game was closed afterwards (Wine processes stopped); the server is still running on the new build.
