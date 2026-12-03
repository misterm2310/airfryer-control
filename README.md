<img src="docs/icon.png" width="96" align="right" alt="Icon">

# 🍟 Airfryer Control für Home Assistant

🇬🇧 **English?** → [README in English](README.en.md)

**Deine Cosori-Heißluftfritteuse im Dashboard.** Restzeit, „Fertig um“, Temperatur und Programm für jede Zone einzeln. Dazu eine Nachricht, wenn das Essen fertig ist („🍟 Pommes sind fertig!“), ein Stopp-Knopf, zwei fertige Karten und eine kleine Handy-App. Gemacht für Modelle, die die offizielle VeSync-Integration **nicht** kennt, allen voran die **Dual Blaze TwinFry 10 L** (CAF-TF101S / CAF-TF102S).

Ein Klick öffnet es direkt in deinem Home Assistant: [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=misterm2310&repository=airfryer-control&category=integration) [![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=airfryer_control) [![Downloads](https://img.shields.io/github/downloads/misterm2310/airfryer-control/total?label=Downloads)](https://github.com/misterm2310/airfryer-control/releases)

<p align="center"><img src="docs/karte-handy-hell.png" width="260" alt="Karte auf dem Handy"> <img src="docs/karte-fenster-dunkel.png" width="260" alt="Einstellfenster dunkel"></p>

<details><summary>📱 Handy-App ansehen</summary>

<p align="center"><img src="docs/app-handy.png" width="520" alt="Handy-App: normal und ohne Verbindung"></p>

</details>

> 🧪 **Inoffiziell & teils Beta:** Cosori legt die Daten nirgends offen. Vieles ist **noch nicht an jeder echten Fritteuse geprüft** – was genau, steht unter [Was (noch) nicht geht](#-ehrlich-gesagt-was-noch-nicht-geht).

---

## ✨ Was kann das Ding?

- 🔥 **Zustand, Restzeit und „Fertig um“** – gesamt und für jede Zone (auch die Grandzone).
- 📤 **Senden wie in der App:** Programm, Temperatur und Zeit hinschicken, gestartet wird am Gerät.
- 🔔 **Ereignis „fertig“** für Handy-Nachricht, Durchsage oder „Fernseher pausieren“.
- 📲 **Fertig-Meldung aufs Handy ohne Automation** – einfach in ⚙️ dein Handy anhaken (Standard: aus).
- 🃏 **Zwei fertige Karten** (Zonen-Karte + Laufband) und eine 📱 **Handy-App** – nichts extra installieren.
- 🟰 **Match & Sync**, damit beide Zonen gleichzeitig fertig werden.
- ⭐ **Lieblings-Programme** und 🕘 **Zuletzt gesendet** – ein Tipp statt drei Felder.
- 🕒 **Fertig um …** – Uhrzeit eintippen, die Karte rechnet die Startzeit aus und erinnert („⏰ Jetzt starten!“). Gestartet wird nie von allein.
- ↕️ **Schütteln-Knopf pro Schublade** (Aus · Halbzeit · alle 3/5/8 Minuten) – mit blinkendem ↕️ in Karte und Laufband, ein Liebling stellt ihn passend ein (Standard aus).
- ⏰ **„Vergessen zu starten?“** – wartet eine Zone 10 Minuten auf Start am Gerät, sagt die Karte Bescheid.
- 🏷️ **Was ist drin?** – „Zone 1: Pommes“ steht im Laufband und in der Fertig-Meldung.
- 🛡️ **Datenschutz:** Passwort wird nicht gespeichert, es redet nur Home Assistant mit VeSync.

<details><summary>📋 Alle Funktionen im Detail</summary>

| Funktion | So klappt's |
|---|---|
| 🔥 **Zustand** | Aus, Bereit, Wartet auf Start, Heizt vor, Gart, Pausiert, Schublade offen, Fertig, Hält warm, Offline. Die TwinFry hat nur eine Schublade: Ist sie offen, zeigen alle Zonen „Schublade offen“ (auch die, die gerade nichts macht). |
| ⏱️ **Restzeit & „Fertig um“** | In Minuten und als Uhrzeit – gesamt und für jede Zone. |
| 🧩 **Zonen** | Bei der TwinFry eigene Entitäten für Zone 1, Zone 2 und die **Grandzone** (die ganze Schublade ohne Trennwand, die Fritteuse nennt sie Zone 3). Eine TwinFry behält ihre Zonen immer – auch wenn sie beim Start von Home Assistant kurz schweigt. **Grandzone ↔ Zone 1/2 schaltet automatisch um:** Ist die andere Seite nur vorbereitet („Wartet auf Start“), wird sie vorher zurückgesetzt. Gart sie gerade, wird nichts beendet, sondern du bekommst eine klare Meldung („Die Grandzone gart gerade – bitte erst beenden“). |
| 🌡️ **Grenzen** | Die Temperatur passt sich dem Programm an: Heißluft 120–205 °C, Braten 120–205 °C, Backen 80–205 °C, Grillen 205–240 °C, Aufwärmen 40–205 °C. Passt ein Wert nicht, sagt die Integration es dir im Klartext. |
| 🌡️ **Temperatur & Programm** | Eingestellte Temperatur und Programm (AirFry, Roast …). Eine gemessene Temperatur gibt's nur, wenn die Fritteuse sie meldet (die TwinFry tut das nicht). |
| 🔔 **Ereignis „fertig“** | `airfryer_control_fertig` – für Handy-Nachricht, Alexa-/Google-Durchsage oder „Fernseher pausieren“. |
| 📲 **Fertig-Meldung aufs Handy** | Ganz ohne eigene Automation: In der Karte unter ⚙️ › Integration › **Fertig melden an** (oder in den Optionen der Integration) ein oder mehrere Handys anhaken (`notify.mobile_app_…`, auch andere notify-Dienste gehen). Dann schreibt die Fritteuse selbst **„🍟 Fritteuse fertig! – Zone 1: fertig – guten Appetit!“** – sind zwei Zonen gleichzeitig fertig, kommt nur **eine** Nachricht. Bei „vorgeheizt“ kommt „🔥 Vorgeheizt!“. Hat jemand selbst auf Stopp gedrückt, kommt nichts. Auf Wunsch auch **„↕️ Jetzt schütteln!“** (Schalter „↕️ auch aufs Handy“ – wann, stellst du am ↕️-Knopf der Schublade ein). Kein Häkchen = aus (Standard). Hast du schon eine eigene Automation, lass es einfach aus – sonst kommt die Nachricht doppelt. |
| ↕️ **Schütteln-Knopf pro Schublade** | Zeile antippen → beim Programm steht nur **ein Knopf „↕️ Schütteln: Aus“**. Antippen klappt die Zeiten auf: **Aus · Halbzeit · alle 3 · 5 · 8 Min** – eine antippen = gespeichert, die Zeile klappt wieder zu. Jede Schublade (Zone 1, Zone 2, Grandzone) merkt sich ihre Wahl, auch nach dem Neustart. Per Dienst `schuetteln_setzen` gehen auch 1–30 Minuten. Standard: aus. |
| ↕️ **Ereignis „schütteln“** | `airfryer_control_schuetteln` – zur Halbzeit (einmal pro Garvorgang und Zone) oder **alle X Minuten**, je nachdem, was am ↕️-Knopf der Schublade steht. In der letzten Minute wird nicht mehr erinnert. Knopf auf Aus = kein Ereignis. |
| 📺 **↕️ in Karte und Laufband** | Zur Schüttel-Zeit blinkt 3 Minuten lang **„↕️ Jetzt schütteln!“** in der Zone und im Laufband (Rahmen orange) – fürs Küchen-Tablet und den Fire TV, auch für alle ohne Handy in der Tasche. Schublade auf (= geschüttelt) und es ist sofort weg. Kommt, sobald der ↕️-Knopf der Schublade nicht auf Aus steht. Attribute `jetzt_schuetteln` und `schuetteln_alle` (leer = aus, 0 = Halbzeit, sonst Minuten) am Zonen-Status. |
| ↕️ **Schütteln pro Liebling** | Pommes ja, Kuchen nein: Im Liebling-Formular ↕️ an- oder ausschalten, später unter ✏️ Bearbeiten ändern. Ein Liebling mit ↕️ aus stellt den Knopf der Schublade auf **Aus**, einer mit ↕️ an auf **Halbzeit** (nur wenn er aus war – „alle 5 Min“ bleibt also). |
| ⏰ **Vergessen zu starten?** | Nach „Senden“ wartet die Zone auf Start am Gerät. Steht sie **10 Minuten** so da (einstellbar 0–60, 0 = aus), zeigt die Karte „⏰ Wartet seit 10 Min – Start am Gerät vergessen?“, das Laufband wird orange, und es kommt **einmal** das Ereignis `airfryer_control_start_vergessen`. Mit Handys unter „Fertig melden an“ kommt auch „⏰ Vergessen zu starten?“ aufs Handy (Schalter „Auch ⏰ …“, Standard an). Attribute `wartet_seit` und `start_vergessen` am Zonen-Status. |
| 🕒 **Fertig um …** | Zeile antippen → bei „🕒 Fertig um“ die Uhrzeit eintippen, z. B. **18:30**. Die Integration rechnet **Uhrzeit minus Garzeit = Startzeit** und zeigt in Zeile und Laufband „🕒 Start um 18:12 → fertig um 18:30“ (auch im Küchen-Ticker der Einkaufsliste). Zur Startzeit (mit **⏱️ Vorlauf** schon etwas früher, Standard 2 Min, einstellbar unter ⚙️ › Integration, 0 = genau zur Startzeit) blinkt **„⏰ Jetzt starten!“**, es kommt **einmal** das Ereignis `airfryer_control_jetzt_starten` und mit Handys unter „Fertig melden an“ eine Nachricht. **Gestartet wird nie von allein** – Senden und Start drückst du selbst. Früh gesendet? Dann kommt „⏰ Start vergessen?“ erst 10 Minuten nach der Startzeit. Gart die Zone, ist die Uhrzeit erledigt; nie gestartet → 30 Minuten nach der Wunsch-Zeit weg. Ist die Uhrzeit heute schon vorbei, gilt morgen. Dienst `fertig_um_setzen`, Attribute `fertig_wunsch`, `start_um`, `jetzt_starten` am Zonen-Status. |
| 🧹 **Zone räumt sich auf** | **✕ Abbrechen** löscht „Was ist drin?“, „Fertig um“ und ↕️ „Jetzt schütteln!“ der Zone gleich mit. Geht die Fritteuse nach dem Garen direkt von „Fertig“ auf **Offline** (ausgeschaltet), wird die Zone ebenfalls geleert. Hängt doch mal etwas: Zone antippen → **🧹 Zone leeren** (Dienst `zone_leeren`). Lieblinge und der ↕️-Knopf bleiben immer. |
| ⏹️ **Alle abbrechen** | Wartet mindestens eine Zone auf Start am Gerät, steht über den Zonen **„⏹️ Alle abbrechen“** – bricht alle wartenden Zonen auf einmal ab und räumt sie auf. Was schon gart, läuft weiter. |
| ⏫ **„Fertig um“ aufgerundet** | Die Fritteuse zählt die Restzeit nur in ganzen Minuten und meldet „fertig“ erst, wenn die letzte Minute ganz um ist. Deshalb wird „Fertig um“ (Sensoren, Karte, Laufband, Küchen-Ticker) auf die **nächste volle Minute aufgerundet** (17:56:35 → 17:57). |
| 🔒 **Grandzone oder Zone 1/2** | Ist Zone 1 oder Zone 2 **an** (vorbereitet, heizt vor, gart, Pause, warmhalten), ist die **Grandzone grau und gesperrt** („🔒 Gesperrt – Zone 1 ist an“) – und andersherum. Bereit, fertig oder aus = wieder frei. Eine Zone, die selbst an ist, wird nie gesperrt (Abbrechen/Beenden geht immer). |
| 😴 **Programm verworfen** | Drückt nach „Senden“ keiner Start, wirft die Fritteuse das Programm nach ca. **5 Minuten** selbst weg (Cosori-Firmware). Dann steht „😴 Fritteuse hat das Programm verworfen“ in der Zeile mit dem Knopf **📤 Nochmal senden** und im Laufband „😴 … Programm verworfen – nochmal senden“. Deine Werte und „Was ist drin?“ bleiben stehen. Selbst abgebrochen zählt nicht. Attribut `verworfen` am Zonen-Status. |
| 🏷️ **Was ist drin?** | Zeile antippen → „🏷️ Was ist drin?“ eintippen, z. B. **Pommes**. Steht dann im Laufband („Zone 1 (Pommes): noch 12 Min · fertig 18:30 Uhr“), in der Zeile und in der Fertig-Meldung („Zone 1 (Pommes): fertig“). Ein ⭐ Liebling trägt seinen Namen selbst ein, wenn das Feld leer ist. Nach dem Garen (Zone wieder „Bereit“/„Aus“) wird es von selbst vergessen. Liegt in Home Assistant – alle Geräte sehen dasselbe. Dienst `inhalt_setzen`, Attribut `inhalt` am Zonen-Status. |
| ⭐ **Lieblings-Programme** | Programm, Temperatur und Zeit unter einem Namen speichern (z. B. „Pommes 200 °C, 18 min“), höchstens 12 pro Fritteuse. In der Karte ein Tipp = an die Zone senden (nur bereitstellen). Liegen in Home Assistant, nicht im Browser – Handy und Küchen-Tablet sehen dieselben. Sensor **„Lieblings-Programme“** (Wert = Anzahl, Attribute `lieblinge` und `zuletzt`). |
| 🕘 **Zuletzt gesendet** | Die letzten 5 Programme, die an die Fritteuse gingen – egal ob aus der Karte, per Schalter oder per Dienst. In der Karte zum nochmal Antippen. |
| 📤 **Senden (wie in der App)** | Pro Zone Programm, Temperatur und Garzeit einstellen und den Schalter **„Zone n senden / beenden“** auf An legen – wie „Senden“ in der VeSync-App. Die Fritteuse wacht auf und wartet, bis du am Gerät auf Start drückst. (Starten aus der Ferne sperrt Cosori in der EU.) |
| ⏹️ **Garen beenden** | Als Knopf für die ganze Fritteuse – und derselbe Schalter pro Zone: Aus = Zone beenden. |
| 🎛️ **Temperatur & Zeit ändern** | Eingabefelder pro Zone. Gart die Zone schon, gehen neue Werte direkt an die Fritteuse. |
| 🐢🐇 **Schlauer Takt** | Tut sie nichts: alle 60 Sekunden nachfragen (einstellbar). Arbeitet sie: alle 15 Sekunden. Verpasst sie mal eine Antwort, bleiben die letzten Werte stehen und es wird nach 5 Sekunden nochmal gefragt – „Offline“ steht erst da, wenn sie länger als 90 Sekunden schweigt. |
| 🛡️ **Datenschutz** | Dein Passwort wird nicht gespeichert, Kennungen werden überall geschwärzt. Details unten. |

</details>

---

## 📦 Installation

1. **HACS** öffnen (ab Home Assistant 2026.11: **Einstellungen › Marketplace**) → oben rechts **⋮ → Benutzerdefinierte Repositories**.
2. `https://github.com/misterm2310/airfryer-control` eintragen, Typ **Integration**, **Hinzufügen**.
3. Nach **Airfryer Control** suchen → ⋮ → **Neu herunterladen** → neueste Version wählen → **Herunterladen**.
4. **Home Assistant neu starten.**
5. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Airfryer Control.**
6. Mit **demselben Konto wie in der VeSync-App** anmelden, Region **EU** (Deutschland/Europa) wählen – fertig. 🎉

<details><summary>Ohne HACS (von Hand)</summary>

Den Ordner `custom_components/airfryer_control` nach `/config/custom_components/airfryer_control` kopieren und Home Assistant neu starten.
</details>

> 💡 **Tipp:** Die Fritteuse muss zuerst in der VeSync-App eingerichtet sein. Die App kannst du weiter benutzen – beides geht gleichzeitig.

---

## 👀 Was du danach bekommst

<details><summary>Alle Sensoren, Schalter und Knöpfe – <i>aufklappen</i></summary>

Pro Fritteuse ein Gerät. Die Namen hängen davon ab, wie deine Fritteuse in der App heißt (hier: „Fritteuse“) und ob dein Home Assistant auf Deutsch läuft:

| Entität | Was steht drin |
|---|---|
| `sensor.fritteuse_zustand` | Gesamtzustand (Attribut `rohwert` = was die Fritteuse wirklich gemeldet hat) |
| `sensor.fritteuse_restzeit` | Minuten bis fertig (gesamt) |
| `sensor.fritteuse_fertig_um` | Uhrzeit, wann alles fertig ist |
| `sensor.fritteuse_zone_1_…` / `zone_2_…` / `zone_3_…` (Grandzone) | Zustand, Restzeit, fertig um, Programm (nur beim Garen) |
| `select.fritteuse_zone_1_programm` / `zone_2_…` / `zone_3_…` | Programm für „Senden“: Heißluft, Braten, Backen, Grillen, Aufwärmen, Dörren. Beim Wechsel setzt es Temperatur und Zeit auf die Vorschlagswerte der Fritteuse. |
| `number.fritteuse_zone_1_temperatur_einstellen` | Temperatur der Zone (35–240 °C) – wird beim Senden mitgeschickt |
| `number.fritteuse_zone_1_garzeit_einstellen` | Garzeit der Zone in Minuten – wird beim Senden mitgeschickt. Grenzen je Programm: Heißluft 1–60, Braten 1–240, Backen 1–240, Grillen 1–30, Aufwärmen 1–60, Dörren 1–2880 (48 h); Dörren 34–95 °C |
| `switch.fritteuse_zone_1_senden_beenden` / `zone_2_…` / `zone_3_…` | **An = Werte an die Fritteuse senden** (sie wartet dann auf Start am Gerät). **Aus = Zone beenden.** Das Programm, Temperatur und Zeit stehen als Attribute dabei. |
| `binary_sensor.fritteuse_gart_gerade` | An, solange vorgeheizt, gegart oder kurz pausiert wird |
| `button.fritteuse_garen_beenden` | Stopp für die ganze Fritteuse |
| *Diagnose:* `binary_sensor.fritteuse_online`, `button.fritteuse_jetzt_aktualisieren`, `sensor.fritteuse_rohdaten` | Verbindung, sofort nachfragen, letzte Antwort der Cloud (ohne Kennungen) und welche Abfragen die Fritteuse ablehnt |

Einfache Fritteusen mit nur einer Kammer bekommen statt der Zonen-Sensoren einfach `…_solltemperatur` und `…_programm` (und `…_temperatur`, wenn sie eine meldet). Nach einem Update räumt die Integration Entitäten, die es nicht mehr gibt, selbst weg.

> ⏱️ **Wie oft wird nachgefragt?** Tut die Fritteuse nichts: alle 60 Sekunden (einstellbar unter Konfigurieren). Gart sie: alle 15 Sekunden. Das sind bei 20 Minuten Pommes rund 80 kleine Anfragen – für den Server ein Klacks.

</details>

---

## 🃏 Die fertigen Karten

Kommen mit der Integration und werden automatisch eingetragen: **Karte hinzufügen** → nach **Airfryer Control** suchen. 🎉

<details><summary>Zonen-Karte, Laufband, Match & Sync – <i>aufklappen</i></summary>

Du musst **nichts extra installieren** – die Integration bringt zwei Karten selbst mit und trägt sie automatisch bei den Dashboard-Ressourcen ein. Im Dashboard auf **Karte hinzufügen** gehen und nach **Airfryer Control** suchen (nach einem Update einmal die Seite neu laden).

| Karte | Was sie macht |
|---|---|
| `custom:airfryer-control-card` | Eine Zeile pro Zone (Zone 1, Zone 2, Grandzone) mit Status, „fertig um …“ und Knopf zum **Senden / Abbrechen / Beenden**. Wartet mindestens eine Zone auf Start, steht darüber **⏹️ Alle abbrechen**. Antippen der Zeile klappt direkt darunter **⭐ Lieblinge**, **🕘 Zuletzt gesendet**, Programm, Temperatur und Zeit auf (die Zeile bleibt stehen, nochmal antippen = zu) (Grenzen je Programm werden beachtet). Das (i) oben zeigt Credits, Spenden-Link und Datenschutz, das ⚙️ daneben die Einstellungen. |
| `custom:airfryer-control-ticker` | Das **Laufband**: „Fritteuse Zone 1 (Pommes): noch 12 Min · fertig 19:42 Uhr +++ Zone 2: Start um 19:30 Uhr → fertig um 19:48 Uhr“ (die Minuten zählen still runter). Rahmen **rot und blinkend**, wenn eine Zone fertig ist, **orange blinkender Rahmen** mit pulsierenden ↕️ zur Schüttel-Zeit oder bei ⏰ „Start vergessen?“, sonst türkis. Läuft nach der Uhrzeit – neu laden oder neuer Text = es läuft nahtlos weiter, statt vorne neu anzufangen (wie der Küchen-Ticker). Blendet sich aus, wenn nichts läuft. Optional mit weiteren Kochtimern (z. B. `sensor.einkaufsliste_kochtimer`). |

```yaml
type: custom:airfryer-control-card
title: Heißluftfritteuse
maskottchen: true   # 🍟 kleiner Airfryer mit Gesicht oben links (Standard: aus)
statuszeile: true   # 🟢 Leiste über der Karte: verbunden, Gruß, Version (Standard: an)
anleitung: true     # 📖 Knopf „Anleitung“ unter der Karte (Standard: an)
```
```yaml
type: custom:airfryer-control-ticker
hide_when_idle: true
extra_entities:
  - sensor.einkaufsliste_kochtimer
speed: 60      # Pixel pro Sekunde (20–200)
```

Die Handy-Seite und die Seitenleiste (Option „📌 In der Seitenleiste anzeigen“, standardmäßig aus) zeigen dieselben Karten. Das Maskottchen schaltest du für die Seitenleiste in denselben Optionen ein („🍟 Maskottchen in der Seitenleiste zeigen“).

**⚙️ Einstellungen in der Karte:** Das Zahnrad oben in der Karte öffnet eine Seite 1:1 wie die Einstellungen der Einkaufsliste: Suchfeld oben, Gruppen zum Aufklappen, Schalter direkt in der Zeile, und Antippen einer Zeile öffnet eine eigene Seite mit Erklärung:
- **👁️ Ansicht:** Schriftgröße (Kleiner / Standard / Größer) und Farben (Auto / Hell / Dunkel). Gilt nur auf diesem Gerät, z. B. größer auf dem Küchen-Tablet.
- **🍟 Karte:** Maskottchen, Leiste oben und Anleitung-Knopf an/aus, nur auf diesem Gerät. „Wie im Karten-Editor“ nimmt wieder die Werte aus dem Editor.
- **🔌 Integration** (nur Admins, auch in der Handy-App): Abfrage-Takt, Seitenleiste, Maskottchen in der Seitenleiste, ⏰ Vergessen zu starten? (Aus/5/10/15/20 Minuten) und 📲 Fertig melden an (Handys anhaken, dazu „↕️ auch aufs Handy“ und „⏰ Vergessen zu starten?“). Gilt für alle. Beim Speichern lädt die Integration kurz neu – du bleibst dabei auf der Seite, auch auf der Seite „Fritteuse“ in der Seitenleiste. Das Schütteln stellst du **nicht hier**, sondern am ↕️-Knopf jeder Schublade ein.
- **ℹ️ Über:** Anleitung, **📢 Was ist neu** und Credits.

**📢 Was ist neu** (wie bei der Einkaufsliste): In einer Beta steht oben ein oranger Kasten **🧪 Du bist in der Beta …** mit allem, was in dieser Beta-Reihe neu ist (höchste Beta oben). Darunter **„Die letzten Neuerungen bis Version …“** – höchstens 15, das Neueste oben, jeder Punkt mit fettem Stichwort und kurzer Erklärung (wie bei Kegelclub und Fixkosten). Ohne Beta gibt es nur die normale Liste.

**🔄 Neue Version da:** Hat Home Assistant schon eine neuere Version als die Karte, die dein Browser gerade geladen hat, steht über der Karte **„Neue Version … ist da – Neu laden“**. Ein Tipp lädt die Seite neu (in der Handy-App wird dabei auch der Zwischenspeicher erneuert). Gilt für Karte, Seitenleiste und Handy-App.

**⭐ Lieblinge & 🕘 Zuletzt gesendet:** Zeile antippen → oben stehen deine Lieblinge. Antippen = sofort an diese Zone senden (nur bereitstellen, Start am Gerät). **＋ Neu** öffnet ein Formular mit Name, Programm, Temperatur, Zeit und ↕️ Schütteln (vorbelegt mit der Einstellung unten). **✏️ Bearbeiten** → Liebling antippen = alles ändern, auch den Namen, 🗑️ = löschen. Ist der letzte weg, endet ✏️ von selbst. Darunter **🏷️ Was ist drin?** für den Inhalt der Zone. Darunter die letzten 5 gesendeten Programme. Gart die Zone gerade, sind die Knöpfe grau.

**📖 Anleitung:** eigene Seite mit ← zurück, Kapitel zum Aufklappen und Suchfeld. Beim ersten Start zeigt die Karte einmal einen 💡 Tipp.

Beide Karten haben einen Editor, passen sich Hell/Dunkel an und laufen auch flüssig auf dem Fire TV. Die Zonen werden automatisch gefunden. Die Karten reden nur mit deinem Home Assistant.

**📋 Match und 🔗 Sync (in der Karte):** In der aufgeklappten Zone übernimmt **„Einstellungen auf Zone 2 übernehmen“** Programm, Temperatur und Zeit auf die andere Zone (Match). Darüber sagt dir ein Hinweis, **wann du die andere Zone starten sollst, damit beide gleichzeitig fertig werden** (Sync), z. B. „Zone 2 in 4 Min starten“. Ehrlich: Die Cosori-Cloud bietet dafür keine bekannten Befehle. Deshalb ist das **meine eigene Lösung**: Die Karte rechnet nur und kopiert Werte. Gestartet wird weiterhin von dir am Gerät. Für die Grandzone gibt es beides nicht.

**🟰 Match senden / 🔗 Sync senden:** In der aufgeklappten Zone gibt es zusätzlich zwei Knöpfe (und die Dienste `match_senden` / `sync_senden`), die Match bzw. Sync wie in der VeSync-App an die Fritteuse schicken – **nur bereitstellen** (Zone steht auf „Wartet auf Start“), gestartet wird am Gerät. Match nimmt die Werte der Zone, in der du gerade bist. Beim Sync bekommt die kürzere Zone eine Wartezeit (Zustand „Wartet auf Sync-Start“ mit Restzeit). **Arbeitet eine Zone gerade, wird nichts gesendet** – die Fritteuse wird nie mittendrin umgestellt. ⚠️ Ehrlich: Den App-Befehl habe ich nachgebaut (`startMultiCook` mit `syncType` 1/2). An einer **Turbo Tower Pro** wurde er getestet, an der **TwinFry noch nicht**.

> 🧪 Die Karten sind noch **Beta** – wenn etwas hakt, sag Bescheid (Fehler melden, siehe unten).

</details>

<details><summary><b>🖼️ Dashboard ohne eigene Karte (nur HA-Kacheln)</b></summary>

```yaml
type: vertical-stack
cards:
  - type: tile
    entity: sensor.fritteuse_zustand
    name: Fritteuse
    icon: mdi:pot-steam
  - type: horizontal-stack
    cards:
      - type: tile
        entity: sensor.fritteuse_zone_1_restzeit
        name: Zone 1
      - type: tile
        entity: sensor.fritteuse_zone_2_restzeit
        name: Zone 2
  - type: tile
    entity: sensor.fritteuse_fertig_um
    name: Fertig um
  - type: entities
    entities:
      - entity: select.fritteuse_zone_1_programm
        name: Zone 1 Programm
      - entity: number.fritteuse_zone_1_temperatur_einstellen
        name: Zone 1 Temperatur
      - entity: number.fritteuse_zone_1_garzeit_einstellen
        name: Zone 1 Garzeit
      - entity: switch.fritteuse_zone_1_senden_beenden
        name: Zone 1 senden / beenden
      - entity: select.fritteuse_zone_2_programm
        name: Zone 2 Programm
      - entity: number.fritteuse_zone_2_temperatur_einstellen
        name: Zone 2 Temperatur
      - entity: number.fritteuse_zone_2_garzeit_einstellen
        name: Zone 2 Garzeit
      - entity: switch.fritteuse_zone_2_senden_beenden
        name: Zone 2 senden / beenden
  - type: tile
    entity: button.fritteuse_garen_beenden
    name: Alles stoppen
```

</details>

---

## 📱 Die Handy-App

<details><summary>Laufband und Zonen-Karte im Vollbild, ohne App-Store – <i>aufklappen</i></summary>

Die Integration bringt eine **eigene kleine Seite** mit: **`/airfryer_control/app/`** hinter deiner Home-Assistant-Adresse (z. B. `https://dein-name.ui.nabu.casa/airfryer_control/app/`). Sie zeigt das Laufband und die Zonenkarte im Vollbild.

1. Adresse auf dem Handy oder Tablet im Browser öffnen (Chrome/Safari, **nicht** in der HA-App). Die fertige Adresse zum Kopieren steht auch in der Karte unter **📖 Anleitung → 📱 Als App aufs Handy**.
2. **Anmelden** (mit deinem Home-Assistant-Konto, genau wie bei der Home-Assistant-App). Die Seite selbst enthält keine Daten.
3. Im Browser-Menü **„Zum Startbildschirm hinzufügen“** – fertig, das Symbol öffnet direkt die Fritteuse.

> ⚠️ **Nicht das Dashboard als Verknüpfung speichern!** Sonst landest du auf der Home-Assistant-Startseite. Richtig ist es, wenn die Adresse auf **`/airfryer_control/app/`** endet.

Der Knopf **🔅 Bildschirm anlassen** hält das Display an (praktisch für ein Küchen-Tablet).

**Ehrlich:** Ohne Netz geht an der Fritteuse nichts, denn jeder Befehl läuft über Home Assistant und die Cosori-Cloud. Deshalb zeigt die App dann **„Keine Verbindung“** und merkt sich **nie** einen Befehl, um ihn später nachzuschicken (ein verspäteter Start wäre gefährlich). Gespeichert wird nur das Programm, damit sie schnell startet. Hat Home Assistant schon eine **neuere Version**, steht oben **„🔄 Neue Version da – Neu laden“** (genau wie in der Karte und in der Seitenleiste). Für „Zum Startbildschirm“ und den Schnellstart braucht der Browser meist eine **https-Adresse** (z. B. Nabu Casa).

</details>

---

## 🤖 Für Automationen

<details><summary>Ereignisse „fertig“ und „schütteln“, fertige Beispiele und alle Dienste – <i>aufklappen</i></summary>

#### 🔔 Das Ereignis `airfryer_control_fertig`

Kommt, sobald etwas aufhört zu garen. Mit dabei:

| Feld | Beispiel | Bedeutung |
|---|---|---|
| `geraet` | `Fritteuse` | Name aus der App |
| `modell` | `CAF-TF101S-AEUR` | Modell |
| `zone` | `1`, `2`, `3` oder `alle` | Welche Zone fertig ist (`3` = Grandzone, `alle` = die ganze Fritteuse) |
| `zustand` | `fertig` | Zustand danach (`fertig`, `bereit`, `warmhalten` …) |
| `programm` | `AirFry` | Programm der Zone (falls bekannt) |
| `inhalt` | `Pommes` | 🏷️ Was drin war (falls eingetippt, sonst leer) |

#### 🍟 Beispiel: „Pommes sind fertig!“ aufs Handy

```yaml
alias: Fritteuse – Essen ist fertig
description: "Schickt eine Nachricht aufs Handy, sobald die Cosori-Fritteuse komplett fertig ist."
mode: single
triggers:
  - trigger: event
    event_type: airfryer_control_fertig
    event_data:
      zone: alle
conditions:
  # Wartungsschalter: Steht er auf „an“, bleibt es still.
  # Hast du keinen? Dann diese Bedingung einfach löschen.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: notify.mobile_app_dein_handy
    continue_on_error: true
    data:
      title: "🍟 Essen ist fertig!"
      message: "Die {{ trigger.event.data.geraet }} ist fertig. Guten Appetit!"
      data:
        ttl: 0
        priority: high
        sticky: true
        car_ui: true
        notification_icon: mdi:french-fries
        tag: fritteuse_fertig_01
```

> 💡 Nur Zone 1? Dann bei `event_data` statt `zone: alle` einfach `zone: 1` schreiben.

#### ↕️ Das Ereignis `airfryer_control_schuetteln`

Kommt zur **Halbzeit** (z. B. nach 9 von 18 Minuten) – einmal pro Garvorgang und Zone, nur bei Garzeiten ab 2 Minuten. Steht der ↕️-Knopf der Schublade auf „alle X Min“, kommt es öfter (nicht mehr in der letzten Minute). **Knopf auf Aus = kommt nicht** (Standard: aus). Startet Home Assistant mitten im Garen neu und die Hälfte ist schon um, kommt keine verspätete Erinnerung.

| Feld | Beispiel | Bedeutung |
|---|---|---|
| `geraet` | `Fritteuse` | Name aus der App |
| `modell` | `CAF-TF101S-AEUR` | Modell |
| `zone` | `1`, `2` oder `3` | Welche Zone (`3` = Grandzone) |
| `programm` | `AirFry` | Programm der Zone (falls bekannt) |
| `rest_minuten` | `9` | So lange gart sie noch |
| `garzeit_minuten` | `18` | Eingestellte Garzeit |
| `mal` | `1` | Die wievielte Erinnerung in diesem Garvorgang |
| `alle_minuten` | `0` | Wahl am ↕️-Knopf: `0` = Halbzeit, sonst alle X Minuten |
| `inhalt` | `Pommes` | 🏷️ Was drin ist (falls eingetippt) |

```yaml
alias: Fritteuse – Jetzt schütteln
description: "Erinnert zur Halbzeit per Handy-Nachricht daran, den Korb der Cosori-Fritteuse zu schütteln."
mode: queued
triggers:
  - trigger: event
    event_type: airfryer_control_schuetteln
conditions:
  # Wartungsschalter: Steht er auf „an“, bleibt es still.
  # Hast du keinen? Dann diese Bedingung einfach löschen.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: notify.mobile_app_dein_handy
    continue_on_error: true
    data:
      title: "↕️ Jetzt schütteln!"
      message: "Zone {{ trigger.event.data.zone }}: Halbzeit – noch {{ trigger.event.data.rest_minuten }} Minuten."
      data:
        ttl: 0
        priority: high
        notification_icon: mdi:french-fries
        tag: fritteuse_schuetteln_{{ trigger.event.data.zone }}
```

#### 🕒 Das Ereignis `airfryer_control_jetzt_starten`

Kommt **einmal** zur Startzeit (minus ⏱️ Vorlauf, Standard 2 Min), wenn bei einer Zone „🕒 Fertig um“ eingetragen ist (Startzeit = Wunsch-Zeit minus Garzeit). Es startet nichts – es sagt nur Bescheid.

| Feld | Beispiel | Bedeutung |
|---|---|---|
| `geraet` | `Fritteuse` | Name aus der App |
| `modell` | `CAF-TF101S-AEUR` | Modell |
| `zone` | `1`, `2` oder `3` | Welche Zone (`3` = Grandzone) |
| `inhalt` | `Pommes` | 🏷️ Was drin ist (falls eingetippt) |
| `fertig_um` | `2026-11-25T17:30:00+00:00` | Wunsch-Zeit (UTC) |
| `minuten` | `18` | Mit dieser Garzeit wurde gerechnet |

#### ⏰ Das Ereignis `airfryer_control_start_vergessen`

Kommt **einmal**, wenn eine Zone länger als eingestellt (Standard 10 Minuten) auf **Start am Gerät** wartet. 0 Minuten = aus.

| Feld | Beispiel | Bedeutung |
|---|---|---|
| `geraet` | `Fritteuse` | Name aus der App |
| `modell` | `CAF-TF101S-AEUR` | Modell |
| `zone` | `1`, `2` oder `3` | Welche Zone (`3` = Grandzone) |
| `programm` | `AirFry` | Programm der Zone (falls bekannt) |
| `wartet_minuten` | `10` | So lange wartet sie schon |
| `inhalt` | `Pommes` | 🏷️ Was drin ist (falls eingetippt) |

```yaml
alias: Fritteuse – Start vergessen
description: "Sagt per Alexa/Google-Lautsprecher Bescheid, wenn an der Cosori-Fritteuse nach dem Senden niemand auf Start gedrückt hat."
mode: single
triggers:
  - trigger: event
    event_type: airfryer_control_start_vergessen
conditions:
  # Wartungsschalter: Steht er auf „an“, bleibt es still.
  # Hast du keinen? Dann diese Bedingung einfach löschen.
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: tts.speak
    continue_on_error: true
    target:
      entity_id: tts.google_translate_de_de
    data:
      media_player_entity_id: media_player.kueche
      message: "Die Fritteuse wartet seit {{ trigger.event.data.wartet_minuten }} Minuten auf Start. Bitte am Gerät drücken."
```

> 💡 Eine Handy-Nachricht brauchst du dafür nicht selbst zu bauen: ⚙️ › Fertig melden an › „Auch ⏰ Vergessen zu starten?“ macht das schon.

#### 🛠️ Dienste

| Dienst | Was er tut |
|---|---|
| `airfryer_control.senden_testen` | **Für Bastler, nur Admins:** schickt `zone`, `temperatur`, `minuten`, `programm` an die Fritteuse (ohne zu starten) und zeigt, welche Schreibweise sie angenommen hat. Ohne `variante` werden die sicheren Schreibweisen der Reihe nach probiert, bis eine klappt (nie mit Start). 🍗 Bei der Dual Blaze (CAF-P583S) kommen dabei zusätzlich Test-Schreibweisen dran, bei denen je ein Feld anders ist (`single_ohne_konto`, `single_ohne_zusatz`, `single_modus_klein`, `single_ohne_rezept`, `single_schritte`, `single_ohne_vorheizen`, `single_linkage`, `single_als_multi`) – auch die starten nichts. Die angenommene wird gemerkt und von „Senden“ zuerst benutzt. Die EU-Version (CAF-P583S-KEU) will die Konto-Nummer als `accountId` (kleines d) – das ist seit 1.0.6 Standard, `single_app_gross` (`accountID`) bleibt als Ausweich. |
| `airfryer_control.garen_beenden` | Stopp. |
| `airfryer_control.programm_senden` | **Für alle Nutzer** (auch ohne Admin-Rechte, z. B. für die Einkaufsliste): schickt `zone`, `temperatur`, `minuten`, `programm` an die Fritteuse – **nur zum Bereitstellen**, sie startet nie von selbst. Temperatur und Zeit werden auf den Bereich des Programms gesetzt. Ohne `geraet` wird die einzige Fritteuse genommen. Antwort: `ok`, `ergebnis` und bei Fehler `fehler`/`code`. Extras für andere Integrationen siehe unten. |
| `airfryer_control.liebling_speichern` | **Für alle Nutzer:** ⭐ speichert `name`, `programm`, `temperatur`, `minuten` als Liebling (gleicher Name = überschreiben, mit `alter_name` umbenennen – bleibt an seinem Platz, höchstens 12 pro Fritteuse, Werte werden auf die Grenzen des Programms gesetzt). `schuetteln: false` = ↕️ aus: stellt den Knopf der Schublade beim Senden auf Aus (Standard: an). Ohne `geraet` wird die einzige Fritteuse genommen. |
| `airfryer_control.inhalt_setzen` | **Für alle Nutzer:** 🏷️ `inhalt` (z. B. „Pommes“, höchstens 40 Zeichen) für `zone` merken – steht im Laufband und in der Fertig-Meldung, nach dem Garen wird es vergessen. Leer = löschen. Optional `schuetteln: false` = bei diesem Garen nicht ans Schütteln erinnern. |
| `airfryer_control.schuetteln_setzen` | **Für alle Nutzer:** ↕️ stellt den Schütteln-Knopf einer `zone` (`1`, `2`, `3`) ein: `wie_oft` = `aus`, `halbzeit` oder eine Zahl 1–30 (alle X Minuten). Bleibt für die Schublade gemerkt. Ohne `geraet` wird die einzige Fritteuse genommen. |
| `airfryer_control.zone_leeren` | **Für alle Nutzer:** 🧹 löscht bei `zone` „Was ist drin?“, „Fertig um“ und ↕️ „Jetzt schütteln!“. Lieblinge und ↕️-Knopf bleiben, an die Fritteuse geht nichts. |
| `airfryer_control.fertig_um_setzen` | **Für alle Nutzer:** 🕒 `uhrzeit` (z. B. `18:30`) für `zone` – wann es fertig sein soll. Das nächste 18:30 (heute schon vorbei = morgen). Leer = löschen. Startet **nie** etwas. |
| `airfryer_control.liebling_loeschen` | **Für alle Nutzer:** löscht einen Liebling über seinen `name`. |
| `airfryer_control.garzeit_plus` | **Nur noch für Automationen** (die Knöpfe +1 / +3 sind seit 1.0.6 aus der Karte raus). **Für alle Nutzer:** ⏱️ `minuten` (1–30, Standard 1) dazu für `zone`. Gart die Zone: laufende Zeit wird länger (TwinFry: Fehlermeldung, sie lehnt das ab). Wartet auf Start: Programm mit neuer Zeit nochmal bereitstellen. Fertig/warmhalten: dasselbe Programm nochmal bereitstellen (Start am Gerät). Sonst: nur das Zeit-Feld. Antwort (freiwillig): `ergebnis` = `verlaengert`, `neu_bereitgestellt`, `bereitgestellt` oder `gemerkt`, dazu `minuten`. |
| `airfryer_control.faehigkeiten` | **Für alle Nutzer, nur lesen:** Programme, Temperatur- und Zeitgrenzen und Zonen einer Fritteuse – jeweils mit Angabe, ob **bestätigt** oder nur **geschätzt**. Dazu `verbindung`, `letzte_meldung` und `revision`. |
| `airfryer_control.match_senden` | **Match:** schickt Programm, Temperatur und Zeit einer Zone (`quelle`, Standard 1) an beide Zonen. Nur bereitstellen – gestartet wird am Gerät. Arbeitet eine Zone, wird nichts gesendet. Extras siehe „Für andere Integrationen“. |
| `airfryer_control.sync_senden` | **Sync:** schickt beide Zonen mit ihren Zeiten; die kürzere Zone wartet (Zustand „Wartet auf Sync-Start“), damit beide zusammen fertig werden. Nur bereitstellen – Start am Gerät. Arbeitet eine Zone, wird nichts gesendet. Extras siehe „Für andere Integrationen“. |
| `airfryer_control.befehl_senden` | **Für Bastler, nur Admins:** schickt einen App-Befehl (z. B. `getAirfryerMultiStatus`) und zeigt die Antwort – ohne Konto-Daten. Damit finden wir in der Beta heraus, was die Fritteuse alles versteht. |

</details>

<details><summary><b>🔌 Für andere Integrationen (z. B. Airfryer Recipes) – 🧪 Beta</b></summary>

Andere Integrationen sollen **nicht** an der Cloud vorbei bauen. Sie benutzen einfach die Dienste oben. Anmeldung und Gerätekommunikation bleiben komplett bei Airfryer Control.

**`programm_senden` – Extras (alle freiwillig, ohne sie läuft alles wie bisher):**

| Feld | Was es tut |
|---|---|
| `variante` | Genau diese sichere Schreibweise (`multi_app`, `multi_app_celsius`, `multi_app_zone0`, Dual Blaze: `single_app`, `single_app_gross`, `single_app_celsius` und die Test-Schreibweisen). Die startende Form ist hier nie erlaubt. |
| `einmal: true` | **Genau ein Befehl.** Keine zweite Schreibweise, keine automatische Wiederholung nach neuer Anmeldung. Ist das Token abgelaufen, kommt `abgelehnt` (nichts gesendet) – beim nächsten Versuch wird vorher angemeldet. |
| `streng: true` | Werte außerhalb der Programm-Grenzen werden **abgelehnt** (`fehler: ausserhalb_grenzen` mit `grenzen`) statt still angepasst. |
| `bestaetigen: true` | Nach dem Senden bis zu 3-mal (ca. 6 s) nachsehen, ob die Zone die Werte wirklich zeigt → `bestaetigt: true/false` und `am_geraet`. |
| `inhalt` | 🏷️ Was reinkommt (z. B. „Pommes“) – wird nach dem Annehmen für die Zone gemerkt. |
| `schuetteln` | `false` = ↕️-Knopf dieser Schublade auf Aus (z. B. Kuchen), `true` = auf Halbzeit, wenn er aus war. |

**Antwort:** `ok`, `ergebnis`, `variante`, `versuche`, `gesendet` (was wirklich rausging), `revision_vorher`, bei Fehler `fehler`/`code`.

| `ergebnis` | Bedeutet |
|---|---|
| `angenommen` | Die Cloud hat den Befehl angenommen. Ob die Werte am Gerät stehen, sagt erst `bestaetigt`. |
| `abgelehnt` | Sicher **nicht** ausgeführt (Fehlercode, Fritteuse offline, Anmeldung abgelaufen, außerhalb der Grenzen). |
| `unbekannt` | Verbindung weg, Zeitüberschreitung oder die Fritteuse antwortet nicht rechtzeitig: Der Befehl **kann** angekommen sein. Es wird dann **nie** automatisch eine weitere Schreibweise geschickt – erst an der Fritteuse nachsehen. |

**`match_senden` / `sync_senden` – Extras (alle freiwillig):**

| Feld | Was es tut |
|---|---|
| `zone1`, `zone2` | Eigene Werte pro Zone, z. B. `{programm: airfry, temperatur: 200, minuten: 12}`. Ohne sie gelten die Einstellungen der Karte. Sync braucht beide oder keine. |
| `quelle` | Nur Match: Von welcher Zone (1 oder 2) die Werte kommen. Standard 1. |
| `einmal: true` | Genau ein Befehl, keine Wiederholung nach neuer Anmeldung. |
| `streng: true` | Werte außerhalb der Grenzen werden abgelehnt statt angepasst. |
| `zuruecksetzen: false` | Schon vorbereitete Zonen **nicht** zurücksetzen, sondern abbrechen (`fehler: zone_vorbereitet`). |

**Antwort:** `ok`, `ergebnis` (`angenommen`/`abgelehnt`/`unbekannt`), `art` (`match`/`sync`), `gesendet` (Werte je Zone), `revision_vorher`, bei Fehler `fehler`. Mögliche `fehler`: `zone_arbeitet` (eine Zone kocht gerade – nichts gesendet), `zone_vorbereitet`, `zuruecksetzen_dauert`, `offline`, `beide_zonen_noetig`, `quelle_fehlt`, `programm_unbekannt`, `ausserhalb_grenzen`. Ohne Antwort-Abfrage (normale Automation) gibt es wie bisher eine Fehlermeldung.

**Wie frisch sind die Daten?** War die Verbindung zu Home Assistant weg (Funkloch, Fire TV im Standby) und ist sie wieder da, drückt die Karte im Hintergrund einmal „Jetzt aktualisieren“ – höchstens alle 30 Sekunden, eine Abfrage für alle Karten. Befehle werden dabei nie nachgeschickt. Der Status-Sensor der Fritteuse und jeder Zonen-Status haben die Attribute `letzte_meldung` (Zeitpunkt der letzten echten Antwort), `verbindung` (`ok`, `offline`, `fehler`) und `revision` (zählt hoch, sobald sich die Antwort der Fritteuse ändert – praktisch, um Änderungen zwischen Vorschau und Bestätigung zu erkennen). Zonen haben zusätzlich `gemeldet`: `false` heißt, die Fritteuse hat diese Zone gerade **gar nicht** gemeldet. Der Zustand zeigt dann aus Gewohnheit „Bereit“ (damit bestehende Automationen nicht brechen), ist aber nicht bestätigt.

**Ehrlich:** Programme und Grenzen hat Marco an der **TwinFry** in der VeSync-App abgelesen. „Senden“ ist dort nur für **Heißluft** bestätigt. Für alle anderen Modelle (z. B. Turbo Tower Pro CAF-DC111S) meldet `faehigkeiten` die Werte als `geschaetzt`/`ungeprueft`, bei der Dual Blaze CAF-P583S als `pyvesync`.

</details>

---

## 🛡️ Datenschutz

Kurz gesagt: **Es redet nur Home Assistant mit dem VeSync-Server – genau wie deine App. Sonst niemand.**

<details><summary>Was gespeichert wird, was ins Internet geht, was geschwärzt wird – <i>aufklappen</i></summary>

**Was wird gespeichert?** (in Home Assistant, Datei `/config/.storage/core.config_entries`, also auch in deinen HA-Backups)
- deine **E-Mail** des VeSync-Kontos,
- **nicht** dein Passwort, sondern nur sein **MD5-Wert**. Den braucht VeSync zum Anmelden – auch die App schickt nie das Passwort selbst. ⚠️ Ehrlich: Mit diesem Wert kann man sich bei VeSync anmelden. Behandle deine Backups also wie einen Schlüssel.
- eine **zufällige Geräte-Kennung** für Home Assistant (wie ein „Handy“ in deinem Konto),
- deine Einstellungen (Takt, Zeiteinheit).

**Was geht ins Internet – und wohin?**
- Nur zu **VeSync** (`smartapi.vesync.eu` bzw. `smartapi.vesync.com` – der Server hinter der App).
- Anmeldung, Geräteliste, Zustand der Fritteuse (alle 15–60 Sekunden) und deine Befehle (Start/Stopp).
- **Nichts** geht an mich, an GitHub oder an andere Firmen. Keine Statistik, kein „nach Hause telefonieren“.

**Was wird geschwärzt?** Token, Konto-Nummer, Geräte-Nummern (cid/uuid/MAC), E-Mail und Bild-Links – im Sensor „Rohdaten“, in „Diagnose herunterladen“ und in den Antworten von „Befehl senden“. Ins Protokoll schreibt die Integration weder Passwort noch Token.

**Was passiert beim Entfernen?** Integration löschen = alles oben Gespeicherte ist aus Home Assistant weg. Dein VeSync-Konto und die App bleiben, wie sie sind. Wer ganz sichergehen will, ändert danach in der App sein Passwort – dann ist auch der alte MD5-Wert wertlos.

</details>

---

## 🙈 Ehrlich gesagt: Was (noch) nicht geht

Kurz: **inoffiziell**, **kein Start aus der Ferne** (sperrt Cosori in der EU), und manches ist **nur an der TwinFry** geprüft.

<details><summary>Alle Einschränkungen im Detail – <i>aufklappen</i></summary>

- **Inoffiziell.** Cosori/VeSync bieten keine offene Schnittstelle. Ändern sie etwas am Server, kann die Integration ausfallen, bis sie angepasst ist.
- **Starten aus der Ferne:** In der EU erlaubt Cosori das **nicht** – darum gibt es keinen Start-Knopf. „Senden“ weckt die Fritteuse nur auf; gestartet wird am Gerät.
- **„Senden“ ist neu.** Der Befehl (`startMultiCook` mit `readyStart: true`) stammt von einer Schwester-Fritteuse (Cosori Turbo Tower Pro, pyvesync). An der TwinFry stellt er das Programm bereit; die Zone steht dann auf „Wartet auf Start“ und wartet auf den Start-Knopf am Gerät. Bestätigt ist bisher nur das Programm **Heißluft (AirFry)**. Die Rezept-Nummern der anderen Programme kommen jetzt aus pyvesync (dort aus der VeSync-App gelesen), vorher waren sie geraten. ⚠️ Mit `readyStart: false` **startet** die TwinFry sofort – das schickt die Integration nie von selbst (nur im Dienst „Senden testen“ mit `variante: multi_app_startet`).
- **Match/Sync und schon vorbereitete Zonen:** Hast du vorher einzelne Zonen mit „Senden“ vorbereitet, setzt die Integration diese (und **nur** diese) vor Match/Sync zurück. Gemeldet an einer Turbo Tower Pro Smart. **Arbeitet irgendeine Zone, wird gar nichts gesendet und nichts beendet.**
- **Pausieren/Fortsetzen:** Den Befehl dafür kennen wir noch nicht sicher – darum gibt es (noch) keinen Knopf.
- **Zone einzeln beenden** schickt den Befehl so, wie die App es nach heutigem Wissen tut (`endCook` mit Zone). Lehnt die Fritteuse ab, bekommst du eine Meldung mit dem Grund.
- **Zeit/Temperatur beim Garen ändern:** Die **TwinFry lehnt das ab** (`setTimeOrTemp`, Code 11030000, gemeldet in #8), und pyvesync kennt keinen anderen Befehl dafür. Darum: bei der TwinFry sind +1/+3 beim Garen ausgeblendet, und die Zahlenfelder Zeit/Temperatur melden beim Garen „bitte am Gerät ändern“ (der Wert bleibt, wie er war). Andere Modelle probieren es weiter.
- **Feldnamen:** Den Stillstand der TwinFry kennen wir aus einer echten Antwort, die Werte **während des Garens** noch nicht. Zeigt ein Sensor Quatsch, schau in `sensor.…_rohdaten` – dort steht, was die Fritteuse wirklich geschickt hat.
- **Dual Blaze CAF-P583S (ein Korb):** Hat ein eigenes Profil mit ihren Programmen (Heißluft, Überbacken, Braten, Backen, Hähnchen, Steak, Fisch, Gemüse, Pommes, Tiefkühl, Aufwärmen) und dem passenden Befehl `startCook`. Ihre Steuerung erscheint als **Zone 1**. Programme, Grenzen und Befehl stammen aus pyvesync, an einer echten P583S ist es **noch nicht getestet** (Tester gesucht, siehe Issue #10). Die Garzeit ist bis 60 Minuten geschätzt. ⏱️ Weil sie nur eine **Gesamt-Restzeit** meldet, bekommt Zone 1 genau diese Restzeit (und damit auch „fertig um“ in Karte, App und Laufband) – seit 1.0.7.
- **Ältere 3,7/5,8-Quart-Modelle** (CS…): nur Anzeige, kein Start. Für die gibt es auch die offizielle VeSync-Integration.

</details>

---

## 🍳 Du hast ein anderes Modell?

<details><summary>Was geht und wie du hilfst, dass dein Modell dazukommt – <i>aufklappen</i></summary>

Getestet ist Airfryer Control bisher nur an der **Cosori Dual Blaze TwinFry (CAF-TF101S)**. Andere Modelle tauchen zwar automatisch auf, aber:

- **Neue Modelle (CA…)** bekommen Anzeige und Steuerung. Ob Start, Temperatur- und Zeitgrenzen und die Programme bei deinem Modell stimmen, ist **nicht geprüft**.
- **Ältere Modelle (CS…)** bekommen nur die Anzeige.
- Ein Modell mit anderen Programmen kennt die Integration nicht. Die Programm-Nummern muss jemand an einem echten Gerät ablesen.

**So hilfst du, dass dein Modell dazukommt:**
1. Installiere die Integration und lass die Fritteuse einmal **an**, am besten mit laufendem Programm.
2. Lade die Datei über **Geräte & Dienste → Airfryer Control → ⋮ → Diagnose herunterladen** herunter. Kennungen, E-Mail und Token sind dort schon geschwärzt.
3. Schreibe ein [Issue](https://github.com/misterm2310/airfryer-control/issues) mit **Modellnummer** (steht am Gerät und in der App), der Diagnose-Datei und den **Grenzen aus der VeSync-App** (kleinste/größte Temperatur und Zeit je Programm).

Daraus kann das Modell sauber eingebaut werden. Ohne diese Daten wäre es geraten.

</details>

---

## ❓ Häufige Fragen

**Die Restzeit ist 60-mal zu groß oder zu klein.** Geräte & Dienste → Airfryer Control → **Konfigurieren** → „Zeitangaben der Fritteuse“ auf **Sekunden** oder **Minuten** stellen.

**Der Zustand steht auf „Offline“.** Die Fritteuse ist für die Cloud nicht erreichbar (Stecker, WLAN). Geht's in der App? Wenn ja: einmal `button.…_jetzt_aktualisieren` drücken.

**Muss ich die offizielle VeSync-Integration löschen?** Nein, beide können parallel laufen.

**Mein Modell wird nicht gefunden.** Dann ist es keine Fritteuse laut Cloud (Gerätetyp beginnt nicht mit CA/CS). Mach ein Issue auf, mit Modellnummer vom Typenschild.

**Wann kommen neue Versionen?** Offizielle Versionen immer **sonntags**. An den anderen Tagen gibt es nur **Test-Versionen (Beta)**. Die siehst du in HACS (ab Home Assistant 2026.11: Einstellungen › Marketplace), wenn du ⋮ → „Neu herunterladen“ wählst und **„Beta-Versionen anzeigen“** einschaltest.

**⏳ Wann kommt die nächste Beta?** Ehrlich gesagt: Ich baue die Integrationen mit Hilfe von Claude (KI). Wie schnell neue Betas kommen, hängt davon ab, wie viel Claude-Kontingent (Tokens) gerade frei ist. Ist es aufgebraucht, muss ich warten, bis es wieder aufgefüllt ist – keine Tokens, keine Betas. 😅 Danke für eure Geduld und euer Verständnis! 🙏

---

## 💙 Gefällt dir Airfryer Control?

⭐ **Gefällt dir die Karte? Gib uns einen Stern:** Auf [GitHub](https://github.com/misterm2310/airfryer-control) oben rechts auf „⭐ Star“ tippen (kostenloses GitHub-Konto nötig) – so sehe ich, wie vielen die Integration gefällt, und andere finden sie leichter. Den Knopf gibt es auch in der Karte unter (i) → Credits.

📊 **Download-Zähler:** Das Schild „Downloads“ oben zählt, wie oft die fertige ZIP-Datei der Releases (Betas und offizielle Versionen zusammen) geladen wurde. Das zählt nur GitHub, von dir wird nichts übertragen. In der Karte unter (i) → Credits steht dieselbe Zahl als „📥 rund N Downloads (Stand letztes Release)“: Beim Release schreibt GitHub die Summe in die Datei `www/downloads.json`, die mit der ZIP kommt. Die Karte fragt dafür **nicht** im Internet nach, deshalb wächst die Zahl erst mit dem nächsten Release.

Sie ist und bleibt **kostenlos**. Wenn du magst, kannst du mir ganz freiwillig eine kleine Spende per PayPal schicken: [paypal.me/MarcoStrickmann](https://paypal.me/MarcoStrickmann). Den Link gibt es auch in der Karte unter (i) → Credits. Danke! 🙏

[![PayPal](https://img.shields.io/badge/PayPal-Spenden-0070BA?logo=paypal&logoColor=white)](https://paypal.me/MarcoStrickmann)

---

## 💡 Ideen, Wünsche und Fehler

- **Idee oder Wunsch?** Schreib sie bei den [Diskussionen](https://github.com/misterm2310/airfryer-control/discussions).
- **Etwas funktioniert nicht?** Mach ein [Issue](https://github.com/misterm2310/airfryer-control/issues) auf. Am hilfreichsten: Modellnummer, Version und die Datei aus **Geräte & Dienste → Airfryer Control → ⋮ → Diagnose herunterladen** (Kennungen sind dort schon geschwärzt).

---

## 🧪 Für Entwickler

<details><summary>Tests – <i>aufklappen</i></summary>

```bash
pip install -r requirements_test.txt
pytest -q
```

Die Tests laufen mit einer Attrappe der Cloud – es wird nichts ins Internet geschickt.

</details>

Gemacht von **Mister-M** mit Hilfe von **Claude** · Anmelde-Ablauf und Befehle aus [ioBroker.vesync](https://github.com/TA2k/ioBroker.vesync) (MIT) und [pyvesync](https://github.com/webdjoe/pyvesync) (MIT) – danke! 🙏 · Kein offizielles Produkt von Cosori, VeSync oder Arovast. Lizenz: [MIT](LICENSE)
