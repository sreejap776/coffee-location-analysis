"""
=============================================================================
BOSTON COFFEE SHOP LOCATION OPPORTUNITY ANALYSIS (FIXED)
=============================================================================

BUSINESS PROBLEM:
-----------------
As a boutique coffee chain entering Boston, we need locations that are:
1. HIGH TRAFFIC: Within 400m (5-min walk) of Universities or T-Stops
2. LOW COMPETITION: At least 300m away from Dunkin' or Starbucks

Boston is saturated with big chains. We cannot compete if we're right next
door to them. This analysis finds "Sweet Spots" — areas near transit/colleges
but far from major competitors.

CRITICAL FIXES IN THIS VERSION:
--------------------------------
1. POLYGON TRAP FIX: Universities are fetched as massive campus polygons.
   We convert ALL geometries to CENTROIDS (points) FIRST, before buffering.
   This prevents giant campus shapes from creating overlapping blobs.

2. PROJECTION FIX: Explicitly use EPSG:32619 (UTM Zone 19N) for Boston
   to ensure buffers are calculated in METERS, not degrees.

3. COMPETITOR FILTER FIX: Case-insensitive regex matching to catch
   "Dunkin'", "Dunkin Donuts", "STARBUCKS", "starbucks coffee", etc.

Author: Geospatial Data Scientist
Target Audience: Strategy Manager
=============================================================================
"""

import os
import osmnx as ox
import geopandas as gpd
import folium
from shapely.geometry import Point
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("BOSTON COFFEE SHOP LOCATION OPPORTUNITY ANALYSIS (FIXED)")
print("=" * 80)

# ============================================================================
# CONFIGURATION
# ============================================================================

PLACE_NAME = "Boston, Massachusetts, USA"
ANCHOR_BUFFER_M = 400      # 5-minute walk from universities/T-stops
COMPETITOR_BUFFER_M = 300  # Slightly tighter - allow nearby but not next door
UTM_ZONE_BOSTON = "EPSG:32619"  # UTM Zone 19N for accurate meter-based calculations

print(f"\nConfiguration:")
print(f"  Location: {PLACE_NAME}")
print(f"  Anchor buffer: {ANCHOR_BUFFER_M}m (high traffic zone)")
print(f"  Competitor buffer: {COMPETITOR_BUFFER_M}m (avoid zone)")
print(f"  Projection: {UTM_ZONE_BOSTON} (meters, not degrees)")

# ============================================================================
# STEP 1: DATA ACQUISITION FROM OPENSTREETMAP
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: Fetching Data from OpenStreetMap (this may take 30s)...")
print("=" * 80)

# FIX: Added 'college' tag to catch smaller schools that aren't tagged 'university'
print("\n[1.1] Fetching anchors (universities, colleges, T-stops)...")

anchors = ox.features_from_place(
    PLACE_NAME,
    tags={
        "amenity": ["university", "college"],
        "railway": "station",
        "station": "subway"
    }
)

print(f"       Raw anchor POIs: {len(anchors)}")

print("\n[1.2] Fetching competitors (cafes & fast food)...")
competitors = ox.features_from_place(
    PLACE_NAME,
    tags={
        "amenity": ["cafe", "fast_food"]
    }
)

print(f"       Raw competitor POIs: {len(competitors)}")

# ============================================================================
# STEP 2: PROJECTION FIX + POLYGON TRAP FIX
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: Projecting to UTM & Converting Polygons to Centroids")
print("=" * 80)

print("\n[2.1] Projecting to UTM Zone 19N (EPSG:32619) for meter-based calculations...")
anchors_proj = anchors.to_crs(UTM_ZONE_BOSTON)
competitors_proj = competitors.to_crs(UTM_ZONE_BOSTON)

print(f"       Projected to: {anchors_proj.crs}")

print("\n[2.2] FIX: Converting ALL geometries to CENTROIDS (points)...")
print("       This prevents campus polygons from creating massive buffers.")

# Before: universities could be huge campus polygons
# After: everything becomes a single point (centroid)
anchors_proj['geometry'] = anchors_proj.geometry.centroid
competitors_proj['geometry'] = competitors_proj.geometry.centroid

print(f"       All geometries converted to: Point")

# ============================================================================
# STEP 3: IDENTIFY COMPETITORS (DUNKIN + STARBUCKS)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: Filtering for Dunkin' and Starbucks")
print("=" * 80)

