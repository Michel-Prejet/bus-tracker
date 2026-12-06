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
        time_recorded: timedelta
    ):
        self._bus = bus
        self._block = block
        self._service_date = service_date
        self._time_recorded = time_recorded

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
    def time_recorded(self) -> timedelta:
        return self._time_recorded

    def _check_bus_assignment(self) -> None:
        require_type(Bus, bus=self._bus)
        require_type(Block, block=self._block)
        require_type(date, service_date=self._service_date)
        require_type(timedelta, time_recorded=self._time_recorded)