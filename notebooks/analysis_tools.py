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
    # Check if station msl json file exists
    station_msl_data_path = Path("../", "data", "monthly_mean", f"{station_id}_msl.json")
    if station_msl_data_path.exists():
        # Open station msl json file and read into DataFrame
        with open(station_msl_data_path, "r") as file:
            json_data = json.load(file)
        msl_data_df = pd.DataFrame(json_data["data"])

        # Convert string fields to float and int
        msl_data_df["MSL"] = pd.to_numeric(msl_data_df["MSL"], errors='coerce')
        msl_data_df["year"] = msl_data_df["year"].astype(int)
        msl_data_df["month"] = msl_data_df["month"].astype(int)
        # Return data frame 
        return msl_data_df

    # Request data for as long as possible, 200 years
    start_year = 1836
    end_year = 2026
    month = 10
    month = f"{month:02d}"
    day = 1
    day = f"{day:02d}"

    # Format start date, end date, and station id for msl url
    start_date = f"{start_year}{month}{day}" 
    end_date = f"{end_year}{month}{day}"
    msl_url = f"https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date={start_date}&end_date={end_date}&station={station_id}&product=monthly_mean&datum=STND&time_zone=gmt&units=english&format=json"
    # Get json response from noaa database
    urlResponse = requests.get(msl_url)
    content = urlResponse.json()

    # Check if there was an error when requesting the json data
    if "error" in content:
        raise ValueError("Invalid station ID inputted") 

    # Write json file to disk
    with open(station_msl_data_path, "w") as f:
        json.dump(content, f, indent=4 )

    # Parse json and convert to DataFrame
    msl_data = content["data"]
    msl_data_df = pd.DataFrame(msl_data)

    # Convert string fields to float and int
    msl_data_df["MSL"] = pd.to_numeric(msl_data_df["MSL"], errors='coerce')
    msl_data_df["year"] = msl_data_df["year"].astype(int)
    msl_data_df["month"] = msl_data_df["month"].astype(int)
    # Return data frame
    return msl_data_df

def plot_data_on_contiguous_usa(lats, lons, values, title, color_bar_title, colormap='RdBu_r'):
    """Plot positive and negative values on contiguous US.
    
    Creates matplotlib figure and draws US features. Creates a positive and negative mask for
    positive and negative values. Plots values at corresponding lat lon on US map.
    Displays plot and saves figure to disk. 

    Args:
        lats: latitude values to be used.
        lons: longitude values to be used.
        values: values which are being displayed and contextualized with the color bar.
        title: figure title.
        color_bar_title: title for color bar.
        colormap: colormap to be used with figure.
    """

    # Define the US-centered projection
    proj = ccrs.AlbersEqualArea(
        central_longitude=-96, 
        central_latitude=39, 
        standard_parallels=(29.5, 45.5)
    )

    # Create figure and axis for plot
    fig, ax = plt.subplots(figsize=(10, 6), subplot_kw={'projection': proj})

    # Zoom to the contiguous US: [lon_min, lon_max, lat_min, lat_max]
    ax.set_extent([-125, -66.5, 24, 50], crs=ccrs.PlateCarree())

    # Add map features
    ax.add_feature(cfeature.STATES, linewidth=0.5, edgecolor='gray')

    # Create positive and negative masks based on values
    positive_mask = values >= 0
    negative_mask = values < 0

    # Create norm to map colorbar to values
    norm = mcolors.CenteredNorm(vcenter=0)

    # Plot data points. Positive data points have a plus, while negative have a minus. 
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

    # Create colorbar to contextualize values
    fig.colorbar(scatter, ax=ax, label=color_bar_title) 
    # Add title
    plt.title(title)
    # Create file path and save figure to disk
    file_name = title.replace(" ", "_") + ".png"
    file_path = Path("../", "figures", file_name)
    plt.savefig(file_path)
    # Display figure
    plt.show()



