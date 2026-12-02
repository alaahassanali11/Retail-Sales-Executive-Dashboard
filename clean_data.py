from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_FILE = BASE_DIR / "data" / "Sample - Superstore.csv"
CLEAN_FILE = BASE_DIR / "data" / "cleaned_superstore.csv"

def main():
    if not RAW_FILE.exists():
        raise FileNotFoundError(
            "Dataset missing. Download 'Sample - Superstore.csv' and place it inside the data folder."
        )

    df = pd.read_csv(RAW_FILE, encoding="latin1")
    df.columns = df.columns.str.strip()

    # Clean text columns without changing meaningful negative profits.
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype("string").str.strip()

    required = ["Order ID", "Order Date", "Region", "Category", "Segment",
                "Sales", "Profit", "Quantity"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Required columns are missing from the dataset: {missing}")

    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    for col in ["Sales", "Profit", "Quantity", "Discount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove rows that cannot support the dashboard's core analysis.
    df = df.dropna(subset=["Order ID", "Order Date", "Region", "Category",
                           "Segment", "Sales", "Profit", "Quantity"])
    df = df.drop_duplicates()

    # Save clean dataset in the required data/ folder.
    df.to_csv(CLEAN_FILE, index=False)
    print(f"Cleaning complete. {len(df):,} rows saved to: {CLEAN_FILE}")

if __name__ == "__main__":
    main()
