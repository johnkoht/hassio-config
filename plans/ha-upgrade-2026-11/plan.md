---
title: HA Core upgrade 2026.7.4 → 2026.12.2
slug: ha-upgrade-2026-11
status: in-progress
created: 2026-12-07
has_pre_mortem: false
has_review: false
has_prd: false
---

# HA Core upgrade 2026.7.4 → 2026.12.2: runbook

Findings, sources and the "why" are in `plans/2026-12-ha-upgrade-report.md`. This file is the **how**: every step, with its check and its way back. John approved the target and the sequence on 2026-12-07.

**Retargeted 2026-12-10: 11.3 → 12.2.** HA alert `orjson`: Core ≤ 12.1 ships orjson with critical CVEs and no upstream fix. 12.2 swaps in meteorjson, and there's no 11.x backport. John chose one jump from 7.4 and accepted the open ZHA #197218 risk. Window A (done 12-07/08) is unchanged, and Z-Wave JS UI 11.26.2 already meets 12.x's schema 52. What 12.x adds: the A5 prep PR, the B3 version changes, and the B5 watch items. 12.0 fixes the 11.3 "Not loaded" bug, so the 11.2 fallback is gone.

**Who does what.**
- **John:** everything that changes a host (snapshot, compose edits, HACS/Marketplace clicks, restarts, merges).
- **Claude:** checks after every step (`postcheck.sh`, logs, registry reads) and the repo PRs.
- **Rule:** never move on from a step whose check failed. Roll that step back instead.

**Hosts.**
- `anaxagoras`: Proxmox; epicurus is VM 102 on ZFS.
- `epicurus`: HA in `/root/homeassistant`; service and container `homeassistant`.
- `hermes`: Z-Wave JS UI in `/root/zwave-js-ui`; mosquitto container `mosquitto`.
- Frigate host: `/root/frigate`.

**Post-check tool.** `.claude/skills/ha-upgrade-check/postcheck.sh <file>` takes a read-only snapshot: version, config entries not loaded, open repairs per domain, unavailable entities per platform, and a few watch entities. The token never leaves epicurus.
- Keep the outputs in the scratchpad, never in the repo: they contain account names and IPs.
- Baseline on 7.4 (12-07): 19 entries already not loaded (stale HomeKit pairings, duplicate UniFi/Protect entries, TVs off). Judge each step by the **diff**, not the totals.

---

## Window A: prep, core stays on 7.4

### A0. Snapshot (before anything)
1. Run on anaxagoras:
   `qm snapshot 102 pre-ha-2026-11-3 --vmstate 0 --description "Before HA Core 2026.7.4 -> 2026.11.3 upgrade"`
   Proxmox rejects dots in snapshot names.
   Also snapshot hermes (VM 100) before A1: `qm snapshot 100 pre-zwjsui-11-26-2 --vmstate 0`. hermes has no guest agent, so its snapshot is crash-consistent.
   `--vmstate 0` is near-instant and doesn't pause HA. The guest agent freezes the filesystem for a moment.
2. Check: `qm listsnapshot 102` shows `pre-ha-2026-11-3` under `current`, and `qm listsnapshot 100` shows `pre-zwjsui-11-26-2`. Keep the older `pre-cutover-20261107` chain as is.
3. Claude: `postcheck.sh baseline-a0.txt`.

**Rollback for anything in window A or B:**
- `qm rollback 102 pre-ha-2026-11-3 && qm start 102` on anaxagoras.
- That also rolls back the recorder DB to the snapshot moment. History since then is lost.
- hermes has its own snapshot; its rollback is in A1.

### A1. Z-Wave JS UI 11.22.0 → 11.26.2 (hermes)
11.x core needs server schema 51. The new server still accepts 7.4's schema 49 (`minSchemaVersion = 0`). The release notes from 11.22 to 11.26.2 show nothing breaking: a Node 24 base image and one driver-options fix.

