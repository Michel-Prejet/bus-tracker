from typing import Protocol
from api.domain.raw_api_data.live_trip import LiveTrip
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class CachedBlockWriter(Protocol):
    def cache_block_id_with_live_trip(
            self, block_id: WinnipegBlockID, live_trip: LiveTrip
    ) -> None:
        """
        Associates the given block ID with the trip keys in the given live
        trip in the cache.
        """
        pass
