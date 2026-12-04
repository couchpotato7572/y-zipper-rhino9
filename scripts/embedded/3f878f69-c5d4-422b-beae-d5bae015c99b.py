# GH Python Script for Generating a 3D Spiral Curve
# Inputs: radius (float), height (float - height per turn), turns (float - supports decimal turns)
# Output: curve (Rhino.Geometry.Curve)

import Rhino.Geometry as rg
import math

# Get inputs from GH with safe defaults (handle None values)
radius = float(radius) if 'radius' in globals() and radius is not None else 1.0
height = float(height) if 'height' in globals() and height is not None else 1.0
turns = float(turns) if 'turns' in globals() and turns is not None else 5.0

# Parameters for smoothness (points per turn) - increased for better density
points_per_turn = 100  # Increased from 50 for better smoothness, especially for small angles

# Calculate number of segments (for precise t normalization)
num_segments = int(turns * points_per_turn)
total_points = num_segments + 1

# Ensure minimum points for small turns to avoid too few points
min_points = 10
if total_points < min_points:
    total_points = min_points
    num_segments = total_points - 1
    # Adjust points_per_turn effectively for small turns
    effective_ppt = num_segments / turns if turns > 0 else 1
else:
    effective_ppt = points_per_turn

# Generate points
points = []
for i in range(total_points):
    t = i * turns / num_segments if num_segments > 0 else 0  # Normalized t from 0 to turns
    angle = 2 * math.pi * t  # Angle in radians
    x = radius * math.cos(angle)
    y = radius * math.sin(angle)
    z = height * t  # Linear height increase
    
    point = rg.Point3d(x, y, z)
    points.append(point)

# Create interpolated curve (NURBS)
if len(points) > 1:
    curve = rg.NurbsCurve.CreateInterpolatedCurve(points, 3)  # Degree 3 for smoothness
else:
    curve = None

# Output the curve
a = curve  # 'a' is the default output variable in GH Python