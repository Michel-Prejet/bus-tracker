from datetime import timedelta
from global_packages.utilities.invariant_helper import require_type, require_state
from gtfs.domain.route import Route
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class Block:
    """
    Represents a static GTFS block to which a bus has been assigned.
    """
    def __init__(
            self,
            block_id: WinnipegBlockID,
            routes: list[Route],
            start_time: timedelta,
            end_time: timedelta
    ):
        self._block_id = block_id
        self._routes = set(routes)
        self._start_time = start_time
        self._end_time = end_time

        self._check_block()

    @property
    def block_id(self) -> WinnipegBlockID:
        return self._block_id

    @property
    def routes(self) -> list[Route]:
        return list(self._routes)

    @property
    def start_time(self) -> timedelta:
        return self._start_time

    @property
    def end_time(self) -> timedelta:
        return self._end_time

    def _check_block(self) -> None:
        require_type(WinnipegBlockID, block_id=self._block_id)
        require_type(set, route_set=self._routes)

        for route in self._routes:
            require_type(Route, route_in_set=route)

        require_type(
            timedelta,
            start_time=self._start_time,
            end_time=self._end_time
        )

        require_state(
            self._start_time >= timedelta(0),
            "Start time should not be negative."
        )
        require_state(
            self._end_time >= timedelta(0),
            "End time should not be negative."
        )

        require_state(
            self._start_time <= self._end_time,
            "Start time should not come before the end time."
        )