"""Tests mit einem echten (Test-)Home-Assistant und einer Attrappe der Cloud."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.airfryer_control.core.api import (
    AirfryerAuthError,
    AirfryerConnectionError,
    AirfryerDeviceOffline,
    AirfryerError,
    hash_password,
)
from custom_components.airfryer_control.const import DOMAIN, EVENT_FINISHED, EVENT_SHAKE
from custom_components.airfryer_control.diagnostics import (
    async_get_config_entry_diagnostics,
)

CID = "geheime-cid-123"
DEVICE = {
    "cid": CID,
    "uuid": "geheime-uuid",
    "deviceType": "CAF-TF101S-AEUR",
    "deviceName": "Fritteuse",
    "configModule": "WiFi_AirFryer_CAF-TF101S_EU",
    "deviceRegion": "EU",
}
LAMP = {"cid": "lampe", "deviceType": "ESL100", "deviceName": "Lampe", "configModule": "bulb"}


def cooking_multi(z1: int = 400, z2: int = 650) -> dict[str, Any]:
    return {
        "statusList": [
            {"chamber": 1, "cookStatus": "cooking", "cookLastTime": z1, "cookTemp": 200,
             "currentTemp": 190, "mode": "AirFry"},
            {"chamber": 2, "cookStatus": "cooking", "cookLastTime": z2, "cookTemp": 180,
             "mode": "Roast"},
        ],
        "totalTimeRemaining": max(z1, z2),
    }


def finished_multi() -> dict[str, Any]:
    return {
        "statusList": [
            {"chamber": 1, "cookStatus": "cookEnd", "cookLastTime": 0},
            {"chamber": 2, "cookStatus": "cookEnd", "cookLastTime": 0},
        ],
        "totalTimeRemaining": 0,
    }


def real_twinfry(status: str = "standby", remaining: int = 0, set_time: int = 0, temp: int = 0):
    """Echte Antwort von Marcos TwinFry (getAirfryerMultiStatus), 20.10.2026."""
    zone = {
        "cookStatus": status, "startTime": 0, "recipeType": 3, "recipeId": 14,
        "recipeName": "", "upc": "", "holdTime": 0, "cookSetTime": set_time,
        "cookTemp": temp, "mode": "AirFry", "currentRemainingTime": remaining,
        "totalTimeRemaining": remaining,
    }
    return {
        "statusList": [
            {**zone, "chamber": 1},
            {**zone, "chamber": 2, "cookStatus": "standby", "currentRemainingTime": 0,
             "cookSetTime": 0, "cookTemp": 0, "totalTimeRemaining": 0},
        ],
        "tempUnit": "c",
        "syncType": 0,
        "workChamber": 0,
    }


class FakeApi:
    """Attrappe der VeSync-Cloud."""

    instances: list[FakeApi] = []
    login_error: Exception | None = None
    devices: list[dict[str, Any]] = [DEVICE, LAMP]
    status: dict[str, Any] = {"cookStatus": "cooking"}
    multi: dict[str, Any] = cooking_multi()
    offline = False
    status_rejected = False
    reject: set[str] = set()
    reject_code = 11000000
    timeout: set[str] = set()

    def __init__(self, session, email, password_md5, region, terminal_id, time_zone="x"):
        self.email = email
        self.password_md5 = password_md5
        self.region = region
        self.calls: list[tuple[str, dict[str, Any] | None]] = []
        self.retries: list[bool] = []
        self.extras: list[dict[str, Any] | None] = []
        FakeApi.instances.append(self)

    @property
    def account_id(self) -> str:
        return "konto-42"

    async def login(self) -> None:
        if FakeApi.login_error:
            raise FakeApi.login_error

    async def get_devices(self):
        return list(FakeApi.devices)

    async def bypass_v2(self, device, method, data=None, *, retry=True, payload_extra=None):
        self.calls.append((method, data))
        self.retries.append(retry)
        self.extras.append(payload_extra)
        if method in FakeApi.timeout:
            raise AirfryerConnectionError("VeSync-Server nicht erreichbar: Zeitüberschreitung")
        if FakeApi.offline:
            raise AirfryerDeviceOffline("offline", -11300030)
        if method == "getAirfryerStatus":
            if FakeApi.status_rejected:
                raise AirfryerError("„getAirfryerStatus“ vom Gerät abgelehnt (Code 11030000)", 11030000)
            return dict(FakeApi.status)
        if method == "getAirfryerMultiStatus":
            return dict(FakeApi.multi)
        if method in FakeApi.reject:
            raise AirfryerError(
                f"„{method}“ vom Gerät abgelehnt (Code {FakeApi.reject_code})", FakeApi.reject_code
            )
        if method == "kaputt":
            raise AirfryerError("„kaputt“ abgelehnt", 11000000)
        return {"cid": CID, "ok": 1}

    async def bypass_v1_status(self, device):
        return {}


@pytest.fixture(autouse=True)
def fake_api():
    FakeApi.instances = []
    FakeApi.login_error = None
    FakeApi.reject = set()
    FakeApi.reject_code = 11000000
    FakeApi.timeout = set()
    FakeApi.devices = [DEVICE, LAMP]
    FakeApi.status = {"cookStatus": "cooking"}
    FakeApi.multi = cooking_multi()
    FakeApi.offline = False
    FakeApi.status_rejected = False
    with (
        patch("custom_components.airfryer_control.AirfryerApi", FakeApi),
        patch("custom_components.airfryer_control.config_flow.AirfryerApi", FakeApi),
    ):
        yield FakeApi


def make_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="marco@example.com",
        title="marco@example.com",
        data={
            "email": "marco@example.com",
            "password_md5": hash_password("geheim"),
            "region": "eu",
            "terminal_id": "ABC",
        },
    )


async def setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def eid(hass: HomeAssistant, platform: str, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{CID}_{key}")
    assert entity_id, f"{platform} {key} fehlt"
    return entity_id


# ---------------------------------------------------------------- Einrichtung
async def test_config_flow_stores_only_hash(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"email": " Marco@Example.com ", "passwort": "geheim", "region": "eu"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    data = result["data"]
    assert data["email"] == "Marco@Example.com"
    assert data["password_md5"] == hash_password("geheim")
    assert "geheim" not in str(data)
    assert len(data["terminal_id"]) == 32


async def test_config_flow_wrong_password(hass: HomeAssistant, fake_api) -> None:
    fake_api.login_error = AirfryerAuthError("nein")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"email": "a@b.de", "passwort": "x", "region": "eu"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "anmeldung_falsch"}


async def test_config_flow_no_fryer(hass: HomeAssistant, fake_api) -> None:
    fake_api.devices = [LAMP]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"email": "a@b.de", "passwort": "x", "region": "eu"}
    )
    assert result["errors"] == {"base": "keine_fritteuse"}


async def test_options_flow(hass: HomeAssistant) -> None:
    entry = await setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"intervall": 120, "zeiteinheit": "minuten"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"intervall": 120, "zeiteinheit": "minuten", "sidebar": False, "maskottchen": False, "melden_an": [], "melden_schuetteln": False, "start_vergessen": 10, "melden_vergessen": True, "vorlauf": 2}


async def test_reauth_when_login_fails(hass: HomeAssistant, fake_api) -> None:
    fake_api.login_error = AirfryerAuthError("abgelaufen")
    entry = make_entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


# --------------------------------------------------------------- Sensoren
async def test_sensors_while_cooking(hass: HomeAssistant) -> None:
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "status")).state == "gart"
    assert hass.states.get(eid(hass, "sensor", "restzeit")).state == "11"  # 650 s → 11 min
    assert hass.states.get(eid(hass, "sensor", "zone1_restzeit")).state == "7"
    assert hass.states.get(eid(hass, "sensor", "zone2_programm")).state == "Roast"
    assert hass.states.get(eid(hass, "sensor", "zone1_temperatur")).state == "190"
    assert hass.states.get(eid(hass, "sensor", "fertig_um")).state not in ("unknown", "unavailable")
    assert hass.states.get(eid(hass, "binary_sensor", "gart")).state == "on"
    raw = hass.states.get(eid(hass, "sensor", "rohdaten"))
    assert CID not in str(raw.attributes)
    # Nur die Fritteuse wird ein Gerät, nicht die Lampe
    devices = dr.async_entries_for_config_entry(
        dr.async_get(hass), hass.config_entries.async_entries(DOMAIN)[0].entry_id
    )
    assert len(devices) == 1


async def test_finished_event(hass: HomeAssistant, fake_api) -> None:
    await setup(hass)
    events = async_capture_events(hass, EVENT_FINISHED)
    fake_api.status = {"cookStatus": "cookEnd"}
    fake_api.multi = finished_multi()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=20))
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "status")).state == "fertig"
    assert hass.states.get(eid(hass, "sensor", "restzeit")).state == "0"
    assert hass.states.get(eid(hass, "binary_sensor", "gart")).state == "off"
    zones = sorted(str(e.data["zone"]) for e in events)
    assert zones == ["1", "2", "alle"]
    assert events[0].data["geraet"] == "Fritteuse"


async def _offline_for_long(hass: HomeAssistant, coordinator) -> None:
    """Erst ein kurzer Aussetzer, dann (laut Uhr) über 90 Sekunden Funkstille."""
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    later = dt_util.utcnow() + timedelta(seconds=120)
    with patch("custom_components.airfryer_control.coordinator.dt_util.utcnow", return_value=later):
        await coordinator.async_refresh()
        await hass.async_block_till_done()


async def test_short_hiccup_is_not_offline(hass: HomeAssistant, fake_api) -> None:
    """Issue #8: eine verpasste Antwort beim Garen = letzte Werte bleiben, nach 5 s nochmal fragen."""
    await setup(hass)
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    before = hass.states.get(eid(hass, "sensor", "status")).state
    fake_api.offline = True
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "status")).state == before != "offline"
    assert hass.states.get(eid(hass, "binary_sensor", "online")).state == "on"
    assert coordinator.update_interval == timedelta(seconds=5)
    fake_api.offline = False  # Fritteuse antwortet wieder → alles normal
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.update_interval != timedelta(seconds=5)


async def test_short_timeout_keeps_entities_available(hass: HomeAssistant, fake_api) -> None:
    """Zeitüberschreitung beim Server: Entitäten bleiben verfügbar (nicht „unavailable“)."""
    await setup(hass)
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    FakeApi.timeout = {"getAirfryerStatus", "getAirfryerMultiStatus"}
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "status")).state not in ("unavailable", "offline")


async def test_offline(hass: HomeAssistant, fake_api) -> None:
    await setup(hass)
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    fake_api.offline = True
    await _offline_for_long(hass, coordinator)
    assert hass.states.get(eid(hass, "sensor", "status")).state == "offline"
    assert hass.states.get(eid(hass, "binary_sensor", "online")).state == "off"
    assert hass.states.get(eid(hass, "sensor", "restzeit")).state == "unknown"


# ---------------------------------------------------------- Knöpfe & Dienste
async def test_stop_button(hass: HomeAssistant) -> None:
    await setup(hass)
    await hass.services.async_call(
        "button", "press", {"entity_id": eid(hass, "button", "garen_beenden")}, blocking=True
    )
    calls = FakeApi.instances[-1].calls
    assert ("endCook", {"chamber": 1}) in calls and ("endCook", {"chamber": 2}) in calls