print("\n[3.1] FIX: Case-insensitive regex matching...")
print("       Catches: 'Dunkin'', 'dunkin donuts', 'Dunkin Donuts', 'STARBUCKS', etc.")

# Fill missing names with empty string to avoid errors
competitors_proj['name'] = competitors_proj.get('name', '').fillna('').astype(str)

# FIX: Case-insensitive regex to catch all variations
mask_bad = competitors_proj['name'].str.contains(
    "dunkin|starbucks",
    case=False,
    na=False,
    regex=True
)

bad_guys = competitors_proj[mask_bad].copy()

# Classify competitor type
bad_guys['competitor_type'] = bad_guys['name'].apply(
    lambda x: 'Dunkin' if 'dunkin' in x.lower() else 'Starbucks'
)

print(f"       Dunkin' locations: {len(bad_guys[bad_guys['competitor_type'] == 'Dunkin'])}")
print(f"       Starbucks locations: {len(bad_guys[bad_guys['competitor_type'] == 'Starbucks'])}")
print(f"       Total competitors to avoid: {len(bad_guys)}")

# ============================================================================
# STEP 4: SPATIAL ANALYSIS - FIND OPPORTUNITY ZONES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: Spatial Analysis - Good Zone minus Bad Zone")
print("=" * 80)

print("""
SPATIAL LOGIC EXPLAINED:
------------------------
We use simple buffer operations with point geometries:

1. GOOD ZONE = All points within 400m of anchors (universities/T-stops)
2. BAD ZONE = All points within 300m of competitors (Dunkin'/Starbucks)
3. OPPORTUNITY ZONE = GOOD ZONE - BAD ZONE

The unary_union merges overlapping circles into clean, non-redundant shapes.
""")

print("\n[4.1] Creating GOOD zone (400m around anchors)...")
good_zone = anchors_proj.buffer(ANCHOR_BUFFER_M).unary_union
print(f"       Good zone type: {good_zone.geom_type}")

print("\n[4.2] Creating BAD zone (300m around competitors)...")
if len(bad_guys) > 0:
    bad_zone = bad_guys.buffer(COMPETITOR_BUFFER_M).unary_union
    print(f"       Bad zone type: {bad_zone.geom_type}")
else:
    bad_zone = gpd.GeoSeries([None]).unary_union
    print("       No competitors found - entire good zone is opportunity!")

print("\n[4.3] Computing OPPORTUNITY zone (Good - Bad)...")

if bad_zone.is_empty:
    opportunity_zone = good_zone
    print("       No competitor overlap - entire good zone available!")
else:
    opportunity_zone = good_zone.difference(bad_zone)
    print(f"       Opportunity zone type: {opportunity_zone.geom_type}")

# Calculate area
if hasattr(opportunity_zone, 'geoms'):
    # MultiPolygon - sum all areas
    total_area_sqm = sum(g.area for g in opportunity_zone.geoms)
else:
    # Single Polygon
    total_area_sqm = opportunity_zone.area

total_area_hectares = total_area_sqm / 10000
print(f"       Total opportunity area: {total_area_hectares:.1f} hectares ({total_area_sqm/10000:.1f} ha)")

# ============================================================================
# STEP 5: CREATE INTERACTIVE MAP
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: Creating Interactive Folium Map")
print("=" * 80)

# Convert back to WGS84 for Folium
opportunity_gdf = gpd.GeoSeries([opportunity_zone], crs=UTM_ZONE_BOSTON).to_crs("EPSG:4326")
bad_guys_wgs84 = bad_guys.to_crs("EPSG:4326") if len(bad_guys) > 0 else gpd.GeoDataFrame()
anchors_wgs84 = anchors_proj.to_crs("EPSG:4326")

# Create base map
boston_coords = [42.3601, -71.0589]
m = folium.Map(
    location=boston_coords,
    zoom_start=13,
    tiles='CartoDB positron'
)

print("\n[5.1] Adding opportunity zones (GREEN - Build Here)...")
folium.GeoJson(
    opportunity_gdf,
    name='Opportunity Zones (Build Here)',
    style_function=lambda x: {
        'fillColor': '#00CC00',  # Bright green
        'color': '#00AA00',
        'weight': 2,
        'fillOpacity': 0.4
    },
    tooltip=folium.GeoJsonTooltip(fields=[], aliases=[], sticky=False),
    popup=folium.Popup(
        '<b style="color:#00AA00;">Opportunity Zone!</b><br>'
        '✓ Within 400m of university/T-stop<br>'
        '✓ At least 300m from Dunkin/Starbucks<br>'
        '✓ GOOD LOCATION FOR COFFEE SHOP',
        max_width=300
    )
).add_to(m)

