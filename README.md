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

## Step-by-Step Instructions

### Pre-Requisites (in addition to files)

- A Windows computer with **ArcGIS Pro** installed and licensed
- The files listed under **Files in Repository** (or your own downloaded crash data from PennDOT, if not analyzing Dauphin County)
- About 10 to 30 minutes, depending on the size of the specified county

### Step 1: Download the Tool

1. On this repository's main page, click the green **Code** button, then **Download ZIP**.
2. Right-click the downloaded ZIP file and choose **Extract All**.
3. Move the extracted folder to a simple location like `C:\GIS\CrashTool`. Long names or locations that synch with the cloud may cause runtime or file-locking issues.

### Step 2: Check Your Folder

Open the folder. Next to `final_script.py`, there should be:

- Five crash CSV files, one per year from 2021 to 2025, named like `CRASH_DAUPHIN_2021.csv`
- The three shapefile sets (`PaCounty2026_07_PA`, `RMSTRAFFIC__Traffic_Volumes_`, and `roadwayadmin_`). Each shapefile is made of several files with the same name and different endings (`.shp`, `.dbf`, `.shx`, `.prj`, and so on). **Keep them all together.**

**Interested in a county besides Dauphin?** Download its crash data first. See **Pre-Requisite Files** above. Copy the five `CRASH_{County}_{Year}.csv` files into this folder, and **remove the Dauphin crash CSVs** so the tool doesn't mix the two counties.

> **Important:** Ensure that the ArcGIS Pro Project file is closed before running the script to prevent file-locking.

### Step 3: Open the ArcGIS Pro Python Prompt

1. Click the Windows **Start** menu.
2. Open the **ArcGIS** folder.
3. Click **Python Command Prompt**.

> Do not use a regular Command Prompt or a separate version of Python. These cannot be used with ArcGIS tools.

### Step 4: Point the Prompt at Your Folder

In the black window, type `cd /d` followed by a space and the path to your folder, then press **Enter**. For example:

```
cd /d C:\GIS\CrashTool
```

### Step 5: Run the Tool

Type the following and press **Enter**:

```
python final_script.py
```

### Step 6: Answer the Three Questions

The tool will ask you the following, in order:

| # | Question     | What to type | Example |
|---|--------------|--------------|---------|
| 1 | *Do you have all the above files and wish to proceed? (y/n)* | `y` and Enter. Type `n` to stop and fix your files. | `y` |
| 2 | *Please enter the name of the Pennsylvania county...* | The county name in **ALL CAPITAL LETTERS**, spelled correctly | `DAUPHIN` |
| 3 | *Please enter the number of ranked road segments you would like tables for* | A whole number. This is how many "most dangerous" roads segments appear in each table. | `20` |

### Step 7: Wait for It to Finish

Text will scroll by as the tool runs ("Converting coordinate system...", "Joining crash data to road segments...", and so on). Please note that larger counties take longer.

### Step 8: Find Your Results

When the script finishes running, the folder will contain:

- **`tables/`**: spreadsheets (CSV files) that can be opened in Excel. Start with **`top_exposure_combined_min3_crashes.csv`**, which ranks road segments on all the safety measures at once and ignores segments with fewer than three crashes.
- **`crashes.gdb`**: a geodatabase holding all the map layers for ArcGIS Pro.
- **`all_crashes.csv`**: all five years of crash records combined into one file.

### Step 9: View the Results on a Map in ArcGIS Pro

1. Open ArcGIS Pro and create a new **Map** project (or open an existing one).
2. In the **Catalog** pane, right-click **Databases** and choose **Add Database**. Browse to your folder and select **`crashes.gdb`**.
3. Expand `crashes.gdb` and drag these layers onto your map:
   - **`Roads_Crash_Counts`**: every road segment with its crash statistics
   - **`transition_buf_300m_counts`**: areas around places where the speed limit changes, with the number of crashes in each
4. To color roads by risk, right-click `Roads_Crash_Counts` → **Symbology** → choose **Graduated Colors**, and set **Field** to `EXPOSURE` (or any field from the table below).
5. **Hide roads with no data:** right-click `Roads_Crash_Counts` → **Properties** → **Definition Query** → **New definition query**, and enter `EXPOSURE >= 0`. Segments with no traffic data are stored as `-1` and would otherwise distort the classifications.

### Understanding the Measures

| Measure | Meaning               |
|---------|-----------------------|
| **Crash Total** | The number of crashes recorded on that road segment from 2021 to 2025 |
| **Severe Crashes** | The number of those crashes that involved an injury or a fatality |
| **Severity Proportion** | The share of crashes on that segment that were severe (0 to 1) |
| **AADT** | Average Annual Daily Traffic: the typical number of vehicles per day |
| **Crashes per AADT** | Crashes divided by daily traffic, to normalize each segment by volume |
| **Crashes per Million Vehicles** | Crashes relative to the total number of vehicles that traveled the road over five years |
| **Exposure** | Crashes adjusted for both traffic *and* segment length, so long, busy roads don't overpower the results |
| **Sinuosity** | How curvy a segment is. A value of 1 is perfectly straight; higher values are curvier. |
| **-1** | No data available (usually missing traffic counts) |

> **Note:** A high raw crash count may just mean a road is long or busy. Exposure and the "per vehicle" measures help to account for these variables and indicate roads that are unusually dangerous *relative to the amount of traffic they carry/ their length*.

### Running a Different County

The tool reuses files from earlier runs to save time, so **do not try to run an analysis for two counties in the same folder.** For each new county:

1. Make a **fresh copy** of the tool folder (or delete `crashes.gdb`, `all_crashes.csv`, and the `tables` folder from the old one).
2. Add the new county's five crash CSVs (see Pre-Requisite Files for data retrieval info) and remove the old ones.
3. Repeat Steps 3 to 9.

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
