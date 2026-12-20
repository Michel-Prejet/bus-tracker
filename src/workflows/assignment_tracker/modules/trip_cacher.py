from datetime import date
from api.domain.raw_api_data.live_trip import LiveTrip
from global_packages.utilities.invariant_helper import require_state
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID
from workflows.assignment_tracker.protocols.bulk_cached_block_manager import BulkCachedBlockManager


class TripCacher:
    """
    Manages trip caching in the assignment builder. Stores cached trips in
    both short-term and long-term storage simultaneously, and allows for
    retrieval from short-term storage.
    """

    def __init__(
        self,
        service_date: date,
        bulk_cached_block_manager: BulkCachedBlockManager
    ):
        self._bulk_cached_block_manager = bulk_cached_block_manager
        self._cached_blocks = (
            bulk_cached_block_manager.get_all_active_cached_block_ids(service_date)
        )

    def get_cached_block_id_from_trip_key(
        self, trip_key: str
    ) -> WinnipegBlockID | None:
        """
        Retrieves any block ID associated with the given trip key in short-term
        storage, or None if no such association exists.
        """
        return self._cached_blocks.get(trip_key)

    def cache_block_id_for_live_trip(
        self,
        block_id: WinnipegBlockID,
        live_trip: LiveTrip
    ) -> None:
        """
        Saves the association of the given block ID and the given trip key
        to both short-term and long-term storage.
        """
        if live_trip.trip_key not in self._cached_blocks:
            self._bulk_cached_block_manager.persist_cached_block_id(
                block_id, live_trip
            )

            self._cached_blocks[live_trip.trip_key] = block_id

        require_state(
            block_id == self._cached_blocks[live_trip.trip_key],
            "A single trip key can only map to one block ID."
        )