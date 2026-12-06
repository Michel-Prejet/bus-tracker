from typing import Any
from api.domain.raw_api_data.live_stop_visit import LiveStopVisit
from api.domain.raw_api_data.live_trip import LiveTrip
from api.parsing.helpers.json_parsing_factory import JsonParsingFactory
from api.parsing.times_parser import parse_times
from global_packages.validation.tuple_validator import assert_not_greater_than
from global_packages.value_parsing.datetime_parser import parse_time_gtfs_format, parse_date_iso_format


def parse_api_trip(
    response: dict[str, Any],
    api_resource_url: str
) -> LiveTrip:
    """
    Creates a LiveTrip object from the trip described in the given Winnipeg
    Transit API response. Tokens are validated and exceptions are thrown if any
    required data is missing, or if any token is invalid.
    """
    stop_visits: list[LiveStopVisit] = []

    parser = JsonParsingFactory(
        api_resource_url=api_resource_url,
        root=response
    )
    parser = parser.next("trip")

    trip_key = parser.get("key", expected_type=int)

    effective_from = parser.get(
        "effective-from",
        expected_type=str,
        parser=parse_date_iso_format
    )
    effective_until = parser.get(
        "effective-to",
        expected_type=str,
        parser=parse_date_iso_format
    )

    parser.assert_valid_attribute_combination(
        lambda f=effective_from, u=effective_until:
            assert_not_greater_than(effective_from, effective_until),
        [effective_from, effective_until]
    )

    for scheduled_stop_parser in parser.next_as_list("scheduled-stops"):
        stop_id = scheduled_stop_parser.next("stop").get("key", expected_type=int)

        times = parse_times(
            scheduled_stop_parser.next("times"),
            time_parsing_function=parse_time_gtfs_format
        )

        stop_visits.append(LiveStopVisit(
            stop_id=str(stop_id),
            times=times
        ))

    return LiveTrip(
        trip_key=str(trip_key),
        effective_from=effective_from,
        effective_until=effective_until,
        stop_visits=stop_visits
    )