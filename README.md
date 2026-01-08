# Boston Coffee Shop Opportunity Analysis

> **Finding Sweet Spots: High Traffic + Low Competition for Boutique Coffee**

A geospatial analysis to identify optimal locations for a new coffee shop in Boston — areas near universities and T-stops but far from big chains like Dunkin' and Starbucks.

---

## The Business Problem

**Challenge:** Boston is saturated with Dunkin' and Starbucks. A boutique coffee shop cannot compete if located right next door to these giants.

**Our Solution:** Find locations that are:
1. **High Traffic:** Within 400m (5-minute walk) of Universities or T-Stops
2. **Low Competition:** At least 400m away from Dunkin' or Starbucks

---

## Methodology

### Spatial Logic: The "Opportunity Zone"

```
OPPORTUNITY ZONES = (ANCHOR ISOCHRONES) - (COMPETITOR ISOCHRONES)
```

In set theory: **Good ∩ Not-Bad**

**Step-by-Step:**
1. **Fetch Data** from OpenStreetMap using OSMnx
2. **Calculate Isochrones:** 400m walking polygons around:
   - Anchors (Universities, T-Stops) → "Good Zones"
   - Competitors (Dunkin', Starbucks) → "Bad Zones"
3. **Subtract** bad zones from good zones using Geopandas overlay
4. **Result:** Areas with high foot traffic and low competition

---

## Running the Analysis

```bash
# Install dependencies
pip install -r requirements.txt

# Run the analysis
python boston_coffee_opportunity.py
```

**Output:** `boston_opportunity_map.html` — Interactive map

---

## Map Layers

| Layer | Color | Meaning |
|-------|-------|---------|
| **Green Polygons** | Green | Opportunity Zones — Build here! |
| **Red Polygons** | Red | Competitor Zones — Within 400m of Dunkin/Starbucks |
| **Blue Dots** | Blue | Universities (traffic anchors) |
| **Orange Dots** | Orange | T-Stops / Subway (traffic anchors) |
| **Cluster Markers** | Orange/Green | Competitor locations |

---

## Key Findings

The analysis identifies:
- **Total Competitors:** All Dunkin' and Starbucks in Boston
- **Total Anchors:** Universities and Subway stations
- **Opportunity Zones:** Areas meeting both criteria

**Recommendation:**
1. Prioritize largest green zones (highest capacity)
2. Focus on zones near multiple anchors
3. Conduct site visits to assess street-level conditions

---

## Technical Details

### Tools Used
- **OSMnx:** Fetch OpenStreetMap data
- **NetworkX:** Street network traversal
- **Geopandas:** Spatial overlay operations
- **Folium:** Interactive map visualization

### Isochrone Calculation
Uses network-based isochrones (not simple circular buffers):
- Finds nearest node on street network
- Uses Dijkstra's algorithm to find all reachable nodes within 400m
- Creates convex hull around reachable points
- More accurate than circles — respects actual walkable paths

---

## Author

**Geospatial Data Scientist**
Boutique Coffee Chain Strategy Team
