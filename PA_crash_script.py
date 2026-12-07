## Cassandra Lanza
## CP-6581 Programming for GIS - Final Project
## Prof. Gervais Tabopda
## Dec. 4, 2026

## This ArcPy program uses a set of input files sourced from USGS, PennDOT,
## and PASDA to analyze motor vehicle crash data in a user-specified Pennsylvania
## County between 2021 and 2025.
## After running this program, a series of road segment shapefiles are
## produced that can be used to display relative crash frequency across
## traffic volume, segment length, sinuosity, and
## speed limit transitions in county roadways. Ranked tables are also
## produced as CSVs for non-spatial data analysis.

## 8 Pre-requisite Files:
## 5 Crash Data CSV Files: CRASH_CountyName_2021.csv, CRASH_CountyName_2022.csv, CRASH_CountyName_2023.csv, CRASH_CountyName_2024.csv, CRASH_CountyName_2025.csv
## PA County Boundaries Shapefile: PaCounty2026_07_PA.shp
## PA Roadway Shapefile: RMSTRAFFIC__Traffic_Volumes_.shp
## PA Traffic Volume Shapefile: roadwayadmin_.shp

## ALL FILES SHOULD START IN SAME FOLDER (PROJECT DIRECTORY) AS ARC PROJECT

## How to Visualize in ArcGIS Pro:
## crashes.gdb will hold all feature classes generated from running this script
##
## Some helpful feature class names:
## {CountyName}_road_data - road segments: joined traffic volume and roadway data
## crash_segment_j - crash points joined to road segments
## Roads_Crash_Counts - road segments with all crash frequency metric attributes
## transition_buf_300m_counts - buffers around speed limit transitions with
##   counts for crashes w/in radius

import arcpy
import pandas as pd
from arcgis.features import GeoAccessor, GeoSeriesAccessor
from arcpy import sa
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

print("Before entering data for the rest of the script, please ensure the following files are in your project directory:")
print(" *** ArcGIS Pro Project - closed to prevent file locking")
print(" *** 5 Crash Data CSV Files: CRASH_CountyName_2021, CRASH_CountyName_2022, CRASH_CountyName_2023, CRASH_CountyName_2024, CRASH_CountyName_2025")
print(" *** PA County Boundaries Shapefile: PaCounty2026_07_PA.shp")
print(" *** PA Roadway Shapefile: RMSTRAFFIC__Traffic_Volumes_.shp")
print(" *** PA Traffic Volume Shapefile: roadwayadmin_.shp")
print("----------------------------------------------------")

answer = input("Do you have all the above files and wish to proceed? (y/n): ").strip().lower()
if answer != "y":
    print("Exiting script. Re-run with correct files.")
    sys.exit()

print("----------------------------------------------------")
print("Please enter the name of the Pennsylvania county you are examining crash data for:")
county = input("NOTE: Ensure that the county name is ALL UPPERCASE and spelled correctly (ex: ALLEGHENY, DAUPHIN)").strip().upper()


while True:
    try:
        n = int(input("Please enter the number of ranked road segments you would like tables for (ex: 5, 10, 20, etc) ").strip())
        break
    except ValueError:
        print("Please enter a whole number.")

proj_dir = os.getcwd()

gdb = os.path.join(proj_dir, "crashes.gdb")
if not arcpy.Exists(gdb):
    arcpy.management.CreateFileGDB(proj_dir, "crashes.gdb")

arcpy.env.workspace = proj_dir
arcpy.env.overwriteOutput = True

all_c = os.path.join(gdb, f"{county}_crashes")
traff_v = os.path.join(gdb, f"{county}_Traffic_Vol")
roads = os.path.join(gdb, f"{county}_Roads")
road_sj = os.path.join(gdb, f"{county}_road_data")
crash_roads = os.path.join(gdb, "crashes_seg_j")
road_cc = os.path.join(gdb, "Roads_Crash_Counts")
endpoint_fc = os.path.join(gdb, "endpoints")


