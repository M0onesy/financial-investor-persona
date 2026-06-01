"""Data discovery, cleaning, and caching for synthetic or official NFCS data."""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src import make_synthetic
else:
    from pathlib import Path

    from . import config as C
    from . import make_synthetic

import json

import pandas as pd


CANONICAL_ALIASES: dict[str, tuple[str, ...]] = {
    "A3a": ("A3a", "A3Ar_w", "A3"),
    "A50a": ("A50a", "A50A", "S_Gender2"),
    "A4a": ("A4a", "A4A_new_w", "S_Ethnicity"),
    "A5": ("A5", "A5_2015", "A5_2012", "S_Education"),
    "A8": ("A8", "A8_2021", "A8_2018", "S_Income"),
    "Ea_1": ("Ea_1", "EA_1"),
    "E15": ("E15", "E15_2015"),
    "C1": ("C1", "C1_2012", "C1_2009"),
    "C4": ("C4", "C4_2012", "C4_2009"),
    "B14": ("B14", "B14A_1"),
    "P50": ("P50", "P60"),
    "P52": ("P52", "P61"),
}

EXCLUDE_MAIN_DATA_PATTERNS = ("tracking", "pr data", "pr tracking", "puerto_rico")
BLANK_LIKE = {"", " ", "  ", ".", "NA", "N/A", "nan", "NaN"}


def _read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".dta":
        return pd.read_stata(path, convert_categoricals=False)
    return pd.read_csv(path, low_memory=False)


def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    return out.replace(list(BLANK_LIKE), pd.NA)


