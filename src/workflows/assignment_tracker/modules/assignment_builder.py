from datetime import date, timedelta
from api.domain.enums.bus_status import BusStatus
from api.domain.inferred_api_data.bus import Bus
from api.domain.inferred_api_data.bus_assignment import BusAssignment
from api.domain.raw_api_data.bus_observation import BusObservation
from workflows.assignment_tracker.modules.block_builder import BlockReconstructor
from workflows.assignment_tracker.protocols.bus_manager import BusManager


class AssignmentBuilder:
    """
    Constructs bus assignments from lists of bus observations. Reconstructs
    the block for the assignment, retrieves the bus, and infers the bike rack
    status.
    """

    def __init__(
        self,
        service_date: date,
        block_reconstructor: BlockReconstructor,
        bus_manager: BusManager
    ):
        self._service_date = service_date
        self._block_reconstructor = block_reconstructor
        self._bus_manager = bus_manager

    def build_assignments(
        self,
        observation_lookup: dict[str, list[BusObservation]],
        scan_timestamp: timedelta
    ) -> dict[str, BusAssignment]:
        """
        Builds a dictionary mapping bus tracking numbers to the corresponding bus
        assignment. For each bus in the given observation dictionary, uses the
        associated list of observations to infer a block, retrieve the corresponding
        bus, and infer the bike rack status of the assignment. Any bus whose block
        ID could not be inferred is omitted from the result.
        """
        assignments_by_bus: dict[str, BusAssignment] = {}

        for bus_tracking_num, observations in observation_lookup.items():
            block = self._block_reconstructor.get_block_from_observations(
                observations
            )

            if block is None:
                continue

            bus = self._find_or_create_bus(bus_tracking_num)

            bike_rack_status = _infer_universal_bike_rack_status(observations)

            assignments_by_bus[bus_tracking_num] = BusAssignment(
                bus=bus,
                block=block,
                service_date=self._service_date,
                bike_rack=bike_rack_status,
                scan_timestamp=scan_timestamp
            )

        return assignments_by_bus

    def _find_or_create_bus(self, bus_tracking_num: str) -> Bus:
        """
        Loads the active bus with the given tracking number if it exists.
        Otherwise, creates a new bus, saves it, and returns it.
        """
        bus = self._bus_manager.get_bus_by_tracking_number(bus_tracking_num)

        if bus is None:
            bus = Bus(
                tracking_number=bus_tracking_num,
                status=BusStatus.ACTIVE
            )
            self._bus_manager.write_bus(bus)

        return bus

def _infer_universal_bike_rack_status(
        observations: list[BusObservation]
) -> bool | None:
    """
    Infers the bike rack status for the entire assignment based on the
    individual observations.
    If all individual bike rack statuses are None, returns None.
    If there are two conflicting bike rack statuses, returns None.
    Otherwise, returns the bike rack status shared by the bus observations
    whose bike rack status is not None.
    """
    bike_rack_status = None

    for observation in observations:
        if observation.bike_rack is None:
            continue

        if bike_rack_status is None:
            bike_rack_status = observation.bike_rack
        elif bike_rack_status != observation.bike_rack:
            bike_rack_status = None
            break

    return bike_rack_status




