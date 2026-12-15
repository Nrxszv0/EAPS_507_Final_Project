# EAPS 507 Final Project
This project explores how the coastal sea level changed around the United States over the past 100 years. It uses data from the National Oceanic and Atmospheric Administration's Center for Operational Oceanographic Products and Services (NOAA's CO-OPS). It contains accurate and reliable information on tides, water level, currents, and other coastal oceanographic and meteorological information. 

Repository Layout
* **`notebooks/final_analysis.ipynb` notebook containing all analysis. Simply run all cells in the notebook**
* `notebooks/analysis_tools.py` python file containing helper functions for analysis
* `notebooks/test_analysis_tools.ipynb` python file containing test functions for analysis functions
* `environment.yml` conda environment file. Run these commands to create the environment. 
```bash
conda env create -f environment.yml
conda activate eaps_507_project
```
* `data/` contains json files from database
* `figures/` contains the figures generated from the analysis notebook
