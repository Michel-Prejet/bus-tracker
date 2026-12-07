from datetime import date
from typing import Protocol
from api.domain.raw_api_data.live_trip import LiveTrip
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class BulkCachedBlockManager(Protocol):
    """
    Provides functions to manage long-term block caching.
    """

    def get_all_active_cached_block_ids(self, service_date: date) -> dict[str, WinnipegBlockID]:
        """
        Returns a dictionary mapping trip keys to their associated block IDs
        stored in cache, ignoring any pairs that are not active on the given
        service date.
        """

    def persist_cached_block_id(
            self, block_id: WinnipegBlockID, live_trip: LiveTrip
    ) -> None:
        """
        Associates the given block ID with the trip key of the given live
        trip in long-term storage.
        """
