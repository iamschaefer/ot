"""Configuration parser for OpenTable reservation bot."""

import yaml
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any


class ReservationConfig:
    """Parses and validates YAML configuration for reservations."""

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._validate()

    def _load_config(self) -> Dict[str, Any]:
        """Load YAML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)

    def _validate(self):
        """Validate required configuration fields."""
        required_fields = ['restaurant', 'party_size', 'dates', 'preferred_time', 'time_window']
        missing = [field for field in required_fields if field not in self.config]

        if missing:
            raise ValueError(f"Missing required config fields: {', '.join(missing)}")

        # Validate time window has earliest and latest
        if 'earliest' not in self.config['time_window'] or 'latest' not in self.config['time_window']:
            raise ValueError("time_window must have 'earliest' and 'latest' fields")

        # Validate dates are in future (optional check)
        for date_str in self.config['dates']:
            try:
                datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                raise ValueError(f"Invalid date format: {date_str}. Expected YYYY-MM-DD")

    @property
    def restaurant(self) -> str:
        return self.config['restaurant']

    @property
    def party_size(self) -> int:
        return int(self.config['party_size'])

    @property
    def dates(self) -> List[str]:
        return self.config['dates']

    @property
    def preferred_time(self) -> str:
        return self.config['preferred_time']

    @property
    def earliest_time(self) -> str:
        return self.config['time_window']['earliest']

    @property
    def latest_time(self) -> str:
        return self.config['time_window']['latest']

    @property
    def booking_time(self) -> str:
        return self.config.get('booking_time', '00:00')

    @property
    def result_dir(self) -> Path:
        result_dir = Path(self.config.get('result_dir', './reservations'))
        result_dir.mkdir(parents=True, exist_ok=True)
        return result_dir
