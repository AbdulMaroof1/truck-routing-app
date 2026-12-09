from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from routing.serializers import (
    PlaceQuerySerializer,
    PlaceSerializer,
    TripRequestSerializer,
    serialize_heatmap,
    serialize_plan,
)
from routing.services.geocoding import search_places
from routing.services.heatmap import build_heatmap
from routing.services.planner import plan_trip


@api_view(["GET"])
def health(request: Request) -> Response:
    return Response({"status": "ok"})


@api_view(["GET"])
def places(request: Request) -> Response:
    query = PlaceQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    results = search_places(query.validated_data["q"])
    return Response(PlaceSerializer(results, many=True).data)


@api_view(["POST"])
def trip_plan(request: Request) -> Response:
    serializer = TripRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serialize_plan(plan_trip(serializer.to_trip_request())))


@api_view(["POST"])
def trip_heatmap(request: Request) -> Response:
    serializer = TripRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    trip = serializer.to_trip_request()
    heatmap = build_heatmap(
        trip.origin.coordinate,
        trip.destination.coordinate,
        trip.departure,
        trip.load_lb,
    )
    return Response(serialize_heatmap(heatmap))