1. **Baseline:** note the node count and which nodes are dead in the Z-Wave JS UI control panel (port 8091 on hermes). Claude: note the HA Z-Wave entity counts from `baseline-a0.txt`.
2. On hermes:
   ```
   cd /root/zwave-js-ui
   docker compose stop zwave-js-ui
   tar czf /root/zwave-config-pre-11.26.2-$(date +%F).tgz -C /var/lib/docker/volumes/zwave-config/_data .
   cp docker-compose.yml docker-compose.yml.bak-pre-11.26.2
   sed -i 's|zwavejs/zwave-js-ui:11.22.0|zwavejs/zwave-js-ui:11.26.2|' docker-compose.yml
   grep image: docker-compose.yml
   docker compose pull zwave-js-ui && docker compose up -d zwave-js-ui
   docker exec zwave-js-ui grep '"version"' /usr/src/app/package.json
   docker logs --tail 80 zwave-js-ui
   ```
   Z-Wave is down for about a minute; Zigbee, MQTT and HA keep running.
   The tarball holds secrets. Leave it on hermes.
3. **Checks:**
   - The UI shows the same node count and the driver is ready.
   - HA → Z-Wave JS shows Connected, with no new repair.
   - Claude: the `postcheck.sh a1.txt` diff shows no new `zwave_js` unavailables.
   - Aeotec plugs report power within a few minutes. If one goes silent, **re-interview** that node (the #184346 lead).
4. **Rollback:**
   - `cp docker-compose.yml.bak-pre-11.26.2 docker-compose.yml && docker compose up -d zwave-js-ui`.
   - If the store migrated badly: stop the container, extract the tarball back into the volume, then start it.
   - Last resort: `qm rollback 100 pre-zwjsui-11-26-2 && qm start 100` on anaxagoras. This reverts all of hermes, including mosquitto.
5. Let it run on 11.26.2 through at least one normal evening and night before window B, so Z-Wave problems don't get mixed up with core problems.

### A2. HACS updates that must land before core
Do these in HACS, then do **one** HA restart at the end: `cd /root/homeassistant && docker compose restart homeassistant`. A restart drops the house for about a minute.

| Order | Item | To | Why / watch |
|---|---|---|---|
| 2 | alexa_media | 5.24.1 | 5.15.7 fails to import on 10+ (aiofiles pin) |
| 3 | Bubble-Card | 3.4.3 | Pop-ups can't be clicked on 11.x. **Don't edit pop-ups in the UI editor afterwards**: 3.4 migrates a card one way when it's edited |
| 4 | pirateweather | 1.9.3 | Not 1.9.5 yet (it needs 10.x) |
| 5 (opt.) | variable 3.5.18, alarmo 1.10.20, frigate 5.16.0, adaptive_lighting 1.34.1, nws_alerts, kleenex, watersmart | latest | All fine on 7.4. Skip if you want a smaller change |
| 6 | smartthinq_sensors | uninstall | Orphan (no config entry; LG login has been broken upstream since 09-23) |
| 7 | SmartThings integration | delete | 22 dead "Unavailable" devices, including a Z-Wave switch whose shape fails SmartThings setup on 10.x/11.x. Nothing references it |

**Don't** update vivint, browser_mod, scene_presets, kiosk-mode or home-llm yet: those need the new core.

**home-llm is after-core (found 12-07).** 0.5.2 needs `openai>=3.26`. 7.4 core pins `openai==2.21.0` and 11.3 pins `3.26.0`, so it can't set up on 7.4. It was installed in A2 and has been left unloaded until B1. It is used only by the test pipeline "Ollama New"; the preferred pipeline is ChatGPT.

**Checks** (Claude, `postcheck.sh a2.txt` against `a1.txt`):
- `alexa_media` entries loaded. `llama_conversation` stays not-loaded until B1 (expected).
- No new not-loaded entries.
- Announcements still play: trigger one test announcement.
- Kohbo pop-ups open and close on a phone and on a wall tablet.
- Alexa can still control a light.

**Rollback:**
- Reinstall the previous version from HACS (Redownload → pick the version).
- Worst case: the A0 snapshot.

### A3. Merge the prep PR (#236)
Contents:
- removes the picotts YAML, the dead Tempest template and the parked `kids_sleeping.yml`;
- moves the hue-icons module to `/local/community`;
- adds the report, this runbook and `postcheck.*`.

1. Merge #236, then `HA_TARGET=epicurus ./deploy.sh --reload --skip-ci` from the merge commit.
2. The picotts and Tempest removals only take effect on the next restart, which is the core bump. That's expected.
3. **Check:** hue icons still render after a hard refresh.
   - `/local/community/hass-hue-icons/hass-hue-icons.js` is served today because `www/` exists.
   - The change is safe on 7.4 and is the path the Marketplace keeps on 11.x.

### A4. Pre-pull the 12.2 image
Done 12-10: `ghcr.io/home-assistant/home-assistant:2026.12.2` (03c0f60f78b6) is on epicurus. The unused 11.3 image can go in B6.

### A5. Merge the 12.x prep PR
Contents: cloud TTS `gender=female` → `voice=LibbyNeural`, which is what en-GB female resolves to today (12.0 removed `gender`, and every announcement would fail); and `lovelace: mode: storage` removed (ignored with an error on 12.x). Both are safe on 7.4.
1. Merge, then `HA_TARGET=epicurus ./deploy.sh --reload --skip-ci` from the merge commit.
2. **Check:** trigger one test announcement; it plays in the same voice. The lovelace change applies on the B1 restart.

---

## Window B: core 2026.7.4 → 2026.12.2

**Pick a quiet moment.** The recreate drops the house for a few minutes. The 12.2 first start also runs the Marketplace migration.

**What will alert:**
- Uptime Kuma monitors "Home Assistant" and "HA epicurus" will page. Pause them in Kuma (on pi-utils) first, or expect the page.
- No Prometheus or Grafana rule watches HA.
- `ha-watchdog` ignores a stopped container and gives a freshly started one 600 s of grace. Optionally `touch /etc/ha-watchdog.disabled` on epicurus for the window, then `rm` it afterwards.

### B0. Fresh snapshot and backups
1. On anaxagoras: `qm snapshot 102 pre-ha-2026-12-2 --vmstate 0 --description "Before HA Core 2026.7.4 -> 2026.12.2, after window A"`. Keep `pre-ha-2026-11-3` too: it is the clean point from before window A.
2. On epicurus:
   ```
   cd /root/homeassistant
   cp docker-compose.yml docker-compose.yml.bak-pre-2026.12.2
   ls -lt config/backups | head -3     # last night's 04:30 backup exists
   tar czf /root/ha-pre-2026.12.2-marketplace.tgz -C config .storage/hacs .storage/hacs.hacs .storage/hacs.critical .storage/hacs.repositories .storage/hacs.data .storage/core.config_entries .storage/core.entity_registry .storage/core.device_registry .storage/repairs.issue_registry .storage/lovelace_resources custom_components www/community
   ```
   The tar is a fallback for the Marketplace migration only; the VM snapshot is the real rollback.
   The tar holds the GitHub token (in `core.config_entries`). Leave it on epicurus.
3. Claude: `postcheck.sh b0.txt`.

**Don't** start HACS downloads between B0 and B1.

### B1. Image bump
On epicurus:
```
cd /root/homeassistant
sed -i 's|ghcr.io/home-assistant/home-assistant:2026.7.4|ghcr.io/home-assistant/home-assistant:2026.12.2|' docker-compose.yml
grep -n 'home-assistant:' docker-compose.yml
docker compose pull homeassistant
docker compose up -d homeassistant      # name the service: only HA is recreated
docker logs -f homeassistant
```
- Always name the service; a bare `up -d` could touch postgres, matter or esphome.
- A bare `docker restart` keeps the old image.
- There's no DB migration (schema 53 both sides) and no Python change.

**In the log, expect:**
- "Migrated config entries of 'hacs' to 'marketplace'"
- "Adopting the data in 'hacs.repositories'"
- "Took over the existing installation of 113 entities and 57 devices, 137 repair issues removed"
- "Moved 34 dashboard resource(s)"
- "Removed what the previous installation left behind"

**Stop and roll back if** HA doesn't reach RUNNING, or the log shows a Marketplace `restore_failed`. If the restore fails, nothing was deleted, but don't retry blind.

### B2. Immediate checks (Claude: `postcheck.sh b2.txt` against `b0.txt`)
1. Version 2026.12.2 and RUNNING.
2. **Marketplace:**
   - `.storage/marketplace.{common,repositories,critical}` exist, and `custom_components/hacs` is gone.
   - All 21 custom integrations are loaded. Check Frigate, Alarmo, Bermuda, adaptive_lighting and home-llm by name.
   - No `invalid_token` repair.
   - The only expected new repairs are `removed_*` for simpleicons and fontawesome.
3. **If 12.2 itself misbehaves** (it's a same-day release on a brand-new orjson fork): set the image to `2026.12.1` and run `up -d homeassistant` again. It's the same storage format, so that's safe, but 12.1 still has the orjson CVEs, so treat it as a stopgap.
4. **Z-Wave connected:** no zwave_js repair, and the node count matches A1.
5. **ZHA:** no new unavailables beyond the baseline. `light.office_lights` responds to the Inovelli paddle (11.0 gives ZHA groups their own device, #188830/#195210). New `event.*` button entities for the remotes are expected; nothing should split into child devices (checked 12-10: no model on the split list).
6. **Usual restart fallout:**
   - Aqara occupancy entities restored `on` clear on the next motion.
   - If Frigate entities are all unavailable, check the retained `frigate/available` on hermes. If it's `offline`, republish `online` retained (the command is in the homelab notes and uses the Frigate MQTT user), or `docker restart frigate` on the Frigate host.
7. **`http:` YAML is imported into the UI (8.0):** a repair is raised. Check remote access through Nabu Casa and the proxy (the `trusted_proxies` single host).
8. **Announcements:** one test announcement plays (confirms `voice=LibbyNeural` on 12.x).

**Rollback from here:** `qm rollback 102 pre-ha-2026-12-2` (the B0 snapshot) and `qm start 102`.
- **Not** an image-tag swap back to 7.4: `.storage/http` is now v3, and HACS has been deleted.
- In an emergency without Proxmox: stop HA, restore the compose backup and the B0 tar, delete `.storage/marketplace.*`, then start.

### B3. Marketplace updates that must come after core
In **Settings → Marketplace**, accept the community notice first; installs stay blocked until you do. Then:

| Item | To | Note |
|---|---|---|
| home-llm | 0.5.2 (already on disk) | Loads once core ships openai 3.26. Check its entries load and the "Ollama New" pipeline answers. 0.5.0 moved to the HA chat API |
| vivint | 2025.12.2 | Needs ≥ 12.0 (earlier versions can hang on 12.x). Its cameras break until it's installed. 12.0/12.1 drop the RTSP stream and log-URL options, so re-check camera settings. #259: reauth can fail, so have the Vivint login ready |
| browser_mod | 3.5.0 | Needs ≥ 2026.10 |
| scene_presets | 2.5.0 | Needs 2026.11 |
| pirateweather | 1.9.5 | |
| kiosk-mode | 15.x or 16.1.0 | v15+ needed on ≥ 10.1. Marketplace can't install 16.0.0 (#195860) |

Do one restart (`docker compose restart homeassistant`).
**Check:**
- the Vivint panel, sensors and cameras are available;
- the browser_mod pop-ups and kiosk mode work on the wall tablets;
- `postcheck.sh b3.txt`.

### B4. Repo fixes that need the new entity IDs (Claude, PRs)
1. **UniFi Protect thumbnails.** 8.0 removed `event_id` from the detection binary sensors.
   - Affected: 17 automations in `packages/security/cameras/detections/*/` build `image_path` from it.
   - Read the new `event.*` smart-detection entity IDs from the registry.
   - Switch `event_id` to read from them, or trigger on the event entity.
   - Until then, alerts still fire and push the `proxy_camera` view; only the thumbnail link is broken.
2. **Vacuum battery.** `vacuum.main_floor_vacuum` (xiaomi_miio) lost `battery_level`.
   - Point the card in `dashboards/kohbo/rooms/main_floor/vacuum.yaml` (around L250–266) at the new battery sensor, read from the registry.
3. Dismiss the ~78 stale `deprecate_legacy_templates_*` repairs from the Yellow era.
4. Update `docs/` and memory, including:
   - `reference_unifi_protect_doorbell_is_event_entity`: person/animal event entities exist from 8.0;
   - the upgrade memory entry.

Process: each fix goes through `/hotfix` with a reviewer. Merging and deploying needs John's go.

### B5. Soak and verify (over the following day)
- **Z-Wave:** Aeotec power reporting, locks.
- **ZHA:** motion-driven lights (watch #183366, motion stuck on), Inovelli bindings.
- **Bermuda / room presence:** adjacent-room jumping (bermuda #913 on 11.3). A `ChildDeviceEntry.connections` warning in the log is expected (bermuda #907).
- **ZHA child aging (new in 12.0, zigpy-znp 1.1.2):** the 9 Aqara P1 motion sensors aren't exempt. Watch for battery sensors going unavailable in the first days. This is the likely cause behind the #197218 dropout reports.
- **Known open 12.x bugs:** ecobee history shading (#197199), two Protect doorbell number entities always unavailable (#196848), Lutron Caseta logs an error per command though lights work (#196875), Hue connection blips (#197593). Expect visual-editor glitches in Bubble-Card and other cards (12.0 dropped `mwc-*`); dashboards themselves render.
- **Protect:** detections firing, and thumbnails after the B4 fix.
- **Alexa:** voice control and announcements; home-llm / voice assistants (9.0 renamed LLM tools).
- **Nest:** the Eco save/restore (PR #22) still holds.
- **Friendly names:** 11.0 composes "Device Entity" names, so check dashboard cards without a `name:`.
- **CPU:** `sensor.system_monitor_processor_use` against the baseline of about 4%.
- **Theme:** no device uses the `rounded` or `minimalist-*` themes (card-mod breaks under them).

### B6. Close-out
- When John is satisfied, delete the snapshots (one name per command): `qm delsnapshot 102 pre-ha-2026-12-2`, `qm delsnapshot 102 pre-ha-2026-11-3`, `qm delsnapshot 100 pre-zwjsui-11-26-2`.
- Remove the unused images on epicurus (`2026.11.3`, then `2026.7.4`).
- Also remove the hermes and epicurus tarballs.
- Remove `/etc/ha-watchdog.disabled` if it was set, and unpause the Kuma monitors.
- Mark this plan `shipped`, and update `memory/` and the upgrade memory entry.

---

## Later (not part of this upgrade)
- **Optional hardening for ZHA child devices:** if a future device splits, its LQI/battery stay on the parent. The lookups in `zigbee_routers_popup.yaml` and `sensor_health/{key_sensor_counts,safety_devices_attention,network_status}.yaml` would then miss them. Fix with `device_attr(d, 'parent_device_id') or d`.
- **Before 2027.1:** replace the 7 Protect `*_uptime` sensors in `cameras_available.yaml`.
- **Before 2027.4:** `protect_detection_watchdog.yaml:29` must use `entry_id:`.
- card-mod → UIX (749 uses) as its own project. UIX 9.2.1 is the 12.x version.
- Matter server 1.3.3 → newer, and esphome 2026.11.x: separately, not in a core window.