async def test_start_service_is_gone(hass: HomeAssistant) -> None:
    await setup(hass)
    assert not hass.services.has_service(DOMAIN, "garen_starten")


async def test_send_test_service_never_starts_by_itself(hass: HomeAssistant) -> None:
    FakeApi.reject = {"startMultiCook"}
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    res = await hass.services.async_call(
        DOMAIN,
        "senden_testen",
        {"geraet": device.id, "zone": 2, "temperatur": 180, "minuten": 10, "programm": "bake"},
        blocking=True,
        return_response=True,
    )
    assert res["ok"] is False
    assert [v["variante"] for v in res["versuche"]] == [
        "multi_app", "multi_app_celsius", "multi_app_zone0"
    ]
    sent = [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"]
    assert len(sent) == 3 and all(c[1]["readyStart"] is True for c in sent)
    assert "konto-42" not in str(res)


async def test_send_test_explicit_start_variant(hass: HomeAssistant) -> None:
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    res = await hass.services.async_call(
        DOMAIN, "senden_testen", {"geraet": device.id, "variante": "multi_app_startet"},
        blocking=True, return_response=True,
    )
    assert [v["variante"] for v in res["versuche"]] == ["multi_app_startet"]
    sent = [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"]
    assert sent[0][1]["readyStart"] is False  # startet wirklich – nur auf ausdrücklichen Wunsch


async def test_raw_service(hass: HomeAssistant) -> None:
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    res = await hass.services.async_call(
        DOMAIN,
        "befehl_senden",
        {"geraet": device.id, "methode": "getAirfryerStatus"},
        blocking=True,
        return_response=True,
    )
    assert res["ok"] is True
    res = await hass.services.async_call(
        DOMAIN,
        "befehl_senden",
        {"geraet": device.id, "methode": "kaputt"},
        blocking=True,
        return_response=True,
    )
    assert res["ok"] is False and res["code"] == 11000000


async def test_diagnostics_redacted(hass: HomeAssistant) -> None:
    entry = await setup(hass)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    assert CID not in text
    assert "geheime-uuid" not in text
    assert "marco@example.com" not in text
    assert diag["fritteusen"][0]["erkannt"]["zustand"] == "gart"


async def test_unload(hass: HomeAssistant) -> None:
    entry = await setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED


# ------------------------------------------------- Echte TwinFry (Beta 2)
async def test_twinfry_real_standby(hass: HomeAssistant, fake_api) -> None:
    """Normale Statusfrage abgelehnt, Mehrzonen-Frage klappt (wie bei Marco)."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "status")).state == "bereit"
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "bereit"
    assert hass.states.get(eid(hass, "sensor", "zone2_status")).state == "bereit"
    assert hass.states.get(eid(hass, "sensor", "restzeit")).state == "0"
    # Im Standby kein „AirFry“ anzeigen
    assert hass.states.get(eid(hass, "sensor", "zone1_programm")).state == "unknown"
    # TwinFry schickt keine gemessene Temperatur → kein Sensor dafür
    reg = er.async_get(hass)
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{CID}_zone1_temperatur") is None
    assert hass.states.get(eid(hass, "switch", "zone1_gart")).state == "off"
    assert hass.states.get(eid(hass, "number", "zone1_temperatur")).state == "200"
    assert hass.states.get(eid(hass, "select", "zone1_programm_waehlen")).state == "airfry"
    raw = hass.states.get(eid(hass, "sensor", "rohdaten")).attributes
    assert "getAirfryerStatus" in raw["abgelehnte_abfragen"]
    # Die abgelehnte Frage wird danach nicht mehr gestellt
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=120))
    await hass.async_block_till_done()
    asked = [c[0] for c in FakeApi.instances[-1].calls].count("getAirfryerStatus")
    assert asked == 1


async def test_twinfry_real_cooking(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("cooking", remaining=754, set_time=900, temp=200)
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "status")).state == "gart"
    assert hass.states.get(eid(hass, "sensor", "zone1_restzeit")).state == "13"
    assert hass.states.get(eid(hass, "sensor", "restzeit")).state == "13"
    assert hass.states.get(eid(hass, "sensor", "zone1_programm")).state == "AirFry"
    assert hass.states.get(eid(hass, "switch", "zone1_gart")).state == "on"
    assert hass.states.get(eid(hass, "switch", "zone2_gart")).state == "off"
    assert hass.states.get(eid(hass, "number", "zone1_temperatur")).state == "200"
    assert hass.states.get(eid(hass, "number", "zone1_garzeit")).state == "20"

    api = FakeApi.instances[-1]
    # TwinFry lehnt neue Zeit/Temperatur beim Garen ab (Code 11030000, #8) → klare Meldung, nichts gesendet
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).attributes["zeit_aendern_beim_garen"] is False
    for key, value in (("zone1_temperatur", 180), ("zone1_garzeit", 20)):
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                "number", "set_value", {"entity_id": eid(hass, "number", key), "value": value}, blocking=True,
            )
    assert not [c for c in api.calls if c[0] == "setTimeOrTemp"]
    assert hass.states.get(eid(hass, "number", "zone1_temperatur")).state == "200"  # Feld bleibt

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
    )
    assert ("endCook", {"chamber": 1}) in api.calls


async def test_switch_on_sends_plan_and_off_ends(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    api = FakeApi.instances[-1]
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": eid(hass, "select", "zone2_programm_waehlen"), "option": "grill"},
        blocking=True,
    )
    # Programmwechsel setzt die Vorschlagswerte der Fritteuse (Grill: 240 °C, 5 min)
    assert hass.states.get(eid(hass, "number", "zone2_temperatur")).state == "240"
    assert hass.states.get(eid(hass, "number", "zone2_garzeit")).state == "5"
    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": eid(hass, "number", "zone2_temperatur"), "value": 220}, blocking=True,
    )
    assert not [c for c in api.calls if c[0] == "setTimeOrTemp"]  # steht still → nur merken
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone2_gart")}, blocking=True
    )
    method, data = [c for c in api.calls if c[0] == "startMultiCook"][0]
    assert data["workChamber"] == 2 and data["accountId"] == "konto-42"
    assert data["readyStart"] is True
    assert data["cookConfigs"] == [
        {"cookSetTime": 300, "cookTemp": 220, "mode": "Grill", "chamber": 2,
         "recipeId": 20, "recipeName": "Grill", "recipeType": 3, "shakeTime": 0}
    ]
    assert hass.states.get(eid(hass, "switch", "zone2_gart")).state == "on"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": eid(hass, "switch", "zone2_gart")}, blocking=True
    )
    assert ("endCook", {"chamber": 2}) in api.calls
    assert hass.states.get(eid(hass, "switch", "zone2_gart")).state == "off"


async def test_switch_on_all_rejected_shows_codes(hass: HomeAssistant, fake_api) -> None:
    from homeassistant.exceptions import HomeAssistantError

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    FakeApi.reject = {"startMultiCook"}
    await setup(hass)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
        )
    assert "11000000" in str(err.value)
    assert hass.states.get(eid(hass, "switch", "zone1_gart")).state == "off"


async def test_old_single_sensors_are_removed(hass: HomeAssistant, fake_api) -> None:
    """Nach dem Update von Beta 1 verschwinden die alten Ein-Kammer-Sensoren."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = make_entry()
    entry.add_to_hass(hass)
    reg = er.async_get(hass)
    old = reg.async_get_or_create("sensor", DOMAIN, f"{CID}_programm", config_entry=entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert reg.async_get(old.entity_id) is None


async def test_nothing_removed_while_offline(hass: HomeAssistant, fake_api) -> None:
    fake_api.offline = True
    entry = make_entry()
    entry.add_to_hass(hass)
    reg = er.async_get(hass)
    old = reg.async_get_or_create("sensor", DOMAIN, f"{CID}_zone1_restzeit", config_entry=entry)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert reg.async_get(old.entity_id) is not None


async def test_ready_shows_waiting_and_switch_on(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "wartet_auf_start"
    assert hass.states.get(eid(hass, "sensor", "zone2_status")).state == "bereit"
    assert hass.states.get(eid(hass, "sensor", "zone1_programm")).state == "AirFry"
    assert hass.states.get(eid(hass, "switch", "zone1_gart")).state == "on"
    assert hass.states.get(eid(hass, "switch", "zone2_gart")).state == "off"
    assert hass.states.get(eid(hass, "binary_sensor", "gart")).state == "off"


async def test_waiting_zone_is_polled_every_5_seconds(hass: HomeAssistant, fake_api) -> None:
    """Wartet eine Zone auf den Start, fragt die Integration besonders oft nach."""
    from datetime import timedelta

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    entry = await setup(hass)
    coordinator = entry.runtime_data
    assert coordinator.update_interval == timedelta(seconds=5)


async def test_stop_button_zone_without_program_is_not_an_error(hass: HomeAssistant) -> None:
    from custom_components.airfryer_control.core.api import AirfryerError as _E

    await setup(hass)
    api = FakeApi.instances[-1]
    orig = api.bypass_v2

    async def picky(device, method, data=None):
        if method == "endCook" and data == {"chamber": 2}:
            api.calls.append((method, data))
            raise _E("kein Programm", 11923000)
        return await orig(device, method, data)

    api.bypass_v2 = picky
    await hass.services.async_call(
        "button", "press", {"entity_id": eid(hass, "button", "garen_beenden")}, blocking=True
    )
    assert ("endCook", {"chamber": 1}) in api.calls and ("endCook", {"chamber": 2}) in api.calls


def whole_drawer(status: str = "ready") -> dict[str, Any]:
    """Echte Antwort der TwinFry ohne Trennwand (19:02, 20.10.2026)."""
    return {
        "statusList": [{
            "cookStatus": status, "startTime": 0, "recipeType": 3, "recipeId": 14,
            "recipeName": "Heißluft-Frittieren", "upc": "", "holdTime": 0,
            "cookSetTime": 1200, "cookTemp": 200, "mode": "AirFry",
            "currentRemainingTime": 1200, "totalTimeRemaining": 1200, "chamber": 3,
        }],
        "tempUnit": "c", "syncType": 0, "workChamber": 3,
    }


async def test_whole_drawer_has_own_entities(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = whole_drawer()
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone3_status")).state == "wartet_auf_start"
    assert hass.states.get(eid(hass, "sensor", "zone3_restzeit")).state == "20"
    assert hass.states.get(eid(hass, "sensor", "zone3_programm")).state == "AirFry"
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "bereit"
    assert hass.states.get(eid(hass, "sensor", "zone2_status")).state == "bereit"
    # Nicht gemeldete Zone = dort gart nichts: Restzeit 0 statt „unbekannt“ (Issue #8, Grandzone im Leerlauf)
    assert hass.states.get(eid(hass, "sensor", "zone1_restzeit")).state == "0"
    assert hass.states.get(eid(hass, "switch", "zone3_gart")).state == "on"
    assert hass.states.get(eid(hass, "switch", "zone1_gart")).state == "off"
    state = hass.states.get(eid(hass, "switch", "zone3_gart"))
    assert "Grandzone" in state.attributes["friendly_name"]


async def test_twinfry_drawer_open_shows_on_all_zones(hass: HomeAssistant, fake_api) -> None:
    """Eine Schublade für alle: Zone 1 meldet „Schublade offen“ → Grandzone zeigt es auch (Issue #8)."""
    fake_api.multi = {
        "statusList": [
            {"chamber": 1, "cookStatus": "pullOut", "cookLastTime": 300, "cookTemp": 200, "mode": "AirFry"},
            {"chamber": 2, "cookStatus": "standby", "cookLastTime": 0},
        ],
        "totalTimeRemaining": 300,
    }
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "schublade_offen"
    assert hass.states.get(eid(hass, "sensor", "zone2_status")).state == "schublade_offen"
    assert hass.states.get(eid(hass, "sensor", "zone3_status")).state == "schublade_offen"
    # umgekehrt: Grandzone gart, Schublade auf → Zone 1 und 2 zeigen es auch
    fake_api.multi = whole_drawer("pullOut")
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "zone3_status")).state == "schublade_offen"
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "schublade_offen"
    # Schublade zu → alles wieder normal
    fake_api.multi = whole_drawer("cooking")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "zone3_status")).state == "gart"
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "bereit"


async def test_whole_drawer_send_and_end(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    api = FakeApi.instances[-1]
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone3_gart")}, blocking=True
    )
    _, data = [c for c in api.calls if c[0] == "startMultiCook"][0]
    assert data["workChamber"] == 3 and data["readyStart"] is True
    assert data["cookConfigs"][0]["chamber"] == 3
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": eid(hass, "switch", "zone3_gart")}, blocking=True
    )
    assert ("endCook", {"chamber": 3}) in api.calls


