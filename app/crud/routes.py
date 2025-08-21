from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection
from schemas.gtfs import RouteShape
from models import routes, trips, shapes

async def get_all_shapes_by_route_name(conn: AsyncConnection, route_id: str) -> list[RouteShape]:
    query = (
        select(
            trips.c.direction_id,
            trips.c.shape_id,
            shapes.c.shape_pt_lat,
            shapes.c.shape_pt_lon,
            shapes.c.shape_pt_sequence,
        ).distinct()
        .select_from(routes)
        .join(trips, routes.c.route_id == trips.c.route_id)
        .join(shapes, trips.c.shape_id == shapes.c.shape_id)
        .where(routes.c.route_id == route_id)
        .order_by(trips.c.shape_id, shapes.c.shape_pt_sequence)
    )

    result = await conn.execute(query)
    return result.mappings().all()
