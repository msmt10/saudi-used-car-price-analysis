# Saudi Used Car Price Analysis

## Project Overview

An exploratory data analysis of the Saudi used car market,
investigating which vehicle attributes are associated with
asking prices, using Python, statistical analysis, and data
visualization.

## Research Questions

### Main Question
- Which listing attribute is most strongly associated with a used car's asking price?

### Secondary Questions
- How do asking prices for similar cars differ across Saudi regions?
- How much more do Semi Full and Full trims ask than Standard for similar cars?


## Key Findings

- **Main question:** Engine size was the single attribute most strongly associated with asking price. Age and mileage together had an even stronger link. The full model explained about 73% of the differences in log price.
- **Regions:** After matching on make, model, year and mileage, typical prices differed little from Riyadh (0% to 1.4%).
- **Trims:** For similar cars, Full typically asked about 17% more than Standard, and Semi Full about 4% more.

These are associations in 2021 asking prices, not causes or final sale prices.


## Project Objectives

- Clean and preprocess real-world automotive data.
- Perform exploratory data analysis (EDA).
- Identify relationships between vehicle features and prices.
- Apply statistical analysis and regression techniques.
- Communicate findings through data visualizations.

## Data

This project uses the [Saudi Arabia Used Cars Dataset](https://www.kaggle.com/datasets/turkibintalib/saudi-arabia-used-cars-dataset)
by Turki Bintaleb on Kaggle. It contains car listings collected
from Syarah in 2021, so prices are asking prices, not final sale prices.

The data is not included in this repository.

## How to Run

1. Download `UsedCarsSA_Unclean_EN.csv` from the Kaggle page above.
2. Put it in the same folder as `Analysis.ipynb` and `analysis_tasks.py`.
3. Install the libraries: `pip install pandas numpy matplotlib seaborn jupyter`
4. Open `Analysis.ipynb` and run all cells.

## Project Files

- `Analysis.ipynb`: the analysis, charts, and conclusions.
- `analysis_tasks.py`: the functions and classes used by the notebook.

## Tools & Technologies

- Python
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Jupyter Notebook

## Project Status

Complete.

- [x] Data cleaning
- [x] Region comparison
- [x] Trim comparison
- [x] Region check against Riyadh
- [x] Correlation heatmap
- [x] Regression for the main question