async def test_value_not_allowed_gives_friendly_message(hass: HomeAssistant, fake_api) -> None:
    from homeassistant.exceptions import HomeAssistantError

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    FakeApi.reject_code = 11011000
    FakeApi.reject = {"startMultiCook"}
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
        )
    assert "nimmt diese Werte" in str(err.value) or "does not accept" in str(err.value)


def test_program_temperature_limits() -> None:
    from custom_components.airfryer_control.const import MODE_DEFAULTS
    from custom_components.airfryer_control.senden import clamp_temp, temp_limits

    assert temp_limits("airfry") == (120, 205)
    assert temp_limits("grill") == (205, 240)
    assert clamp_temp("airfry", 100) == 120
    assert clamp_temp("bake", 300) == 205
    for mode, (temp, _) in MODE_DEFAULTS.items():
        low, high = temp_limits(mode)
        assert low <= temp <= high


async def test_frontend_cards_are_served_and_registered() -> None:
    """Die Karten-Datei existiert und ist als Dashboard-Ressource eingetragen."""
    from pathlib import Path

    from custom_components.airfryer_control import frontend
    from custom_components.airfryer_control.const import CARD_FILENAME

    www = Path(frontend.__file__).parent / "www"
    js = (www / CARD_FILENAME).read_text(encoding="utf-8")
    assert "customElements.define(\"airfryer-control-card\"" in js
    assert "customElements.define(\"airfryer-control-ticker\"" in js
    assert (www / "mister-m.webp").exists()
    assert frontend._version() != "0"


async def test_app_page_is_served(hass, hass_client_no_auth, fake_api) -> None:
    """Die Handy-App wird ohne Anmeldung ausgeliefert (sie enthält keine Daten)."""
    await setup(hass)
    client = await hass_client_no_auth()
    for path, kind in (("/airfryer_control/app/", "text/html"), ("/airfryer_control/app/manifest.webmanifest", "application/manifest+json"),
                       ("/airfryer_control/app/sw.js", "text/javascript"), ("/airfryer_control/app/icon-192.png", "image/png")):
        resp = await client.get(path)
        assert resp.status == 200, path
        assert kind in resp.headers["Content-Type"]
    html = await (await client.get("/airfryer_control/app/")).text()
    assert "__AC_VERSION__" not in html and "Airfryer Control" in html
    assert (await client.get("/airfryer_control/app/geheim.txt")).status == 404
    resp = await client.get("/airfryer_control/app", allow_redirects=False)
    assert resp.status == 302


async def test_sidebar_option_registers_and_removes_panel(hass: HomeAssistant, fake_api) -> None:
    """Die Seitenleiste ist standardmäßig aus und lässt sich per Option ein- und ausschalten."""
    from homeassistant.components import frontend

    from custom_components.airfryer_control.const import OPT_SIDEBAR, PANEL_URL_PATH

    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_URL_PATH not in hass.data.get(frontend.DATA_PANELS, {})  # Standard: aus

    hass.config_entries.async_update_entry(entry, options={**entry.options, OPT_SIDEBAR: True})
    await hass.async_block_till_done()
    panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
    assert panel.sidebar_title == "Fritteuse"
    assert panel.sidebar_icon == "mdi:toaster-oven"
    assert panel.require_admin is False
    assert panel.config["maskottchen"] is False  # 🍟 Standard: aus

    hass.config_entries.async_update_entry(entry, options={**entry.options, "maskottchen": True})
    await hass.async_block_till_done()
    panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
    assert panel.config["maskottchen"] is True  # 🍟 Schalter in den Optionen kommt in der Seitenleiste an

    hass.config_entries.async_update_entry(entry, options={**entry.options, OPT_SIDEBAR: False})
    await hass.async_block_till_done()
    assert PANEL_URL_PATH not in hass.data[frontend.DATA_PANELS]

    hass.config_entries.async_update_entry(entry, options={**entry.options, OPT_SIDEBAR: True})
    await hass.async_block_till_done()
    assert PANEL_URL_PATH in hass.data[frontend.DATA_PANELS]
    # 📌 Eine andere Einstellung speichern (Integration lädt neu): Seitenleiste wird NIE weggenommen
    with patch.object(frontend, "async_remove_panel", wraps=frontend.async_remove_panel) as removed:
        hass.config_entries.async_update_entry(entry, options={**entry.options, "intervall": 90})
        await hass.async_block_till_done()
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
        await hass.async_block_till_done()
    assert not removed.called
    assert PANEL_URL_PATH in hass.data[frontend.DATA_PANELS]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_URL_PATH in hass.data[frontend.DATA_PANELS]  # erst nach ein paar Sekunden …
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
    await hass.async_block_till_done()
    assert PANEL_URL_PATH not in hass.data[frontend.DATA_PANELS]  # … ist sie weg


async def test_match_and_sync_services_only_prepare(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")  # beide Zonen frei
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    for name, sync in (("match_senden", 1), ("sync_senden", 2)):
        await hass.services.async_call(DOMAIN, name, {"geraet": device.id}, blocking=True)
        sent = [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"][-1]
        assert sent[1]["syncType"] == sync and sent[1]["readyStart"] is True
        assert len(sent[1]["cookConfigs"]) == 2


async def test_twinfry_keeps_zones_when_silent_at_start(hass: HomeAssistant) -> None:
    """Issue #8: Schweigt die TwinFry beim Start, hat sie trotzdem sofort alle Zonen-Entitäten."""
    FakeApi.offline = True
    await setup(hass)
    reg = er.async_get(hass)
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{CID}_zone1_restzeit")
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{CID}_zone3_restzeit")
    assert reg.async_get_entity_id("switch", DOMAIN, f"{CID}_zone1_gart")


async def test_zone_entities_appear_when_fryer_comes_online_later(hass: HomeAssistant) -> None:
    FakeApi.devices = [{**DEVICE, "deviceType": "CAF-XY999S"}, LAMP]  # unbekanntes Modell: Zonen erst nach Meldung
    FakeApi.offline = True
    await setup(hass)
    assert not er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{CID}_zone1_gart")
    FakeApi.offline = False
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{CID}_zone1_gart")
    assert er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{CID}_zone2_status")


async def test_cooking_time_limits_follow_program(hass: HomeAssistant) -> None:
    await setup(hass)
    sel = eid(hass, "select", "zone1_programm_waehlen")
    tim = eid(hass, "number", "zone1_garzeit")
    for prog, high in (("airfry", 60), ("roast", 240), ("bake", 240), ("grill", 30), ("reheat", 60), ("dry", 2880)):
        await hass.services.async_call(
            "select", "select_option", {"entity_id": sel, "option": prog}, blocking=True
        )
        await hass.async_block_till_done()
        st = hass.states.get(tim)
        assert (st.attributes["min"], st.attributes["max"]) == (1, high), prog


async def test_dry_temperature_limits(hass: HomeAssistant) -> None:
    await setup(hass)
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": eid(hass, "select", "zone1_programm_waehlen"), "option": "dry"}, blocking=True,
    )
    await hass.async_block_till_done()
    st = hass.states.get(eid(hass, "number", "zone1_temperatur"))
    assert (st.attributes["min"], st.attributes["max"]) == (34, 95)


async def test_program_service_is_for_everyone_and_never_starts(
    hass: HomeAssistant, hass_read_only_user
) -> None:
    from homeassistant.core import Context
    from homeassistant.exceptions import Unauthorized

    await setup(hass)
    ctx = Context(user_id=hass_read_only_user.id)
    res = await hass.services.async_call(
        DOMAIN,
        "programm_senden",
        {"zone": 2, "temperatur": 240, "minuten": 500, "programm": "airfry"},
        blocking=True,
        return_response=True,
        context=ctx,
    )
    assert res["ok"] is True and res["ergebnis"] == "angenommen"
    sent = [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"][-1][1]
    assert sent["readyStart"] is True
    cfg = sent["cookConfigs"][0]
    assert cfg["cookTemp"] == 205 and cfg["cookSetTime"] == 60 * 60 and cfg["chamber"] == 2
    # das Bastler-Werkzeug bleibt Admins vorbehalten
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "senden_testen", {"geraet": device.id}, blocking=True,
            return_response=True, context=ctx,
        )
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "befehl_senden", {"geraet": device.id, "methode": "getAirfryerMultiStatus"},
            blocking=True, return_response=True, context=ctx,
        )


async def test_program_service_reports_rejection(hass: HomeAssistant) -> None:
    FakeApi.reject = {"startMultiCook"}
    await setup(hass)
    res = await hass.services.async_call(
        DOMAIN, "programm_senden",
        {"zone": 1, "temperatur": 180, "minuten": 10, "programm": "bake"},
        blocking=True, return_response=True,
    )
    assert res["ok"] is False and res["fehler"]
    sent = [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"]
    assert sent and all(c[1]["readyStart"] is True for c in sent)


async def test_version_wird_im_hintergrund_gelesen_und_gemerkt(hass):
    """Die Versionsnummer kommt aus dem Hintergrund-Thread und wird nur einmal gelesen (kein Blocking-I/O)."""
    from custom_components.airfryer_control import frontend

    frontend._VERSION = None
    erste = await frontend.async_version(hass)
    assert erste != "0"
    assert frontend._VERSION == erste
    assert await frontend.async_version(hass) == erste


async def _sync_device(hass: HomeAssistant):
    await setup(hass)
    return dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})


async def test_sync_resets_prepared_zone_first(hass: HomeAssistant, fake_api, monkeypatch) -> None:
    """Issue #2: Eine vorbereitete (nicht gestartete) Zone wird vor Match/Sync zurückgesetzt."""
    from custom_components.airfryer_control import senden

    monkeypatch.setattr(senden, "RESET_WAIT_SECONDS", 0)
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    device = await _sync_device(hass)
    api = FakeApi.instances[-1]
    original = api.bypass_v2

    async def clearing(dev, method, data=None):
        answer = await original(dev, method, data)
        if method == "endCook":
            FakeApi.multi = real_twinfry("standby")  # Fritteuse hat das Programm verworfen
        return answer

    api.bypass_v2 = clearing
    await hass.services.async_call(DOMAIN, "sync_senden", {"geraet": device.id}, blocking=True)
    names = [c[0] for c in api.calls]
    assert ("endCook", {"chamber": 1}) in api.calls
    assert ("endCook", {"chamber": 2}) not in api.calls  # Zone 2 war nicht vorbereitet
    assert names.index("endCook") < max(i for i, n in enumerate(names) if n == "startMultiCook")