tbls = [t for t in arcpy.ListTables() if t.lower().endswith(".csv")]
fcs = arcpy.ListFeatureClasses()
arcpy.conversion.FeatureClassToGeodatabase(fcs, gdb)

# display directory, geodatabase path, tables, and feature classes
def display_dir():
    print("Workspace:", arcpy.env.workspace)
    print("Geodatabase:", gdb)

    for tbl in tbls:
        print(f"Table: {tbl}")
        
    for fc in fcs:
        print(f"Feature Class: {fc}")

# Combining individual year crash tables into one comprehensive table
def combine_crashes(tables):
    crash_path = proj_dir + "/all_crashes.csv"

    if(os.path.isfile(crash_path)):
        print("File already exists")
        all_crashes = pd.read_csv(crash_path)
    else:
        print("Creating all crashes csv ...")
        dfs = []
        for table in tables:
            dfs.append(pd.read_csv(proj_dir + "/" + table))
        all_crashes = pd.concat(dfs, axis=0, ignore_index = True)
        all_crashes.to_csv(crash_path, index = False)
        
    return all_crashes

# Adding a severity flag to each crash entry
# 0 - No injury or fatality
# 1 - Injury and/ or fatality
def add_sf(all_crashes):
    print("Add a severity flag ...")
    severity_flag = []
    for index, row in all_crashes.iterrows():
        if (row['FATAL_COUNT'] > 0 or row['INJURY_COUNT'] > 0):
            severity_flag.append(1)
        else:
            severity_flag.append(0)

    all_crashes['SEVERITY_FLAG'] = severity_flag
    return all_crashes


# Convert CSV/ dataframe of crashes to feature class
def create_fc(all_crashes):
    print("Converting crash CSV to feature class ...")
    input_csv = os.path.join(proj_dir, "all_crashes.csv")
    fc_name = os.path.splitext(os.path.basename(input_csv))[0]
    output_fc = os.path.join(gdb, fc_name)

    if arcpy.Exists(output_fc):
        print(output_fc, ": Feature class exists")
    else:
        print("Feature class does not exist, creating...")
        sdf = pd.DataFrame.spatial.from_xy(
            all_crashes,
            x_column = "DEC_LONGITUDE",
            y_column = "DEC_LATITUDE",
            sr = 4326,
        )
        sdf.spatial.to_featureclass(location = output_fc)
        

# Projecting all layers to coordinate system for Pennsylvania
# NAD 1983 StatePlane Pennsylvania South
def project_fcs():
    print("Converting coordinate system ...")
    target_sr = arcpy.SpatialReference(32129)    
    
    for fc in arcpy.ListFeatureClasses():
        if fc.endswith("_PA"):
            continue
        out_fc = f"{fc}_PA"
        in_sr = arcpy.Describe(fc).spatialReference

        if arcpy.Exists(out_fc):
            print(f"{out_fc}: already exists, skipping")
            continue

        arcpy.management.Project(fc, out_fc, target_sr)
        print(f"{fc} converted to {out_fc}")
    
# Clip feature classes by county boundary
def clip_bound(county_n, boundary_fc, county_fc, fcs):
    print("Clipping feature classes by county boundary ...")
    field = arcpy.AddFieldDelimiters(county_fc, "COUNTY_NAM")
    wclause = f"{field} = '{county_n}'"
    arcpy.analysis.Select(county_fc, boundary_fc, wclause)
    
    arcpy.env.workspace = gdb
    prefix = f"{county_n}"

    # iterate through feature classes
    # GIVEN: all_crashes_PA, RMSTRAFFIC__Traffic_Volumes__PA, roadwayadmin__PA
    for fc in fcs:
        in_fc = os.path.join(gdb, fc)
        if fc.startswith(prefix):
            continue
        
        # change name to begin with County Name
        if (fc == "all_crashes_PA"):
            fc_name = f"{prefix}_crashes"
        if (fc == "RMSTRAFFIC__Traffic_Volumes__PA"):
            fc_name = f"{prefix}_Traffic_Vol"
        if (fc == "roadwayadmin__PA"):
            fc_name = f"{prefix}_Roads"
            
        out_fc = os.path.join(gdb, fc_name)
        if arcpy.Exists(out_fc):
            print(f"{out_fc}: exists, skipping")
            continue

        arcpy.analysis.Clip(in_fc, boundary_fc, out_fc)
        print(f"Clipped {fc} to {os.path.basename(out_fc)} ")


