"""Tests für den Übersetzer der Cloud-Antworten (ohne Home Assistant)."""

from custom_components.airfryer_control.const import (
    STATE_COOKING,
    STATE_FINISHED,
    STATE_PAUSED,
    STATE_PREHEAT,
    STATE_STANDBY,
    STATE_UNKNOWN,
    TIME_UNIT_AUTO,
    TIME_UNIT_MINUTES,
    TIME_UNIT_SECONDS,
)
from custom_components.airfryer_control.core.parser import (
    guess_unit,
    map_status,
    parse,
    zone_view,
    zones_for_device,
)
from custom_components.airfryer_control.senden import build_variants


def test_status_mapping():
    assert map_status("cooking") == STATE_COOKING
    assert map_status("cookStop") == STATE_PAUSED
    assert map_status("cookEnd") == STATE_FINISHED
    assert map_status("heating") == STATE_PREHEAT
    assert map_status("standby") == STATE_STANDBY
    assert map_status("irgendwas") == STATE_UNKNOWN
    assert map_status(None) == STATE_UNKNOWN


def test_unit_guess():
    assert guess_unit("CAF-TF101S-AEUR", TIME_UNIT_AUTO) == TIME_UNIT_SECONDS
    assert guess_unit("CS158-AF", TIME_UNIT_AUTO) == TIME_UNIT_MINUTES
    assert guess_unit("CAF-TF101S", TIME_UNIT_MINUTES) == TIME_UNIT_MINUTES


def test_twinfry_two_zones():
    multi = {
        "statusList": [
            {"chamber": 1, "cookStatus": "cooking", "cookSetTime": 900, "cookLastTime": 400,
             "cookTemp": 200, "currentTemp": 185, "mode": "AirFry"},
            {"chamber": 2, "cookStatus": "cooking", "cookSetTime": 600, "cookLastTime": 650,
             "cookTemp": 180, "mode": "Roast"},
        ],
        "totalTimeRemaining": 650,
    }
    state = parse({"cookStatus": "cooking"}, multi, TIME_UNIT_SECONDS)
    assert state.status == STATE_COOKING
    assert state.remaining_s == 650
    assert state.zones[1].remaining_s == 400
    assert state.zones[1].set_temp == 200
    assert state.zones[1].current_temp == 185
    assert state.zones[2].mode == "Roast"
    assert state.active
    assert zones_for_device(state, multizone=True) == [1, 2, 3]


def test_whole_drawer_is_its_own_zone_three():
    multi = {"statusList": [{
        "chamber": 3, "cookStatus": "ready", "cookSetTime": 1200, "cookTemp": 200,
        "mode": "AirFry", "currentRemainingTime": 1200,
    }], "workChamber": 3, "tempUnit": "c"}
    state = parse({}, multi, TIME_UNIT_SECONDS)
    assert zone_view(state, 3).status == "wartet_auf_start"
    assert zone_view(state, 3).remaining_s == 1200 and zone_view(state, 3).set_temp == 200
    assert zone_view(state, 1) is None and zone_view(state, 2) is None
    assert state.status == "wartet_auf_start"


def test_finished_has_no_remaining_time():
    multi = {"statusList": [{"chamber": 1, "cookStatus": "cookEnd", "cookLastTime": 30}]}
    state = parse({"cookStatus": "cookEnd"}, multi, TIME_UNIT_SECONDS)
    assert state.status == STATE_FINISHED
    assert state.remaining_s == 0
    assert not state.active


def test_single_chamber_minutes():
    status = {"returnStatus": {"cookStatus": "cooking", "cookLastTime": 7, "cookSetTemp": 180,
                                "currentTemp": 150, "mode": "Chicken", "tempUnit": "c"}}
    state = parse(status, {}, TIME_UNIT_MINUTES)
    assert state.status == STATE_COOKING
    assert state.remaining_s == 420
    assert state.zones[1].set_temp == 180
    assert zones_for_device(state, multizone=False) == []


def test_status_from_zones_when_top_missing():
    multi = {"statusList": [{"chamber": 1, "cookStatus": "cookStop"},
                            {"chamber": 2, "cookStatus": "standby"}]}
    state = parse({}, multi, TIME_UNIT_SECONDS)
    assert state.status == STATE_PAUSED


def test_garbage_does_not_crash():
    state = parse({"foo": [1, 2, {"bar": None}]}, {"x": "y"}, TIME_UNIT_SECONDS)
    assert state.status == STATE_UNKNOWN
    assert state.zones == {}


def test_send_variants_never_start_by_default():
    variants = build_variants("acc", 2, 180, 10, "bake")
    names = [v.name for v in variants]
    assert names == ["multi_app", "multi_app_celsius", "multi_app_zone0"]
    for v in variants:
        assert v.method == "startMultiCook"
        assert v.payload["readyStart"] is True  # bereitstellen (TwinFry wartet auf Start am Gerät)
        assert v.payload["accountId"] == "acc"
    first = variants[0]
    assert first.payload["workChamber"] == 2 and first.payload["tempUnit"] == "c"
    assert first.payload["cookConfigs"] == [
        {"cookSetTime": 600, "cookTemp": 180, "mode": "Bake", "chamber": 2,
         "recipeId": 9, "recipeName": "Bake", "recipeType": 3, "shakeTime": 0}
    ]
    airfry = build_variants("acc", 1, 200, 15, "airfry")[0].payload["cookConfigs"][0]
    assert airfry["recipeName"] == "Air Fry" and airfry["cookSetTime"] == 900


