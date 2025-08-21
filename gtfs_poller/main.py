import traceback
import asyncio
import aiohttp
import json
from datetime import datetime
from config import GTFSConfig, Feed
from static_data_loader import StaticDataLoader
import redis.asyncio as redis
from google.transit import gtfs_realtime_pb2


class GTFSPollerService:
    def __init__(self):
        self.config = GTFSConfig()
        self.last_modified = {
            Feed.VEHICLE_POSITIONS: None,
            Feed.TRIP_UPDATES: None,
        }
        self.processors = {
            Feed.VEHICLE_POSITIONS: self._process_vehicle_positions,
            Feed.TRIP_UPDATES: self._process_trip_updates,
        }

        self.redis = None
        self.session = None

    async def setup(self):
        self.redis = redis.from_url(self.config.redis_url, decode_responses=True)
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))

    async def cleanup(self):
        if self.redis:
            await self.redis.aclose()
        if self.session:
            await self.session.close()

    async def fetch_feed(self, feed_type):
        headers = {}
        params = {}

        if self.last_modified[feed_type]:
            headers['If-Modified-Since'] = self.last_modified[feed_type]

        if self.config.api_key:
            params['key'] = self.config.api_key

        async with self.session.get(self.config.feed_urls[feed_type], headers=headers, params=params) as response:
            if response.status == 304:
                return
            response.raise_for_status()

            self.last_modified[feed_type] = response.headers.get('Last-Modified')
            content = await response.read()
            feed = gtfs_realtime_pb2.FeedMessage()
            feed.ParseFromString(content)
            return feed

    async def _process_vehicle_positions(self, feed):
        pipe = self.redis.pipeline()
        processed_vehicles = []

        for entity in feed.entity:
            if not entity.HasField('vehicle'):
                continue
            v = entity.vehicle
            vehicle_id = v.vehicle.id if v.HasField('vehicle') else None
            vehicle = {
                'id': entity.id,
                'vehicle_id': vehicle_id,
                'timestamp': str(datetime.fromtimestamp(v.timestamp) if v.HasField('timestamp') else datetime.now())
            }

            if v.HasField('position'):
                vehicle['latitude'] = v.position.latitude
                vehicle['longitude'] = v.position.longitude
                vehicle['speed'] = v.position.speed

            if v.HasField('trip'):
                trip_id = v.trip.trip_id
                vehicle['trip_id'] = trip_id
                vehicle['status'] = 'IN_SERVICE'
                route_id = await self.redis.hget(f'trip:{trip_id}', 'route_id')
                if route_id:
                    vehicle['route_id'] = route_id
                    pipe.sadd(f'route:{route_id}:vehicle', vehicle_id)
                    pipe.expire(f'route:{route_id}:vehicle', 300)
                # pipe.hset(f'vehicle:{vehicle_id}', mapping=vehicle)
                # pipe.expire(f'vehicle:{vehicle_id}', 300)
            else:
                vehicle['status'] = 'NOT_IN_SERVICE'
                # pipe.hset(f"vehicle:inactive:{vehicle_id}", mapping=vehicle)
                # pipe.expire(f"vehicle:inactive:{vehicle_id}", 300)

            processed_vehicles.append(vehicle)

        await pipe.execute()

        if processed_vehicles:
            await self.redis.publish('vehicle_positions', json.dumps(processed_vehicles))

        print("processed vehicle positions")

    async def _process_trip_updates(self, feed):
        pipe = self.redis.pipeline()
        processed_trips = []

        for entity in feed.entity:
            if not entity.HasField('trip_update'):
                continue

            tu = entity.trip_update
            trip_id = tu.trip.trip_id if tu.HasField('trip') else None
            trip = {
                'id': entity.id,
                'trip_id': trip_id,
                'start_date': tu.trip.start_date if tu.trip.HasField('start_date') else None,
                'timestamp': str(datetime.fromtimestamp(tu.timestamp) if tu.HasField('timestamp') else datetime.now())
            }

            stop_time_updates = []
            for stu in tu.stop_time_update:
                stop_update = {
                    "stop_sequence": stu.stop_sequence,
                    "stop_id": stu.stop_id
                }

                if stu.HasField("arrival"):
                    stop_update['arrival_time'] = getattr(stu.arrival, 'time', None)
                    stop_update['arrival_delay'] = getattr(stu.arrival, 'delay', None)

                if stu.HasField("departure"):
                    stop_update['departure_time'] = getattr(stu.departure, 'time', None)
                    stop_update['departure_delay'] = getattr(stu.departure, 'delay', None)

                stop_time_updates.append(stop_update)

            trip["predictions"] = stop_time_updates
            pipe.json().set(f'trip:{trip_id}:predictions', '$', trip)
            pipe.expire(f'trip:{trip_id}:predictions', 300)

            processed_trips.append(trip)

        await pipe.execute()

        print("processed trip updates")

    async def process_feed(self, feed_type):
        while True:
            try:
                feed = await self.fetch_feed(feed_type)
                if feed:
                    await self.processors[feed_type](feed)
                await asyncio.sleep(self.config.intervals[feed_type])
            except Exception as e:
                print(f"Error in {feed_type} poller: {e}")
                traceback.print_exc()
                await asyncio.sleep(self.config.intervals[feed_type])

    async def run(self):
        await self.setup()
        try:
            tasks = [
                asyncio.create_task(self.process_feed(Feed.VEHICLE_POSITIONS)),
                asyncio.create_task(self.process_feed(Feed.TRIP_UPDATES)),
            ]
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            print("Cancelled")
        except KeyboardInterrupt:
            print("Shutting down..")
        finally:
            await self.cleanup()

async def main():
      static_data = StaticDataLoader()
      service = GTFSPollerService()
      await static_data.run()
      await service.run()

if __name__ == "__main__":
      asyncio.run(main())
