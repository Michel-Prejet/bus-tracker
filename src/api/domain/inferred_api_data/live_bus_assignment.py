from datetime import date, timedelta
from api.domain.enums.assignment_status import AssignmentStatus
from api.domain.inferred_api_data.block import Block
from api.domain.inferred_api_data.bus import Bus
from api.domain.inferred_api_data.bus_assignment import BusAssignment
from global_packages.utilities.invariant_helper import require_type, require_state


class LiveBusAssignment:
    """
    Represents an assignment of a bus to a block with a live status (i.e.
    indicates whether the assignment is scheduled/tentative, ongoing,
    cancelled, or swapped out).
    """

    def __init__(
        self,
        assignment: BusAssignment,
        status: AssignmentStatus
    ):
        self._assignment = assignment
        self._status = status

        self._check_bus_assignment()

    @property
    def bus(self) -> Bus:
        return self._assignment.bus

    @property
    def block(self) -> Block:
        return self._assignment.block

    @property
    def service_date(self) -> date:
        return self._assignment.service_date

    @property
    def bike_rack(self) -> bool | None:
        return self._assignment.bike_rack

    @property
    def scan_timestamp(self) -> timedelta:
        return self._assignment.scan_timestamp

    @property
    def status(self) -> AssignmentStatus:
        return self._status

    def _check_bus_assignment(self) -> None:
        require_type(BusAssignment, bus_assignment=self._assignment)
        require_type(AssignmentStatus, bus_assignment_status=self._status)