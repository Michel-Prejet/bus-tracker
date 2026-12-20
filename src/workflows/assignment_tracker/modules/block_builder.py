from api.domain.inferred_api_data.block import Block
from api.domain.raw_api_data.bus_observation import BusObservation
from workflows.assignment_tracker.modules.block_finder import BlockFinder
from workflows.assignment_tracker.protocols.block_manager import BlockManager
from workflows.assignment_tracker.protocols.cached_block_manager import CachedBlockManager
from workflows.assignment_tracker.protocols.live_trip_provider import LiveTripProvider


class BlockReconstructor:
    """
    Constructs Block objects from lists of bus observations. The stored context
    is injected into each instance of the block ID inference algorithm.
    """

    def __init__(
        self,
        service_id: str,
        block_manager: BlockManager,
        trip_loader: LiveTripProvider,
        cached_block_manager: CachedBlockManager
    ):
        self._service_id = service_id
        self._block_manager = block_manager
        self._trip_loader = trip_loader
        self._cached_block_manager = cached_block_manager

    def get_block_from_observations(
        self, observations: list[BusObservation]
    ) -> Block | None:
        """
        Returns the Block object corresponding to the given list of
        observations, or None if no block ID could be determined from the
        block inference algorithm.
        """
        block_finder = BlockFinder(
            observations=observations,
            service_id=self._service_id,
            trip_loader=self._trip_loader,
            block_id_loader=self._block_manager,
            cached_block_manager=self._cached_block_manager
        )

        block_id = block_finder.infer_block_id()

        if block_id is None:
            return None

        routes = self._block_manager.get_routes_on_block(
            service_id=self._service_id,
            block_id=block_id.gtfs_format()
        )
        start_time, end_time = self._block_manager.get_start_and_end_times_for_block(
            service_id=self._service_id,
            block_id=block_id.gtfs_format()
        )

        return Block(
            block_id=block_id,
            routes=routes,
            start_time=start_time,
            end_time=end_time
        )