# Matching crashes to road segments
def match_crashes(county_roads, traff_vol, crashes):
    print("Joining road and traffic volume feature classes ...")

    # joining road and traffic volume feature layers
    roads_sj = os.path.join(gdb, f"{county}_road_data")
    
    arcpy.analysis.SpatialJoin(
        target_features = county_roads,
        join_features = traff_vol,
        out_feature_class = roads_sj,
        join_operation = "JOIN_ONE_TO_ONE",
        join_type = "KEEP_ALL",
        match_option = "LARGEST_OVERLAP",
        search_radius = "1 Meter"
    )

    # joining crash data to road segments
    sj_all = os.path.join(gdb, "crashes_seg_j")

    print("Joining crash data to road segments ...")

    arcpy.analysis.SpatialJoin(
        target_features = crashes,
        join_features = roads_sj,
        out_feature_class = sj_all,
        join_operation = "JOIN_ONE_TO_ONE",
        join_type = "KEEP_ALL",
        match_option = "CLOSEST_GEODESIC",
        search_radius = "30 Meters",
        distance_field_name = "Snap_Dist"
    )
  

# 
def count_crashes(crash_roads, roads_sj):
    seg_dict = dict()
    print("Counting crashes ...")


    # All years
    seg_data = {
        "Segment ID": [],
        "Route Number": [],
        "Severity Count": [], # if death or injury
        "Crash Total": [], # all recorded crash incidences
        "Traffic Volume": [],
        "Segment Length": []
    }

    # Data by year
    seg_data_yr = {
        "seg_data_2021": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [], 
            "Crash Total": [], 
            "Traffic Volume": [],
            "Segment Length": []
        }, 

        "seg_data_2022": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [],
            "Crash Total": [], 
            "Traffic Volume": [],
            "Segment Length": []
        }, 

        "seg_data_2023": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [],
            "Crash Total": [],
            "Traffic Volume": [],
            "Segment Length": []
        }, 

        "seg_data_2024": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [],
            "Crash Total": [],
            "Traffic Volume": [],
            "Segment Length": []
        }, 

        "seg_data_2025": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [],
            "Crash Total": [],
            "Traffic Volume": [],
            "Segment Length": []
        },
        
        "seg_data_2026": {
            "Segment ID": [],
            "Route Number": [],
            "Severity Count": [],
            "Crash Total": [],
            "Traffic Volume": [],
            "Segment Length": []
        }
    }

    # where crn is crash record number
    fields = ["crn", "severity_flag", "OBJECTID_1", "ST_RT_NO", "CUR_AADT", "SEG_LNGTH_"]

    with arcpy.da.SearchCursor(crash_roads, fields) as cursor:
        for row in cursor:
            crn, severity_flag, object_id, road_label, traf_vol, shp_length = row
            year = str(crn)[:4]

            # adding to all years data
            if (object_id in seg_data["Segment ID"]):
                idx = seg_data["Segment ID"].index(object_id)
                
                seg_data["Severity Count"][idx] += severity_flag
                
                seg_data["Crash Total"][idx] += 1
            else:
                seg_data["Segment ID"].append(object_id)
                
                seg_data["Route Number"].append(road_label)
                
                seg_data["Severity Count"].append(severity_flag)
                
                seg_data["Crash Total"].append(1)

                seg_data["Traffic Volume"].append(traf_vol)

                seg_data["Segment Length"].append(shp_length)

            # adding to year-specific data
            if (object_id in seg_data_yr["seg_data_" + year]["Segment ID"]):
                idx_yr = seg_data_yr["seg_data_" + year]["Segment ID"].index(object_id)
                
                seg_data_yr["seg_data_" + year]["Severity Count"][idx_yr] += severity_flag
                
                seg_data_yr["seg_data_" + year]["Crash Total"][idx_yr] += 1
            else:
                seg_data_yr["seg_data_" + year]["Segment ID"].append(object_id)
                
                seg_data_yr["seg_data_" + year]["Route Number"].append(road_label)
                
                seg_data_yr["seg_data_" + year]["Severity Count"].append(severity_flag)
                
                seg_data_yr["seg_data_" + year]["Crash Total"].append(1)

                seg_data_yr["seg_data_" + year]["Traffic Volume"].append(traf_vol)

                seg_data_yr["seg_data_" + year]["Segment Length"].append(traf_vol)
                
    df = pd.DataFrame(seg_data)
    df.set_index("Segment ID")
    
    print("Calculating crash frequency metrics ...")
    
    # Calculating AADT, Crashes per AADT, Crashes per Million Vehicles, Exposure
    aadt = df["Traffic Volume"].replace(0, np.nan) 
    length = df["Segment Length"].replace(0, np.nan)
    df["crash_per_aadt"] = df["Crash Total"] / aadt
    df["severe_prop"] = df["Severity Count"] / df["Crash Total"]
    df["crash_per_mill_veh"] = df["Crash Total"] / (aadt * 365 * 5) * 1000000
    df["exposure"] = df["Crash Total"] / (aadt * length * 365 * 5) * 1000000 
    print(df)

    new_seg = os.path.join(gdb, "Roads_Crash_Counts")
    arcpy.management.CopyFeatures(roads_sj, new_seg)

    for name, ftype in [("CRASH_TOT", "LONG"), ("SEV_CNT", "LONG"),
                        ("PER_AADT", "DOUBLE"), ("SEV_PROP", "DOUBLE"),
                        ("MIL_VEH", "DOUBLE"), ("EXPOSURE", "DOUBLE")]:
        arcpy.management.AddField(new_seg, name, ftype)

    lookup = df.set_index('Segment ID').to_dict(orient='index')

    with arcpy.da.UpdateCursor(new_seg, ["OBJECTID", "CRASH_TOT", "SEV_CNT",
                                          "PER_AADT", "SEV_PROP", "MIL_VEH",
                                          "EXPOSURE"]) as cursor:
        for row in cursor:
            crash_rec = lookup.get(row[0])
            # no data for no crash record
            # -1 for no data
            if crash_rec is None: 
                row[1], row[2] = 0, 0 
                row[3:] = [-1] * 4
            else:
                # check for NA/ Null values
                def clean(x):
                    return -1 if pd.isna(x) else x
                row[1] = crash_rec["Crash Total"]
                row[2] = crash_rec["Severity Count"]
                row[3] = clean(crash_rec["crash_per_aadt"])
                row[4] = clean(crash_rec["severe_prop"])
                row[5] = clean(crash_rec["crash_per_mill_veh"])
                row[6] = clean(crash_rec["exposure"])
            cursor.updateRow(row)


