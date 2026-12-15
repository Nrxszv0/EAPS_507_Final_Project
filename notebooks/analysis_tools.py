"Functions for assisting in data analysis for sea level data."
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import datetime as dt
import json
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
import requests
import time

def get_station_msl_data_frame(station_id: str):
    """Get the mean sea level data frame for a given station id.

    Checks if the json file containing the MSL information exists already.
    If it exists, the file is read into a dataframe and then applies
    formatting to convert data from strings. The MSL dataframe is returned.
    If the file does not exist, the json is fetched from the NOAA database and
    stored on disk. The dataframe is similarly read in from JSON, formatted, 
    and returned.

    Args:
        station_id: The id of the station being used for mean sea level.
    Returns:
        msl_data_df: DataFrame containing the mean sea level for the station
    """
    station_msl_data_path = Path("../", "data", "monthly_mean", f"{station_id}_msl.json")
    if station_msl_data_path.exists():
        with open(station_msl_data_path, "r") as file:
            json_data = json.load(file)
        msl_data_df = pd.DataFrame(json_data["data"])

        # Convert string fields to float and int
        msl_data_df["MSL"] = pd.to_numeric(msl_data_df["MSL"], errors='coerce')
        msl_data_df["year"] = msl_data_df["year"].astype(int)
        msl_data_df["month"] = msl_data_df["month"].astype(int)
        return msl_data_df
    # Request data for as long as possible, 200 years
    start_year = 1836
    end_year = 2026
    month = 10
    month = f"{month:02d}"
    day = 1
    day = f"{day:02d}"

    start_date = f"{start_year}{month}{day}" 
    end_date = f"{end_year}{month}{day}"
    msl_url = f"https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date={start_date}&end_date={end_date}&station={station_id}&product=monthly_mean&datum=STND&time_zone=gmt&units=english&format=json"
    # Get json response from noaa database
    urlResponse = requests.get(msl_url)
    content = urlResponse.json()

    if "error" in content:
        raise ValueError("Invalid station ID inputted") 

    with open(station_msl_data_path, "w") as f:
        json.dump(content, f, indent=4 )

    # Parse json and convert to DataFrame
    msl_data = content["data"]
    msl_data_df = pd.DataFrame(msl_data)

    # Convert string fields to float and int
    msl_data_df["MSL"] = pd.to_numeric(msl_data_df["MSL"], errors='coerce')
    msl_data_df["year"] = msl_data_df["year"].astype(int)
    msl_data_df["month"] = msl_data_df["month"].astype(int)
    return msl_data_df

def plot_data_on_continental_usa(lats, lons, values, title, color_bar_title, colormap='RdBu_r'):
    # Define the US-centered projection
    proj = ccrs.AlbersEqualArea(
        central_longitude=-96, 
        central_latitude=39, 
        standard_parallels=(29.5, 45.5)
    )

    fig, ax = plt.subplots(figsize=(10, 6), subplot_kw={'projection': proj})

    # Zoom to the contiguous US: [lon_min, lon_max, lat_min, lat_max]
    ax.set_extent([-125, -66.5, 24, 50], crs=ccrs.PlateCarree())

    # Add map features
    ax.add_feature(cfeature.STATES, linewidth=0.5, edgecolor='gray')
    # ax.add_feature(cfeature.BORDERS, linewidth=1)
    # ax.coastlines()

    positive_mask = values >= 0
    negative_mask = values < 0

    # norm = mcolors.TwoSlopeNorm(vmin=values.min(), vcenter=0, vmax=values.max())
    norm = mcolors.CenteredNorm(vcenter=0)


    # Plot data points
    scatter = ax.scatter(
        lons[positive_mask],
        lats[positive_mask],
        c=values[positive_mask],
        cmap=colormap,
        norm=norm,
        s=15,
        zorder=5,
        marker="+",
        transform=ccrs.PlateCarree(),
    )
    scatter = ax.scatter(
        lons[negative_mask],
        lats[negative_mask],
        c=values[negative_mask],
        cmap=colormap,
        norm=norm,
        s=15,
        zorder=5,
        marker="_",
        transform=ccrs.PlateCarree(),
    )

    fig.colorbar(scatter, ax=ax, label=color_bar_title)  # Optional colorbar
    plt.title(title)
    file_name = title.replace(" ", "_") + ".png"
    file_path = Path("../", "figures", file_name)
    plt.savefig(file_path)
    plt.show()



