from sqlalchemy import Table, Column, Text, Integer, DECIMAL, ForeignKey
from sqlalchemy.ext.asyncio import AsyncEngine
from core.database import metadata

agency = Table('agency', metadata,
    Column('agency_id', Text, primary_key=True),
    Column('agency_name', Text, nullable=False),
    Column('agency_url', Text, nullable=False),
    Column('agency_timezone', Text, nullable=False),
    Column('agency_lang', Text),
    Column('agency_fare_url', Text)
)

calendar = Table('calendar', metadata,
    Column('service_id', Text, primary_key=True),
    Column('monday', Integer, nullable=False),
    Column('tuesday', Integer, nullable=False),
    Column('wednesday', Integer, nullable=False),
    Column('thursday', Integer, nullable=False),
    Column('friday', Integer, nullable=False),
    Column('saturday', Integer, nullable=False),
    Column('sunday', Integer, nullable=False),
    Column('start_date', Text, nullable=False),
    Column('end_date', Text, nullable=False)
)

calendar_dates = Table('calendar_dates', metadata,
    Column('service_id', Text, nullable=False, primary_key=True),
    Column('date', Text, nullable=False, primary_key=True),
    Column('exception_type', Integer, nullable=False)
)

stops = Table('stops', metadata,
    Column('stop_id', Text, primary_key=True),
    Column('stop_name', Text, nullable=False),
    Column('stop_lat', DECIMAL(10, 8)),
    Column('stop_lon', DECIMAL(11, 8)),
    Column('location_type', Integer, default=0),
    Column('parent_station', Text),
    Column('platform_code', Text)
)

shapes = Table('shapes', metadata,
    Column('shape_id', Text, nullable=False, primary_key=True),
    Column('shape_pt_lat', DECIMAL(10, 8), nullable=False),
    Column('shape_pt_lon', DECIMAL(11, 8), nullable=False),
    Column('shape_pt_sequence', Integer, nullable=False, primary_key=True),
    Column('shape_dist_traveled', DECIMAL(10, 2))
)

feed_info = Table('feed_info', metadata,
    Column('feed_id', Text),
    Column('feed_publisher_name', Text, nullable=False),
    Column('feed_publisher_url', Text, nullable=False),
    Column('feed_lang', Text, nullable=False),
    Column('feed_version', Text)
)

attributions = Table('attributions', metadata,
    Column('trip_id', Text),
    Column('organization_name', Text, nullable=False),
    Column('is_operator', Integer)
)

booking_rules = Table('booking_rules', metadata,
    Column('booking_rule_id', Text, primary_key=True),
    Column('booking_type', Integer),
    Column('prior_notice_duration_min', Integer),
    Column('prior_notice_last_day', Integer),
    Column('prior_notice_last_time', Text),
    Column('message', Text),
    Column('phone_number', Text)
)

routes = Table('routes', metadata,
    Column('route_id', Text, primary_key=True),
    Column('agency_id', Text, ForeignKey('agency.agency_id'), nullable=False),
    Column('route_short_name', Text),
    Column('route_long_name', Text),
    Column('route_type', Integer, nullable=False),
    Column('route_desc', Text)
)

trips = Table('trips', metadata,
    Column('route_id', Text, ForeignKey('routes.route_id'), nullable=False),
    Column('service_id', Text, nullable=False),
    Column('trip_id', Text, primary_key=True),
    Column('trip_headsign', Text),
    Column('direction_id', Integer),
    Column('shape_id', Text)
)

stop_times = Table('stop_times', metadata,
    Column('trip_id', Text, ForeignKey('trips.trip_id'), nullable=False, primary_key=True),
    Column('arrival_time', Text, nullable=False),
    Column('departure_time', Text, nullable=False),
    Column('stop_id', Text, ForeignKey('stops.stop_id'), nullable=False),
    Column('stop_sequence', Integer, nullable=False, primary_key=True),
    Column('stop_headsign', Text),
    Column('pickup_type', Integer, default=0),
    Column('drop_off_type', Integer, default=0),
    Column('shape_dist_traveled', DECIMAL(10, 2)),
    Column('timepoint', Integer),
    Column('pickup_booking_rule_id', Text),
    Column('drop_off_booking_rule_id', Text)
)

async def create_gtfs_tables(engine: AsyncEngine):
    """Create all GTFS tables using SQLAlchemy Core"""
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
