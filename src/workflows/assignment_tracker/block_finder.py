from datetime import timedelta
from api.domain.raw_api_data.bus_observation import BusObservation
from workflows.assignment_tracker.protocols.block_candidate_provider import BlockCandidateProvider
from workflows.assignment_tracker.protocols.cached_block_provider import CachedBlockProvider
from workflows.assignment_tracker.protocols.cached_block_writer import CachedBlockWriter
from workflows.assignment_tracker.protocols.live_trip_provider import LiveTripProvider
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class BlockFinder:
    """
    Infers the block ID of a bus from a list of its live observations.
    """

    def __init__(
        self,
        observations: list[BusObservation],
        service_id: str,
        block_id_loader: BlockCandidateProvider,
        trip_loader: LiveTripProvider,
        cached_block_writer: CachedBlockWriter,
        cached_block_provider: CachedBlockProvider
    ):
        self._observations = observations
        self._service_id = service_id
        self._block_id_loader = block_id_loader
        self._trip_loader = trip_loader
        self._cached_block_writer = cached_block_writer
        self._cached_block_provider = cached_block_provider
        self._trip_keys = _get_distinct_trip_keys(observations)
        self._candidates: set[WinnipegBlockID] | None = None

    def infer_block_id(self) -> WinnipegBlockID | None:
        """
        Infers a single block ID within this service pattern from this list of
        bus observations. The algorithm consists of three phases, and terminates
        as soon as the number of candidate block IDs is one (return that block
        ID) or zero (return None).
        The first phase checks all trip keys against previously stored cache.
        The second phase uses this BlockCandidateProvider to load candidate
        block IDs for each observation, and finds the intersection of those
        candidate sets.
        The third phase retrieves the trips associated with the bus observations,
        and uses the stop visits therein to further narrow down the candidate set.
        If the block ID is confirmed at this stage, it is associated in cache
        with the trip key in that live trip.

        In practice, a single observation is sufficient in ~90% of cases to
        determine the block ID. Using all observations, a block ID can be inferred
        ~95% of the time. The expensive trip-comparison phase is therefore rarely
        executed.
        """
        cached_result = self._get_block_id_from_cache()
        if cached_result is not None:
            return cached_result

        self._candidates = None

        self._update_candidates_from_observations()

        if self._candidates is None:
            return None

        if len(self._candidates) > 1:
            self._update_candidates_from_trip_schedules()

        if len(self._candidates) == 1:
            return self._candidates.pop()

        return None

    def _get_block_id_from_cache(self) -> WinnipegBlockID | None:
        """
        Checks each trip key against the cached block IDs. Immediately returns
        any match.
        """
        for trip_key in self._trip_keys:
            block_id = self._cached_block_provider.get_cached_block_id_from_trip_key(
                trip_key
            )

            if block_id is not None:
                return block_id

        return None

    def _update_candidates_from_observations(self) -> None:
        """
        Compares the list of bus observations with stop visits obtained from
        the BlockCandidateProvider to narrow the given set of block ID
        candidates.
        """
        for obs in self._observations:
            self._update_candidates_from_data_point(
                stop_id=obs.stop_id,
                scheduled_arrival=obs.scheduled_arrival,
                scheduled_departure=obs.scheduled_departure
            )

            if not self._candidates or len(self._candidates) == 1:
                return

    def _update_candidates_from_trip_schedules(self) -> None:
        """
        Compares stop visits obtained from trips with stop visits obtained from
        the BlockCandidateProvider to narrow the given set of block ID
        candidates. For any live trip confirmed to belong to a block ID, that
        block ID is associated with the trip keys of that live trip in cache.
        """
        ##### DELETEME #####
        cand = [c.standard_format() for c in self._candidates]
        print("Falling back on trip schedule...")
        print(f"\tCandidates: {', '.join(cand)}")
        print(f"\tTrip keys: {', '.join(self._trip_keys)}")
        ##### DELETEME #####

        for key in self._trip_keys:
            trip = self._trip_loader.get_live_trip(key)

            for visit in trip.stop_visits:
                self._update_candidates_from_data_point(
                    stop_id=visit.stop_id,
                    scheduled_arrival=visit.scheduled_arrival,
                    scheduled_departure=visit.scheduled_departure
                )

                if len(self._candidates) == 1:
                    self._cached_block_writer.cache_block_id_with_live_trip(
                        block_id=next(iter(self._candidates)),
                        live_trip=trip
                    )
                    return

                if not self._candidates:
                    return

    def _update_candidates_from_data_point(
        self,
        stop_id: str,
        scheduled_arrival: timedelta | None,
        scheduled_departure: timedelta | None,
    ) -> None:
        """
        Obtains all block IDs containing a stop visit matching the given
        information, then uses that set to narrow the set of block ID
        candidates.
        """
        curr_candidates = set(
            self._block_id_loader.get_possible_block_ids(
                service_id=self._service_id,
                stop_id=stop_id,
                scheduled_arrival=scheduled_arrival,
                scheduled_departure=scheduled_departure
            )
        )

        if self._candidates is None:
            self._candidates = curr_candidates
        else:
            self._candidates.intersection_update(curr_candidates)

def _get_distinct_trip_keys(
        observations: list[BusObservation]
) -> list[str]:
    """
    Returns a list containing all distinct trip keys in the given bus
    observations.
    """
    return list(dict.fromkeys(
        o.trip_key for o in observations
    ))