def plot_sea_level_change(start_year, end_year, n_year_average, data_frame, verbose=False):

    month = 10
    month = f"{month:02d}"
    day = 1
    day = f"{day:02d}"

    # Filter stations to create dataframe only with stations established before the start date
    # Filter df by established date year
    # Initial filtering by start year. Need further filtering to ensure data exists
    stations_filtered = data_frame[data_frame['years_established'] >= (end_year - start_year)]
    # start_year < requested_start_year

    # Create arrays for storing start and end date data
    start_year_msl_arr = []
    start_year_n_average_msl_arr = []
    end_year_msl_arr = []
    end_year_n_average_msl_arr = []

    valid_data_station_ids = []

    print("Gathering data") 
    for row in stations_filtered.itertuples():
        msl_data_df = get_station_msl_data_frame(row.id)



        if verbose:
            print(row.name, row.id)

        # Get n year average MSL for start and end dates

        # Check if n_year_average is actually in data we request
        start_series = msl_data_df.loc[(msl_data_df['year'].between(start_year,start_year + n_year_average - 1))  & (msl_data_df['month'] == int(month)), 'MSL']
        if len(start_series) != n_year_average:
            if verbose:
                print(f"Station {row.name},{row.id} does not have the valid start data")
                print(f"start series:{start_series}")
            # print(msl_data_df.head(5))
            continue
        curr_start_year_n_average_msl = start_series.mean()

        # Check if MSL dataframe has valid end years
        end_series = msl_data_df.loc[(msl_data_df['year'].between(end_year - n_year_average + 1,end_year))  & (msl_data_df['month'] == int(month)), 'MSL']
        if len(end_series) != n_year_average:
            if verbose:
                print(f"Station {row.name},{row.id} does not have the valid end data")
                print(f"end series:{end_series}")
            continue
        curr_end_year_n_average_msl = end_series.mean()

        # Get start and end year MSL data. If the dataframe had valid average data, it should have valid single data
        curr_start_year_msl = msl_data_df.loc[(msl_data_df['year'] == start_year)  & (msl_data_df['month'] == int(month)), 'MSL'].item()
        curr_end_year_msl = msl_data_df.loc[(msl_data_df['year'] == end_year)  & (msl_data_df['month'] == int(month)), 'MSL'].item()

        # Append current msl data to respective arrays
        start_year_msl_arr.append(curr_start_year_msl)
        end_year_msl_arr.append(curr_end_year_msl)
        start_year_n_average_msl_arr.append(curr_start_year_n_average_msl) 
        end_year_n_average_msl_arr.append(curr_end_year_n_average_msl) 

        # Append station id to valid ids
        valid_data_station_ids.append(row.id)

        # Prevent requesting too much data too quickly from database
        # time.sleep(0.1)

        # print(curr_start_year_msl)
        # print(curr_end_year_msl)
    start_year_msl_arr = np.array(start_year_msl_arr)
    end_year_msl_arr = np.array(end_year_msl_arr)
    start_year_n_average_msl_arr = np.array(start_year_n_average_msl_arr)
    end_year_n_average_msl_arr = np.array(end_year_n_average_msl_arr)
    if verbose:
        print(start_year_msl_arr)   
        print(end_year_msl_arr)    
        print(start_year_n_average_msl_arr)    
        print(end_year_n_average_msl_arr)    
        print(valid_data_station_ids)

    
    # Plot data
    lats = stations_filtered.loc[stations_filtered["id"].isin(valid_data_station_ids)]["lat"]
    lons = stations_filtered.loc[stations_filtered["id"].isin(valid_data_station_ids)]["lng"]
    sea_level_diff_single = end_year_msl_arr - start_year_msl_arr
    sea_level_diff_arr = end_year_n_average_msl_arr - start_year_n_average_msl_arr
    if verbose:
        print(sea_level_diff_arr)
    print("Plotting data")
    plot_data_on_continental_usa(lats, lons, sea_level_diff_arr, f"Sea Level Difference {n_year_average} Year Average {start_year} to {end_year}", "Difference in Feet")


def convert_to_datetime(df):
    return pd.to_datetime(df[["year", "month"]].assign(day=1))


def plot_station_msl_over_time(station_id, all_station_dataframe, start_year=-1, end_year=-1):
    station_msl_df = get_station_msl_data_frame(station_id)

    station_msl_df["date"] = convert_to_datetime(station_msl_df)
    station_msl_df["MSL_rolling"] = (
        station_msl_df["MSL"].rolling(window=12, center=True).mean()
    )

    station_name = all_station_dataframe.loc[all_station_dataframe["id"] == station_id, "name"].item()
    station_state = all_station_dataframe.loc[all_station_dataframe["id"] == station_id, "state"].item()
    if start_year == -1:
        start_year = station_msl_df["year"].iloc[0]
    if end_year == -1:
        end_year = station_msl_df["year"].iloc[-1]

    time_mask = station_msl_df["year"].between(start_year, end_year)


    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
    station_msl_df["date"][time_mask], station_msl_df["MSL"][time_mask],
    alpha=0.5, label="Monthly Mean Sea Level"
    )

    ax.plot(
        station_msl_df["date"][time_mask], station_msl_df["MSL_rolling"][time_mask],
        label="12-Month Rolling Average"
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Mean Sea Level (Feet)")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.title(f"Mean Sea Level at {station_id} {station_name}, {station_state} from {start_year} to {end_year}")
    plt.savefig(f"../figures/{station_id}_msl_{start_year}_{end_year}.png")
    plt.show()

def calculate_anomaly(value, baseline):
    return value - baseline

def feet_to_meters(value):
    return value * 0.3048
