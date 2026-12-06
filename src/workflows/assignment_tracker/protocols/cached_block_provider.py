from typing import Protocol
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class CachedBlockProvider(Protocol):
    def get_cached_block_id_from_trip_key(
            self, trip_key: str
    ) -> WinnipegBlockID | None:
        """
        Returns the block ID associated with the given trip key, or None if
        that trip key does not exist in the cache.
        """
        pass