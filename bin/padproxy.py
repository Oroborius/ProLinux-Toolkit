#!/usr/bin/env python3
"""padproxy — rate-limit a gamepad's analog reports for Genshin under Wine.

Genshin (Rewired) reads controllers through Windows Raw Input: every HID report becomes a
WM_INPUT message. Under Wine it drains only ~500 messages/s, so a 1000 Hz pad floods the queue
whenever a stick moves and the input lags by seconds ("queues up, then catches up").

This grabs the real pad (so nothing else sees its events), mirrors it as a virtual
"X-Box 360 pad", forwards buttons/d-pad immediately, and coalesces analog axes to RATE Hz.
No root needed (uses /dev/uinput via the seat ACL). Rumble is not forwarded.

  padproxy.py [--rate 125] [--wait] [--device /dev/input/eventN] [--match 2dc8:310b]

Without --device/--match it picks the first real gamepad it finds. With --wait it keeps
running across pad sleep/reconnect. Stop with SIGTERM/Ctrl+C.
"""
import argparse, asyncio, signal, sys, time
import evdev
from evdev import UInput, ecodes as e

VNAME, VVID, VPID = "Microsoft X-Box 360 pad", 0x045e, 0x028e
IMMEDIATE_ABS = {e.ABS_HAT0X, e.ABS_HAT0Y}


def find_pad(match):
    """First real gamepad (optionally a specific vendor:product), never our own virtual pad."""
    want = tuple(int(x, 16) for x in match.split(":")) if match else None
    for path in evdev.list_devices():
        try:
            d = evdev.InputDevice(path)
        except OSError:
            continue
        caps = d.capabilities()
        ids = (d.info.vendor, d.info.product)
        is_pad = e.EV_ABS in caps and e.EV_KEY in caps and \
            any(k in caps[e.EV_KEY] for k in (e.BTN_SOUTH, e.BTN_GAMEPAD))
        is_ours = ids == (VVID, VPID) and d.name == VNAME and not d.phys
        if is_pad and not is_ours and (want is None or ids == want):
            return d
        d.close()
    return None


async def run(src, rate):
    caps = {t: c for t, c in src.capabilities(absinfo=True).items() if t in (e.EV_KEY, e.EV_ABS)}
    out = UInput(caps, name=VNAME, vendor=VVID, product=VPID, version=0x110, bustype=e.BUS_USB)
    src.grab()
    pending = {}
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for s in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(s, stop.set)

    def flush():
        if pending:
            for code, val in pending.items():
                out.write(e.EV_ABS, code, val)
            pending.clear()
            out.syn()

    async def ticker():
        while not stop.is_set():
            await asyncio.sleep(1.0 / rate)
            flush()

    async def reader():
        try:
            async for ev in src.async_read_loop():
                if ev.type == e.EV_ABS and ev.code not in IMMEDIATE_ABS:
                    pending[ev.code] = ev.value            # keep only the newest position
                elif ev.type in (e.EV_KEY, e.EV_ABS):
                    flush()                                # keep ordering, then send at once
                    out.write(ev.type, ev.code, ev.value); out.syn()
        except OSError:
            pass                                           # pad unplugged
        stop.set()

    tasks = [asyncio.create_task(ticker()), asyncio.create_task(reader())]
    print(f"[padproxy] {src.name} ({src.path}) -> virtual pad, analog capped at {rate} Hz", flush=True)
    await stop.wait()
    signalled = not tasks[1].done()
    for t in tasks:
        t.cancel()
    try:
        src.ungrab()
    except OSError:
        pass
    out.close()
    return signalled


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rate", type=int, default=125, help="max analog reports per second (default 125)")
    ap.add_argument("--device", help="event node of the real pad")
    ap.add_argument("--match", help="vendor:product in hex, e.g. 2dc8:310b")
    ap.add_argument("--wait", action="store_true",
                    help="keep running: wait for the pad to appear, and again after it disconnects")
    a = ap.parse_args()
    while True:
        try:
            src = evdev.InputDevice(a.device) if a.device else find_pad(a.match)
        except OSError:
            src = None
        if src:
            if asyncio.run(run(src, max(1, a.rate))):
                break                                   # stopped by signal
        elif not a.wait:
            print("[padproxy] no gamepad found", file=sys.stderr); sys.exit(1)
        if not a.wait:
            break
        time.sleep(2)


if __name__ == "__main__":
    main()
