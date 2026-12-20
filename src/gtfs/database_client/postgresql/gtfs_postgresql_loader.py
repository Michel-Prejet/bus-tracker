from datetime import timedelta, date
from psycopg import Connection
from psycopg.rows import dict_row
from gtfs.database_client.gtfs_loader import GTFSLoader
from gtfs.domain.enums.day_of_week import DayOfWeek
from gtfs.domain.enums.route_types import RouteType
from gtfs.domain.enums.service_pattern_override_type import ServicePatternOverrideType
from gtfs.domain.route import Route
from gtfs.domain.service_pattern.service_pattern import ServicePattern
from gtfs.domain.service_pattern.service_pattern_override import ServicePatternOverride
from gtfs.domain.shape.shape import Shape
from gtfs.domain.shape.shape_point import ShapePoint
from gtfs.domain.stop import Stop
from gtfs.domain.trip.stop_visit import StopVisit
from gtfs.domain.trip.trip import Trip
from gtfs.domain.values.colour import Colour
from gtfs.domain.values.coordinates import Coordinates
from gtfs.domain.values.date_range import DateRange
from gtfs.domain.values.url import Url
from gtfs.domain.values.winnipeg_block_id import WinnipegBlockID


class GTFSPostgreSQLLoader(GTFSLoader):
    """
    Opens a connection to the PostgreSQL database and loads GTFS data
    into memory.
    """

    def __init__(self, db: Connection):
        self._db = db

    def __enter__(self):
        self._db.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._db.__exit__(exc_type, exc_value, traceback)

    def get_possible_block_ids(
            self,
            service_id: str,
            stop_id: str,
            scheduled_arrival: timedelta | None,
            scheduled_departure: timedelta | None
    ) -> list[WinnipegBlockID]:
        """
        Loads WinnipegBlockIDs from the database for which there exists a trip
        with the given service pattern ID associated with a stop visit matching
        the given stop ID and scheduled arrival/departure times. Null times
        are not considered.
        """
        if scheduled_arrival is None and scheduled_departure is None:
            return []

        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT DISTINCT gtfs.trip.block_id
                FROM gtfs.trip
                JOIN gtfs.stop_visit ON gtfs.trip.id = gtfs.stop_visit.trip
                WHERE
                    gtfs.trip.service_pattern = %s AND
                    gtfs.stop_visit.stop = %s AND
                    (%s::INTERVAL IS NULL OR gtfs.stop_visit.scheduled_departure = %s) AND
                    (%s::INTERVAL IS NULL OR gtfs.stop_visit.scheduled_arrival = %s)
                """,
                (service_id, stop_id, scheduled_departure, scheduled_departure,
                 scheduled_arrival, scheduled_arrival)
            )

            return [
                WinnipegBlockID(raw["block_id"])
                for raw in cursor.fetchall()
            ]

    def get_trips_on_block(
            self,
            service_id: str,
            block_id: str
    ) -> list[Trip]:
        """
        Loads all trips from the database associated with the given block ID
        and service ID, in order of increasing start time.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT gtfs.trip.id
                FROM gtfs.trip
                JOIN gtfs.stop_visit 
                     ON gtfs.trip.id = gtfs.stop_visit.trip    
                WHERE 
                    block_id = %s AND
                    service_pattern = %s
                GROUP BY gtfs.trip.id    
                ORDER BY 
                    MIN(scheduled_departure), 
                    MIN(scheduled_arrival)
                """,
                (block_id, service_id,)
            )

            return [
               self._get_trip(r["id"])
               for r in cursor.fetchall()
            ]

    def get_start_and_end_times_for_block(
            self, service_id: str, block_id: str
    ) -> tuple[timedelta, timedelta] | None:
        """
        Loads the first and last departure times on the block with the given ID
        from the database. Returns a tuple of the form (startTime, endTime).
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    MIN(gtfs.stop_visit.scheduled_departure) AS first_departure,
                    MAX(gtfs.stop_visit.scheduled_departure) AS last_departure
                FROM gtfs.stop_visit
                JOIN gtfs.trip ON gtfs.stop_visit.trip = gtfs.trip.id
                WHERE 
                    gtfs.trip.service_pattern = %s AND
                    gtfs.trip.block_id = %s
                GROUP BY gtfs.trip.block_id;    
                """,
                (service_id, block_id,)
            )

            result = cursor.fetchone()

            if result is None:
                return None

            return result["first_departure"], result["last_departure"]

    def _get_trip(self, trip_id: str) -> Trip | None:
        """
        Loads the trip from the database with the given ID, with all of its
        stop visits added.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, route, service_pattern, shape, block_id, 
                    headsign, direction_id
                FROM gtfs.trip
                WHERE id = %s
                """,
                (trip_id,)
            )

            result = cursor.fetchone()

            if result is None:
                return None

            trip = Trip(
                trip_id=result["id"],
                route=self._get_route(result["route"]),
                service_pattern=self._get_service_pattern(result["service_pattern"]),
                block=WinnipegBlockID(result["block_id"]),
                shape=self._get_shape(result["shape"]),
                headsign=result["headsign"],
                direction=int(result["direction_id"])
                    if result["direction_id"] is not None else None
            )

            for visit in self._get_stop_visits_for_trip(trip_id):
                trip.add_stop_visit(visit)

            return trip

    def _get_stop_visits_for_trip(self, trip_id: str) -> list[StopVisit]:
        """
        Loads all stop visits from the database associated with the given trip.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT gtfs.stop.id, stop_code, stop_name, latitude, 
                       longitude, stop_url, scheduled_arrival, 
                       scheduled_departure, sequence_order
                FROM gtfs.stop_visit
                JOIN gtfs.stop 
                     ON gtfs.stop.id = gtfs.stop_visit.stop
                WHERE trip = %s
                ORDER BY sequence_order    
                """,
                (trip_id,)
            )

            return [
                StopVisit(
                    stop=Stop(
                        stop_id=r["id"],
                        stop_code=r["stop_code"],
                        name=r["stop_name"],
                        coordinates=Coordinates(
                            latitude=r["latitude"],
                            longitude=r["longitude"]
                        ),
                        stop_url=Url(r["stop_url"])
                            if r["stop_url"] is not None else None
                    ),
                    scheduled_arrival=r["scheduled_arrival"],
                    scheduled_departure=r["scheduled_departure"],
                    sequence_order=int(r["sequence_order"])
                )
                for r in cursor.fetchall()
            ]

    def _get_route(self, route_id: str) -> Route | None:
        """
        Loads the route from the database with the given ID.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, short_name, long_name, route_type, 
                    route_url, background_colour, text_colour, sort_order
                FROM gtfs.route
                WHERE id = %s    
                """,
                (route_id,)
            )

            result = cursor.fetchone()

            if result is None:
                return None

            return Route(
                route_id=result["id"],
                short_name=result["short_name"],
                long_name=result["long_name"],
                route_type=RouteType(result["route_type"]),
                route_url=Url(result["route_url"])
                    if result["route_url"] is not None else None,
                background_colour=Colour(result["background_colour"])
                    if result["background_colour"] is not None else None,
                text_colour=Colour(result["text_colour"])
                    if result["text_colour"] is not None else None,
                sort_order=int(result["sort_order"])
                    if result["sort_order"] is not None else None
            )

    def _get_service_pattern(self, service_id: str) -> ServicePattern | None:
        """
        Loads the service pattern with the given ID from the database, and
        adds all of its associated service pattern overrides.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, monday, tuesday, wednesday, thursday, friday, 
                    saturday, sunday, start_date, end_date
                FROM gtfs.service_pattern
                WHERE id = %s    
                """,
                (service_id,)
            )

            result = cursor.fetchone()

            if result is None:
                return None

            service_pattern = ServicePattern(
                service_id=result["id"],
                weekdays_active={
                    day for day in DayOfWeek
                    if result[day.name.lower()]
                },
                active_period=DateRange(
                    start_date=result["start_date"],
                    end_date=result["end_date"]
                )
            )

            for override in self._get_overrides_for_service_pattern(
                    service_pattern.service_id
            ):
                service_pattern.add_override(override)

            return service_pattern

    def _get_overrides_for_service_pattern(
            self, service_id: str
    ) -> list[ServicePatternOverride]:
        """
        Loads all service pattern overrides from the database associated with
        the given service ID.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT override_date, override_type
                FROM gtfs.service_pattern_override
                WHERE service_id = %s
                """,
                (service_id,)
            )

            return [
                ServicePatternOverride(
                    override_date=r["override_date"],
                    override_type=ServicePatternOverrideType(r["override_type"])
                )
                for r in cursor.fetchall()
            ]

    def _get_shape(self, shape_id: str) -> Shape | None:
        """
        Loads the shape with the given ID from the database, with all of its
        associated shape point added.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT latitude, longitude, sequence_order
                FROM gtfs.shape    
                LEFT JOIN gtfs.shape_point
                    ON gtfs.shape.id = gtfs.shape_point.shape_id
                WHERE gtfs.shape.id = %s
                ORDER BY sequence_order    
                """,
                (shape_id,)
            )

            results = cursor.fetchall()

            if not results:
                return None

            shape = Shape(shape_id=shape_id)

            shape_points = [
                ShapePoint(
                    coordinates=Coordinates(
                        latitude=r["latitude"],
                        longitude=r["longitude"]
                    ),
                    sequence_order=r["sequence_order"]
                )
                for r in results
                if r["sequence_order"] is not None
            ]
            for point in shape_points:
                shape.add_point(point)

            return shape

    def get_routes_on_block(self, service_id: str,
                            block_id: str) -> list[Route]:
        """
        Loads all routes from the database associated with the given block.
        """
        with self._db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT DISTINCT gtfs.route.id, short_name, long_name,
                                route_type, route_url, background_colour,
                                text_colour, sort_order
                FROM gtfs.route
                JOIN gtfs.trip ON gtfs.route.id = gtfs.trip.route
                WHERE
                    gtfs.trip.service_pattern = %s AND
                    gtfs.trip.block_id = %s
                """,
                (service_id, block_id,)
            )

            return [
                Route(
                    route_id=r["id"],
                    short_name=r["short_name"],
                    long_name=r["long_name"],
                    route_type=RouteType(r["route_type"]),
                    route_url=Url(r["route_url"]),
                    background_colour=Colour(r["background_colour"]),
                    text_colour=Colour(r["text_colour"]),
                    sort_order=int(r["sort_order"])
                        if r["sort_order"] is not None else None
                )
                for r in cursor.fetchall()
            ]


