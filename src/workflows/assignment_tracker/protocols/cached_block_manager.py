from typing import Protocol
from api.domain.raw_api_data.live_trip import LiveTrip
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class CachedBlockManager(Protocol):
    """
    Provides functions to manage short-term block caching.
    """

    def cache_block_id_for_live_trip(
            self, block_id: WinnipegBlockID, live_trip: LiveTrip
    ) -> None:
        """
        Associates the given block ID with the trip keys in the given live
        trip in the cache.
        """
        pass

    def get_cached_block_id_from_trip_key(
            self, trip_key: str
    ) -> WinnipegBlockID | None:
        """
        Returns the block ID associated with the given trip key, or None if
        that trip key does not exist in the cache.
        """
        pass