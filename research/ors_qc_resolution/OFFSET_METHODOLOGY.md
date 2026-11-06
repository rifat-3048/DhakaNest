# Independent coordinate-to-snap separation

This is an ellipsoid coordinate diagnostic, NOT a road-route measurement, an
ORS-reported offset, access-path length, walking estimate or replacement for a
missing ORS field. Provider measurements are never updated.

## Numerical contract and validation

Use WGS84 semi-major axis 6,378,137 m and inverse flattening 298.257223563 at
ellipsoid height zero. Interpret original dictionaries as latitude/longitude;
saved provider `location` arrays are longitude/latitude. Compute Vincenty's
1975 inverse nested equations with 100-iteration bound and 1e-14 radian convergence.
Reject invalid coordinates and nonconvergence; never fall back to a sphere.
Antipodal cases are outside the snap-offset domain and explicitly tested to fail.

An independent SciPy shooting solution integrates the ellipsoid geodesic equations
for latitude, longitude and azimuth, solving the endpoint boundary conditions.
It is restricted to local offsets below 1 km, with a 0.001 m agreement requirement.
It checks all 12 destinations and every >150 m origin. Analytic equator distances,
independent meridian quadrature, symmetry, coincidence, invalid inputs and local
sub-decimetre distances provide additional software tests. Existing installed
SciPy is used; no dependency installation or unapproved binary is required.

Authoritative methodology references:
- Vincenty (1975), Direct and inverse solutions of geodesics on the ellipsoid:
  https://geodesy.noaa.gov/PUBS_LIB/inverse.pdf
- NOAA NGS inverse/forward tool description:
  https://geodesy.noaa.gov/TOOLS/Inv_Fwd/Inv_Fwd.html

## Interpretation and calibration

Compare all 11 known destination provider offsets and all 2,500 known origin
offsets against the derived coordinate separation. Preserve signed and absolute
differences, with prospective tolerance max(1 m, 1% of provider offset). This
tolerance is a diagnostic guard, not a statistical confidence interval. Rounded
six-decimal snap coordinates and possibly differing projection/distance semantics
prevent exact equality claims. Agreement does not establish provider equivalence.

Policy B allows a missing-offset route only when known-destination calibration
passes and derived separation plus a conservative 1 m coordinate-rounding guard
is below the scenario threshold. It remains ACCEPTED_WITH_CAVEAT and the provider
field stays absent. Its numerical separation is not renamed `snapped_distance`.
Known reported offsets retain precedence; derived distances do not erase long
provider snaps. This protocol does not verify an accessible physical path from a
synthetic property point to its snapped road, nor terrain/elevation or traffic.