# Finding points where road segments intersect and/or transition speed limits
def speed_transitions(seg_fc, endpoint_fc):

    print("Finding speed limit transitions ...")

    # getting endpoints of segments
    arcpy.management.FeatureVerticesToPoints(
        seg_fc,
        endpoint_fc,
        point_location="BOTH_ENDS"
    )

    # finding speed limits
    seg_speed = {}
    with arcpy.da.SearchCursor(seg_fc, ["TARGET_FID", "SPEED_LIMI"]) as cursor:
        for seg_id, mph in cursor:
            seg_speed[seg_id] = mph

    del cursor

    # finding speed limit transitions
    transitions = {}
    with arcpy.da.SearchCursor(endpoint_fc, ["ORIG_FID", "SHAPE@XY"]) as cursor:
        for orig_fid, (x, y) in cursor:
            key = (round(x, 2), round(y, 2))
            transitions.setdefault(key, set()).add(orig_fid)

    del cursor

    # new feature class of transition points
    transition_fc = os.path.join(gdb, "transition_points")
    arcpy.management.CreateFeatureclass(gdb, "transition_points", "POINT", spatial_reference = 32129)
    for name, ftype in [("SEG_COUNT",  "SHORT"), ("MIN_SPEED",  "SHORT"),
                        ("MAX_SPEED",  "SHORT"), ("SPEED_DIFF", "SHORT"),
                        ("SPEEDS", "TEXT")]:
        arcpy.management.AddField(transition_fc, name, ftype)

    # adding fields to transition feature class  
    fields = ["SHAPE@XY", "SEG_COUNT", "MIN_SPEED", "MAX_SPEED", "SPEED_DIFF", "SPEEDS"]
    with arcpy.da.InsertCursor(transition_fc, fields) as cursor:
        for (x, y), seg_ids in transitions.items():
            # dead ends
            if len(seg_ids) < 2:
                continue
            
            speeds = [seg_speed[i] for i in seg_ids if seg_speed[i] is not None]
            # speeds the same
            if len(set(speeds)) < 2:
                continue

            cursor.insertRow([(x, y), len(seg_ids), min(speeds), max(speeds), max(speeds) - min(speeds), "/".join(str(s) for s in sorted(set(speeds))),])
            
    print("Counting crashes w/in speed transition buffer ...")
    # buffer around transition point
    buf_fc = os.path.join(gdb, "transition_buf_300m")
    arcpy.analysis.Buffer(transition_fc, buf_fc, "300 Meters")

    # count crashes w/in each buffer
    buf_counts = os.path.join(gdb, "transition_buf_300m_counts")
    arcpy.analysis.SummarizeWithin(
        in_polygons = buf_fc,
        in_sum_features = crash_roads,
        out_feature_class = buf_counts,
        keep_all_polygons = "KEEP_ALL",
        sum_shape = "ADD_SHAPE_SUM"
    )