def test_start_variant_only_when_explicitly_requested():
    explicit = build_variants("acc", 1, 180, 10, "airfry", include_start=True)
    assert explicit[-1].name == "multi_app_startet"
    assert explicit[-1].payload["readyStart"] is False  # false = TwinFry startet sofort
    assert all(v.payload["readyStart"] is True for v in explicit[:-1])


def test_ready_means_waiting_for_start():
    multi = {"statusList": [
        {"chamber": 1, "cookStatus": "ready", "cookSetTime": 600, "cookTemp": 180,
         "mode": "AirFry", "currentRemainingTime": 600},
        {"chamber": 2, "cookStatus": "standby", "currentRemainingTime": 0},
    ], "tempUnit": "c"}
    state = parse({}, multi, TIME_UNIT_SECONDS)
    assert state.zones[1].status == "wartet_auf_start"
    assert state.zones[1].remaining_s == 600 and state.zones[1].mode == "AirFry"
    assert state.zones[2].status == "bereit"
    assert state.status == "wartet_auf_start"
    assert not state.active


def test_hold_zone_waits_for_sync_start():
    from custom_components.airfryer_control.const import STATE_HOLD

    multi = {
        "syncType": 2,
        "workChamber": 4,
        "statusList": [
            {"chamber": 1, "cookStatus": "cooking", "cookSetTime": 1200, "cookTemp": 180,
             "currentRemainingTime": 1200, "totalTimeRemaining": 1200},
            {"chamber": 2, "cookStatus": "hold", "cookSetTime": 600, "cookTemp": 160,
             "holdTime": 600, "currentRemainingTime": 540, "totalTimeRemaining": 1200},
        ],
    }
    st = parse(None, multi, TIME_UNIT_SECONDS)
    assert st.zones[2].status == STATE_HOLD and st.zones[2].remaining_s == 540
    assert st.zones[2].active and st.zones[1].status == STATE_COOKING
    assert st.sync_type == 2


def test_sync_payload_gives_shorter_zone_hold_time():
    from custom_components.airfryer_control.senden import build_sync_payload

    p = build_sync_payload("acc", 2, ("airfry", 180, 20), ("bake", 160, 10))
    assert p["syncType"] == 2 and p["workChamber"] == 4 and p["readyStart"] is True
    c1, c2 = p["cookConfigs"]
    assert c1["holdTime"] == 0 and c2["holdTime"] == 600
    assert c1["chamber"] == 1 and c2["chamber"] == 2


def test_match_payload_uses_zone_one_for_both_and_never_starts():
    from custom_components.airfryer_control.senden import build_sync_payload

    p = build_sync_payload("acc", 1, ("airfry", 180, 20), ("bake", 160, 10))
    c1, c2 = p["cookConfigs"]
    assert p["syncType"] == 1 and p["readyStart"] is True
    assert (c1["cookTemp"], c1["cookSetTime"], c1["mode"]) == (c2["cookTemp"], c2["cookSetTime"], c2["mode"])
    assert "holdTime" not in c1


def test_one_basket_gets_total_remaining_as_zone_one():
    """⏱️ Dual Blaze (Issue #10): nur totalTimeRemaining → Zone 1 bekommt die Restzeit."""
    status = {"cookStatus": "cooking", "cookSetTime": 900, "cookTemp": 200,
              "mode": "AirFry", "totalTimeRemaining": 540}
    state = parse(status, None, TIME_UNIT_SECONDS)
    assert state.remaining_s == 540
    assert zone_view(state, 1).remaining_s == 540
    # Fertig → 0 statt alter Zeit
    done = parse({"cookStatus": "cookEnd", "totalTimeRemaining": 30}, None, TIME_UNIT_SECONDS)
    assert zone_view(done, 1).remaining_s == 0
    # Meldet die Zone selbst eine Restzeit, bleibt die (TwinFry-Regel unberührt)
    own = parse({"cookStatus": "cooking", "cookLastTime": 300, "totalTimeRemaining": 999},
                None, TIME_UNIT_SECONDS)
    assert zone_view(own, 1).remaining_s == 300


def test_twinfry_zone_without_time_does_not_get_total():
    """TwinFry bleibt unberührt: Zonen aus der Liste bekommen keine Gesamt-Restzeit."""
    multi = {"statusList": [{"chamber": 1, "cookStatus": "cooking", "cookTemp": 200}],
             "totalTimeRemaining": 650}
    state = parse({}, multi, TIME_UNIT_SECONDS)
    assert zone_view(state, 1).remaining_s is None
