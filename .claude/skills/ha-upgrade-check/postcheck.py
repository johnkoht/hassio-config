"""Read-only HA health snapshot for upgrade windows.

Runs INSIDE the homeassistant container (aiohttp ships with HA). The token
comes from env HA_TOKEN and is never printed. Use via postcheck.sh.
Output is stable text so a before/after diff shows what changed.
"""
import asyncio
import collections
import json
import os
import sys

import aiohttp

URL = "ws://127.0.0.1:8123/api/websocket"


async def main() -> None:
    token = os.environ["HA_TOKEN"]
    async with aiohttp.ClientSession() as s, s.ws_connect(URL, max_msg_size=0) as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": token})
        if (await ws.receive_json()).get("type") != "auth_ok":
            sys.exit("auth failed")
        n = 0

        async def call(msg):
            nonlocal n
            n += 1
            await ws.send_json({"id": n, **msg})
            while True:
                r = await ws.receive_json()
                if r.get("id") == n:
                    return r.get("result")

        cfg = await call({"type": "get_config"})
        print(f"## version {cfg['version']} state={cfg['state']}")

        entries = await call({"type": "config_entries/get"})
        bad = [
            f"{e['domain']}: {e['title']} -> {e['state']}"
            for e in entries
            if e["state"] != "loaded" and not e.get("disabled_by")
        ]
        print(f"## config entries: {len(entries)} total, {len(bad)} not loaded (enabled only)")
        for b in sorted(bad):
            print("  " + b)

        issues = (await call({"type": "repairs/list_issues"}))["issues"]
        live = [i for i in issues if not i.get("dismissed_version")]
        by = collections.Counter(i["domain"] for i in live)
        print(f"## repairs: {len(live)} open")
        for d, c in sorted(by.items()):
            print(f"  {d}: {c}")

        states = await call({"type": "get_states"})
        reg = await call({"type": "config/entity_registry/list"})
        plat = {e["entity_id"]: e["platform"] for e in reg}
        unav = collections.Counter()
        total = collections.Counter()
        for st in states:
            p = plat.get(st["entity_id"], "-")
            total[p] += 1
            if st["state"] == "unavailable":
                unav[p] += 1
        print("## unavailable entities by platform (platforms with any)")
        for p in sorted(unav):
            print(f"  {p}: {unav[p]}/{total[p]}")

        watch = [
            "light.office_lights",
            "alarm_control_panel.alarmo",
            "binary_sensor.front_door_camera_person_detected",
            "vacuum.main_floor_vacuum",
            "sensor.system_monitor_processor_use",
        ]
        print("## watch entities")
        by_id = {s["entity_id"]: s for s in states}
        for w in watch:
            st = by_id.get(w)
            print(f"  {w}: {st['state'] if st else 'MISSING'}")


asyncio.run(main())
