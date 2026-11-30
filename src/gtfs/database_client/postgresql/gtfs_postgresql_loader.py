from datetime import timedelta
from psycopg import Connection
from psycopg.rows import dict_row
from gtfs.database_client.gtfs_loader import GTFSLoader
from gtfs.domain.enums.route_types import RouteType
from gtfs.domain.route import Route
from gtfs.domain.values.colour import Colour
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

    def get_routes_on_block(self, service_id: str,
                            block_id: WinnipegBlockID) -> list[Route]:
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
                (service_id, block_id.gtfs_format(),)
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


