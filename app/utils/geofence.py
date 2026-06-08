from math import sqrt


def point_in_rectangle(point, bounds):
    """
    point = [x, y]

    bounds = [
        [southWest_x, southWest_y],
        [northEast_x, northEast_y]
    ]
    """

    x, y = point

    sw_x, sw_y = bounds[0]
    ne_x, ne_y = bounds[1]

    return (
        sw_x <= x <= ne_x
        and sw_y <= y <= ne_y
    )


def point_in_circle(point, center, radius):
    """
    point = [x, y]
    center = [x, y]
    """

    x1, y1 = point
    x2, y2 = center

    distance = sqrt(
        (x1 - x2) ** 2
        + (y1 - y2) ** 2
    )

    return distance <= radius


def point_in_polygon(point, polygon):
    """
    Ray casting algorithm

    point = [x, y]

    polygon = [
        [x1, y1],
        [x2, y2],
        ...
    ]
    """

    x, y = point

    inside = False

    n = len(polygon)

    p1x, p1y = polygon[0]

    for i in range(n + 1):
        p2x, p2y = polygon[i % n]

        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (
                            (y - p1y)
                            * (p2x - p1x)
                            / (p2y - p1y)
                            + p1x
                        )

                    if p1x == p2x or x <= xinters:
                        inside = not inside

        p1x, p1y = p2x, p2y

    return inside


def determine_worker_zone(
    worker_position,
    zones,
):
    """
    worker_position = [x, y]

    Returns:
        matching zone or None
    """

    for zone in zones:
        if (
            not zone.coordinates
            or not zone.geofence_type
        ):
            continue

        geofence_type = zone.geofence_type
        coordinates = zone.coordinates

        try:
            if geofence_type == "rectangle":
                if point_in_rectangle(
                    worker_position,
                    coordinates["bounds"],
                ):
                    return zone

            elif geofence_type == "circle":
                if point_in_circle(
                    worker_position,
                    coordinates["center"],
                    coordinates["radius"],
                ):
                    return zone

            elif geofence_type == "polygon":
                if point_in_polygon(
                    worker_position,
                    coordinates["points"],
                ):
                    return zone

        except Exception:
            continue

    return None