def plot_sea_level_change(start_year, end_year, n_year_average, data_frame, verbose=False):
    """Plot sea level change over time from start to end year across contiguous US.

    Filters for stations with data from start to end year. Compares the difference in mean
    sea level from start to end year. Creates an n_year_average by averaging n years. Plots data
    on contiguous US.

    Args:
        start_year: starting year for plot.
        end_year: ending year for plot.
        n_year_average: number of years to average for.
        data_frame: data frame containing station data
        verbose: flag to enable/disable debugging print statements.
    """

    # Format months for filtering data
    month = 10
    month = f"{month:02d}"
    day = 1
    day = f"{day:02d}"

    # Filter stations to create dataframe only with stations established before the start date
    # The initial filtering is done by years established but further filtering is needed to ensure data exists.
    stations_filtered = data_frame[data_frame['years_established'] >= (end_year - start_year)]

    # Create arrays for storing start and end date data
    start_year_msl_arr = []
    start_year_n_average_msl_arr = []
    end_year_msl_arr = []
    end_year_n_average_msl_arr = []

    # Create array of valid station ids
    valid_data_station_ids = []

    print("Gathering data") 
    # Iterate through dataframe and check for valid stations which contain data from start and end years.
    for row in stations_filtered.itertuples():
        # Get mean sea level dataframe from function
        msl_data_df = get_station_msl_data_frame(row.id)

        if verbose:
            print(row.name, row.id)

        # Get n year average MSL for start and end dates

        # Check if n_year_average is actually in data we request
        # Check for starting n_year_average
        start_series = msl_data_df.loc[(msl_data_df['year'].between(start_year,start_year + n_year_average - 1))  & (msl_data_df['month'] == int(month)), 'MSL']
        if len(start_series) != n_year_average:
            if verbose:
                print(f"Station {row.name},{row.id} does not have the valid start data")
                print(f"start series:{start_series}")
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

    # Convert arrays to NumPy arrays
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

    
    # Extract latitude, longitude and mean sea level difference data
    lats = stations_filtered.loc[stations_filtered["id"].isin(valid_data_station_ids)]["lat"]
    lons = stations_filtered.loc[stations_filtered["id"].isin(valid_data_station_ids)]["lng"]
    sea_level_diff_single = end_year_msl_arr - start_year_msl_arr
    sea_level_diff_arr = end_year_n_average_msl_arr - start_year_n_average_msl_arr
    if verbose:
        print(sea_level_diff_arr)
    print("Plotting data")
    # Call function to plot data
    plot_data_on_contiguous_usa(lats, lons, sea_level_diff_arr, f"Sea Level Difference {n_year_average} Year Average {start_year} to {end_year}", "Difference in Feet")


def convert_to_datetime(df):
    """Converts a dataframe from year,month to datetime.
    
    Converts year,month to pandas series.
    
    Args:
        df: dataframe with year,month columns to be converted. 
    Returns:
        pandas series with datetime data
    """
    # Extract date time values and return series
    return pd.to_datetime(df[["year", "month"]].assign(day=1))


def plot_station_msl_over_time(station_id, all_station_dataframe, start_year=-1, end_year=-1):
    """Plot the change in mean sea level over time from start to end year for given station.

    Extract station mean sea level dataframe. Creates datetime field. 
    Filters for mean sea level data from start to end year and plots data. 

    Args:
        station_id: id of station which mean sea level is being plotted
        all_station_dataframe: DataFrame which contains general information about all stations
        start_year: starting year for data analysis. Defaults to -1 which gives first available year.
        end_year: ending year for data analysis. Defaults to -1 which gives last available year.
    """
    
    # Get station mean sea level dataframe from function
    station_msl_df = get_station_msl_data_frame(station_id)

    # Create new date column by converting year,month to datetime
    station_msl_df["date"] = convert_to_datetime(station_msl_df)
    # Create rolling average to reduce spikes and smooth out data
    station_msl_df["MSL_rolling"] = (
        station_msl_df["MSL"].rolling(window=12, center=True).mean()
    )

    # Find station name and state
    station_name = all_station_dataframe.loc[all_station_dataframe["id"] == station_id, "name"].item()
    station_state = all_station_dataframe.loc[all_station_dataframe["id"] == station_id, "state"].item()
    # Find start and end year by getting first and last available data
    if start_year == -1:
        start_year = station_msl_df["year"].iloc[0]
    if end_year == -1:
        end_year = station_msl_df["year"].iloc[-1]

    # Mask rows which are between the start and end years.
    time_mask = station_msl_df["year"].between(start_year, end_year)


    # Create figure and axis for plot
    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot the raw monthly sea level data from start to end year with time_mask
    ax.plot(
    station_msl_df["date"][time_mask], station_msl_df["MSL"][time_mask],
    alpha=0.5, label="Monthly Mean Sea Level"
    )

    # Plot the 12 month rolling average form start to end year with time mask
    ax.plot(
        station_msl_df["date"][time_mask], station_msl_df["MSL_rolling"][time_mask],
        label="12-Month Rolling Average"
    )

    # Set x and y label
    ax.set_xlabel("Year")
    ax.set_ylabel("Mean Sea Level (Feet)")
    # Add legend to graph
    ax.legend()
    # Add grid to allow for easier interpretation
    ax.grid(alpha=0.3)
    # Create title and save figure to disk
    plt.title(f"Mean Sea Level at {station_id} {station_name}, {station_state} from {start_year} to {end_year}")
    plt.savefig(f"../figures/{station_id}_msl_{start_year}_{end_year}.png")
    # Show figure
    plt.show()

def calculate_anomaly(value, baseline):
    """Calculate the difference between a value and the baseline.

    Subtracts baseline from value to get difference.

    Args:
        value: value to be used. 
        baseline: baseline value to be used.
    Returns:
        difference between value and baseline
    """
    # Return difference
    return value - baseline

def feet_to_meters(value):
    """Convert feet to meters for unit conversion.
    
    Multiply feet by 0.3048 to get meters.
    
    Args: 
        value: value to be converted from feet to meters.
    Returns:
        converted value in meters.
    """
    return value * 0.3048
