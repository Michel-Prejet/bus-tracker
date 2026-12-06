from global_packages.utilities.invariant_helper import require_type
from gtfs.domain.trip.trip import Trip
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class Block:
    """
    Represents a static GTFS block to which a bus has been assigned.
    """
    def __init__(
            self,
            block_id: WinnipegBlockID,
            trips: list[Trip]
    ):
        self._block_id = block_id
        self._trips = trips

        self._check_block()

    @property
    def block_id(self) -> WinnipegBlockID:
        return self._block_id

    def _check_block(self) -> None:
        require_type(WinnipegBlockID, block_id=self._block_id)
        require_type(Trip, trip_list=self._trips)