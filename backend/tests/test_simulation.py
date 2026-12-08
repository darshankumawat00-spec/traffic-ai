import pytest

from app.services.simulation import recommend_timings
from app.services.vision.detector import count_unique_track_ids


def recommendation(lanes, **override):
    return recommend_timings({"intersection_name":"Test","lanes":lanes,"min_green":10,"max_green":60,"cycle_seconds":120,"yellow_seconds":3,"all_red_seconds":1,**override})


def test_zero_vehicles_gets_fair_minimum_timing():
    result = recommendation([{"lane":"A","vehicle_count":0,"capacity":30,"phase":"A"},{"lane":"B","vehicle_count":0,"capacity":30,"phase":"B"}])
    assert len(result["phases"]) == 2
    assert all(p["green_seconds"] >= 10 for p in result["phases"])
    assert result["safe_state"] == "all_red"


def test_single_vehicle_and_high_demand_are_bounded():
    result = recommendation([{"lane":"A","vehicle_count":1,"capacity":30,"phase":"A"},{"lane":"B","vehicle_count":500,"capacity":30,"phase":"B"}])
    assert all(10 <= p["green_seconds"] <= 60 for p in result["phases"])
    assert result["phases"][1]["green_seconds"] > result["phases"][0]["green_seconds"]


def test_timing_cycle_keeps_green_and_clearance_within_cycle():
    result = recommendation([{"lane":"A","vehicle_count":10,"capacity":30,"phase":"A"},{"lane":"B","vehicle_count":15,"capacity":30,"phase":"B"}])
    elapsed = sum(p["green_seconds"]+p["yellow_seconds"]+p["all_red_seconds"] for p in result["phases"])
    assert elapsed <= result["cycle_seconds"]


def test_too_short_cycle_fails_safe():
    with pytest.raises(ValueError, match="too short"):
        recommendation([{"lane":"A","vehicle_count":3,"capacity":20,"phase":"A"},{"lane":"B","vehicle_count":4,"capacity":20,"phase":"B"}],cycle_seconds=25)


def test_conflicting_groups_run_as_sequential_exclusive_phases():
    result = recommendation([{"lane":"Northbound","vehicle_count":5,"capacity":30,"phase":"NorthSouth"},{"lane":"Southbound","vehicle_count":7,"capacity":30,"phase":"NorthSouth"},{"lane":"Eastbound","vehicle_count":12,"capacity":30,"phase":"EastWest"},{"lane":"Westbound","vehicle_count":8,"capacity":30,"phase":"EastWest"}])
    assert [x["phase"] for x in result["phases"]] == ["NorthSouth","EastWest"]
    assert all(x["yellow_seconds"] > 0 and x["all_red_seconds"] > 0 for x in result["phases"])


def test_repeated_tracking_ids_are_counted_once():
    assert count_unique_track_ids([10,10,10,11,11,12]) == 3
    assert count_unique_track_ids([]) == 0
