# LunaGC-Renewed-ProLinux — changelog

What this fork fixes and adds on top of base LunaGC-Renewed, for a stable, Linux-friendly,
co-op-capable private server. (Server-side only; the client launcher lives in GI-PS-Launcher.)

## Co-op (play with friends)
- **Passcode co-op tunnel** — two people play together with nothing but a shared passcode: no
  port-forwarding, no relay account, no login, no installer. Each side runs one launcher.
- **Position & combat sync fixes** — avatars, movement and combat state stay in sync between the
  host and the joiner (fixed frozen/desynced avatars and a client-sequence race).
- **Friend-add / join flow** reliability fixes.

## Stability & resilience
- **Per-world tick isolation** — one world (or one player, or a scheduled task) throwing an error
  can no longer abort the whole server tick; the rest of the worlds keep running.
- **Health/status readout** — a `GET /api/status` endpoint reports uptime, CPU, memory, GC and
  background-queue depth, so you can see when the server is unwell.
- **Clean shutdown** — the server now finishes writing player data before the database is stopped.

## Data integrity (no more lost progress)
- Database saves no longer race each other and silently drop a write.
- Logging in while the server is still starting no longer wipes that player's quests.
- Player saves no longer fail intermittently under concurrent modification.
- A failing logout step no longer skips the final save.

## Gameplay fixes
- Hitting trees drops wood again; gadget "controller" scripts can affect the world again.
- Statues of the Seven usable again (fixed the stuck/red-glow statue).
- Collected Oculi stay collected across relogs.
- Story quests can no longer push a party past its member limit.
- Forge queue loads, shows its "obtained" popup, and "Claim All" works; alchemy opens correctly.
- Shops show "Sold Out" when an item is gone; inventory capacity shows correctly.
- Radiant Spincrystals are removed from the ground after pickup.

## Gacha / wishes
- **Banner rotation system** — drop per-version banner sets into a `data/Banners/` folder and the
  server rotates through the ones it can build, skipping any it can't. Fixes a rotation bug where a
  pull during a banner swap could hit the wrong banner.

## Quality of life & config
- Per-server **Quest Mode** toggle.
- Fixed the "Failed to load language file" warning on every start.
- Reduced start-up and in-play log noise (debug/warn spam, unhandled-type noise).
- Region / world-entry fix so "Begin" reliably lands you in the world.

## Notes
This fork tracks 40+ server issues in its internal tracker; the items above are the shipped,
player-facing fixes and features. Open items and in-progress work are tracked separately.
