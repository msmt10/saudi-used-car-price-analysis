from pathlib import Path
import pandas as pd
import numpy as np

def load_data(filename):
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(
            f"Could not find {path.name}. Put the CSV in the notebook's working directory."
        )

    cars = pd.read_csv(path)

    required_columns = {
        "Price", "Make", "Type", "Year", "Mileage", "Region",
        "Options", "Engine_Size", "Gear_Type", "Origin",
    }
    missing_columns = required_columns - set(cars.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing_columns))}")

    return cars

def clean_data(cars):
    cars = cars.copy()

    for column in ["Year", "Mileage", "Engine_Size"]:
        original = cars[column]
        numeric = pd.to_numeric(original, errors="coerce")

        invalid = original.notna() & numeric.isna()
        infinite = numeric.isin([float("inf"), float("-inf")])

        if (invalid | infinite).any():
            count = int((invalid | infinite).sum())
            raise ValueError(f"'{column}' contains {count} invalid numeric value(s).")

        if column in {"Year", "Mileage"} and numeric.isna().any():
            raise ValueError(f"'{column}' contains missing values.")

        cars[column] = numeric

    removal_counts = {}

    cars["Price"] = pd.to_numeric(cars["Price"], errors="coerce")

    for column in ["Gear_Type", "Make", "Options", "Type"]:
        cars[column] = cars[column].str.strip()

    missing_price = cars["Price"].isna()
    removal_counts["Missing or non-numeric prices"] = int(missing_price.sum())
    cars = cars.loc[~missing_price]

    low_price = cars["Price"] < 10_000
    removal_counts["Prices below 10,000 SAR"] = int(low_price.sum())
    cars = cars.loc[~low_price]

    duplicate = cars.duplicated()
    removal_counts["Duplicate listings"] = int(duplicate.sum())
    cars = cars.loc[~duplicate].copy()

    high_mileage = cars["Mileage"] > 1_000_000
    removal_counts["Mileage above 1,000,000 km"] = int(high_mileage.sum())
    cars = cars.loc[~high_mileage].copy()

    cars["Engine_Size_Flag"] = (
        (cars["Engine_Size"] < 1.2) | (cars["Engine_Size"] > 7)
    )

    cars["Low_Mileage_Flag"] = (
        (cars["Mileage"] < 1_000) & (cars["Year"] <= 2016)
    )

    if cars.empty:
        raise ValueError("No listings remain after cleaning.")

    return cars, removal_counts

def group_regions(cars):
    cars = cars.copy()

    major_locations = {"Riyadh", "Jeddah", "Dammam"}
    cars["Region_Group"] = cars["Region"].where(cars["Region"].isin(major_locations),"Other",)
    
    return cars

class AnalysisTask:
    def __init__(self, title):
        self.title = title

    def describe(self):
        return self.title

    def run(self, data):
        raise NotImplementedError("Subclasses must implement run().")


class RegionComparison(AnalysisTask):
    def __init__(self):
        super().__init__("Regional asking-price comparison")

    def matched_listings(self, data):
        match_columns = ["Make", "Type", "Year"]
        usable = data.dropna(subset=["Region_Group", "Price_Ratio"])

        region_count = usable.groupby(match_columns)["Region_Group"].transform("nunique")
        matched = usable.loc[region_count >= 2]

        if matched.empty:
            raise ValueError("Q1 found no make-model-year group with usable listings ""in at least two location groups.")

        return matched

    def run(self, data):
        regional_cars = self.matched_listings(data)

        summary = regional_cars.groupby("Region_Group")["Price_Ratio"].agg(
            Median_Price_Ratio="median",
            Listings="size",
        )
        summary["Percent_From_Matched_Median"] = (
            summary["Median_Price_Ratio"] - 1
        ) * 100

        return summary

class TrimComparison(AnalysisTask):
    def __init__(self):
        super().__init__("Trim asking-price comparison")

    def matched_prices(self, data):
        data = data.copy()
        bands = [0, 50_000, 100_000, 150_000, 200_000, 300_000, 1_000_000]
        data["Mileage_Band"] = pd.cut(
            data["Mileage"], bins=bands, include_lowest=True
        )

        band_prices = (
            data
            .groupby(["Make", "Type", "Year", "Mileage_Band", "Options"], observed=True)["Price"]
            .median()
            .unstack()
        )

        has_standard = band_prices["Standard"].notna()
        has_higher = band_prices["Full"].notna() | band_prices["Semi Full"].notna()

        return band_prices[has_standard & has_higher]

    def run(self, data):
        matched = self.matched_prices(data)

        full_gap = ((matched["Full"] - matched["Standard"]) / matched["Standard"] * 100)
        semi_gap = ((matched["Semi Full"] - matched["Standard"]) / matched["Standard"] * 100)

        return pd.DataFrame(
            {
                "Median_Percent_From_Standard": [semi_gap.median(), full_gap.median()],
                "Matched_Groups": [semi_gap.count(), full_gap.count()],
            },
            index=["Semi Full", "Full"],
        ) 



def add_derived(cars):
    cars = cars.copy()

    cars["Car_Age"] = 2021 - cars["Year"]

    age_for_mileage = cars["Car_Age"].replace(0, 1)
    cars["Km_per_Year"] = cars["Mileage"] / age_for_mileage

    match_columns = ["Make", "Type", "Year"]
    matched_median = cars.groupby(match_columns)["Price"].transform("median")
    cars["Price_Ratio"] = cars["Price"] / matched_median

    return cars

def model_r_squared(features, y):

    X = np.column_stack([np.ones(len(y)), features])
    coefficients, *_ = np.linalg.lstsq(X, y, rcond=None)
    predicted = X @ coefficients
    
    return 1 - ((y - predicted) ** 2).sum() / ((y - y.mean()) ** 2).sum()