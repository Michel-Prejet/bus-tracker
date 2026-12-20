from datetime import date, timedelta
from api.domain.inferred_api_data.block import Block
from api.domain.inferred_api_data.bus import Bus
from global_packages.utilities.invariant_helper import require_type


class BusAssignment:
    """
    Represents an assignment of a bus to a block on a specific date.
    """
    def __init__(
        self,
        bus: Bus,
        block: Block,
        service_date: date,
        bike_rack: bool | None,
        scan_timestamp: timedelta
    ):
        self._bus = bus
        self._block = block
        self._service_date = service_date
        self._bike_rack = bike_rack
        self._scan_timestamp = scan_timestamp

        self._check_bus_assignment()

    @property
    def bus(self) -> Bus:
        return self._bus

    @property
    def block(self) -> Block:
        return self._block

    @property
    def service_date(self) -> date:
        return self._service_date

    @property
    def scan_timestamp(self) -> timedelta:
        return self._scan_timestamp

    @property
    def bike_rack(self) -> bool | None:
        return self._bike_rack

    def _check_bus_assignment(self) -> None:
        require_type(Bus, bus=self._bus)
        require_type(Block, block=self._block)
        require_type(date, service_date=self._service_date)
        require_type(bool | None, bike_rack_status=self._bike_rack)
        require_type(timedelta, scan_timestamp=self._scan_timestamp)