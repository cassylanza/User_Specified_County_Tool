# User-Specified PA County Tool
This automated ArcPy script, completed for a CP-6581/ Programming for GIS final course project at Georgia Tech, uses PennDOT crash and road data to analyze frequency of motor vehicle accidents
for a user-specified county in Pennsylvania. This repository provides sample data for an 
analysis of Dauphin County. Users will have to download crash data themselves if they desire
to test the tool with a different county. The script generates ranked tables and layout-ready feature classes for visualizing road segments of concern.

## Files in Repository
```text
User_Specified_County_Tool/
├── final_script.py                   # ArcPy pipeline for processing input files
├── CRASH_DAUPHIN_2021.csv            # Tabular PennDOT crash data for Dauphin County (2021)
├── CRASH_DAUPHIN_2022.csv            # Tabular PennDOT crash data for Dauphin County (2022)
├── CRASH_DAUPHIN_2023.csv            # Tabular PennDOT crash data for Dauphin County (2023)
├── CRASH_DAUPHIN_2024.csv            # Tabular PennDOT crash data for Dauphin County (2024)
├── CRASH_DAUPHIN_2025.csv            # Tabular PennDOT crash data for Dauphin County (2025)
├── PaCounty2026_07_PA.shp            # PASDA Pennsylvania County Boundaries
├── RMSTRAFFIC__Traffic_Volumes_.shp  # PennDOT statewide traffic volume roadway data
├── roadwayadmin_.shp                 # PennDOT statewide road segment data
└── README.md                         # Project documentation
```

## Pre-Requisite Files
Before running this script, if you are not using the sample data for Dauphin County, please navigate to
[PennDOT Crash Data Download](https://experience.arcgis.com/experience/51809b06e7b140208a4ed6fbad964990/page/Statewide), find your county of interest, and select/ download data for 2021, 2022, 2023, 2024, and 2025. Within each of the downloaded zip files, there will be several CSVs. Please copy the CSV entitled
CRASH_{Name_of_your_county}_{Year}.csv into the folder where you will run the PA_crash_script.py tool.


## Output Files
PA_crash_script.py generates two primary groups of deliverables:
- A geodatabase with all feature classes necessary for visualization
- Tables (CSVs) of road segments ranked by crash counts, traffic volume, crashes per million vehicles, exposure, percent grade, sinuosity

```
User_Specified_County_Tool/
├── all_crashes.csv                          # Combined 2021-2025 crash records (with SEVERITY_FLAG)
├── crashes.gdb/
│   │
│   │  # Input copies and projected versions
│   ├── PaCounty2026_07_PA                   # PA county boundaries (copied from shapefile)
│   ├── RMSTRAFFIC__Traffic_Volumes_         # Statewide traffic volume (copied from shapefile)
│   ├── RMSTRAFFIC__Traffic_Volumes__PA      # Traffic volume projected to NAD83 PA South
│   ├── roadwayadmin_                        # Statewide road network (copied from shapefile)
│   ├── roadwayadmin__PA                     # Road network projected to NAD83 PA South
│   ├── all_crashes                          # Crash points built from lat/long (WGS 84)
│   ├── all_crashes_PA                       # Crash points projected to NAD83 PA South
│   ├── dem_mosaic                           # Mosaic of the two 1/3 arc-second USGS rasters
│   ├── dem_mosaic_PA                        # Projected elevation mosaic
│   │
│   │  # County clips
│   ├── {COUNTY_NAME}                        # User-specified county boundary polygon
│   ├── {COUNTY_NAME}_crashes                # Crash points clipped to county boundary
│   ├── {COUNTY_NAME}_Roads                  # Road segments clipped to county boundary
│   ├── {COUNTY_NAME}_Traffic_Vol            # Traffic volume segments clipped to county boundary
│   │
│   │  # Joins and crash frequency
│   ├── {COUNTY_NAME}_road_data              # Roads joined with traffic volume (AADT + speed limit)
│   ├── crashes_seg_j                        # Crash points joined to nearest road segment (30 m)
│   ├── Roads_Crash_Counts                   # Road segments with all crash metrics, grade, and sinuosity
│   │
│   │  # Speed limit transitions
│   ├── endpoints                            # Start/end vertices of each road segment
│   ├── transition_points                    # Points where adjoining segments differ in speed limit
│   ├── transition_buf_300m                  # 300 m buffers around transition points
│   └── transition_buf_300m_counts           # Buffers with crash counts per buffer
│
└── tables/
    ├── top_raw_crashes.csv                  # Top N segments by total crashes
    ├── top_aadt.csv                         # Top N segments by traffic volume
    ├── top_severity_proportion.csv          # Top N by proportion of injury/fatal crashes
    ├── top_severe_crashes.csv               # Top N by count of injury/fatal crashes
    ├── top_crashes_per_aadt.csv             # Top N by crashes / AADT
    ├── top_crashes_per_mill_veh.csv         # Top N by crashes per million vehicles
    ├── top_exposure.csv                     # Top N by exposure (traffic and segment length)
    ├── top_sinuosity.csv                    # Top N by sinuosity (curvature)
    ├── top_exposure_combined.csv            # All metrics, ranked by exposure
    └── top_exposure_combined_min3_crashes.csv  # Same, excluding segments with fewer than 3 crashes
```

`N` is the number of ranked segments entered at the prompt. Segments without AADT data receive a value of `-1` for the traffic-dependent metrics and are excluded from those rankings.

## Links to Data Sources
- Crash data from [PennDOT Crash Data Download](https://experience.arcgis.com/experience/51809b06e7b140208a4ed6fbad964990/page/Statewide)
- Traffic volume data from [PennDOT Open Data](https://data-pennshare.opendata.arcgis.com/datasets/PennShare::rmstraffic-traffic-volumes/explore?filters=eyJDVFlfQ09ERSI6WyI1MCJdfQ%3D%3D&location=40.473928%2C-76.912367%2C11)
- Roadway data from [PennDOT Open Data](https://data-pennshare.opendata.arcgis.com/datasets/a934887d51e647d295806cc2d9c02097_0/explore?filters=eyJDVFlfQ09ERSI6WyI1MCJdfQ%3D%3D&location=40.363406%2C-77.330576%2C13)
- Elevation data from [USGS TNM Downloader](https://apps.nationalmap.gov/downloader/)
- County boundary data from [PASDA](https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=24)
