import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

import pandas as pd

# Parameters (can be overridden via CLI)
# Default layout expected:
# data_lake/<index>/<expiry>/<option_type>/<strike>/data_*.json + meta.json

def discover_json_files(base_dir: Path, index_name: Optional[str] = None, expiry: Optional[str] = None) -> List[Path]:
    base = base_dir
    if index_name:
        base = base / index_name
    if expiry:
        base = base / expiry
    if not base.exists():
        raise FileNotFoundError(f"Base path not found: {base}")
    files = list(base.rglob("data_*.json"))
    # Filter only direct strike folders under CE/PE
    kept = []
    for p in files:
        try:
            # Expect .../<CE|PE>/<STRIKE>/data_*.json
            opt_type = p.parents[1].name
            strike = p.parent.name
            if opt_type in {"CE", "PE"} and strike.isdigit():
                kept.append(p)
        except Exception:
            continue
    return sorted(kept)


def parse_one_series(data_file: Path) -> Dict[str, Any]:
    # Extract attributes from path
    strike = int(data_file.parent.name)
    option_type = data_file.parents[1].name  # CE/PE
    expiry = data_file.parents[2].name       # e.g., 2025-11-04
    index_name = data_file.parents[3].name   # e.g., NIFTY

    meta_path = data_file.parent / "meta.json"
    meta = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    try:
        rows = json.loads(data_file.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("data file not a list")
    except Exception as e:
        raise ValueError(f"Failed to read {data_file}: {e}")

    out_rows = []
    for r in rows:
        # Expected keys: datetime, open, high, low, close, volume
        out_rows.append({
            "index": index_name,
            "expiry": expiry,
            "option_type": option_type,
            "strike": strike,
            "datetime": r.get("datetime"),
            "open": r.get("open"),
            "high": r.get("high"),
            "low": r.get("low"),
            "close": r.get("close"),
            "volume": r.get("volume"),
            # Optional meta passthroughs
            "token": meta.get("token"),
            "symbol": meta.get("symbol"),
            "interval": meta.get("interval"),
        })
    return {"records": out_rows}


def build_dataframe(files: List[Path]) -> pd.DataFrame:
    all_rows: List[Dict[str, Any]] = []
    for f in files:
        parsed = parse_one_series(f)
        all_rows.extend(parsed["records"])
    if not all_rows:
        return pd.DataFrame(columns=[
            "index", "expiry", "option_type", "strike", "datetime",
            "open", "high", "low", "close", "volume", "token", "symbol", "interval"
        ])
    df = pd.DataFrame(all_rows)

    # Convert dtypes
    # datetime: parse to pandas datetime with timezone if present
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True, errors="coerce")
    df["expiry_date"] = pd.to_datetime(df["expiry"], errors="coerce").dt.date
    # numeric
    for col in ["open", "high", "low", "close", "volume", "strike"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Sort canonical
    df = df.sort_values(["index", "expiry_date", "option_type", "strike", "datetime"]).reset_index(drop=True)
    return df


def write_csv(df: pd.DataFrame, out_dir: Path, index_name: Optional[str], expiry: Optional[str]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    name_parts = [p for p in [index_name, expiry, "ohlcv"] if p]
    out_path = out_dir / f"{'_'.join(name_parts)}.csv"
    df.to_csv(out_path, index=False)
    return out_path


def write_sqlite(df: pd.DataFrame, out_dir: Path, db_name: str = "options.db", table: str = "ohlcv") -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / db_name
    con = sqlite3.connect(db_path)
    try:
        df.to_sql(table, con, if_exists="replace", index=False)
        # Create useful indices
        cur = con.cursor()
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_key ON {table}(\"index\", expiry_date, option_type, strike)")
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_dt ON {table}(datetime)")
        con.commit()
    finally:
        con.close()
    return db_path


def write_feather(df: pd.DataFrame, out_dir: Path, index_name: Optional[str], expiry: Optional[str]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    name_parts = [p for p in [index_name, expiry, "ohlcv"] if p]
    out_path = out_dir / f"{'_'.join(name_parts)}.feather"
    # feather requires pyarrow installed
    df.to_feather(out_path)
    return out_path


def run(base_dir: Path, index_name: Optional[str], expiry: Optional[str], out_dir: Path) -> Dict[str, Path]:
    files = discover_json_files(base_dir, index_name=index_name, expiry=expiry)
    df = build_dataframe(files)
    results = {}
    results["csv"] = write_csv(df, out_dir, index_name, expiry)
    results["sqlite"] = write_sqlite(df, out_dir)
    results["feather"] = write_feather(df, out_dir, index_name, expiry)
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Convert data_lake option OHLCV JSON into CSV, SQLite, and Feather.")
    parser.add_argument("base_dir", nargs="?", default=str(Path(__file__).parent / "data_lake"), help="Base data_lake directory")
    parser.add_argument("--index", dest="index_name", default="NIFTY", help="Index name (folder under data_lake)")
    parser.add_argument("--expiry", dest="expiry", default="2025-11-04", help="Expiry folder name (e.g., 2025-11-04)")
    parser.add_argument("--out", dest="out_dir", default=str(Path(__file__).parent / "outputs"), help="Output directory")

    args = parser.parse_args()

    base_dir = Path(args.base_dir).resolve()
    out_dir = Path(args.out_dir).resolve()

    results = run(base_dir=base_dir, index_name=args.index_name, expiry=args.expiry, out_dir=out_dir)
    print("Written:")
    for k, v in results.items():
        print(f"- {k}: {v}")