# Calculate sinuosity (ratio measuring how much a path deviates/ curves compared to straight-line path)
def sinuosity(seg_fc):
    print("Calculating sinuosity ...")
    
    if "SINUOSITY" not in [f.name for f in arcpy.ListFields(seg_fc)]:
        arcpy.management.AddField(seg_fc, "SINUOSITY", "DOUBLE")

    min_line = 0.01   # prevent division by zero

    with arcpy.da.UpdateCursor(seg_fc, ["SHAPE@", "SINUOSITY"]) as cursor:
        for row in cursor:
            shp = row[0]
            
            sinuosity = None
            if shp is not None and shp.length > 0:
                p0, p1 = shp.firstPoint, shp.lastPoint
                dist = math.hypot(p1.X - p0.X, p1.Y - p0.Y)
                if dist > min_line:
                    sinuosity = shp.length / dist
            cursor.updateRow([shp, sinuosity])


# exporting CSV files for top N segments for:
# Total Raw Crash Frequency
# Average Annual Daily Traffic (AADT)
# Proportion of Crashes with Severity Flag
# Number of Severe Crashes
# Crashes per AADT
# Crashes per Million Vehicles
# Exposure (normalizing frequency by traffic AND segment length)
# Sinuosity (curvature)
#
# Combined Table:
# All Metrics ranked by Exposure
# All Metrics ranked by Exposure (excluding crash number under 3)
def create_tables(top_n):
    print("Creating tables ...")
    
    seg_fc = os.path.join(gdb, "Roads_Crash_Counts")
    out_dir = os.path.join(proj_dir, "tables")
    os.makedirs(out_dir, exist_ok=True)

    rows = []
    fields = ["TARGET_FID", "ST_RT_NO", "CUR_AADT", "SEG_LNGTH_", "SPEED_LIMI",
              "CRASH_TOT", "SEV_CNT", "PER_AADT", "SEV_PROP", "MIL_VEH",
              "EXPOSURE", "SINUOSITY"]
    with arcpy.da.SearchCursor(seg_fc, fields) as cursor:
        for row in cursor:
            rows.append(row)

    df = pd.DataFrame(rows, columns=[
        "Segment ID", "Route", "AADT", "Segment Length", "Speed Limit",
        "Crash Total", "Severe Crashes", "Crashes per AADT", "Severity Proportion",
        "Crashes per Million Veh", "Exposure", "Sinuosity"])

    print(df.head(10))

    rankings = [
        ("Crash Total", "top_raw_crashes.csv", False),
        ("AADT", "top_aadt.csv", False),
        ("Severity Proportion", "top_severity_proportion.csv", True),
        ("Severe Crashes", "top_severe_crashes.csv", False),
        ("Crashes per AADT", "top_crashes_per_aadt.csv", True),
        ("Crashes per Million Veh", "top_crashes_per_mill_veh.csv", True),
        ("Exposure", "top_exposure.csv", True),
        ("Sinuosity", "top_sinuosity.csv", False)
    ]

    for col, fname, drop_neg in rankings:
        # checking for NAs
        valid = df[df[col].notna()]
        if drop_neg:
            valid = valid[valid[col] >= 0]
            
        top = valid.sort_values(col, ascending = False).head(top_n)
        top = top[["Segment ID", "Route", col]]
        top.to_csv(os.path.join(out_dir, fname), index = False)

    combined_cols = ["Segment ID", "Route", "Exposure", "Crash Total", "Severe Crashes",
                     "Severity Proportion", "AADT", "Crashes per AADT",
                     "Crashes per Million Veh", "Sinuosity", "Segment Length", "Speed Limit"]
    combined = (df[df["Exposure"] >= 0]
                .sort_values("Exposure", ascending = False)
                .head(top_n)[combined_cols])
    combined.to_csv(os.path.join(out_dir, "top_exposure_combined.csv"), index = False)
    print(combined)

    combined_min3 = (df[(df["Exposure"] >= 0) & (df["Crash Total"] >= 3)]
                 .sort_values("Exposure", ascending = False)
                 .head(top_n)[combined_cols])
    combined_min3.to_csv(os.path.join(out_dir, "top_exposure_combined_min3_crashes.csv"), index = False)
    print(combined_min3)
    

