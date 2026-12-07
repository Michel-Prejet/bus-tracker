from typing import Protocol
from api.domain.inferred_api_data.bus import Bus


class BusManager(Protocol):
    def get_bus_by_tracking_number(self, tracking_number: str) -> Bus | None:
        """
        Returns the non-retired bus with the given tracking number, or None
        if no such bus exists.
        """

    def write_bus(self, bus: Bus) -> None:
        """
        Saves the given bus. If another non-retired bus exists with the
        same tracking number, its status is set to 'retired'.
        """