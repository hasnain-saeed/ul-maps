import asyncpg
import redis.asyncio as redis

from config import GTFSConfig


class StaticDataLoader:
    def __init__(self):
        self.config = GTFSConfig()
        self.redis = None
        self.postgres = None

    async def run(self):
        redis_pool = redis.from_url(self.config.redis_url, decode_responses=True)
        pg_pool = await asyncpg.create_pool(self.config.database_url)

        async with redis_pool.pipeline() as redis_pipe, pg_pool.acquire() as pg_conn:
            await self._load_routes(pg_conn, redis_pipe)
            await self._load_stops(pg_conn, redis_pipe)
            await self._load_trips(pg_conn, redis_pipe)
            await self._load_shapes(pg_conn, redis_pipe)

            print("Pipeline executing...")

        await pg_pool.close()
        await redis_pool.close()
        print("All data loaded and connections closed.")

    async def _load_shapes(self, postgres, pipe):
        shape_query = """
        SELECT shape_id, shape_pt_lat, shape_pt_lon, shape_pt_sequence
        FROM shapes
        ORDER BY shape_id, shape_pt_sequence
        """
        shape_points = await postgres.fetch(shape_query)
        all_shapes = {}
        for point in shape_points:
            shape_id = point['shape_id']
            if shape_id not in all_shapes:
                all_shapes[shape_id] = []
            all_shapes[shape_id].append({
                'lat': float(point['shape_pt_lat']),
                'lon': float(point['shape_pt_lon']),
            })

        for shape_id, coords in all_shapes.items():
            pipe.json().set(f'shape:{shape_id}', "$", coords)

        await pipe.execute()
        print("loaded static shapes")

    async def _load_routes(self, postgres, pipe):
        query = """
        SELECT agency_name, route_id, route_short_name, route_desc
        FROM agency JOIN routes
        ON agency.agency_id=routes.agency_id
        """

        routes = await postgres.fetch(query)

        for route in routes:
            route_id = route['route_id']
            hash_to_store = {
                key: value
                for key, value in route.items()
                if value is not None
            }
            pipe.hset(f'route:{route_id}', mapping=hash_to_store)

        await pipe.execute()
        print("loaded static routes")

    async def _load_trips(self, postgres, pipe):
        query = """
        SELECT t.trip_id, t.route_id, t.shape_id, t.direction_id
        FROM trips t
        """

        trips = await postgres.fetch(query)
        for trip in trips:
            trip_id = trip['trip_id']
            hash_to_store = {
                key: value
                for key, value in trip.items()
                if value is not None
            }
            pipe.hset(f'trip:{trip_id}', mapping=hash_to_store)

        await pipe.execute()
        print("loaded static trips")

    async def _load_stops(self, postgres, pipe):
        query = """
        SELECT stop_id, stop_name, stop_lat, stop_lon, platform_code
        FROM stops
        WHERE location_type=0
        """
        stops = await postgres.fetch(query)

        for stop in stops:
            stop_id = stop['stop_id']
            stop_dict = {
                'stop_name': stop['stop_name'],
                'stop_lat': float(stop['stop_lat']),
                'stop_lon': float(stop['stop_lon']),
                'platform_code': stop['platform_code'],
            }
            pipe.hset(f'stop:{stop_id}', mapping=stop_dict)

        await pipe.execute()
        print("loaded static stops")
