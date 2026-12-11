# Home Assistant Upgrade Report — 2026.7.4 → 2026.11.3

**Date:** 2026-12-07
**Host:** epicurus (Docker; image pinned in `/root/homeassistant/docker-compose.yml`)
**Generated with:** `.claude/skills/ha-upgrade-check`. Supersedes `plans/2026-10-ha-upgrade-report.md` (target 9.4, never run).

> **2026-12-10: target is now 2026.12.2** (orjson CVEs; no 11.x fix). The 12.x delta (version bumps, watch items, open bugs) is in the runbook `plans/ha-upgrade-2026-11/plan.md`. Findings below still hold for 7.4 → 11.x.

## Current state

| Component | Installed | Notes |
|---|---|---|
| Core | 2026.7.4 (pinned = running) | Latest: 2026.12.1 (released today). Last November patch: **2026.11.3** |
| Python (image) | 3.14.6 | 11.3 image ships 3.14.10; core floor unchanged at 3.14.2 |
| Recorder DB | 3.3 GB SQLite | Schema **53** at 7.4, 8.0, 9.4, 10.x and 11.3: **no migration** |
| Disk | 100 GB free | |
| Backups | Daily 04:30 automatic, newest today | Partial only; rollback is the VM snapshot |
| Z-Wave JS UI (hermes) | 11.22.0 (server schema 50) | **Too old for 11.x** (see Blocker 1) |
| matterjs-server | 1.3.3 | Compatible with 11.3 (serves schema 12, accepts the client's 11). Bump optional |
| esphome container | 2026.10.1 | Compatible; bump optional, separately |

Live checks done:
- The ~78 `deprecate_legacy_templates_*` repairs are **stale**. They were created between 01-18 and 07-28, before the 08-03 migration, and came across in the Yellow restore. Legacy template support was already removed in 2026.6. Dismiss them.
- `check_config` inside the container flags 12 automations and the `Alarm - Arm Home` script for "Device … has no config entry from domain 'zha'". That's a check-script quirk: the script doesn't load config entries. All six devices exist and are bound to ZHA, and the live log has no such errors.
- `known_devices.yaml` has 87 entries, far below the thousands that hang 10.x/11.x startup (#185571).
- The `custom_components/` root has no loose files. Stray files there are the main cause of the 11.x Marketplace "Not loaded" bug (#190450).

## Verdict

**Target 2026.11.3.** The jump is large but mechanical:
- no DB migration and no Python change;
- every repo-side break is either already known from October (Protect `event_id`, vacuum `battery_level`) or dead config.

The work is outside the repo: Z-Wave JS UI on hermes, and four HACS updates that must land before core.

The big structural change: **11.0 absorbs HACS as the built-in Marketplace.** On first start it adopts HACS, then deletes `custom_components/hacs` and its storage. That, plus the `.storage/http` format going 1 → 3, makes **an image-tag downgrade to 7.4 unsafe** (port 8123 stays closed, #190583). The VM snapshot is the only way back.

One 11.3-specific report: custom integrations show "Not loaded" with no error, while 11.2 worked and 12.0 fixed it (#194302, merged into #190450). It's a single report, and our `custom_components` root is clean. If it hits anyway, swapping the image tag to **2026.11.2** is safe, because both use the same storage formats.

12.1 is not a target: it shipped today, and 12.x adds another Z-Wave floor, ZHA child devices and the cloud TTS `gender` removal.

---

## Blockers — before Core

### 1. Z-Wave JS UI on hermes ≥ 11.25.0 (recommend latest 11.26.x, ≥ 11.26.2)
2026.11 pins zwave-js-server-python 0.74.0, which accepts server schema 51 only. 11.22.0 serves 50, so **Z-Wave won't connect**. 12.x needs schema 52 (Z-Wave JS UI ≥ 11.26.2), so going to 11.26.x covers both.
- zwave-js-server keeps `minSchemaVersion = 0`, so the new server works with the 7.4 core. Do it in its own window, before core, and let it settle.
- 11.27.3 shipped today; skip it.
- Watch Aeotec ZW096 power reporting. The old #184346 was closed as a driver/interview issue. The maintainer's fix is to **re-interview the node** if it stops reporting.

### 2. `llama_conversation` (home-llm) 0.4.12 → 0.5.2: **correction, AFTER core**
Found during A2 on 12-07: 0.5.2 requires `openai>=3.26.0`. Core 7.4 pins `openai==2.21.0` and 11.3 pins `3.26.0`, so it fails setup on 7.4 despite its declared 2026.5 minimum. It's installed but left unloaded until the core bump; only a test pipeline uses it.

0.4.12 imports `async_track_state_change`, which is removed in 11, so the integration won't load (home-llm #416). 0.5.1+ also fixes a `pip_kwargs()` TypeError (#419). Its minimum is 2026.5, so it's safe on 7.4.
- **0.5.0 is a breaking release.** It moves to the HA chat API and drops the text-generation-webui backend. All our live entries are Ollama-backed, which is supported. There are 7 entries (one disabled), so it's worth pruning while there.

### 3. `alexa_media` 5.15.7 → 5.24.1
5.15.7's alexapy pins `aiofiles<25`. Core 10+ ships 25.x, so the integration fails to import (#3617, #3641). Fixed in 5.18.0+, safe on 7.4.
- Open: #3743 (Echo Zigbee lights unavailable since 5.22). We don't use Echo Zigbee.

### 4. Bubble-Card 3.2.5 → 3.4.3
On 11.x pop-ups render behind the backdrop and can't be clicked (#2689, #2694). 3.4.3 fixes it; its minimum is 2023.9, so it's safe on 7.4. 83 dashboard files use it.
- **3.4.0 notes that editing a card in the UI migrates it one way.** Our cards are YAML, so that's low risk, but don't edit pop-ups in the UI editor after the bump.

### 5. Vivint: AFTER core, not before
2025.8.1 broke on 9.x (fixed 2025.8.2), and its camera platform breaks on 11 (`DeviceInfo.setdefault`, #239). Releases 2025.8.6+ need 2026.8. **Install 2025.11.8 immediately after the core bump.**
- Open #259: reauth fails after updating to 2025.11.2. Have the Vivint login ready.

## Do before Core (safe on 7.4)

| Item | Action |
|---|---|
| pirateweather 1.9.0 | → 1.9.3 now (min 2026.7); 1.9.5 after core |
| variable, alarmo, frigate, adaptive_lighting, nws_alerts, kleenex, watersmart | Optional minor bumps, all compatible with 7.4 |
| winix 1.6.0 → 2.0.3 | Optional. 2.0 removes `air_quality`/`air_qvalue` sensors (unused; repo only uses `fan.winix_basement`). Fix the open reauth repair while there |
| smartthinq_sensors | Orphan (no config entry), and LG login has been broken upstream since 09-23. **Uninstall** |
| SmartThings integration | 22 devices, all "Unavailable" legacy junk, including a Z-Wave switch with no manufacturer, which is the exact shape that fails SmartThings setup on 10.x/11.x (#184789, open). Nothing references it. **Delete the integration** |
| `configuration.yaml:13-15` picotts YAML | Platform schema removed in 2026.10; a config entry already exists. **Delete the block** (repo PR) |
| `packages/weather/tempest_weather_entity.yaml` | Legacy template, dead since 2026.6 (the open `platform_integration_no_support_weather_template` repair); zero references. **Delete** (repo PR) |
| `sensors/kids_sleeping.yml` | Parked legacy file; inert. Delete for hygiene (same PR) |
| VM snapshot | `qm snapshot <VMID> pre-2026.11.3` on the Proxmox host (John). Copy the compose file to `docker-compose.yml.bak-pre-2026.11.3-<date>`. Confirm the 04:30 backup |

## AFTER Core

| Item | Action |
|---|---|
| vivint | → 2025.11.8 (see Blocker 5) |
| browser_mod 3.2.0 | → 3.5.0 (3.3.0+ needs 2026.10) |
| scene_presets 2.3.3 | → 2.5.0 (min 2026.11). The 2.3.3 panel broke in 8.0; services were unaffected |
| pirateweather | → 1.9.5 (min 2026.10) |
| kiosk-mode 14.0.2 | → v15+ is required on 10.1+, and the notes say don't install it on older HA. Marketplace can't install 16.0.0 (#195860); use **15.x or 16.1.0** |
| HACS | Nothing to do: Marketplace migrates it. Check **Settings → Marketplace** lists everything and update entities carried over |

## HACS → Marketplace (11.0): low risk

Read from core `marketplace/migration.py` at 2026.11.3 and the 34 `integration: marketplace` issues.

- **What it does on first start:**
  - renames the `hacs` config entry to `marketplace`, keeping the GitHub token;
  - moves the 113 HACS entities to the new platform, keeping their entity_ids;
  - deletes the 137 stale `hacs` repairs;
  - rewrites the 34 storage-mode Lovelace resources from `/hacsfiles/X` to `/local/community/X`;
  - copies `hacs.*` storage into `marketplace.*`.
  It deletes `custom_components/hacs` and `hacs.*` **only after the copy succeeds**. It's idempotent and is skipped in safe/recovery mode.
- **Why we're clean:**
  - no stray files in the `custom_components/` root (cause of #190450/#193669);
  - no custom repositories;
  - no duplicate domains (#190454);
  - every folder has a HACS record (#192802);
  - integration folders themselves are never touched.
- `frontend: extra_module_url` is not rewritten. It's moved to `/local/community/...` ahead of time (this PR).
- **Expected leftovers:** `removed_*` repairs for simpleicons and fontawesome (dropped from the catalog, still installed). Open **Settings → Marketplace** once and accept the notice; installs and updates stay blocked until you do.
- **Verify:**
  - the log shows "Migrated config entries of 'hacs' to 'marketplace'" and "Took over … 113 entities";
  - `.storage/marketplace.*` exists;
  - all 21 custom integrations are loaded (check Frigate);
  - `lovelace_resources` has no `/hacsfiles`;
  - no `invalid_token` repair (#191928).
- **Rollback** is the VM snapshot. The rewritten `/local/community` resources also work on 7.4.

## Post-upgrade fixes (need the new entity IDs; do right after Core is up)

1. **UniFi Protect `event_id` (8.0, PR #174948).** Still 17 files in `packages/security/cameras/detections/*/` build `/api/unifiprotect/thumbnail/{nvr}/{event_id}` from `trigger.to_state.attributes.event_id`. Alerts still fire; the thumbnail link breaks.
   - Switch them to the new per-camera `event.*` entities, which carry `event_id` and `smart_detect_types`.
   - The PR adds person/vehicle/animal smart-detection event entities, so `reference_unifi_protect_doorbell_is_event_entity` ("no person event entity") goes out of date.
   - The same PR moves detection to the public API and fixes unreliable 7.x detections (#172164), possibly the 09-08 freeze.
2. **Vacuum `battery_level` (8.0, xiaomi_miio).** `dashboards/kohbo/rooms/main_floor/vacuum.yaml` L259, L263, L266 go blank. Point them at the new battery sensor. `popup/footer/vacuum.yaml:135` is unreferenced legacy code.
3. **`http:` YAML is auto-imported into the UI (8.0)** and a repair is raised. The block at `configuration.yaml:108` then becomes dead config (#178284). Our `trusted_proxies` is a single host, so the CIDR-collapse bugs (#182040, #187375) shouldn't apply. Check remote access.

## Watch after upgrade

1. **Entity naming (11.0, #184340/1).** Names are now composed as "Device Entity". Cards without `name:` will show longer names. 15 files read `friendly_name` in templates, including button-card templates and announce automations. Entity IDs are unchanged.
2. **ZHA groups get their own device (11.0, #188830).** Check `light.office_lights` membership and the Inovelli paddle binding still control it (#195210, one report of a group losing members). Also check that nothing targets the coordinator device (#190913).
3. **Z-Wave multi-endpoint devices split into child devices (11.0).** Entity IDs are kept; friendly names drop the parent name.
4. **Device trackers (11.0, #188883).** UniFi/nmap trackers get a device, and renamed trackers gain a device-name prefix in their friendly name. **New** trackers start disabled, which matters for future phones per `reference_iphone_detect_targets`.
5. **card-mod 4.2.1 is abandoned and broken since 8.0** for themes that define `card-mod-*-yaml` (#606). `kohbo` is clean; `rounded` and `minimalist-*` aren't. Make sure no tablet or phone uses those themes. Replacement: **UIX** (drop-in, v9.1.0 for 11.x). The dashboards have 749 `card_mod` uses, so that's its own project.
6. **Wall tablets.** 11.0 raises the minimum browser versions. Fire OS 5 tablets (2015–16) on the old WebView stop loading. Confirm what the wall tablets run.
7. **LLM tool names gain a domain prefix (9.0, #179938).** home-llm prompts configured in the UI may need a tweak.
8. **Nest:** `supported_features` recomputed (9.2) and `turn_on` made idempotent (9.3). Re-check the PR #22 Eco save/restore.
9. **Private BLE Device needs the IRK in its config flow (9.3).** Relevant to the remaining Bermuda enrollments.
10. **Bermuda 0.8.7** loads on 11. #913: on 11.3, proxies match multiple registry devices plus a deprecation warning; watch room accuracy. Fixes are in 0.9.0-pre1/main, not yet released.
11. **Template fans now restore state on restart (8.0).** Powder room and mudroom bathroom fans may come back "on" after a restart.
12. **Camera-stream CPU (#178556)** reportedly eased in 10.x; watch epicurus CPU.
13. **ZHA motion stuck "on" (#183366)** is still open on 11.2/12.0; watch occupancy-driven lights.
14. **Usual restart fallout:** ZHA Aqara occupancy restored `on`; Frigate MQTT `frigate/available` stuck `offline`.

## Prep for 2026.12 (no action now)

- **Cloud TTS `gender` removed (12.0, PR #190008).** `packages/announcements/announcement_engine.yaml:153` passes `gender=female`. On 12.x **every announcement fails** with `unsupported_options`. Swap it for an explicit `voice=` before 12.
- **Z-Wave JS UI ≥ 11.26.2 (schema 52).** Covered if Blocker 1 goes to 11.26.x.
- **ZHA multi-output devices become child devices (12.0).** `device_entities(device_id(...))` LQI/battery lookups in `dashboards/kohbo/sensors/zigbee_routers_popup.yaml:38` and `packages/system/sensor_health/{key_sensor_counts,safety_devices_attention,network_status}.yaml` may resolve to a child device with no label or LQI sensor.
- **`mode: storage`** at `configuration.yaml:56` is ignored and logs an error from 12.0. Delete it.
- **Early 12.0 regressions:** ZHA "Unknown Parent device" with devices dropping off (#197218, open), ecobee runtime graphs (#197199), several Protect entities unavailable (#197255, #196848).
- **Runway:**
  - Protect private-API entities break in **2027.1.0**. `packages/security/cameras/cameras_available.yaml` depends on 7 `sensor.*_uptime` Protect sensors.
  - `homeassistant.reload_config_entry` with `target:` breaks in **2027.4**. `protect_detection_watchdog.yaml:29` needs `entry_id:`.
  - Template `*_template` options, `zwave_js.ping` and non-entity conversation agents (check home-llm) break in 2027.6.
  - `DeviceInfo` dict access is removed in 2027.12.

## Recommended sequence

**Window A: prep on 7.4 (no core change)**
1. Z-Wave JS UI → latest 11.26.x on hermes. Confirm the Z-Wave nodes and Aeotec power reporting, then let it settle before window B.
2. HACS: home-llm 0.5.2, alexa_media 5.24.1, Bubble-Card 3.4.3, pirateweather 1.9.3, plus the optional minors. Uninstall smartthinq. Delete the SmartThings integration. Restart and confirm clean on 7.4.
3. Repo PR: delete the picotts block, the Tempest weather file and `kids_sleeping.yml`. Dismiss the stale template repairs.

**Window B: core (John picks the moment; a recreate drops the house briefly)**
4. VM snapshot `qm snapshot 102 pre-2026.11.3 --vmstate 0` on the Proxmox host (also taken before window A), compose backup, confirm the 04:30 backup. Don't start HACS downloads in between.
5. Edit the `homeassistant` image line to `2026.11.3`, then `docker compose pull homeassistant && docker compose up -d homeassistant`. No DB migration; watch `docker logs -f homeassistant` for the Marketplace migration.
6. If custom integrations show "Not loaded" with no error, set the tag to `2026.11.2` and recreate. Same storage formats, so that's safe.
7. AFTER-core HACS: vivint 2025.11.8, browser_mod 3.5.0, scene_presets 2.5.0, pirateweather 1.9.5, kiosk-mode 15/16.1.
8. Post-upgrade fixes: the Protect automations, the vacuum card, the `http` repair.
9. Verify:
   - Z-Wave and ZHA (Inovelli bindings, `light.office_lights`, motion)
   - Bermuda/BLE
   - Protect detections and thumbnails
   - Alexa, home-llm/voice, announcements
   - remote access
   - Nest Eco
   - wall tablets and pop-ups
   - CPU load
10. Rollback: `qm rollback <VMID> pre-2026.11.3`. **Not** an image-tag downgrade to 7.4.

## Sources

- Release posts (raw, `home-assistant/home-assistant.io@current`): `2026-08-05-release-20268`, `2026-09-02-release-20269`, `2026-10-07-release-202610`, `2026-11-04-release-202611`, `2026-12-02-release-202612`
- Core source at tags 2026.7.4 / 10.0 / 10.4 / 11.3 / 12.1: `recorder/db_schema.py`, `const.py`, `zwave_js`/`matter` manifests, `template/helpers.py`, `http/config.py`; zwave-js-server `src/lib/const.ts` (3.11–3.13)
- Core issues and PRs: #174948, #178284, #178556, #182040, #183366, #184789, #184340, #185571, #187375, #188830, #188883, #190008, #190450, #190583, #190913, #192310, #194302, #195210, #195860, #197199, #197218
- HACS/custom: hacs/integration#5590; home-llm #416/#419; alexa_media #3617/#3641/#3743; ha-vivint #218/#239/#259; Bubble-Card #2689/#2694; lovelace-card-mod #606/#617; Lint-Free-Technology/uix; bermuda #817/#913; adaptive-lighting #1658
- https://version.home-assistant.io/stable.json
