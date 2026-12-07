from datetime import date
from zoneinfo import ZoneInfo
from api.domain.enums.bus_status import BusStatus
from api.domain.inferred_api_data.bus import Bus
from api.domain.inferred_api_data.live_bus_assignment import LiveBusAssignment
from api.domain.raw_api_data.bus_observation import BusObservation
from api.domain.raw_api_data.live_trip import LiveTrip
from global_packages.utilities.invariant_helper import require_state
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID
from workflows.assignment_tracker.block_finder import BlockFinder
from workflows.assignment_tracker.protocols.block_candidate_provider import BlockCandidateProvider
from workflows.assignment_tracker.protocols.bulk_cached_block_manager import BulkCachedBlockManager
from workflows.assignment_tracker.protocols.bus_provider import BusManager
from workflows.assignment_tracker.protocols.live_trip_provider import LiveTripProvider


class BusAssignmentBuilder:
    """
    Must be refreshed for each service date.
    """

    def __init__(
        self,
        service_date: date,
        service_id: str,
        timezone: ZoneInfo,
        block_id_loader: BlockCandidateProvider,
        trip_loader: LiveTripProvider,
        bus_manager: BusManager,
        bulk_cached_block_manager: BulkCachedBlockManager
    ) -> None:
        self._service_date = service_date
        self._service_id = service_id
        self._timezone = timezone
        self._block_id_loader = block_id_loader
        self._trip_loader = trip_loader
        self._bus_manager = bus_manager
        self._bulk_cached_block_manager = bulk_cached_block_manager
        self._cached_blocks = (
            bulk_cached_block_manager.get_all_active_cached_block_ids(service_date)
        )

    def build_assignments(
        self, observations_by_bus: dict[str, list[BusObservation]]
    ) -> dict[str, LiveBusAssignment]:
        assignments: dict[str, LiveBusAssignment] = {}

        for bus_tracking_num, observations in observations_by_bus:
            block_finder = BlockFinder(
                observations=observations,
                service_id=self._service_id,
                block_id_loader=self._block_id_loader,
                trip_loader=self._trip_loader,
                cached_block_manager=self
            )

            block_id = block_finder.infer_block_id()
            bus = self.find_bus(bus_tracking_num)


    def find_bus(self, bus_tracking_num: str) -> Bus:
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

    def cache_block_id_for_live_trip(
            self, block_id: WinnipegBlockID, live_trip: LiveTrip
    ) -> None:
        """
        Saves the association of the given block ID and the given trip key
        to both short-term and long-term storage.
        """
        if live_trip.trip_key not in self._cached_blocks:
            self._bulk_cached_block_manager.persist_cached_block_id(
                block_id, live_trip
            )

            self._cached_blocks[live_trip.trip_key] = block_id
        else:
            require_state(
                block_id.gtfs_format() == self._cached_blocks[live_trip.trip_key].gtfs_format(),
                "There should not be two block IDs corresponding to the same trip key."
            )

    def get_cached_block_id_from_trip_key(
            self, trip_key: str
    ) -> WinnipegBlockID | None:
        """
        Retrieves any block ID associated with the given trip key in short-term
        storage, or None if no such association exists.
        """
        return self._cached_blocks.get(trip_key)