async def test_sync_never_ends_running_zone(hass: HomeAssistant, fake_api) -> None:
    """Issue #6: Läuft eine Zone, wird nichts beendet UND nichts gesendet – mit klarer Meldung."""
    from homeassistant.exceptions import HomeAssistantError

    fake_api.multi = real_twinfry("cooking", remaining=600, set_time=600, temp=180)
    device = await _sync_device(hass)
    with pytest.raises(HomeAssistantError, match="Zone 1 arbeitet gerade"):
        await hass.services.async_call(DOMAIN, "sync_senden", {"geraet": device.id}, blocking=True)
    api = FakeApi.instances[-1]
    assert not [c for c in api.calls if c[0] == "endCook"]
    assert not [c for c in api.calls if c[0] == "startMultiCook"]


async def test_sync_reset_failure_gives_clear_error(hass: HomeAssistant, fake_api) -> None:
    """Klappt das Zurücksetzen nicht, gibt es eine verständliche Meldung und kein Match/Sync."""
    from homeassistant.exceptions import HomeAssistantError

    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    device = await _sync_device(hass)
    FakeApi.reject = {"endCook"}
    api = FakeApi.instances[-1]
    before = len([c for c in api.calls if c[0] == "startMultiCook"])
    with pytest.raises(HomeAssistantError, match="Zone 1.*zurücksetzen"):
        await hass.services.async_call(DOMAIN, "sync_senden", {"geraet": device.id}, blocking=True)
    assert len([c for c in api.calls if c[0] == "startMultiCook"]) == before


# ------------------------------------------------- Schnittstelle für andere Integrationen
async def _program_call(hass: HomeAssistant, **extra) -> dict[str, Any]:
    data = {"zone": 1, "temperatur": 180, "minuten": 10, "programm": "airfry", **extra}
    return await hass.services.async_call(
        DOMAIN, "programm_senden", data, blocking=True, return_response=True
    )


def _sends() -> list[tuple[str, dict[str, Any] | None]]:
    return [c for c in FakeApi.instances[-1].calls if c[0] == "startMultiCook"]


async def test_program_once_sends_exactly_one_command(hass: HomeAssistant) -> None:
    """einmal: nur eine Schreibweise, keine Wiederholung nach neuer Anmeldung."""
    FakeApi.reject = {"startMultiCook"}
    await setup(hass)
    res = await _program_call(hass, einmal=True, variante="multi_app_celsius")
    assert res["ok"] is False and res["ergebnis"] == "abgelehnt" and res["versuche"] == 1
    assert len(_sends()) == 1
    assert _sends()[0][1]["tempUnit"] == "celsius"
    api = FakeApi.instances[-1]
    assert [r for c, r in zip(api.calls, api.retries) if c[0] == "startMultiCook"] == [False]
    # ohne „einmal“ werden wie bisher die sicheren Schreibweisen durchprobiert
    await _program_call(hass)
    assert len(_sends()) == 1 + 3


async def test_program_timeout_is_unknown_and_never_tries_next_variant(hass: HomeAssistant) -> None:
    """Verbindung weg = Ergebnis unbekannt. Dann keine zweite Schreibweise hinterher."""
    FakeApi.timeout = {"startMultiCook"}
    await setup(hass)
    res = await _program_call(hass)
    assert res["ok"] is False and res["ergebnis"] == "unbekannt"
    assert len(_sends()) == 1


async def test_program_device_timeout_is_unknown(hass: HomeAssistant, fake_api) -> None:
    await setup(hass)
    fake_api.offline = True  # Attrappe meldet -11300030 = offline → sicher nicht ausgeführt
    res = await _program_call(hass, einmal=True)
    assert res["ergebnis"] == "abgelehnt"
    with patch.object(FakeApi, "bypass_v2", side_effect=AirfryerDeviceOffline("timeout", -11302030)):
        res = await _program_call(hass, einmal=True)
    assert res["ergebnis"] == "unbekannt"


async def test_program_start_variant_is_never_allowed(hass: HomeAssistant) -> None:
    import voluptuous as vol

    await setup(hass)
    with pytest.raises(vol.Invalid):
        await _program_call(hass, variante="multi_app_startet")
    assert _sends() == []


async def test_program_strict_rejects_instead_of_clamping(hass: HomeAssistant) -> None:
    await setup(hass)
    res = await _program_call(hass, temperatur=240, streng=True)
    assert res["ok"] is False and res["fehler"] == "ausserhalb_grenzen"
    assert res["grenzen"] == {"temperatur": [120, 205], "minuten": [1, 60]}
    assert _sends() == []
    # ohne „streng“ wie bisher still angepasst – und in der Antwort sichtbar
    res = await _program_call(hass, temperatur=240)
    assert res["ok"] is True and res["gesendet"]["temperatur"] == 205


