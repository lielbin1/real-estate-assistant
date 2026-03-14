# Data Loader Utility
#
# Loads and caches the property data from parquet file

import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import pandas as pd

logger = logging.getLogger(__name__)


class DataLoader:
    """Singleton data loader for property ledger data."""

    _instance = None
    _data: Optional[pd.DataFrame] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DataLoader, cls).__new__(cls)
        return cls._instance

    def load_data(self, force_reload: bool = False) -> pd.DataFrame:
        """
        Load property data from parquet file.

        Args:
            force_reload: Force reload even if cached

        Returns:
            DataFrame with property ledger data
        """
        if self._data is None or force_reload:
            data_path = Path(__file__).parent.parent / "data" / "cortex.parquet"

            if not data_path.exists():
                raise FileNotFoundError(f"Data file not found: {data_path}")

            logger.info("Loading data from %s", data_path)
            self._data = pd.read_parquet(data_path)
            logger.info(
                "Loaded %d rows and %d columns",
                len(self._data),
                len(self._data.columns)
            )

        return self._data

    def get_unique_properties(self) -> List[str]:
        """Get unique property names."""
        df = self.load_data()
        return sorted(df["property_name"].dropna().astype(str).unique().tolist())

    def get_unique_entities(self) -> List[str]:
        """Get unique entity names."""
        df = self.load_data()
        return sorted(df["entity_name"].dropna().astype(str).unique().tolist())

    def get_unique_tenants(self) -> List[str]:
        """Get unique tenant names."""
        df = self.load_data()
        return sorted(df["tenant_name"].dropna().astype(str).unique().tolist())

    def get_date_range(self) -> Dict[str, Any]:
        """Get min/max available time values."""
        df = self.load_data()
        return {
            "earliest_month": None if df["month"].dropna().empty else str(df["month"].dropna().min()),
            "latest_month": None if df["month"].dropna().empty else str(df["month"].dropna().max()),
            "earliest_year": None if df["year"].dropna().empty else str(df["year"].dropna().min()),
            "latest_year": None if df["year"].dropna().empty else str(df["year"].dropna().max()),
        }

    def get_available_metrics(self) -> Dict[str, List[str]]:
        """Get available ledger values."""
        df = self.load_data()
        return {
            "ledger_types": sorted(df["ledger_type"].dropna().astype(str).unique().tolist()),
            "ledger_groups": sorted(df["ledger_group"].dropna().astype(str).unique().tolist()),
            "ledger_categories": sorted(df["ledger_category"].dropna().astype(str).unique().tolist()),
        }


# Singleton instance
data_loader = DataLoader()
