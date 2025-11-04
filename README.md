# NIFTY Options OHLCV (Feather)

This repository publishes a consolidated OHLCV dataset for NIFTY options (expiry 2025-11-04) aggregated from per-strike JSON files under a data lake layout.

- Dataset file: `docs/NIFTY_2025-11-04_ohlcv.feather`
- Format: Apache Feather (via pyarrow)
- Schema:
  - `index` (str)
  - `expiry` (str, folder name)
  - `expiry_date` (date)
  - `option_type` (str: CE/PE)
  - `strike` (int)
  - `datetime` (tz-aware UTC)
  - `open, high, low, close` (float)
  - `volume` (int)
  - `token, symbol, interval` (from meta.json)

## Load in Python

```python
import pandas as pd

df = pd.read_feather("docs/NIFTY_2025-11-04_ohlcv.feather")
print(df.head())
```

## Regenerating the dataset

Use the included `convert_data_lake.py` script to rebuild CSV, SQLite, and Feather outputs.

```bash
python convert_data_lake.py --index NIFTY --expiry 2025-11-04 --out outputs
# Copy only the feather to docs/ for GitHub Pages hosting
mkdir -p docs
copy outputs\NIFTY_2025-11-04_ohlcv.feather docs\NIFTY_2025-11-04_ohlcv.feather  # Windows
# or
cp outputs/NIFTY_2025-11-04_ohlcv.feather docs/NIFTY_2025-11-04_ohlcv.feather    # macOS/Linux
```

## GitHub Pages

This repository uses GitHub Pages with the `docs/` folder to host the dataset for direct download. After pushing to GitHub, enable Pages: Settings → Pages → Source: `Deploy from a branch`, Branch: `main`, Folder: `/docs`.
