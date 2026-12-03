<img src="docs/icon.png" width="96" align="right" alt="Icon">

# 🍟 Airfryer Control for Home Assistant

🇩🇪 **Deutsch?** → [README auf Deutsch](README.md)

**Your Cosori air fryer on your dashboard.** Time remaining, “done at”, temperature and program for each zone. Plus a notification when the food is ready (“🍟 Fries are done!”), a stop button, two ready-made cards and a small phone app. Built for models the official VeSync integration does **not** know, first of all the **Dual Blaze TwinFry 10 L** (CAF-TF101S / CAF-TF102S).

One click opens it right in your Home Assistant: [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=misterm2310&repository=airfryer-control&category=integration) [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=airfryer_control) [![Downloads](https://img.shields.io/github/downloads/misterm2310/airfryer-control/total?label=Downloads)](https://github.com/misterm2310/airfryer-control/releases)

<p align="center"><img src="docs/karte-handy-hell.png" width="260" alt="Card on a phone"> <img src="docs/karte-fenster-dunkel.png" width="260" alt="Settings dialog, dark"></p>

<details><summary>📱 See the phone app</summary>

<p align="center"><img src="docs/app-handy.png" width="520" alt="Phone app: normal and without connection"></p>

</details>

> 🧪 **Unofficial & partly beta:** Cosori does not publish how its fryers talk. Some things are **not yet checked on every real fryer** – see [what doesn't work (yet)](#-honestly-what-doesnt-work-yet).

---

## ✨ What can it do?

- 🔥 **Status, time remaining and “done at”** – overall and per zone (Grandzone too).
- 📤 **Send like the app:** program, temperature and time go to the fryer, you start on the device.
- 🔔 **“Done” event** for phone notifications, announcements or pausing the TV.
- 📲 **Done message to your phone without an automation** – just tick your phone in ⚙️ (off by default).
- 🃏 **Two ready-made cards** (zone card + ticker) and a 📱 **phone app** – nothing extra to install.
- 🟰 **Match & Sync** so both zones finish at the same time.
- ⭐ **Favourite programs** and 🕘 **recently sent** – one tap instead of three fields.
- 🕒 **Done at …** – type a time, the card works out the start time and reminds you (“⏰ Start now!”). It never starts by itself.
- ↕️ **shake button per drawer** (off · half time · every 3/5/8 minutes) – with a blinking ↕️ in the card and the ticker, a favourite sets it to match (off by default).
- ⏰ **“Forgot to start?”** – if a zone waits 10 minutes for start on the device, the card tells you.
- 🏷️ **What's inside?** – “Zone 1: Fries” shows in the ticker and in the done message.
- 🛡️ **Privacy:** your password is not stored, only Home Assistant talks to VeSync.

<details><summary>📋 All features in detail</summary>

| Feature | How |
|---|---|
| 🔥 **Status** | Off, Ready, Waiting for start, Preheating, Cooking, Paused, Drawer open, Done, Keeping warm, Offline. The TwinFry has only one drawer: when it is open, every zone shows “Drawer open” (also the one that is idle). |
| ⏱️ **Time remaining & “done at”** | In minutes and as a time – overall and per zone. |
| 🧩 **Zones** | On the TwinFry, separate entities for zone 1, zone 2 and the **Grandzone** (the whole drawer without divider, the fryer calls it zone 3). A TwinFry always keeps its zones – even if it is silent for a moment while Home Assistant starts. **Grandzone ↔ zone 1/2 switches automatically:** if the other side is only prepared (“Waiting for start”), it is reset first. If it is cooking, nothing is stopped – you get a clear message instead (“The whole basket is cooking right now – please stop it first”). |
| 🌡️ **Limits** | Temperature follows the program: Air Fry 120–205 °C, Roast 120–205 °C, Bake 80–205 °C, Grill 205–240 °C, Reheat 40–205 °C. If a value is not accepted, the integration tells you in plain words. |
| 🌡️ **Temperature & program** | Target temperature, measured temperature (if reported) and program (AirFry, Roast …). |
| 🔔 **“Done” event** | `airfryer_control_fertig` – for phone notifications, announcements or pausing the TV. |
| ↕️ **Shake button per drawer** | Tap a row → at the program there is just **one button “↕️ Shake: Off”**. Tap it to open the times: **off · half time · every 3 · 5 · 8 min** – tap one = saved, the row closes again. Each drawer (zone 1, zone 2, grand zone) remembers its choice, also after a restart. The service `schuetteln_setzen` also takes 1–30 minutes. Default: off. |
| ↕️ **“Shake” event** | `airfryer_control_schuetteln` – at half time (once per cook and zone) or **every X minutes**, whatever the drawer's ↕️ button says. No reminder in the last minute. Button off = no event. |
| 📺 **↕️ in card and ticker** | At shake time **“↕️ Shake now!”** blinks for 3 minutes in the zone and in the ticker (orange frame) – for the kitchen tablet and Fire TV, also for everyone without a phone in their pocket. Drawer open (= shaken) and it is gone right away. Shows as soon as the drawer's ↕️ button is not off. Attributes `jetzt_schuetteln` and `schuetteln_alle` (empty = off, 0 = half time, otherwise minutes) on the zone status. |
| ↕️ **Shaking per favourite** | Fries yes, cake no: switch ↕️ on or off in the favourite form, change it later under ✏️ Edit. A favourite with ↕️ off sets the drawer's button to **off**, one with ↕️ on to **half time** (only if it was off – so “every 5 min” stays). |
| ⏰ **Forgot to start?** | After “Send” the zone waits for start on the device. If it sits there for **10 minutes** (set 0–60, 0 = off), the card shows “⏰ Waiting 10 min – forgot to press Start?”, the ticker turns orange and the event `airfryer_control_start_vergessen` fires **once**. With phones under “Report done to” you also get “⏰ Forgot to start?” (switch “Also ⏰ …”, default on). Attributes `wartet_seit` and `start_vergessen` on the zone status. |
| 🕒 **Done at …** | Tap a row → at “🕒 Done at” type a time, e.g. **18:30**. The integration works out **time minus cooking time = start time** and shows “🕒 Start at 18:12 → done at 18:30” in the row and the ticker (also in the shopping list's kitchen ticker). At start time (with **⏱️ lead time** a little earlier, default 2 min, set under ⚙️ › Integration, 0 = exactly at start time) **“⏰ Start now!”** blinks, the event `airfryer_control_jetzt_starten` fires **once** and phones under “Report done to” get a message. **It never starts by itself** – you press Send and Start. Sent early? Then “⏰ Forgot to start?” only comes 10 minutes after the start time. Once the zone cooks, the time is done; never started → gone 30 minutes after the wanted time. If the time has already passed today, tomorrow counts. Action `fertig_um_setzen`, attributes `fertig_wunsch`, `start_um`, `jetzt_starten` on the zone status. |
| 🧹 **Zones tidy up** | **✕ Cancel** also clears “What's inside?”, “Done at” and ↕️ “Shake now!” of the zone. If the fryer goes straight from “done” to **offline** after cooking (switched off), the zone is cleared too. If something still gets stuck: tap the zone → **🧹 Clear zone** (action `zone_leeren`). Favourites and the ↕️ button always stay. |
| ⏹️ **Cancel all** | When at least one zone waits for start on the device, **“⏹️ Cancel all”** shows above the zones – it cancels all waiting zones at once and tidies them up. Whatever is already cooking keeps going. |
| ⏫ **“Done at” rounded up** | The fryer only counts the time left in whole minutes and reports “done” once the last minute is fully over. So “done at” (sensors, card, ticker, kitchen ticker) is **rounded up to the next full minute** (17:56:35 → 17:57). |
| 🔒 **Whole basket or zone 1/2** | While zone 1 or zone 2 is **on** (prepared, preheating, cooking, paused, keep warm), the **whole basket is grey and locked** (“🔒 Locked – Zone 1 is on”) – and the other way round. Ready, done or off = free again. A zone that is on itself is never locked (cancel/stop always works). |
| 😴 **Program dropped** | If nobody presses Start after “Send”, the fryer throws the program away after about **5 minutes** (Cosori firmware). Then the row says “😴 Fryer dropped the program” with the button **📤 Send again**, and the ticker says “😴 … program dropped – send again”. Your values and “What's inside?” stay. Cancelling yourself doesn't count. Attribute `verworfen` on the zone status. |
| 🏷️ **What's inside?** | Tap a row → type “🏷️ What's inside?”, e.g. **Fries**. Then it shows in the ticker (“Zone 1 (Fries): 12 min left · done 18:30”), in the row and in the done message (“Zone 1 (Fries): done”). A ⭐ favourite fills in its name itself if the field is empty. After cooking (zone back to “Ready”/“Off”) it is forgotten by itself. Stored in Home Assistant – every device sees the same. Action `inhalt_setzen`, attribute `inhalt` on the zone status. |
| ⭐ **Favourite programs** | Save program, temperature and time under a name (e.g. “Fries 200 °C, 18 min”), up to 12 per fryer. In the card one tap = send to the zone (prepare only). Stored in Home Assistant, not in the browser – phone and kitchen tablet see the same ones. Sensor **“Favourite programs”** (value = count, attributes `lieblinge` and `zuletzt`). |
| 🕘 **Recently sent** | The last 5 programs sent to the fryer – from the card, the switch or an action. Tap again in the card. |
| 📤 **Send (like the app)** | Set program, temperature and time per zone, then turn the switch **“Zone n send / stop”** on – like “Send” in the VeSync app. The fryer wakes up and waits for you to press Start on the device. (Cosori blocks remote start in the EU.) |
| ⏹️ **Stop cooking** | Button for the whole fryer – and the same switch per zone: off = stop that zone. |
| 🎛️ **Change temperature & time** | Number fields per zone. If the zone is already cooking, new values go straight to the fryer. |
| 🐢🐇 **Smart polling** | Idle: every 60 seconds (adjustable). Cooking: every 15 seconds. If it misses one answer, the last values stay and it asks again after 5 seconds – “Offline” only shows once it has been silent for more than 90 seconds. |
| 🛡️ **Privacy** | Your password is not stored, identifiers are redacted everywhere. Details below. |

</details>

---

## 📦 Installation

1. Open **HACS** (from Home Assistant 2026.11: **Settings › Marketplace**) → top right **⋮ → Custom repositories**.
2. Add `https://github.com/misterm2310/airfryer-control`, type **Integration**.
3. Search **Airfryer Control** → ⋮ → **Redownload** → pick the newest → **Download**.
4. **Restart Home Assistant.**
5. **Settings → Devices & services → Add integration → Airfryer Control.**
6. Sign in with **the same account as in the VeSync app**, choose region **EU** or **US** – done. 🎉

<details><summary>Without HACS (manual)</summary>

Copy `custom_components/airfryer_control` to `/config/custom_components/airfryer_control` and restart Home Assistant.
</details>

> 💡 **Tip:** The fryer has to be set up in the VeSync app first. You can keep using the app – both work at the same time.

---

## 👀 What you get

<details><summary>All sensors, switches and buttons – <i>expand</i></summary>

One device per air fryer. Entity IDs depend on the name in the app (here “Fritteuse”) and your Home Assistant language:

| Entity | Contents |
|---|---|
| `sensor.fritteuse_status` | Overall status (attribute `rohwert` = what the fryer actually reported) |
| `sensor.fritteuse_time_remaining` | Minutes until done (overall) |
| `sensor.fritteuse_done_at` | Time when everything is done |
| `sensor.fritteuse_zone_1_…` / `zone_2_…` / `zone_3_…` (Grandzone) | Status, time remaining, done at, program (only while cooking) |
| `select.fritteuse_zone_1_program` / `zone_2_…` / `zone_3_…` | Program used by “send”: Air Fry, Roast, Bake, Grill, Reheat, Dry. Changing it resets temperature and time to the fryer's suggested values. |
| `number.fritteuse_zone_1_set_temperature` / `…_set_cooking_time` | Temperature (35–240 °C) / minutes – sent along when you send. Time limits per program: Air Fry 1–60, Roast 1–240, Bake 1–240, Grill 1–30, Reheat 1–60, Dry 1–2880 (48 h); Dry 34–95 °C |
| `switch.fritteuse_zone_1_send_stop` / `zone_2_…` / `zone_3_…` | **On = send the values to the fryer** (it then waits for Start on the device). **Off = stop the zone.** Program, temperature and time are attributes. |
| `binary_sensor.fritteuse_cooking` | On while preheating, cooking or briefly paused |
| `button.fritteuse_stop_cooking` | Stop |
| *Diagnostic:* `binary_sensor.fritteuse_online`, `button.fritteuse_refresh_now`, `sensor.fritteuse_raw_data` | Connection, poll now, last cloud response (without identifiers) |

</details>

---

## 🃏 Ready-made cards

Shipped with the integration and registered automatically: **Add card** → search for **Airfryer Control**. 🎉

<details><summary>Zone card, ticker, Match & Sync – <i>expand</i></summary>

Nothing extra to install – the integration ships two cards and registers them as dashboard resources automatically. In your dashboard choose **Add card** and search for **Airfryer Control** (reload the page once after an update).

| Card | What it does |
|---|---|
| `custom:airfryer-control-card` | One row per zone (Zone 1, Zone 2, Grandzone) with status, “done at …” and a round **send / cancel / stop** button. When at least one zone waits for start, **⏹️ Cancel all** shows above them. Tapping a row unfolds **⭐ favourites**, **🕘 recently sent**, program, temperature and time right below it (per-program limits respected). The (i) shows credits, donation link and privacy, the ⚙️ next to it the settings. |
| `custom:airfryer-control-ticker` | The **ticker**: “Air fryer Zone 1 (Fries): 12 min left · done 19:42 +++ Zone 2: start at 19:30 → done at 19:48” (the minutes count down quietly). Frame **red and pulsing** when a zone is done, **orange blinking frame** with pulsing ↕️ at shake time or for ⏰ “forgot to start?”, otherwise teal. Runs by the clock – reloading or new text = it carries on seamlessly instead of starting over (like a kitchen ticker). Hides itself when idle. Optionally includes extra timers (e.g. `sensor.einkaufsliste_kochtimer`). |

```yaml
type: custom:airfryer-control-card
title: Air fryer
maskottchen: true   # 🍟 little air fryer with a face top left (default: off)
statuszeile: true   # 🟢 bar above the card: connected, greeting, version (default: on)
anleitung: true     # 📖 “Guide” button below the card (default: on)
```
```yaml
type: custom:airfryer-control-ticker
hide_when_idle: true
extra_entities:
  - sensor.einkaufsliste_kochtimer
```

The phone page and the sidebar (option “📌 Show in sidebar”, off by default) show the same cards. For the sidebar you switch the mascot on in the same options (“🍟 Show mascot in the sidebar”).

**⚙️ Settings in the card:** the cog at the top of the card opens a page 1:1 like the shopping list settings: search field at the top, groups to unfold, switches right in the row, and tapping a row opens its own page with an explanation:
- **👁️ View:** font size (smaller / standard / larger) and colours (auto / light / dark). Only on this device, e.g. larger on the kitchen tablet.
- **🍟 Card:** mascot, top bar and guide button on/off, only on this device. “Like in the card editor” goes back to the editor values.
- **🔌 Integration** (admins only, in the phone app too): polling interval, sidebar, mascot in the sidebar, ⏰ forgot to start? (off/5/10/15/20 minutes) and 📲 report done to (tick phones, plus “↕️ also to the phone” and “⏰ forgot to start?”). Applies to everyone. Saving reloads the integration briefly – you stay on the page, also on the “Fritteuse” sidebar page. Shaking is **not set here** but at the ↕️ button of each drawer.
- **ℹ️ About:** guide, **📢 What's new** and credits.

**📢 What's new** (like the shopping list): in a beta an orange box **🧪 You are in the beta …** sits on top with everything new in this beta series (highest beta first). Below it **“The latest new features up to version …”** – at most 15, newest first, every point with a bold keyword and a short explanation (like Kegelclub and Fixkosten). Without a beta there is only the normal list.

**🔄 New version available:** if Home Assistant already has a newer version than the card your browser loaded, a hint **“New version … is available – Reload”** appears above the card. One tap reloads the page (in the phone app it also refreshes the cache). Works in the card, the sidebar and the phone app.

**⭐ Favourites & 🕘 recently sent:** tap a row → your favourites are at the top. Tap = send to this zone right away (prepare only, start on the device). **＋ New** opens a form with name, program, temperature, time and ↕️ shake (prefilled with the setting below). **✏️ Edit** → tap a favourite = change everything, the name too, 🗑️ = delete. Once the last one is gone, ✏️ ends by itself. Below that **🏷️ What's inside?** for the zone's contents. Below that the last 5 programs sent. While the zone is cooking the buttons are grey.

**📖 Guide:** its own page with ← back, chapters to unfold and a search field. On first start the card shows a 💡 tip once.

Both cards have an editor, follow light/dark and run smoothly on a Fire TV. Zones are detected automatically. The cards only talk to your Home Assistant.

<p align="center"><img src="docs/karte-handy-hell.png" width="260" alt="Card on a phone"> <img src="docs/karte-fenster-dunkel.png" width="260" alt="Dialog, dark"></p>

**📋 Match and 🔗 Sync (in the card):** In a zone's dialog, **“Copy settings to Zone 2”** copies program, temperature and time to the other zone (Match). Above it, a hint tells you **when to start the other zone so both finish together** (Sync), e.g. “start Zone 2 in 4 min”. Honestly: there are no known Cosori cloud commands for this, so it is **my own solution**: the card only calculates and copies values. You still start on the device. Neither exists for the whole drawer.

**🟰 Send Match / 🔗 Send Sync:** The zone dialog also has two buttons (and the services `match_senden` / `sync_senden`) that send Match or Sync to the fryer like the VeSync app – **prepare only** (zone shows “Waiting for start”), you start on the device. Match uses the values of the zone you are in. In Sync the shorter zone gets a wait time (state “Waiting for sync start” with remaining time). **If a zone is cooking, nothing is sent** – the fryer is never changed mid-cook. ⚠️ Honestly: the app command is rebuilt (`startMultiCook` with `syncType` 1/2). It was tested on a **Turbo Tower Pro**, **not yet on the TwinFry**.

> 🧪 The cards are still **beta** – if something is off, please report it.

</details>

---

## 📱 The phone app

<details><summary>Ticker and zone card full screen, no app store – <i>expand</i></summary>

The integration ships **its own small page**: **`/airfryer_control/app/`** behind your Home Assistant address (e.g. `https://your-name.ui.nabu.casa/airfryer_control/app/`). It shows the ticker and the zone card full screen.

1. Open the address in your phone or tablet browser (Chrome/Safari, **not** the HA app). The ready-made address to copy is also in the card under **📖 Guide → 📱 As an app on your phone**.
2. **Sign in** (with your Home Assistant account, just like the Home Assistant app). The page itself contains no data.
3. In the browser menu choose **“Add to home screen”** – done, the icon opens the air fryer directly.

> ⚠️ **Don't save the dashboard as a shortcut!** That just opens the Home Assistant start page. It's right when the address ends in **`/airfryer_control/app/`**.

The **🔅 Keep screen on** button keeps the display awake (handy for a kitchen tablet).

**Honestly:** without a connection nothing works on the fryer, because every command goes through Home Assistant and the Cosori cloud. So the app then shows **“No connection”** and **never** remembers a command to send it later (a delayed start would be dangerous). Only the program is cached so it starts fast. “Add to home screen” and fast start usually need an **https address** (e.g. Nabu Casa).

</details>

---

## 🤖 Automations

<details><summary>“Done” and “shake” events, ready-made examples and all actions – <i>expand</i></summary>

**No automation needed for a phone message:** in the card under ⚙️ › Integration › **Report done to** (or in the integration options) tick one or more phones (`notify.mobile_app_…`, other notify services work too). The air fryer then sends **“🍟 Air fryer done!”** itself – two zones finishing together give **one** message, “preheated” gives “🔥 Preheated!”, pressing stop yourself gives nothing. Optionally also **“↕️ Shake now!”** (switch “↕️ also to the phone” – when is set at the drawer's ↕️ button). No tick = off (default). If you already have your own automation, leave it off – otherwise you get the message twice.

The event `airfryer_control_fertig` carries `geraet` (name), `modell`, `zone` (`1`, `2`, `3` or `alle` = whole fryer), `zustand`, `programm` and `inhalt` (🏷️ what was inside, if typed).

```yaml
alias: Air fryer – food is ready
description: "Sends a phone notification as soon as the Cosori air fryer is completely done."
mode: single
triggers:
  - trigger: event
    event_type: airfryer_control_fertig
    event_data:
      zone: alle
conditions:
  # Maintenance switch: if it is on, stay quiet. Don't have one? Delete this condition.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: notify.mobile_app_your_phone
    continue_on_error: true
    data:
      title: "🍟 Food is ready!"
      message: "{{ trigger.event.data.geraet }} is done. Enjoy!"
      data:
        ttl: 0
        priority: high
        sticky: true
        car_ui: true
        notification_icon: mdi:french-fries
        tag: fritteuse_fertig_01
```

The event `airfryer_control_schuetteln` (↕️ shake button of the drawer, **only if not off**, default off) fires at **half time** – once per cook and zone, for cooking times from 2 minutes (with “every X min” on the button more often, not in the last minute). It carries `geraet`, `modell`, `zone` (`1`, `2`, `3`), `programm`, `rest_minuten`, `garzeit_minuten`, `mal` (which reminder of this cook), `alle_minuten` (`0` = half time, otherwise every X minutes) and `inhalt` (🏷️ what's inside, if typed). If Home Assistant restarts mid-cook past half time, no late reminder comes.

```yaml
alias: Air fryer – shake now
description: "Reminds you at half time via phone notification to shake the basket of the Cosori air fryer."
mode: queued
triggers:
  - trigger: event
    event_type: airfryer_control_schuetteln
conditions:
  # Maintenance switch: if it is on, stay quiet. Don't have one? Delete this condition.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: notify.mobile_app_your_phone
    continue_on_error: true
    data:
      title: "↕️ Shake now!"
      message: "Zone {{ trigger.event.data.zone }}: half time – {{ trigger.event.data.rest_minuten }} minutes left."
      data:
        ttl: 0
        priority: high
        notification_icon: mdi:french-fries
        tag: fritteuse_schuetteln_{{ trigger.event.data.zone }}
```

The event `airfryer_control_start_vergessen` (⏰) fires **once** when a zone waits longer than set (default 10 minutes, 0 = off) for **start on the device**. It carries `geraet`, `modell`, `zone`, `programm`, `wartet_minuten` and `inhalt`.

```yaml
alias: Air fryer – forgot to start
description: "Announces on a speaker when nobody pressed Start on the Cosori air fryer after sending a program."
mode: single
triggers:
  - trigger: event
    event_type: airfryer_control_start_vergessen
conditions:
  # Maintenance switch: if it is on, stay quiet. Don't have one? Delete this condition.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: tts.speak
    continue_on_error: true
    target:
      entity_id: tts.google_translate_en_com
    data:
      media_player_entity_id: media_player.kitchen
      message: "The air fryer has been waiting {{ trigger.event.data.wartet_minuten }} minutes for start. Please press Start."
```

| Action | What it does |
|---|---|
| `airfryer_control.senden_testen` | **For tinkerers, admins only:** sends `zone`, `temperatur`, `minuten`, `programm` to the fryer (without starting) and shows which variant it accepted. Without `variante` the safe variants are tried in turn until one works (never with start). 🍗 On the Dual Blaze (CAF-P583S) extra test variants are tried as well, each with one field changed (`single_ohne_konto`, `single_ohne_zusatz`, `single_modus_klein`, `single_ohne_rezept`, `single_schritte`, `single_ohne_vorheizen`, `single_linkage`, `single_als_multi`) – none of them starts anything. The accepted one is remembered and used first by “Send”. The EU version (CAF-P583S-KEU) wants the account number as `accountId` (small d) – that is the default since 1.0.6, `single_app_gross` (`accountID`) stays as a fallback. |
| `airfryer_control.garen_beenden` | Stop. |
| `airfryer_control.programm_senden` | **For all users** (no admin rights needed, e.g. for the shopping list): sends `zone`, `temperatur`, `minuten`, `programm` to the fryer – **prepare only**, it never starts by itself. Temperature and time are limited to the program's range. Without `geraet` the only fryer is used. Response: `ok`, `ergebnis` and on failure `fehler`/`code`. Extras for other integrations below. |
| `airfryer_control.liebling_speichern` | **For all users:** ⭐ saves `name`, `programm`, `temperatur`, `minuten` as a favourite (same name = overwrite, rename with `alter_name` – keeps its place, up to 12 per fryer, values are limited to the program's range). `schuetteln: false` = ↕️ off: sets the drawer's button to off when sending (default: on). Without `geraet` the only fryer is used. |
| `airfryer_control.inhalt_setzen` | **For all users:** 🏷️ remembers `inhalt` (e.g. “Fries”, max. 40 characters) for `zone` – shows in the ticker and in the done message, forgotten after cooking. Empty = delete. Optional `schuetteln: false` = no shake reminder for this cook. |
| `airfryer_control.schuetteln_setzen` | **For all users:** ↕️ sets the shake button of a `zone` (`1`, `2`, `3`): `wie_oft` = `aus` (off), `halbzeit` (half time) or a number 1–30 (every X minutes). Remembered for that drawer. Without `geraet` the only fryer is used. |
| `airfryer_control.liebling_loeschen` | **For all users:** deletes a favourite by its `name`. |
| `airfryer_control.zone_leeren` | **For all users:** 🧹 clears “What's inside?”, “Done at” and ↕️ “Shake now!” of `zone`. Favourites and the ↕️ button stay, nothing is sent to the fryer. |
| `airfryer_control.fertig_um_setzen` | **For all users:** 🕒 `uhrzeit` (e.g. `18:30`) for `zone` – when it should be done. The next 18:30 (already past today = tomorrow). Empty = delete. **Never** starts anything. |
| `airfryer_control.garzeit_plus` | **Only for automations now** (the +1 / +3 buttons left the card in 1.0.6). **For all users:** ⏱️ adds `minuten` (1–30, default 1) to `zone`. Cooking: the running time gets longer (TwinFry: error, it refuses that). Waiting for start: the program is prepared again with the new time. Done/keeping warm: the same program is prepared again (start on the device). Otherwise: only the time field. Optional response: `ergebnis` = `verlaengert`, `neu_bereitgestellt`, `bereitgestellt` or `gemerkt`, plus `minuten`. |
| `airfryer_control.faehigkeiten` | **For all users, read only:** programs, temperature and time limits and zones of a fryer – each marked **confirmed** or only **estimated**. Plus `verbindung`, `letzte_meldung` and `revision`. |
| `airfryer_control.match_senden` | **Match:** sends program, temperature and time of one zone (`quelle`, default 1) to both zones. Prepares only – start on the device. If a zone is cooking, nothing is sent. Extras see “For other integrations”. |
| `airfryer_control.sync_senden` | **Sync:** sends both zones with their times; the shorter zone waits (state “Waiting for sync start”) so both finish together. Prepares only – start on the device. If a zone is cooking, nothing is sent. Extras see “For other integrations”. |
| `airfryer_control.befehl_senden` | **Tinkerers, admins only:** sends an app command and returns the response (without account data). |

</details>

<details><summary><b>🔌 For other integrations (e.g. Airfryer Recipes) – 🧪 beta</b></summary>

Other integrations should **not** talk to the cloud themselves. They just use the actions above. Login and device communication stay entirely with Airfryer Control.

**`programm_senden` extras (all optional – without them everything works as before):**

| Field | What it does |
|---|---|
| `variante` | Exactly this safe variant (`multi_app`, `multi_app_celsius`, `multi_app_zone0`, Dual Blaze: `single_app`, `single_app_gross`, `single_app_celsius` and the test variants). The starting form is never allowed here. |
| `einmal: true` | **Exactly one command.** No second variant, no automatic repeat after a new login. If the token expired you get `abgelehnt` (nothing sent) – the next attempt logs in first. |
| `streng: true` | Values outside the program limits are **rejected** (`fehler: ausserhalb_grenzen` with `grenzen`) instead of silently adjusted. |
| `bestaetigen: true` | After sending, check up to 3 times (about 6 s) whether the zone really shows the values → `bestaetigt: true/false` and `am_geraet`. |
| `inhalt` | 🏷️ What goes in (e.g. “Fries”) – remembered for the zone once accepted. |
| `schuetteln` | `false` = this drawer's ↕️ button off (e.g. cake), `true` = half time if it was off. |

**Response:** `ok`, `ergebnis`, `variante`, `versuche`, `gesendet` (what was really sent), `revision_vorher`, on failure `fehler`/`code`.

| `ergebnis` | Meaning |
|---|---|
| `angenommen` | The cloud accepted the command. Only `bestaetigt` tells you whether the values are on the device. |
| `abgelehnt` | Definitely **not** executed (error code, fryer offline, login expired, outside limits). |
| `unbekannt` | Connection lost, timeout or the fryer did not answer in time: the command **may** have arrived. No further variant is ever sent automatically – check the fryer first. |

**`match_senden` / `sync_senden` extras (all optional):**

| Field | What it does |
|---|---|
| `zone1`, `zone2` | Own values per zone, e.g. `{programm: airfry, temperatur: 200, minuten: 12}`. Without them the card's settings are used. Sync needs both or none. |
| `quelle` | Match only: which zone (1 or 2) the values come from. Default 1. |
| `einmal: true` | Exactly one command, no repeat after a new login. |
| `streng: true` | Values outside the limits are rejected instead of adjusted. |
| `zuruecksetzen: false` | Do **not** reset already prepared zones, abort instead (`fehler: zone_vorbereitet`). |

**Response:** `ok`, `ergebnis` (`angenommen`/`abgelehnt`/`unbekannt`), `art` (`match`/`sync`), `gesendet` (values per zone), `revision_vorher`, on failure `fehler`. Possible `fehler`: `zone_arbeitet` (a zone is cooking – nothing sent), `zone_vorbereitet`, `zuruecksetzen_dauert`, `offline`, `beide_zonen_noetig`, `quelle_fehlt`, `programm_unbekannt`, `ausserhalb_grenzen`. Without asking for a response (normal automation) you get an error message as before.

**How fresh is the data?** If the connection to Home Assistant was gone (dead zone, Fire TV in standby) and is back, the card presses “Refresh now” once in the background – at most every 30 seconds, one request for all cards. Commands are never sent later. The fryer status sensor and every zone status have the attributes `letzte_meldung` (time of the last real answer), `verbindung` (`ok`, `offline`, `fehler`) and `revision` (goes up whenever the fryer's answer changes – handy to detect changes between preview and confirmation). Zones also have `gemeldet`: `false` means the fryer did **not** report this zone at all. The state then shows “Ready” out of habit (so existing automations don't break), but it is not confirmed.

**Honestly:** programs and limits were read from the VeSync app on the **TwinFry**. “Send” is only confirmed there for **Air Fry**. For every other model (e.g. Turbo Tower Pro CAF-DC111S) `faehigkeiten` reports the values as `geschaetzt`/`ungeprueft`, for the Dual Blaze CAF-P583S as `pyvesync`.

</details>

---

## 🛡️ Privacy

In short: **Only Home Assistant talks to the VeSync server – exactly like your app. Nobody else.**

<details><summary>What is stored, what goes online, what is redacted – <i>expand</i></summary>

- **Stored** (in Home Assistant, so also in your backups): your account **email**, **not** your password but only its **MD5 value** (VeSync needs it to log in; ⚠️ it can be used to log in, so treat backups like a key), a **random device ID**, your options.
- **Sent** only to **VeSync** (`smartapi.vesync.eu` / `smartapi.vesync.com`): login, device list, fryer status (every 15–60 s), your commands. **Nothing** goes to the developer or anyone else. No telemetry.
- **Redacted** everywhere (raw-data sensor, diagnostics, “send command” responses): token, account ID, device IDs (cid/uuid/MAC), email, image links. Password and token are never logged.
- **Removing** the integration deletes everything above from Home Assistant.

</details>

---

## 🙈 Honestly: what doesn't work (yet)

In short: **unofficial**, **no remote start** (Cosori blocks it in the EU), and some things are **only checked on the TwinFry**.

<details><summary>All limitations in detail – <i>expand</i></summary>

- **Unofficial.** If Cosori/VeSync change their server, it may break until updated.
- **Remote start** is blocked by Cosori in the EU – so there is no start button. “Send” only wakes the fryer; you start on the device.
- **“Send” is new.** The command (`startMultiCook` with `readyStart: true`) comes from a sister fryer (Cosori Turbo Tower Pro, pyvesync). On the TwinFry it prepares the program; the zone then shows “Waiting for start” and waits for the Start button on the device. Only **Air Fry** is confirmed so far. The recipe numbers of the other programs now come from pyvesync (read from the VeSync app there); before they were guessed. ⚠️ With `readyStart: false` the TwinFry **starts right away** – the integration never sends that on its own (only via “Test sending” with `variante: multi_app_startet`).
- **Pause/resume:** command not known for sure yet – no button.
- **Stopping a single zone** is sent as the app is believed to do (`endCook` with zone).
- **Changing time/temperature while cooking:** the **TwinFry refuses it** (`setTimeOrTemp`, code 11030000, reported in #8) and pyvesync knows no other command. So on the TwinFry +1/+3 are hidden while cooking, and the time/temperature number fields say “please change it on the device” while cooking (the value stays as it was). Other models keep trying.
- **Field names** on the TwinFry are partly guessed. If a sensor shows nonsense, check `sensor.…_raw_data`.
- **Match/Sync and zones you already prepared:** If you prepared single zones with “Send” first, the integration resets those (and **only** those) before Match/Sync. Reported on a Turbo Tower Pro Smart. **If any zone is cooking, nothing is sent and nothing is ended.**
- **Dual Blaze CAF-P583S (one basket):** has its own profile with its programs (Air Fry, Broil, Roast, Bake, Chicken, Steak, Seafood, Veggies, French Fries, Frozen, Reheat) and the matching `startCook` command. Its controls show up as **zone 1**. Programs, limits and command come from pyvesync and are **not tested yet** on a real P583S (testers welcome, see issue #10). Cooking time is estimated up to 60 minutes. ⏱️ Since it only reports an **overall time left**, zone 1 gets exactly that time (and with it “done at” in the card, app and ticker) – since 1.0.7.
- **Older 3.7/5.8 qt models** (CS…): display only, no start.

</details>

---

## 🍳 Got a different model?

<details><summary>What works and how to help get your model added – <i>expand</i></summary>

So far Airfryer Control is only tested on the **Cosori Dual Blaze TwinFry (CAF-TF101S)**. Other models show up automatically, but:

- **Newer models (CA…)** get display and control. Whether start, temperature/time limits and programs are right for your model is **untested**.
- **Older models (CS…)** get display only.
- A model with different programs is unknown to the integration. Someone has to read the program numbers off a real device.

**How to help get your model added:**
1. Install the integration and turn the fryer **on** once, ideally with a program running.
2. Download the file via **Settings → Devices & services → Airfryer Control → ⋮ → Download diagnostics**. IDs, e-mail and token are already redacted.
3. Open an [issue](https://github.com/misterm2310/airfryer-control/issues) with the **model number** (on the device and in the app), the diagnostics file and the **limits from the VeSync app** (lowest/highest temperature and time per program).

That lets the model be added properly. Without this data it would be guesswork.

</details>

---

## ❓ FAQ

**Time remaining 60× too large or too small?** Devices & services → Airfryer Control → **Configure** → “Time values of the air fryer” → seconds or minutes.

**Status says “Offline”.** The cloud cannot reach the fryer (plug, Wi-Fi). Does it work in the app? If yes, press `button.…_refresh_now` once.

**Do I have to remove the official VeSync integration?** No, both can run side by side.

**My model is not found.** Then the cloud does not see it as an air fryer (device type does not start with CA/CS). Open an issue with the model number from the type plate.

**When are new versions released?** Official releases on **Sundays**, beta versions on other days (HACS – from Home Assistant 2026.11: Settings › Marketplace – → ⋮ → Redownload → “Show beta versions”).

**⏳ When will the next beta come?** To be honest: I build these integrations with the help of Claude (AI). How fast new betas come depends on how much Claude quota (tokens) is available. Once it is used up, I have to wait until it is refilled – no tokens, no betas. 😅 Thank you for your patience and understanding! 🙏

---

## 💙 Like Airfryer Control?

⭐ **Like the card? Give us a star:** on [GitHub](https://github.com/misterm2310/airfryer-control), tap “⭐ Star” at the top right (free GitHub account needed) – that shows me how many people like the integration and helps others find it. The button is also in the card under (i) → Credits.

📊 **Download counter:** the “Downloads” badge at the top counts how often the ready-made ZIP file of the releases (betas and official versions together) was downloaded. Only GitHub counts this, nothing about you is sent. The card shows the same number under (i) → Credits as “📥 about N downloads (as of last release)”: at release time GitHub writes the total into the file `www/downloads.json` that ships with the ZIP. The card does **not** ask the internet for it, so the number only grows with the next release.

It is and stays **free**. If you like, you can send me a small donation via PayPal – completely voluntary: [paypal.me/MarcoStrickmann](https://paypal.me/MarcoStrickmann). The link is also in the card under (i) → Credits. Thank you! 🙏

[![PayPal](https://img.shields.io/badge/PayPal-Donate-0070BA?logo=paypal&logoColor=white)](https://paypal.me/MarcoStrickmann)

---

## 💡 Ideas, wishes and bugs

- **Idea or wish?** Post it in the [Discussions](https://github.com/misterm2310/airfryer-control/discussions).
- **Something broken?** Open an [issue](https://github.com/misterm2310/airfryer-control/issues). Most helpful: model number, version and the file from **Settings → Devices & services → Airfryer Control → ⋮ → Download diagnostics** (identifiers are already redacted).

---

## 🧪 For developers

<details><summary>Tests – <i>expand</i></summary>

```bash
pip install -r requirements_test.txt
pytest -q
```

The tests run against a fake cloud – nothing is sent to the internet.

</details>

Made by **Mister-M** with help from **Claude** · Login flow and commands based on [ioBroker.vesync](https://github.com/TA2k/ioBroker.vesync) (MIT) and [pyvesync](https://github.com/webdjoe/pyvesync) (MIT) – thanks! 🙏 · Not an official product of Cosori, VeSync or Arovast. License: [MIT](LICENSE)
