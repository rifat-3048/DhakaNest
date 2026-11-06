"""WGS84 coordinate separation, never a substitute road distance or ORS offset.

Vincenty's inverse nested equations (1975), with bounded convergence and no
spherical fallback. An independent short-line geodesic ODE shooting solution
using the installed SciPy validates the affected coordinates. No new packages.
"""

import math

A = 6378137.0
F = 1 / 298.257223563
B = A * (1 - F)
E2 = F * (2 - F)


def coordinates(value):
    lat, lon = value["latitude"], value["longitude"]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in (lat, lon)) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("Invalid WGS84 coordinate")
    return math.radians(lat), math.radians(lon)


def inverse(first, second):
    phi1, lon1 = coordinates(first)
    phi2, lon2 = coordinates(second)
    if phi1 == phi2 and lon1 == lon2:
        return 0.0
    length = (lon2 - lon1 + math.pi) % (2 * math.pi) - math.pi
    u1, u2 = math.atan((1 - F) * math.tan(phi1)), math.atan((1 - F) * math.tan(phi2))
    s1, c1, s2, c2 = math.sin(u1), math.cos(u1), math.sin(u2), math.cos(u2)
    lam = length
    for _ in range(100):
        sl, cl = math.sin(lam), math.cos(lam)
        sin_sigma = math.hypot(c2 * sl, c1 * s2 - s1 * c2 * cl)
        cos_sigma = s1 * s2 + c1 * c2 * cl
        if sin_sigma == 0:
            if cos_sigma > 0:
                return 0.0
            raise ValueError("Antipodal geodesic unsupported")
        sigma = math.atan2(sin_sigma, cos_sigma)
        sin_alpha = c1 * c2 * sl / sin_sigma
        cos2_alpha = max(0.0, 1 - sin_alpha ** 2)
        cos2_middle = cos_sigma - 2 * s1 * s2 / cos2_alpha if cos2_alpha > 1e-24 else 0.0
        coef = F / 16 * cos2_alpha * (4 + F * (4 - 3 * cos2_alpha))
        updated = length + (1 - coef) * F * sin_alpha * (sigma + coef * sin_sigma * (cos2_middle + coef * cos_sigma * (-1 + 2 * cos2_middle ** 2)))
        if abs(updated - lam) < 1e-14:
            break
        lam = updated
    else:
        raise ValueError("WGS84 inverse did not converge; no approximate fallback")
    u2coef = cos2_alpha * (A * A - B * B) / (B * B)
    aa = 1 + u2coef / 16384 * (4096 + u2coef * (-768 + u2coef * (320 - 175 * u2coef)))
    bb = u2coef / 1024 * (256 + u2coef * (-128 + u2coef * (74 - 47 * u2coef)))
    delta = bb * sin_sigma * (cos2_middle + bb / 4 * (cos_sigma * (-1 + 2 * cos2_middle ** 2) - bb / 6 * cos2_middle * (-3 + 4 * sin_sigma ** 2) * (-3 + 4 * cos2_middle ** 2)))
    return B * aa * (sigma - delta)


def short_line_ode(first, second):
    """Independent ellipsoid geodesic equations, limited to local <1 km checks."""
    from scipy.integrate import solve_ivp
    from scipy.optimize import root
    import numpy as np
    phi, lon = coordinates(first)
    target_phi, target_lon = coordinates(second)
    delta_lon = (target_lon - lon + math.pi) % (2 * math.pi) - math.pi
    if phi == target_phi and delta_lon == 0:
        return 0.0
    def radii(p):
        scale = 1 - E2 * math.sin(p) ** 2
        return A * (1 - E2) / scale ** 1.5, A / math.sqrt(scale)
    meridian, prime = radii(phi)
    north, east = (target_phi - phi) * meridian, delta_lon * prime * math.cos(phi)
    distance = math.hypot(north, east)
    if not 0 < distance < 1000:
        raise ValueError("Independent ODE check is restricted to local snap offsets")
    def residual(parameters):
        azimuth, length = parameters
        def ode(_, value):
            p, _, alpha = value
            m, n = radii(p)
            return [length * math.cos(alpha) / m, length * math.sin(alpha) / (n * math.cos(p)), length * math.sin(alpha) * math.tan(p) / n]
        solution = solve_ivp(ode, (0, 1), [phi, lon, azimuth], rtol=1e-12, atol=1e-14)
        if not solution.success:
            raise ValueError("Independent geodesic integration failed")
        return np.array([(solution.y[0, -1] - target_phi) * A, (solution.y[1, -1] - (lon + delta_lon)) * A * math.cos(phi)])
    solved = root(residual, [math.atan2(east, north), distance], tol=1e-10)
    if np.linalg.norm(residual(solved.x)) > 1e-5 or not 0 <= solved.x[1] < 1000:
        raise ValueError("Independent geodesic endpoint solution failed")
    return float(solved.x[1])
