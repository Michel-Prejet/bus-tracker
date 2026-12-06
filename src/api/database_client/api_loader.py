from abc import ABC, abstractmethod
from datetime import date
from api.domain.inferred_api_data.bus import Bus


class APILoader(ABC):
    """
    Loads API domain objects from persistent storage.
    """

    @abstractmethod
    def get_bus_by_tracking_number(self, tracking_number: str) -> Bus | None:
        """
        Loads the non-retired bus with the given tracking number from persistent
        storage, or None if no such bus exists.
        """

    @abstractmethod
    def get_active_cached_block_ids(self, service_date: date) -> dict[str, str]:
        """
        Loads all cached block IDs active on the given service date. Returns a
        dictionary mapping trip keys to their associated block ID.
        """