print("[5.2] Adding competitor locations (RED dots - Avoid)...")

if len(bad_guys_wgs84) > 0:
    for idx, row in bad_guys_wgs84.iterrows():
        if row.geometry.geom_type == 'Point':
            folium.CircleMarker(
                location=[row.geometry.y, row.geometry.x],
                radius=5,
                color='#CC0000',  # Red
                fill=True,
                fill_color='#CC0000',
                fillOpacity=1.0,
                popup=folium.Popup(
                    f"<b style='color:#CC0000;'>{row['competitor_type']}</b><br>"
                    f"{row.get('name', 'Competitor')}",
                    max_width=200
                ),
                tooltip=f"{row['competitor_type']}: {row.get('name', 'Competitor')}"
            ).add_to(m)

print(f"       Added {len(bad_guys_wgs84)} competitor markers")

# Add legend
legend_html = '''
<div style="position: fixed;
            top: 10px; right: 10px; width: 280px; height: auto;
            background-color: white; z-index: 9999;
            border: 3px solid #333; border-radius: 8px;
            padding: 15px; font-size: 14px;">
    <h4 style="margin-top: 0; color: #333;">Boston Coffee Map</h4>

    <p><span style="display:inline-block; width:20px; height:20px; background:#00CC00; border:2px solid #00AA00; opacity:0.6; vertical-align:middle;"></span>
       <b>GREEN zones:</b> Build Here!<br>
       <i>High traffic + Low competition</i></p>

    <p><span style="display:inline-block; width:12px; height:12px; background:#CC0000; border-radius:50%; vertical-align:middle;"></span>
       <b>RED dots:</b> Competitors<br>
       <i>Dunkin' & Starbucks (300m exclusion)</i></p>

    <p style="font-size: 12px; color: #666; border-top: 1px solid #ccc; padding-top: 8px; margin-top: 8px;">
        <b>Methodology:</b><br>
        • Green = Within 400m of universities/T-stops<br>
        • Red dots = Dunkin'/Starbucks locations<br>
        • Opportunity zones = Green minus Red buffers
    </p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Fit map bounds to show opportunity zones
try:
    bounds = opportunity_gdf.total_bounds
    m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
    print("\n[5.3] Auto-fitted map to show opportunity zones")
except:
    pass

# Save map
output_file = 'boston_coffee_map_fixed.html'
m.save(output_file)
print(f"\n✓ Map saved to: {output_file}")

# ============================================================================
# STEP 6: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("ANALYSIS SUMMARY")
print("=" * 80)

print(f"""
┌──────────────────────────────────────────────────────────────────────────────┐
│                    BOSTON COFFEE OPPORTUNITY ANALYSIS                       │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  DATA SUMMARY                                                                │
│  ├─ Total Anchors (Universities + T-Stops):  {len(anchors):>8,}                           │
│  ├─ Total Competitors Analyzed:               {len(competitors):>8,}                           │
│  ├─ Dunkin' locations:                       {len(bad_guys[bad_guys['competitor_type']=='Dunkin']):>8,}                           │
│  └─ Starbucks locations:                     {len(bad_guys[bad_guys['competitor_type']=='Starbucks']):>8,}                           │
│                                                                              │
│  ZONE ANALYSIS                                                                │
│  ├─ Anchor Buffer (High Traffic):              {ANCHOR_BUFFER_M:>4} meters                        │
│  ├─ Competitor Buffer (Avoid):                {COMPETITOR_BUFFER_M:>4} meters                        │
│  └─ Total Opportunity Area:                   {total_area_hectares:>6.1f} hectares                        │
│                                                                              │
│  KEY FIXES APPLIED                                                           │
│  ├─ ✓ Polygons converted to Centroids (no more giant blobs)               │
│  ├─ ✓ UTM Zone 19N projection (meters, not degrees)                        │
│  └─ ✓ Case-insensitive competitor matching (Dunkin Donuts, etc.)          │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
""")

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)
print(f"\nOpen the map: file://{os.path.abspath(output_file)}")