def _coalesce_aliases(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """Create canonical columns and fill them from same-meaning cross-wave aliases."""
    out = _clean_columns(df)
    used: dict[str, list[str]] = {}
    for canonical, aliases in CANONICAL_ALIASES.items():
        present = [c for c in aliases if c in out.columns]
        if not present:
            continue
        if canonical not in out.columns:
            out[canonical] = out[present[0]]
        for alias in present:
            if alias == canonical:
                continue
            out[canonical] = out[canonical].combine_first(out[alias])
        used[canonical] = present
    return out, used


def _find_nfcs_file(year: str, survey: str, tracking: bool = False) -> Path | None:
    """Locate the preferred CSV/DTA in the downloaded NFCS mirror."""
    year = str(year)
    target_term = {
        ("sxs", False): "state data",
        ("sxs", True): "state tracking data",
        ("inv", False): "investor data",
        ("inv", True): "investor tracking data",
    }[(survey, tracking)]

    matches: list[Path] = []
    for ext in ("*.csv", "*.dta"):
        for path in C.DATA_RAW.rglob(ext):
            name = path.name.lower()
            full = str(path).lower()
            if f"nfcs {year}" not in name:
                continue
            if target_term not in name:
                continue
            if not tracking and any(pattern in full for pattern in EXCLUDE_MAIN_DATA_PATTERNS):
                continue
            matches.append(path)
        if matches:
            return sorted(matches, key=lambda p: (p.suffix.lower() != ".csv", len(str(p))))[0]
    return None


def _processed_stem(year: str | None = None, scope: str | None = None) -> str:
    scope = (scope or C.NFCS_SCOPE).lower()
    year = str(year or C.NFCS_YEAR)
    if scope == "tracking":
        return "nfcs_2009_2024_tracking_model_ready"
    return f"nfcs_{year}_model_ready"


def processed_paths(year: str | None = None, scope: str | None = None) -> tuple[Path, Path]:
    stem = _processed_stem(year, scope)
    return C.DATA_PROCESSED / f"{stem}.csv", C.DATA_PROCESSED / f"{stem}_metadata.json"


def labels_path(year: str | None = None, scope: str | None = None) -> Path:
    stem = _processed_stem(year, scope).replace("_model_ready", "_with_labels")
    return C.DATA_PROCESSED / f"{stem}.csv"


def _sample_if_requested(df: pd.DataFrame) -> pd.DataFrame:
    if C.NFCS_MAX_ROWS and len(df) > C.NFCS_MAX_ROWS:
        return df.sample(C.NFCS_MAX_ROWS, random_state=C.RANDOM_SEED).sort_index()
    return df


def _merge_investor_fields(sxs: pd.DataFrame, inv_path: Path, metadata: dict[str, object]) -> pd.DataFrame:
    inv_raw = _read_any(inv_path)
    inv, inv_aliases = _coalesce_aliases(inv_raw)
    if "NFCSID" not in inv.columns:
        metadata["investor_warning"] = f"NFCSID not found in {inv_path}"
        return sxs

    key = ["NFCSID"]
    if "TRACK" in sxs.columns and "TRACK" in inv.columns:
        key = ["TRACK", "NFCSID"]
    keep = key + [c for c in inv.columns if c not in sxs.columns and c not in key]
    before_cols = len(sxs.columns)
    out = sxs.merge(inv[keep], on=key, how="left", suffixes=("", "_inv"))
    metadata.update({
        "investor_path": str(inv_path.relative_to(C.ROOT)),
        "investor_rows": int(len(inv)),
        "investor_columns": int(len(inv.columns)),
        "investor_key": key,
        "investor_matched_rows": int(out["B10"].notna().sum()) if "B10" in out.columns else 0,
        "investor_added_columns": int(len(out.columns) - before_cols),
        "investor_aliases": inv_aliases,
    })
    return out


def _build_real_year(year: str) -> pd.DataFrame:
    sxs_path = _find_nfcs_file(year, "sxs")
    if sxs_path is None:
        raise FileNotFoundError(f"Could not find NFCS {year} State Data under {C.DATA_RAW}.")

    print(f"[data_io] reading NFCS {year} State-by-State: {sxs_path}")
    sxs_raw = _read_any(sxs_path)
    sxs, sxs_aliases = _coalesce_aliases(sxs_raw)
    if "NFCSID" not in sxs.columns:
        raise KeyError(f"NFCSID not found in {sxs_path}")
    sxs["TRACK"] = int(year)

    metadata: dict[str, object] = {
        "data_source": "real",
        "scope": "year",
        "year": str(year),
        "years": [int(year)],
        "sxs_path": str(sxs_path.relative_to(C.ROOT)),
        "sxs_rows": int(len(sxs)),
        "sxs_columns": int(len(sxs.columns)),
        "sxs_aliases": sxs_aliases,
    }

    inv_path = _find_nfcs_file(year, "inv")
    if inv_path is not None:
        print(f"[data_io] merging NFCS {year} Investor Survey: {inv_path}")
        sxs = _merge_investor_fields(sxs, inv_path, metadata)
    else:
        metadata["investor_warning"] = f"No NFCS {year} Investor Data file found"

    metadata["output_rows"] = int(len(sxs))
    metadata["output_columns"] = int(len(sxs.columns))
    out_csv, out_meta = processed_paths(year, "year")
    sxs.to_csv(out_csv, index=False)
    out_meta.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[data_io] cached model-ready data: {out_csv}")
    return _sample_if_requested(sxs)


def _build_real_tracking() -> pd.DataFrame:
    sxs_path = _find_nfcs_file("2024", "sxs", tracking=True)
    if sxs_path is None:
        raise FileNotFoundError("Could not find NFCS 2024 State Tracking Data under data/raw.")

    print(f"[data_io] reading NFCS 2009-2024 State Tracking: {sxs_path}")
    sxs_raw = _read_any(sxs_path)
    sxs, sxs_aliases = _coalesce_aliases(sxs_raw)
    if "TRACK" not in sxs.columns:
        raise KeyError(f"TRACK not found in {sxs_path}")
    if "NFCSID" not in sxs.columns:
        raise KeyError(f"NFCSID not found in {sxs_path}")
    sxs["TRACK"] = pd.to_numeric(sxs["TRACK"], errors="coerce").astype("Int64")

    metadata: dict[str, object] = {
        "data_source": "real",
        "scope": "tracking",
        "year": "2009-2024",
        "years": [int(y) for y in sorted(sxs["TRACK"].dropna().unique())],
        "sxs_path": str(sxs_path.relative_to(C.ROOT)),
        "sxs_rows": int(len(sxs)),
        "sxs_columns": int(len(sxs.columns)),
        "sxs_aliases": sxs_aliases,
        "rows_by_year": {
            str(int(k)): int(v)
            for k, v in sxs["TRACK"].value_counts().sort_index().items()
            if pd.notna(k)
        },
    }

    inv_path = _find_nfcs_file("2024", "inv", tracking=True)
    if inv_path is not None:
        print(f"[data_io] merging NFCS 2015-2024 Investor Tracking: {inv_path}")
        sxs = _merge_investor_fields(sxs, inv_path, metadata)
    else:
        metadata["investor_warning"] = "No NFCS 2024 Investor Tracking Data file found"

    metadata["output_rows"] = int(len(sxs))
    metadata["output_columns"] = int(len(sxs.columns))
    out_csv, out_meta = processed_paths(scope="tracking")
    sxs.to_csv(out_csv, index=False)
    out_meta.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[data_io] cached tracking model-ready data: {out_csv}")
    return _sample_if_requested(sxs)


def load_data() -> pd.DataFrame:
    """Return a unified DataFrame using real NFCS or synthetic fallback data."""
    if C.USE_REAL_DATA:
        scope = C.NFCS_SCOPE
        out_csv, _ = processed_paths(C.NFCS_YEAR, scope)
        if out_csv.exists() and not C.REBUILD_PROCESSED:
            print(f"[data_io] reading cached real data: {out_csv}")
            return _sample_if_requested(pd.read_csv(out_csv, low_memory=False))
        if scope == "tracking":
            return _build_real_tracking()
        if scope == "year":
            return _build_real_year(str(C.NFCS_YEAR))
        raise ValueError("NFCS_SCOPE must be 'tracking' or 'year'.")

    synth_path = C.DATA_SYNTH / "nfcs_synthetic.csv"
    if not synth_path.exists():
        make_synthetic.main()
    print(f"[data_io] reading synthetic data: {synth_path}")
    return _sample_if_requested(pd.read_csv(synth_path))


def load_state_tracking(year: str | None = None) -> pd.DataFrame | None:
    """Load official State Tracking data for trend plots."""
    path = _find_nfcs_file(str(year or "2024"), "sxs", tracking=True)
    if path is None:
        return None
    print(f"[data_io] reading State Tracking: {path}")
    df, _ = _coalesce_aliases(_read_any(path))
    return df


def data_signature(df: pd.DataFrame | None = None, feature_cols: list[str] | None = None) -> dict:
    years: list[int] | None = None
    if df is not None and "TRACK" in df.columns:
        vals = pd.to_numeric(df["TRACK"], errors="coerce").dropna().astype(int)
        years = sorted(vals.unique().tolist())
    return {
        "data_source": "real" if C.USE_REAL_DATA else "synthetic",
        "scope": C.NFCS_SCOPE if C.USE_REAL_DATA else None,
        "nfcs_year": str(C.NFCS_YEAR) if C.USE_REAL_DATA and C.NFCS_SCOPE == "year" else None,
        "years": years,
        "nfcs_max_rows": int(C.NFCS_MAX_ROWS),
        "n_rows": int(len(df)) if df is not None else None,
        "feature_cols": list(feature_cols or []),
    }


if __name__ == "__main__":
    d = load_data()
    print(d.shape)
    print(d.head(3).T)
    if C.USE_REAL_DATA:
        _, meta = processed_paths(C.NFCS_YEAR, C.NFCS_SCOPE)
        if meta.exists():
            print(meta.read_text(encoding="utf-8"))
