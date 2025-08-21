import { useEffect } from 'react';
import type { Map as MapLibreMap, GeoJSONSource } from 'maplibre-gl';
import { useRouteShape } from '../../../api';
import maplibregl from 'maplibre-gl';
import type { FeatureCollection } from 'geojson';
import type { RouteShape } from '../../../api/types/routes';

interface RoutesLayerProps {
    map: MapLibreMap;
    isMapLoaded: boolean;
    routeId?: string;
}

export const RoutesLayer = ({ map, isMapLoaded, routeId = "9011003000800000" }: RoutesLayerProps) => {
    const { data: routeShapes, isLoading, error } = useRouteShape(routeId);

    // Initialize route layer
    useEffect(() => {
        if (!isMapLoaded) return;

        // Add source for route shape (initially empty)
        map.addSource('route-shape', {
            type: 'geojson',
            data: {
                type: 'FeatureCollection',
                features: [],
            },
        });

        // Add line layer for route
        map.addLayer({
            id: 'route-line',
            type: 'line',
            source: 'route-shape',
            layout: {
                'line-join': 'round',
                'line-cap': 'round',
            },
            paint: {
                // Different colors for different directions
                'line-color': [
                    'case',
                    ['==', ['get', 'direction_id'], 0], '#3b82f6', // Direction 0: Blue
                    ['==', ['get', 'direction_id'], 1], '#ef4444', // Direction 1: Red
                    '#6b7280' // Default: Gray
                ],
                'line-width': 4,
                'line-opacity': 0.8,
            },
        });

        // Cleanup on unmount
        return () => {
            if (map.getLayer('route-line')) {
                map.removeLayer('route-line');
            }
            if (map.getSource('route-shape')) {
                map.removeSource('route-shape');
            }
        };
    }, [map, isMapLoaded]);

    // Update route data when shape data changes
    useEffect(() => {
        if (!isMapLoaded || !routeShapes || isLoading || routeShapes.length === 0) return;

        const source = map.getSource('route-shape') as GeoJSONSource;
        if (source) {
            // Convert array of RouteShapes to GeoJSON
            const geoJson: FeatureCollection = {
                type: 'FeatureCollection',
                features: routeShapes.map((shape: RouteShape, index: number) => ({
                    type: 'Feature',
                    geometry: {
                        type: 'LineString',
                        coordinates: shape.coordinates
                    },
                    properties: {
                        shape_id: shape.shape_id,
                        direction_id: shape.direction_id,
                        index: index
                    }
                }))
            };

            source.setData(geoJson);

            // Optional: Fit map to route bounds (all shapes)
            const allCoordinates = routeShapes.flatMap((shape: RouteShape) => shape.coordinates);
            if (allCoordinates.length > 0) {
                const bounds = allCoordinates.reduce(
                    (bounds: maplibregl.LngLatBounds, coord: [number, number]) => bounds.extend(coord),
                    new maplibregl.LngLatBounds()
                );
                map.fitBounds(bounds, { padding: 50 });
            }
        }
    }, [map, isMapLoaded, routeShapes, isLoading]);

    // Handle loading and error states
    useEffect(() => {
        if (error) {
            console.error('Failed to load route shape:', error);
        }
    }, [error]);

    return null; // This component doesn't render anything directly
};
