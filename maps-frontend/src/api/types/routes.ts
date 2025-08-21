export interface Route {
  id: string;
  name: string;
  description?: string;
  color?: string;
  type: 'bus' | 'train' | 'tram' | 'subway';
  agency_id: string;
}

export interface RouteStop {
  stop_id: string;
  sequence: number;
  arrival_time?: string;
  departure_time?: string;
}

export interface RouteShape {
  shape_id: string;
  direction_id: number;
  coordinates: [number, number][];
}