async def test_program_confirm(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    await setup(hass)
    with patch("custom_components.airfryer_control.services.CONFIRM_WAIT_SECONDS", 0):
        res = await _program_call(hass, bestaetigen=True)
        assert res["ok"] is True and res["bestaetigt"] is True
        assert res["am_geraet"]["zustand"] == "wartet_auf_start"
        # Zone 2 zeigt etwas anderes → nicht bestätigt, aber trotzdem angenommen
        res = await _program_call(hass, zone=2, bestaetigen=True)
    assert res["ok"] is True and res["ergebnis"] == "angenommen" and res["bestaetigt"] is False


async def test_zone_not_reported_is_marked_and_freshness_attributes(hass: HomeAssistant, fake_api) -> None:
    await setup(hass)
    # cooking_multi meldet Zone 1 und 2, aber nicht die Grandzone (3)
    z1 = hass.states.get(eid(hass, "sensor", "zone1_status"))
    z3 = hass.states.get(eid(hass, "sensor", "zone3_status"))
    assert z1.attributes["gemeldet"] is True
    assert z3.attributes["gemeldet"] is False and z3.state == "bereit"
    main = hass.states.get(eid(hass, "sensor", "status"))
    assert main.attributes["verbindung"] == "ok"
    assert main.attributes["letzte_meldung"]
    rev = main.attributes["revision"]
    assert rev >= 1
    # gleiche Antwort → gleiche Revision, neue Antwort → höhere Revision
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(main.entity_id).attributes["revision"] == rev
    fake_api.multi = finished_multi()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(main.entity_id).attributes["revision"] == rev + 1
    fake_api.offline = True
    await _offline_for_long(hass, coordinator)
    assert hass.states.get(main.entity_id).attributes["verbindung"] == "offline"
    assert hass.states.get(z1.entity_id).attributes["gemeldet"] is False


async def test_capabilities_service(hass: HomeAssistant, fake_api) -> None:
    await setup(hass)
    res = await hass.services.async_call(
        DOMAIN, "faehigkeiten", {}, blocking=True, return_response=True
    )
    assert res["modell"] == "CAF-TF101S-AEUR" and res["modell_bekannt"] is True
    assert res["zonen"] == [1, 2, 3]
    assert res["programme"]["airfry"]["senden"] == "bestaetigt"
    assert res["programme"]["bake"]["senden"] == "ungeprueft"
    assert res["programme"]["airfry"]["grenzen"] == "vesync_app"
    assert res["verbindung"] == "ok"


async def test_capabilities_other_model_is_only_estimated(hass: HomeAssistant, fake_api) -> None:
    fake_api.devices = [{**DEVICE, "deviceType": "CAF-XX999S-AEU"}]
    fake_api.multi = {}
    await setup(hass)
    res = await hass.services.async_call(
        DOMAIN, "faehigkeiten", {}, blocking=True, return_response=True
    )
    assert res["modell_bekannt"] is False
    assert {p["grenzen"] for p in res["programme"].values()} == {"geschaetzt"}
    assert {p["senden"] for p in res["programme"].values()} == {"ungeprueft"}


async def test_switch_unknown_result_gives_clear_message(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import HomeAssistantError

    FakeApi.timeout = {"startMultiCook"}
    await setup(hass)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
        )
    assert err.value.translation_key == "ergebnis_unbekannt"
    assert len(_sends()) == 1


async def test_turbo_tower_profile_and_proof(hass: HomeAssistant, fake_api) -> None:
    """🗼 Turbo Tower Pro (CAF-DC111S): eigene Grenzen je Programm + Gären 30–45 °C in 1-°C-Schritten (Issue #5)."""
    fake_api.devices = [{**DEVICE, "deviceType": "CAF-DC111S-AEU"}]
    await setup(hass)
    res = await hass.services.async_call(DOMAIN, "faehigkeiten", {}, blocking=True, return_response=True)
    assert res["modell_bekannt"] is True and res["modellfamilie"] == "turbotower"
    pr = res["programme"]
    assert pr["airfry"]["temperatur"] == [120, 230] and pr["roast"]["temperatur"] == [175, 230]
    assert pr["grill"]["temperatur"] == [160, 230] and pr["grill"]["vorschlag"]["temperatur"] == 230
    assert pr["proof"]["temperatur"] == [30, 45] and pr["proof"]["temperatur_schritt"] == 1
    assert {p["grenzen"] for p in pr.values()} == {"besitzer"}
    # streng: modellgültige Werte gehen unverändert raus, ungültige werden abgelehnt
    for t in (30, 31, 45):
        r = await _program_call(hass, programm="proof", temperatur=t, minuten=60, streng=True, einmal=True)
        assert r["ok"] is True and r["gesendet"]["temperatur"] == t, r
    for t in (29, 46):
        r = await _program_call(hass, programm="proof", temperatur=t, minuten=60, streng=True)
        assert r["fehler"] == "ausserhalb_grenzen" and r["grenzen"]["temperatur"] == [30, 45]
    r = await _program_call(hass, programm="airfry", temperatur=230, streng=True, einmal=True)
    assert r["ok"] is True
    assert _sends()[-1][1]["cookConfigs"][0]["cookTemp"] == 230
    proof = [c for c in _sends() if c[1]["cookConfigs"][0]["mode"] == "Proof"]
    assert len(proof) == 3
    # Auswahl: Gären ist da, Programmwechsel setzt Vorschlag und 1-°C-Schritte
    sel = eid(hass, "select", "zone1_programm_waehlen")
    assert "proof" in hass.states.get(sel).attributes["options"]
    await hass.services.async_call("select", "select_option", {"entity_id": sel, "option": "proof"}, blocking=True)
    st = hass.states.get(eid(hass, "number", "zone1_temperatur"))
    assert st.state == "35" and st.attributes["min"] == 30 and st.attributes["max"] == 45 and st.attributes["step"] == 1


async def test_twinfry_has_no_proof(hass: HomeAssistant) -> None:
    """TwinFry bleibt, wie sie war: kein Gären, Grill 205–240 °C."""
    await setup(hass)
    r = await _program_call(hass, programm="proof", temperatur=35, minuten=60)
    assert r["ok"] is False and r["fehler"] == "programm_unbekannt"
    assert "proof" not in hass.states.get(eid(hass, "select", "zone1_programm_waehlen")).attributes["options"]
    assert _sends() == []


# ------------------------------------------------- Match/Sync für andere Integrationen (Issue #6)
async def _sync_call(hass: HomeAssistant, name: str = "sync_senden", **extra) -> dict[str, Any]:
    return await hass.services.async_call(
        DOMAIN, name, extra, blocking=True, return_response=True
    )


async def test_sync_busy_zone_answer_instead_of_error(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("cooking", remaining=600, set_time=600, temp=180)
    await setup(hass)
    res = await _sync_call(hass)
    assert res["ok"] is False and res["ergebnis"] == "abgelehnt" and res["fehler"] == "zone_arbeitet"
    assert _sends() == []


async def test_sync_without_reset_aborts_on_prepared_zone(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    await setup(hass)
    res = await _sync_call(hass, zuruecksetzen=False)
    assert res["fehler"] == "zone_vorbereitet"
    api = FakeApi.instances[-1]
    assert not [c for c in api.calls if c[0] in ("endCook", "startMultiCook")]


async def test_sync_reset_that_never_clears_aborts(hass: HomeAssistant, fake_api, monkeypatch) -> None:
    """Bleibt die Zone nach dem Zurücksetzen vorbereitet, wird NICHT trotzdem gesendet."""
    from custom_components.airfryer_control import senden

    monkeypatch.setattr(senden, "RESET_WAIT_SECONDS", 0)
    fake_api.multi = real_twinfry("ready", remaining=600, set_time=600, temp=180)
    await setup(hass)
    res = await _sync_call(hass)
    assert res["fehler"] == "zuruecksetzen_dauert"
    assert _sends() == []


async def test_sync_with_own_values_per_zone(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    await setup(hass)
    res = await _sync_call(
        hass,
        zone1={"programm": "airfry", "temperatur": 200, "minuten": 15},
        zone2={"programm": "bake", "temperatur": 160, "minuten": 10},
        einmal=True,
    )
    assert res["ok"] is True and res["ergebnis"] == "angenommen" and res["art"] == "sync"
    sent = _sends()[-1][1]
    cfg = {c["chamber"]: c for c in sent["cookConfigs"]}
    assert cfg[1]["cookTemp"] == 200 and cfg[1]["cookSetTime"] == 900 and cfg[1]["holdTime"] == 0
    assert cfg[2]["mode"] == "Bake" and cfg[2]["cookTemp"] == 160 and cfg[2]["holdTime"] == 300
    api = FakeApi.instances[-1]
    assert [r for c, r in zip(api.calls, api.retries) if c[0] == "startMultiCook"] == [False]
    assert res["gesendet"]["zone2"] == {"programm": "bake", "temperatur": 160, "minuten": 10}


async def test_sync_needs_both_zones_or_none(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    await setup(hass)
    res = await _sync_call(hass, zone1={"programm": "airfry", "temperatur": 200, "minuten": 15})
    assert res["fehler"] == "beide_zonen_noetig" and _sends() == []


async def test_match_source_zone_2(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    await setup(hass)
    res = await _sync_call(
        hass, "match_senden", quelle=2, zone2={"programm": "roast", "temperatur": 190, "minuten": 25}
    )
    assert res["ok"] is True and res["art"] == "match"
    cfgs = _sends()[-1][1]["cookConfigs"]
    assert [c["cookTemp"] for c in cfgs] == [190, 190] and [c["chamber"] for c in cfgs] == [1, 2]
    # Quelle angegeben, aber ihre Werte fehlen → nichts senden
    res = await _sync_call(hass, "match_senden", quelle=1, zone2={"programm": "roast", "temperatur": 190, "minuten": 25})
    assert res["fehler"] == "quelle_fehlt"


async def test_sync_strict_rejects_instead_of_clamping(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    await setup(hass)
    values = {
        "zone1": {"programm": "airfry", "temperatur": 240, "minuten": 15},
        "zone2": {"programm": "bake", "temperatur": 160, "minuten": 10},
    }
    res = await _sync_call(hass, streng=True, **values)
    assert res["fehler"] == "ausserhalb_grenzen" and res["zone"] == 1 and _sends() == []
    res = await _sync_call(hass, **values)  # ohne „streng“ wie bisher angepasst
    assert res["ok"] is True and res["gesendet"]["zone1"]["temperatur"] == 205


async def test_sync_unknown_program_for_model(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    await setup(hass)  # TwinFry kennt kein Gären
    res = await _sync_call(
        hass, "match_senden", zone1={"programm": "proof", "temperatur": 35, "minuten": 60}
    )
    assert res["fehler"] == "programm_unbekannt" and _sends() == []


async def test_sync_connection_lost_is_unknown(hass: HomeAssistant, fake_api) -> None:
    fake_api.multi = real_twinfry("standby")
    FakeApi.timeout = {"startMultiCook"}
    await setup(hass)
    res = await _sync_call(hass, einmal=True)
    assert res["ok"] is False and res["ergebnis"] == "unbekannt"
    assert len(_sends()) == 1



# ---------------------------------------------------------- 🔀 Grandzone ↔ Zone 1/2 (Issue #9)
def _twinfry_with(**zones: str) -> dict[str, Any]:
    """TwinFry-Antwort mit eigenem Zustand je Zone, z. B. _twinfry_with(z3="ready")."""
    base = {"startTime": 0, "recipeType": 3, "recipeId": 14, "recipeName": "", "upc": "", "holdTime": 0,
            "cookSetTime": 600, "cookTemp": 180, "mode": "AirFry", "currentRemainingTime": 600, "totalTimeRemaining": 600}
    lst = [{**base, "chamber": int(k[1:]), "cookStatus": v} for k, v in zones.items()]
    return {"statusList": lst, "tempUnit": "c", "syncType": 0, "workChamber": 0}


async def test_zone1_resets_prepared_grandzone_first(hass: HomeAssistant, fake_api, monkeypatch) -> None:
    from custom_components.airfryer_control import senden

    monkeypatch.setattr(senden, "RESET_WAIT_SECONDS", 0)
    fake_api.status_rejected = True
    fake_api.multi = _twinfry_with(z3="ready")
    await setup(hass)
    api = FakeApi.instances[-1]
    original = api.bypass_v2

    async def clearing(dev, method, data=None, **kw):
        answer = await original(dev, method, data, **kw)
        if method == "endCook":
            FakeApi.multi = real_twinfry("standby")  # Grandzone verworfen
        return answer

    api.bypass_v2 = clearing
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
    )
    names = [c[0] for c in api.calls]
    assert ("endCook", {"chamber": 3}) in api.calls
    assert names.index("endCook") < names.index("startMultiCook")


async def test_zone1_never_stops_cooking_grandzone(hass: HomeAssistant, fake_api) -> None:
    from homeassistant.exceptions import HomeAssistantError

    fake_api.status_rejected = True
    fake_api.multi = _twinfry_with(z3="cooking")
    await setup(hass)
    with pytest.raises(HomeAssistantError, match="Whole basket is cooking"):
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
        )
    api = FakeApi.instances[-1]
    assert not [c for c in api.calls if c[0] in ("endCook", "startMultiCook")]


# ---------------------------------------------------------- 🍗 Dual Blaze CAF-P583S (Issue #10)
P583S = {**DEVICE, "deviceType": "CAF-P583S-KEU", "configModule": "VS_WFON_AFR_CAF-P583S-KEU_ONL_EU"}


async def test_p583s_sends_start_cook(hass: HomeAssistant, fake_api) -> None:
    FakeApi.devices = [P583S, LAMP]
    fake_api.status = {"cookStatus": "standby", "stepArray": []}
    fake_api.multi = {}
    fake_api.reject = {"getAirfryerMultiStatus"}
    await setup(hass)
    sel = eid(hass, "select", "zone1_programm_waehlen")
    assert "chicken" in hass.states.get(sel).attributes["options"]
    await hass.services.async_call("select", "select_option", {"entity_id": sel, "option": "fries"}, blocking=True)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
    )
    api = FakeApi.instances[-1]
    i, (method, data) = next((n, c) for n, c in enumerate(api.calls) if c[0] == "startCook")
    assert data["readyStart"] is True and data["mode"] == "French fries"
    assert data["recipeId"] == 6 and data["accountId"] == "konto-42" and data["hasLinkage"] is False
    assert "accountID" not in data  # EU will kleines d (Issue #10)
    assert data["startAct"]["cookTemp"] == 195 and data["startAct"]["cookSetTime"] == 20 * 60
    assert api.extras[i] == {"subDeviceNo": 0, "subDeviceType": ""}
    assert not [c for c in api.calls if c[0] == "startMultiCook"]


async def test_p583s_zone1_shows_total_remaining(hass: HomeAssistant, fake_api) -> None:
    """⏱️ Issue #10: Die Dual Blaze meldet nur totalTimeRemaining → Zone 1 zeigt Restzeit + fertig um."""
    FakeApi.devices = [P583S, LAMP]
    fake_api.status = {"cookStatus": "cooking", "cookSetTime": 900, "cookTemp": 200,
                       "mode": "AirFry", "totalTimeRemaining": 420, "stepArray": []}
    fake_api.multi = {}
    fake_api.reject = {"getAirfryerMultiStatus"}
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone1_restzeit")).state == "7"
    assert hass.states.get(eid(hass, "sensor", "zone1_fertig_um")).state not in ("unknown", "unavailable")


async def test_p583s_test_variants(hass: HomeAssistant, fake_api) -> None:
    """🧪 Issue #10: Senden testen probiert bei der Dual Blaze die Test-Schreibweisen – nie mit Start."""
    from custom_components.airfryer_control.senden import SINGLE_TEST_VARIANTS

    FakeApi.devices = [P583S, LAMP]
    fake_api.status = {"cookStatus": "standby", "stepArray": []}
    fake_api.multi = {}
    FakeApi.reject = {"getAirfryerMultiStatus", "startCook"}
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    res = await hass.services.async_call(
        DOMAIN, "senden_testen", {"geraet": device.id, "programm": "airfry"},
        blocking=True, return_response=True,
    )
    names = [v["variante"] for v in res["versuche"]]
    assert names == ["single_app", "single_app_gross", "single_app_celsius", *SINGLE_TEST_VARIANTS]
    # Nur die letzte (startMultiCook) wird hier angenommen und gemerkt
    assert res["ok"] is True and res["gemerkte_variante"] == "single_als_multi"
    api = FakeApi.instances[-1]
    sent = [(n, c) for n, c in enumerate(api.calls) if c[0] in ("startCook", "startMultiCook")]
    assert all(c[1]["readyStart"] is True for _, c in sent)  # nichts startet
    by_name = dict(zip(names, sent))
    i, (_, ohne) = by_name["single_ohne_zusatz"]
    assert api.extras[i] is None
    i, (_, gross) = by_name["single_app_gross"]
    assert gross["accountID"] == "konto-42" and "accountId" not in gross
    assert api.extras[i] == {"subDeviceNo": 0, "subDeviceType": ""}
    assert "accountId" not in by_name["single_ohne_konto"][1][1]
    assert by_name["single_modus_klein"][1][1]["mode"] == "airfry"
    assert "recipeId" not in by_name["single_ohne_rezept"][1][1]
    assert "startAct" not in by_name["single_schritte"][1][1]
    assert by_name["single_ohne_vorheizen"][1][1]["startAct"] == {"cookSetTime": 600, "cookTemp": 180}
    assert by_name["single_linkage"][1][1]["hasLinkage"] is True
    # Danach nimmt „Senden“ die gemerkte Schreibweise zuerst
    n = len(api.calls)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True
    )
    first = next(c for c in api.calls[n:] if c[0] in ("startCook", "startMultiCook"))
    assert first[0] == "startMultiCook"


async def test_p583s_raw_command_has_extras(hass: HomeAssistant, fake_api) -> None:
    FakeApi.devices = [P583S, LAMP]
    fake_api.status = {"cookStatus": "standby", "stepArray": []}
    fake_api.multi = {}
    FakeApi.reject = {"getAirfryerMultiStatus"}
    await setup(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, CID)})
    api = FakeApi.instances[-1]
    n = len(api.calls)
    await hass.services.async_call(
        DOMAIN, "befehl_senden", {"geraet": device.id, "methode": "getAirfryerStatus"},
        blocking=True, return_response=True,
    )
    assert api.extras[n] == {"subDeviceNo": 0, "subDeviceType": ""}


def test_recipe_numbers_from_pyvesync() -> None:
    from custom_components.airfryer_control import senden

    v = senden.build_variants("a", 1, 180, 10, "bake")[0]
    assert v.payload["cookConfigs"][0]["recipeId"] == 9
    assert v.payload["cookConfigs"][0]["recipeName"] == "Bake"
    p = senden.build_sync_payload("a", 2, ("grill", 240, 5), ("dry", 55, 60))
    assert [c["recipeId"] for c in p["cookConfigs"]] == [20, 21]


# --------------------------------------------- ⭐ Lieblinge, 🕘 zuletzt, ↕️ schütteln, ⏱️ +1/+3
async def test_favorites_and_recent(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    sid = eid(hass, "sensor", "programme")
    assert hass.states.get(sid).state == "0"
    await hass.services.async_call(
        DOMAIN, "liebling_speichern",
        {"name": "Pommes", "programm": "airfry", "temperatur": 200, "minuten": 18}, blocking=True,
    )
    await hass.services.async_call(  # gleicher Name = überschreiben, Werte auf die Grenzen gesetzt
        DOMAIN, "liebling_speichern",
        {"name": "pommes", "programm": "airfry", "temperatur": 300, "minuten": 19}, blocking=True,
    )
    await hass.async_block_till_done()
    st = hass.states.get(sid)
    assert st.state == "1"
    assert st.attributes["lieblinge"] == [{"name": "pommes", "programm": "airfry", "temperatur": 205, "minuten": 19, "schuetteln": True}]
    # Senden (für alle) → landet in „zuletzt gesendet“, doppelt rutscht nach vorn, höchstens 5
    for minutes in (10, 11, 12, 13, 14, 15, 10):
        await hass.services.async_call(
            DOMAIN, "programm_senden",
            {"zone": 1, "programm": "airfry", "temperatur": 180, "minuten": minutes},
            blocking=True, return_response=True,
        )
    await hass.async_block_till_done()
    recent = hass.states.get(sid).attributes["zuletzt"]
    assert [r["minuten"] for r in recent] == [10, 15, 14, 13, 12]
    assert recent[0]["zone"] == 1
    await hass.services.async_call(DOMAIN, "liebling_loeschen", {"name": "Pommes"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(sid).state == "0"


async def _knob(hass: HomeAssistant, zone: int, wie_oft) -> None:
    await hass.services.async_call(DOMAIN, "schuetteln_setzen", {"zone": zone, "wie_oft": wie_oft}, blocking=True)
    await hass.async_block_till_done()


async def test_shake_event_only_with_zone_button(hass: HomeAssistant, fake_api) -> None:
    """↕️ Ohne Knopf (Standard: aus) kein Ereignis; Knopf „Halbzeit“ an Zone 1 → genau einmal."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("cooking", remaining=800, set_time=900, temp=200)
    entry = await setup(hass)
    events = async_capture_events(hass, EVENT_SHAKE)
    coordinator = entry.runtime_data
    fake_api.multi = real_twinfry("cooking", remaining=400, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert events == []  # Standard: aus
    assert _zone1(hass).attributes["schuetteln_alle"] is None
    fake_api.multi = real_twinfry()
    await coordinator.async_refresh()
    await _knob(hass, 1, "halbzeit")
    assert _zone1(hass).attributes["schuetteln_alle"] == 0
    for rest in (800, 440, 300):
        fake_api.multi = real_twinfry("cooking", remaining=rest, set_time=900, temp=200)
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(events) == 1  # genau einmal pro Garvorgang
    assert events[0].data["zone"] == 1
    assert events[0].data["rest_minuten"] == 7
    assert events[0].data["garzeit_minuten"] == 15
    assert events[0].data["alle_minuten"] == 0


async def test_shake_button_turned_on_mid_cook_does_not_catch_up(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    events = async_capture_events(hass, EVENT_SHAKE)
    coordinator = entry.runtime_data
    for rest in (880, 400):
        fake_api.multi = real_twinfry("cooking", remaining=rest, set_time=900, temp=200)
        await coordinator.async_refresh()
    await _knob(hass, 1, 3)  # mitten drin auf „alle 3 Min“ (8:20 schon vorbei)
    fake_api.multi = real_twinfry("cooking", remaining=390, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert events == []  # nichts nachholen
    fake_api.multi = real_twinfry("cooking", remaining=350, set_time=900, temp=200)  # 9:10 vorbei → 3. Zeitpunkt
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert [e.data["mal"] for e in events] == [3]


async def test_old_shake_option_moves_to_zone_buttons(hass: HomeAssistant, fake_api) -> None:
    """↕️ Wer bis beta.3 die Schüttel-Erinnerung an hatte, bekommt jede Zone auf seinen Takt."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"schuettel_erinnerung": True, "schuettel_takt": 5})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["schuetteln_alle"] == 5
    assert hass.states.get(eid(hass, "sensor", "zone2_status")).attributes["schuetteln_alle"] == 5
    # nur einmal: ausgeschaltet bleibt aus
    await _knob(hass, 1, "aus")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["schuetteln_alle"] is None


async def test_add_time(hass: HomeAssistant, fake_api) -> None:
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("cooking", remaining=600, set_time=900, temp=200)
    await setup(hass)
    api = FakeApi.instances[-1]
    # gart (TwinFry) → geht nicht, die Fritteuse lehnt das ab (#8): klare Meldung, nichts gesendet
    with pytest.raises(HomeAssistantError, match="nicht ändern"):
        await hass.services.async_call(
            DOMAIN, "garzeit_plus", {"zone": 1, "minuten": 3}, blocking=True, return_response=True
        )
    assert not [c for c in api.calls if c[0] == "setTimeOrTemp"]
    # Zone 2 steht still → nur das Zeit-Feld
    before = int(float(hass.states.get(eid(hass, "number", "zone2_garzeit")).state))
    res = await hass.services.async_call(
        DOMAIN, "garzeit_plus", {"zone": 2, "minuten": 1}, blocking=True, return_response=True
    )
    await hass.async_block_till_done()
    assert res["ergebnis"] == "gemerkt"
    assert hass.states.get(eid(hass, "number", "zone2_garzeit")).state == str(before + 1)
    # fertig → Nachgaren: dasselbe Programm für 3 min bereitstellen (nie starten)
    fake_api.multi = real_twinfry("cookEnd", remaining=0, set_time=900, temp=200)
    await hass.config_entries.async_entries(DOMAIN)[0].runtime_data.async_refresh()
    api.calls.clear()
    res = await hass.services.async_call(
        DOMAIN, "garzeit_plus", {"zone": 1, "minuten": 3}, blocking=True, return_response=True
    )
    assert res["ergebnis"] == "bereitgestellt"
    sent = [c for c in api.calls if c[0] == "startMultiCook"]
    assert sent and all(c[1].get("readyStart") is True for c in sent)
    assert sent[-1][1]["cookConfigs"][0]["cookSetTime"] == 180


async def test_add_time_waiting_resends(hass: HomeAssistant, fake_api) -> None:
    """⏳ Wartet auf Start: +3 schickt dasselbe Programm mit 3 Minuten mehr nochmal hin – ohne Start."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).state == "wartet_auf_start"
    api = FakeApi.instances[-1]
    api.calls.clear()
    res = await hass.services.async_call(
        DOMAIN, "garzeit_plus", {"zone": 1, "minuten": 3}, blocking=True, return_response=True
    )
    assert res == {"ergebnis": "neu_bereitgestellt", "minuten": 18}
    assert not [c for c in api.calls if c[0] == "setTimeOrTemp"]
    sent = [c for c in api.calls if c[0] == "startMultiCook"]
    assert sent and all(c[1].get("readyStart") is True for c in sent)
    assert sent[-1][1]["cookConfigs"][0]["cookSetTime"] == 1080
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "number", "zone1_garzeit")).state == "18"


async def test_add_time_cooking_other_model_still_tries(hass: HomeAssistant, fake_api) -> None:
    """🗼 Turbo Tower: nicht als kaputt gemeldet → beim Garen wird die Zeit weiter per setTimeOrTemp verlängert."""
    fake_api.devices = [{**DEVICE, "deviceType": "CAF-DC111S-AEU"}]
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry("cooking", remaining=600, set_time=900, temp=200)
    await setup(hass)
    assert hass.states.get(eid(hass, "sensor", "zone1_status")).attributes["zeit_aendern_beim_garen"] is True
    res = await hass.services.async_call(DOMAIN, "faehigkeiten", {}, blocking=True, return_response=True)
    assert res["zeit_aendern_beim_garen"] is True
    api = FakeApi.instances[-1]
    res = await hass.services.async_call(
        DOMAIN, "garzeit_plus", {"zone": 1, "minuten": 3}, blocking=True, return_response=True
    )
    assert res["ergebnis"] == "verlaengert"
    assert ("setTimeOrTemp", {"cookSetTime": 1080, "cookSetTemp": 200, "chamber": 1}) in api.calls


# --------------------------------------------------------------- 📲 Handy-Meldung ohne Automation
async def _set_options(hass: HomeAssistant, entry, **opts) -> None:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"intervall": 60, "zeiteinheit": "auto", **opts}
    )
    await hass.async_block_till_done()


async def test_notify_done_one_message_for_both_zones(hass: HomeAssistant, fake_api) -> None:
    from pytest_homeassistant_custom_component.common import async_mock_service

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    entry = await setup(hass)
    await _set_options(hass, entry, melden_an=["notify.mobile_app_marco", "mobile_app_marco", "gibts_nicht"])
    assert entry.options["melden_an"] == ["mobile_app_marco", "gibts_nicht"]  # „notify.“ weg, keine Doppelten
    fake_api.status = {"cookStatus": "cookEnd"}
    fake_api.multi = finished_multi()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert len(calls) == 1  # zwei Zonen fertig = EINE Nachricht; fehlender Dienst stört nicht
    data = calls[0].data
    assert data["title"].endswith("fertig!") or data["title"].endswith("done!")
    assert "Zone 1" in data["message"] and "Zone 2" in data["message"]
    assert data["data"]["tag"].startswith("airfryer_control_fertig_")


async def test_notify_off_by_default(hass: HomeAssistant, fake_api) -> None:
    from pytest_homeassistant_custom_component.common import async_mock_service

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    entry = await setup(hass)
    fake_api.status = {"cookStatus": "cookEnd"}
    fake_api.multi = finished_multi()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert calls == []


async def test_notify_shake_to_phone(hass: HomeAssistant, fake_api) -> None:
    from pytest_homeassistant_custom_component.common import async_mock_service

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, melden_an=["mobile_app_marco"], melden_schuetteln=True)
    await _knob(hass, 1, "halbzeit")
    coordinator = entry.runtime_data
    for rest in (800, 440, 300):
        fake_api.multi = real_twinfry("cooking", remaining=rest, set_time=900, temp=200)
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0].data["title"].startswith("↕️")
    assert "7" in calls[0].data["message"]


async def test_ws_options_for_card_and_app(hass: HomeAssistant, hass_ws_client) -> None:
    """🔌 Einstellungen über den eigenen Websocket-Befehl lesen und speichern (geht auch in der Offline-App)."""
    entry = await setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "airfryer_control/optionen"})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["entry"] == entry.entry_id
    assert msg["result"]["data"]["start_vergessen"] == 10
    assert "schuettel_erinnerung" not in msg["result"]["data"]
    await client.send_json({"id": 2, "type": "airfryer_control/optionen_speichern", "entry_id": entry.entry_id,
                            "daten": {"start_vergessen": 99, "intervall": 5, "quatsch": 1}})
    msg = await client.receive_json()
    assert msg["success"]
    await hass.async_block_till_done()
    assert entry.options["start_vergessen"] == 60  # Grenzen
    assert entry.options["intervall"] == 30
    assert "quatsch" not in entry.options


async def test_ws_info_reports_version(hass: HomeAssistant, hass_ws_client) -> None:
    import json as _json
    from pathlib import Path as _Path

    await setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "airfryer_control/info"})
    msg = await client.receive_json()
    assert msg["success"]
    manifest = _json.loads((_Path(__file__).parent.parent / "custom_components/airfryer_control/manifest.json").read_text(encoding="utf-8"))
    assert msg["result"]["version"] == manifest["version"]


# ------------------------------------- ⏰ Start vergessen, 🏷️ Inhalt pro Zone, ↕️ je Liebling / öfter
def _zone1(hass: HomeAssistant):
    return hass.states.get(eid(hass, "sensor", "zone1_status"))


async def test_forgot_to_start_event_and_phone(hass: HomeAssistant, fake_api) -> None:
    """⏰ Zone wartet 10 Minuten auf Start → einmal Ereignis + Handy, Karte sieht start_vergessen."""
    from datetime import timedelta as _td
    from pytest_homeassistant_custom_component.common import async_mock_service
    from homeassistant.util import dt as _dt
    from custom_components.airfryer_control.const import EVENT_FORGOT

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, melden_an=["mobile_app_marco"])
    events = async_capture_events(hass, EVENT_FORGOT)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    st = _zone1(hass)
    assert st.state == "wartet_auf_start" and st.attributes["wartet_seit"]
    assert st.attributes["start_vergessen"] is False and events == []
    # 11 Minuten später – immer noch nicht gestartet
    key = next(iter(coordinator.waiting_since))
    coordinator.waiting_since[key] = _dt.utcnow() - _td(minutes=11)
    await coordinator.async_refresh()
    await coordinator.async_refresh()  # zweimal → trotzdem nur EINE Erinnerung
    await hass.async_block_till_done()
    assert len(events) == 1
    assert events[0].data["zone"] == 1 and events[0].data["wartet_minuten"] == 11
    assert events[0].data["inhalt"] == "Pommes"
    assert _zone1(hass).attributes["start_vergessen"] is True
    assert len(calls) == 1 and "Zone 1 (Pommes)" in calls[0].data["message"]
    # Gestartet → Hinweis weg
    fake_api.multi = real_twinfry("cooking", remaining=880, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["start_vergessen"] is False
    assert _zone1(hass).attributes["wartet_seit"] is None


async def test_forgot_off_with_zero(hass: HomeAssistant, fake_api) -> None:
    from datetime import timedelta as _td
    from homeassistant.util import dt as _dt
    from custom_components.airfryer_control.const import EVENT_FORGOT

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, start_vergessen=0)
    events = async_capture_events(hass, EVENT_FORGOT)
    coordinator = entry.runtime_data
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    for key in coordinator.waiting_since:
        coordinator.waiting_since[key] = _dt.utcnow() - _td(minutes=60)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert events == [] and _zone1(hass).attributes["start_vergessen"] is False


async def test_content_in_done_message_and_forgotten_after(hass: HomeAssistant, fake_api) -> None:
    """🏷️ Inhalt steht in der Fertig-Meldung und ist nach dem Garen (Zone wieder still) weg."""
    from pytest_homeassistant_custom_component.common import async_mock_service

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, melden_an=["mobile_app_marco"])
    coordinator = entry.runtime_data
    done = async_capture_events(hass, EVENT_FINISHED)
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "  Pommes  "}, blocking=True)
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] == "Pommes"  # sofort sichtbar, Leerzeichen weg
    await coordinator.async_refresh()  # Zone steht still, hat aber noch nicht gegart → Inhalt bleibt
    assert _zone1(hass).attributes["inhalt"] == "Pommes"
    fake_api.multi = real_twinfry("cooking", remaining=300, set_time=900, temp=200)
    await coordinator.async_refresh()
    fake_api.multi = real_twinfry("cookEnd", remaining=0, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert calls and "Zone 1 (Pommes)" in calls[-1].data["message"]
    assert [e.data.get("inhalt") for e in done if e.data["zone"] == 1] == ["Pommes"]
    assert _zone1(hass).attributes["inhalt"] == "Pommes"  # „Fertig!“ – steht noch da
    fake_api.multi = real_twinfry()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] is None  # wieder still → vergessen
    # Leer = löschen
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Kuchen"}, blocking=True)
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": ""}, blocking=True)
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] is None


async def test_favorite_without_shake_switches_button_off(hass: HomeAssistant, fake_api) -> None:
    """↕️ Liebling „Kuchen“ (Schütteln aus) stellt den Knopf der Zone auf aus; „Pommes“ (an) auf Halbzeit."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    events = async_capture_events(hass, EVENT_SHAKE)
    await _knob(hass, 1, 5)
    await hass.services.async_call(
        DOMAIN, "liebling_speichern",
        {"name": "Kuchen", "programm": "bake", "temperatur": 160, "minuten": 15, "schuetteln": False}, blocking=True,
    )
    await hass.async_block_till_done()
    fav = hass.states.get(eid(hass, "sensor", "programme")).attributes["lieblinge"][0]
    assert fav["schuetteln"] is False
    res = await hass.services.async_call(
        DOMAIN, "programm_senden",
        {"zone": 1, "programm": "bake", "temperatur": 160, "minuten": 15, "inhalt": "Kuchen", "schuetteln": False},
        blocking=True, return_response=True,
    )
    assert res["ok"] is True
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] == "Kuchen"
    assert _zone1(hass).attributes["schuetteln_alle"] is None
    coordinator = entry.runtime_data
    for rest in (800, 440, 300):
        fake_api.multi = real_twinfry("cooking", remaining=rest, set_time=900, temp=200)
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert events == []
    assert _zone1(hass).attributes["jetzt_schuetteln"] is False
    await hass.services.async_call(
        DOMAIN, "programm_senden",
        {"zone": 1, "programm": "airfry", "temperatur": 200, "minuten": 15, "schuetteln": True},
        blocking=True, return_response=True,
    )
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["schuetteln_alle"] == 0  # aus → Halbzeit


async def test_shake_every_x_minutes_and_arrows(hass: HomeAssistant, fake_api) -> None:
    """↕️ Alle 4 Minuten statt Halbzeit; ↕️ in Karte/Laufband, Schublade auf = weg; letzte Minute nicht."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _knob(hass, 1, 4)
    events = async_capture_events(hass, EVENT_SHAKE)
    coordinator = entry.runtime_data
    # 15 min Garzeit: nach 4, 8 und 12 min erinnern
    fake_api.multi = real_twinfry("cooking", remaining=880, set_time=900, temp=200)
    await coordinator.async_refresh()
    fake_api.multi = real_twinfry("cooking", remaining=650, set_time=900, temp=200)  # 4:10 vorbei
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(events) == 1 and events[0].data["mal"] == 1
    assert _zone1(hass).attributes["jetzt_schuetteln"] is True
    fake_api.multi = real_twinfry("pullOut", remaining=640, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["jetzt_schuetteln"] is False  # geschüttelt → ↕️ weg
    for rest in (600, 410, 170, 100, 50):  # 8:10 und 12:10 vorbei → 2 weitere
        fake_api.multi = real_twinfry("cooking", remaining=rest, set_time=900, temp=200)
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert [e.data["mal"] for e in events] == [1, 2, 3]


async def test_grandzone_forgets_waiting_when_cancelled(hass: HomeAssistant, fake_api) -> None:
    """🐞 Grandzone wartet, wird abgebrochen (danach gar nicht mehr gemeldet) → wartet_seit + start_vergessen weg."""
    from datetime import timedelta as _td
    from homeassistant.util import dt as _dt

    fake_api.status_rejected = True
    fake_api.multi = _twinfry_with(z3="ready")
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 3, "inhalt": "Frikadellen"}, blocking=True)
    await coordinator.async_refresh()
    key = next(k for k in coordinator.waiting_since if k[1] == 3)
    coordinator.waiting_since[key] = _dt.utcnow() - _td(minutes=11)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    grand = lambda: hass.states.get(eid(hass, "sensor", "zone3_status"))  # noqa: E731
    assert grand().attributes["start_vergessen"] is True
    # Abgebrochen: Fritteuse meldet nur noch Zone 1/2 im Ruhezustand
    fake_api.multi = real_twinfry("standby")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert grand().attributes["start_vergessen"] is False
    assert grand().attributes["wartet_seit"] is None
    assert grand().attributes["inhalt"] == "Frikadellen"  # noch nicht gegart → bleibt (wie bei Zone 1)


async def test_grandzone_forgets_content_after_cooking(hass: HomeAssistant, fake_api) -> None:
    """🐞 Grandzone hat gegart und wird danach nicht mehr gemeldet → Inhalt weg."""
    fake_api.status_rejected = True
    fake_api.multi = _twinfry_with(z3="cooking")
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 3, "inhalt": "Frikadellen"}, blocking=True)
    await coordinator.async_refresh()
    fake_api.multi = real_twinfry("standby")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(eid(hass, "sensor", "zone3_status")).attributes["inhalt"] is None


async def test_favorite_rename_keeps_place(hass: HomeAssistant, fake_api) -> None:
    """✏️ Liebling umbenennen (alter_name): bleibt an seinem Platz, alle Werte neu."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    for name in ("Pommes", "Nuggets"):
        await hass.services.async_call(
            DOMAIN, "liebling_speichern", {"name": name, "programm": "airfry", "temperatur": 200, "minuten": 18}, blocking=True,
        )
    await hass.services.async_call(
        DOMAIN, "liebling_speichern",
        {"name": "Süßkartoffel-Pommes", "alter_name": "Pommes", "programm": "airfry", "temperatur": 190, "minuten": 20, "schuetteln": False},
        blocking=True,
    )
    await hass.async_block_till_done()
    favs = hass.states.get(eid(hass, "sensor", "programme")).attributes["lieblinge"]
    assert [f["name"] for f in favs] == ["Süßkartoffel-Pommes", "Nuggets"]
    assert favs[0]["temperatur"] == 190 and favs[0]["minuten"] == 20 and favs[0]["schuetteln"] is False


async def test_done_at_start_time_reminder_never_starts(hass: HomeAssistant, fake_api) -> None:
    """🕒 „Fertig um“: Startzeit = Wunsch minus Garzeit, zur Startzeit einmal Ereignis + Handy, nie ein Start-Befehl."""
    from datetime import timedelta as _td
    from pytest_homeassistant_custom_component.common import async_mock_service
    from custom_components.airfryer_control.const import EVENT_START_NOW, EVENT_FORGOT

    calls = async_mock_service(hass, "notify", "mobile_app_marco")
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, melden_an=["mobile_app_marco"])
    coordinator = entry.runtime_data
    events = async_capture_events(hass, EVENT_START_NOW)
    forgot = async_capture_events(hass, EVENT_FORGOT)
    goal = dt_util.now() + _td(hours=2)
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": goal.strftime("%H:%M")}, blocking=True)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    a = _zone1(hass).attributes
    minutes = coordinator.plan_minutes(next(iter(coordinator.fryers)), 1)
    target = dt_util.parse_datetime(a["fertig_wunsch"])
    assert target.strftime("%H:%M") == dt_util.as_utc(goal).strftime("%H:%M")
    assert dt_util.parse_datetime(a["start_um"]) == target - _td(minutes=minutes)
    assert a["jetzt_starten"] is False and events == []
    sent_before = list(fake_api.calls) if hasattr(fake_api, "calls") else None
    # Startzeit ist da (Wunsch rückt näher) → genau EINE Erinnerung
    cid = next(iter(coordinator.fryers))
    store_goal = (dt_util.utcnow() + _td(minutes=minutes - 1)).isoformat()
    from custom_components.airfryer_control.programme import get_store
    get_store(hass).set_zone_info(cid, 1, fertig_wunsch=store_goal)
    await coordinator.async_refresh()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(events) == 1 and events[0].data["inhalt"] == "Pommes"
    assert _zone1(hass).attributes["jetzt_starten"] is True
    assert len(calls) == 1 and "⏰" in calls[0].data["title"] and "Zone 1 (Pommes)" in calls[0].data["message"]
    if sent_before is not None:
        assert fake_api.calls == sent_before  # 🚫 von selbst wurde nichts an die Fritteuse geschickt
    assert _zone1(hass).state != "gart"
    # Gart die Zone → Wunsch erledigt und weg
    fake_api.multi = real_twinfry("cooking", remaining=880, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    a = _zone1(hass).attributes
    assert a["fertig_wunsch"] is None and a["start_um"] is None and a["jetzt_starten"] is False
    assert forgot == []


async def test_done_at_delays_forgot_until_start_time(hass: HomeAssistant, fake_api) -> None:
    """🕒 Früh gesendet, Wunsch in 2 Stunden → kein „Start vergessen?“ nach 10 Minuten."""
    from datetime import timedelta as _td
    from homeassistant.util import dt as _dt

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    goal = dt_util.now() + _td(hours=2)
    await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": goal.strftime("%H:%M")}, blocking=True)
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    for key in coordinator.waiting_since:
        coordinator.waiting_since[key] = _dt.utcnow() - _td(minutes=30)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["start_vergessen"] is False
    # Uhrzeit löschen → normales „Start vergessen?“ greift wieder
    await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": ""}, blocking=True)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["fertig_wunsch"] is None
    assert _zone1(hass).attributes["start_vergessen"] is True


async def test_done_at_rejects_bad_time(hass: HomeAssistant, fake_api) -> None:
    from homeassistant.exceptions import ServiceValidationError
    import voluptuous as vol

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    await setup(hass)
    with pytest.raises((ServiceValidationError, vol.Invalid)):
        await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": "25:99"}, blocking=True)
    with pytest.raises((ServiceValidationError, vol.Invalid)):
        await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": "halb sieben"}, blocking=True)


async def test_dropped_program_after_waiting(hass: HomeAssistant, fake_api) -> None:
    """😴 Fritteuse wirft ein gesendetes Programm ohne Start weg → „verworfen“; selbst abgebrochen → nicht."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    fake_api.multi = real_twinfry()  # 5 Minuten später: wieder „bereit“, keiner hat abgebrochen
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    a = _zone1(hass).attributes
    assert a["verworfen"] is True and a["inhalt"] == "Pommes"  # Inhalt bleibt stehen
    # Neu gesendet → Hinweis weg
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["verworfen"] is False
    # Selbst abgebrochen → kein „verworfen“
    coordinator.note_cancel(next(iter(coordinator.fryers)))
    fake_api.multi = real_twinfry()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["verworfen"] is False


# ---------------------------------------------------------- 1.0.6-beta.6: Aufräumen, Vorlauf, Aufrunden
async def test_done_then_offline_clears_zone(hass: HomeAssistant, fake_api) -> None:
    """🧹 Fertig → direkt Offline (TwinFry ausgeschaltet): Inhalt ist danach weg, Lieblinge bleiben."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(
        DOMAIN, "liebling_speichern", {"name": "Pommes", "programm": "airfry", "temperatur": 200, "minuten": 15}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    fake_api.multi = real_twinfry("cooking", remaining=300, set_time=900, temp=200)
    await coordinator.async_refresh()
    fake_api.multi = real_twinfry("cookEnd", remaining=0, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] == "Pommes"
    fake_api.offline = True
    await _offline_for_long(hass, coordinator)
    from custom_components.airfryer_control.programme import get_store
    cid = next(iter(coordinator.fryers))
    assert get_store(hass).zone_info(cid, 1) == {}
    assert [p["name"] for p in get_store(hass).favorites(cid)] == ["Pommes"]


async def test_offline_before_cooking_keeps_plan(hass: HomeAssistant, fake_api) -> None:
    """🧹 Noch nicht gegart (nur eingetippt) + offline → bleibt stehen (z. B. „Fertig um 18:30“ für später)."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Kuchen"}, blocking=True)
    fake_api.offline = True
    await _offline_for_long(hass, coordinator)
    from custom_components.airfryer_control.programme import get_store
    assert get_store(hass).zone_info(next(iter(coordinator.fryers)), 1).get("inhalt") == "Kuchen"


async def test_cancel_waiting_zone_clears_it(hass: HomeAssistant, fake_api) -> None:
    """✕ Abbrechen (Schalter aus) bei „Wartet auf Start“ → Inhalt und „Fertig um“ weg, ↕️-Knopf bleibt."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await _knob(hass, 1, 5)
    goal = dt_util.now() + timedelta(hours=2)
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": goal.strftime("%H:%M")}, blocking=True)
    fake_api.multi = real_twinfry("ready", remaining=900, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] == "Pommes" and _zone1(hass).attributes["fertig_wunsch"]
    await hass.services.async_call("switch", "turn_off", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True)
    await hass.async_block_till_done()
    a = _zone1(hass).attributes
    assert a["inhalt"] is None and a["fertig_wunsch"] is None
    assert a["schuetteln_alle"] == 5  # Einstellung bleibt


async def test_cancel_cooking_zone_keeps_content_for_done_event(hass: HomeAssistant, fake_api) -> None:
    """⏹️ Beenden beim Garen räumt NICHT sofort auf – das Ereignis „fertig“ soll „Pommes“ noch nennen."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    fake_api.multi = real_twinfry("cooking", remaining=300, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.services.async_call("switch", "turn_off", {"entity_id": eid(hass, "switch", "zone1_gart")}, blocking=True)
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["inhalt"] == "Pommes"


async def test_clear_zone_service(hass: HomeAssistant, fake_api) -> None:
    """🧹 Dienst zone_leeren: Inhalt, „Fertig um“ und „Jetzt schütteln!“ weg – Knopf und Lieblinge bleiben."""
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    cid = next(iter(coordinator.fryers))
    await _knob(hass, 1, 3)
    goal = dt_util.now() + timedelta(hours=2)
    await hass.services.async_call(DOMAIN, "inhalt_setzen", {"zone": 1, "inhalt": "Pommes"}, blocking=True)
    await hass.services.async_call(DOMAIN, "fertig_um_setzen", {"zone": 1, "uhrzeit": goal.strftime("%H:%M")}, blocking=True)
    coordinator.shake_at[(cid, 1)] = dt_util.utcnow()
    coordinator.async_update_listeners()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["jetzt_schuetteln"] is True
    api_calls = len(FakeApi.instances[-1].calls)
    await hass.services.async_call(DOMAIN, "zone_leeren", {"zone": 1}, blocking=True)
    await hass.async_block_till_done()
    a = _zone1(hass).attributes
    assert a["inhalt"] is None and a["fertig_wunsch"] is None and a["jetzt_schuetteln"] is False
    assert a["schuetteln_alle"] == 3
    assert len(FakeApi.instances[-1].calls) == api_calls  # 🚫 nichts an die Fritteuse


async def test_lead_time_reminds_earlier(hass: HomeAssistant, fake_api) -> None:
    """⏱️ Vorlauf: Startzeit in 3 Min → mit Vorlauf 5 schon „Jetzt starten!“, mit 0 noch nicht."""
    from custom_components.airfryer_control.const import EVENT_START_NOW
    from custom_components.airfryer_control.programme import get_store

    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    await _set_options(hass, entry, vorlauf=0)
    assert entry.options["vorlauf"] == 0
    coordinator = entry.runtime_data
    events = async_capture_events(hass, EVENT_START_NOW)
    cid = next(iter(coordinator.fryers))
    minutes = coordinator.plan_minutes(cid, 1)
    get_store(hass).set_zone_info(cid, 1, fertig_wunsch=(dt_util.utcnow() + timedelta(minutes=minutes + 3)).isoformat())
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["jetzt_starten"] is False and events == []
    await _set_options(hass, entry, vorlauf=5)
    coordinator = entry.runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _zone1(hass).attributes["jetzt_starten"] is True and len(events) == 1


async def test_lead_time_default_and_limits() -> None:
    from custom_components.airfryer_control.config_flow import clean_options

    assert clean_options({})["vorlauf"] == 2
    assert clean_options({"vorlauf": 99})["vorlauf"] == 30
    assert clean_options({"vorlauf": -3})["vorlauf"] == 0
    assert clean_options({"vorlauf": "kaputt"})["vorlauf"] == 2


async def test_done_at_rounded_up_to_full_minute(hass: HomeAssistant, fake_api) -> None:
    """⏫ „Fertig um“ zeigt die nächste volle Minute (TwinFry zählt nur ganze Minuten)."""
    from custom_components.airfryer_control.coordinator import ceil_minute

    base = datetime(2026, 11, 25, 16, 56, 35, tzinfo=UTC)
    assert ceil_minute(base) == datetime(2026, 11, 25, 16, 57, tzinfo=UTC)
    exact = datetime(2026, 11, 25, 16, 57, tzinfo=UTC)
    assert ceil_minute(exact) == exact and ceil_minute(None) is None
    fake_api.status_rejected = True
    fake_api.multi = real_twinfry()
    entry = await setup(hass)
    coordinator = entry.runtime_data
    fake_api.multi = real_twinfry("cooking", remaining=300, set_time=900, temp=200)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get(eid(hass, "sensor", "zone1_fertig_um")).state
    when = dt_util.parse_datetime(state)
    assert when.second == 0 and when >= dt_util.utcnow() + timedelta(seconds=299)