display_dir()

if not arcpy.Exists(os.path.join(gdb, "all_crashes")):
    create_fc(add_sf(combine_crashes(tbls))) # nested functions for combining crash data

if not arcpy.Exists(os.path.join(gdb, "all_crashes_PA")):
    arcpy.env.workspace = gdb # set to gdb for saving projected version
    project_fcs()
    
if not arcpy.Exists(os.path.join(gdb, f"{county}_Roads")):          
    ## new fc for single county
    ## clip roads and traffic volume feature classes by county boundary
    bfc = os.path.join(gdb, county)
    cfc = os.path.join(gdb, "PaCounty2026_07_PA")
    fcs_toclip = ["all_crashes_PA", "RMSTRAFFIC__Traffic_Volumes__PA", "roadwayadmin__PA"]
    clip_bound(county, bfc, cfc, fcs_toclip)


if not arcpy.Exists(os.path.join(gdb, "crashes_seg_j")):
    match_crashes(roads, traff_v, all_c)

if not arcpy.Exists(os.path.join(gdb, "Roads_Crash_Counts")):
    count_crashes(crash_roads, road_sj)
    sinuosity(road_cc)

if not arcpy.Exists(os.path.join(gdb, "transition_buf_300m_counts")):
    speed_transitions(road_sj, endpoint_fc)

create_tables(n)



