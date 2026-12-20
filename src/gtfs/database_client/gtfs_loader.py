from abc import ABC, abstractmethod
from datetime import timedelta
from gtfs.domain.route import Route
from gtfs.domain.trip.trip import Trip
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class GTFSLoader(ABC):
    """
    Loads GTFS domain objects from persistent storage.
    """

    @abstractmethod
    def get_possible_block_ids(
            self,
            service_id: str,
            stop_id: str,
            scheduled_arrival: timedelta | None,
            scheduled_departure: timedelta | None
    ) -> list[WinnipegBlockID]:
        """
        Returns the blocks in which a stop visit occurs matching the given
        stop ID, service pattern ID, and scheduled arrival/departure times.
        Null times are not considered.
        """

    @abstractmethod
    def get_trips_on_block(
            self,
            service_id: str,
            block_id: WinnipegBlockID
    ) -> list[Trip]:
        """
        Returns a list of trips associated with the given block ID and the given service
        ID, sorted by increasing start time.
        """

    @abstractmethod
    def get_routes_on_block(
            self, service_id: str, block_id: WinnipegBlockID
    ) -> list[Route]:
        """
        Returns the list of distinct routes served by the given block.
        """

    @abstractmethod
    def get_start_and_end_times_for_block(
            self, service_id: str, block_id: str
    ) -> tuple[timedelta, timedelta] | None:
        """
        Returns a tuple of the form (startTime, endTime) indicating the first
        and last departure times on the block with the given ID.
        """