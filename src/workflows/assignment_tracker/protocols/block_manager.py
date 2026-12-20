from datetime import timedelta
from typing import Protocol
from gtfs.domain.route import Route
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class BlockManager(Protocol):
    def get_possible_block_ids(
        self,
        service_id: str,
        stop_id: str,
        scheduled_arrival: timedelta | None,
        scheduled_departure: timedelta | None
    ) -> list[WinnipegBlockID] | None:
        """
        Returns a list of all block IDs containing a stop visit matching the
        given service ID, stop ID, and scheduled arrival/departure times.
        """

    def get_routes_on_block(
        self, service_id: str, block_id: str
    ) -> list[Route]:
        """
        Returns the list of distinct routes served by the given block.
        """

    def get_start_and_end_times_for_block(
            self, service_id: str, block_id: str
    ) -> tuple[timedelta, timedelta] | None:
        """
        Returns a tuple of the form (startTime, endTime) indicating the first
        and last departure times on the block with the given ID.
        """
