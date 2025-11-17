#!/usr/bin/env python3
"""
OpenTable Reservation Bot - CLI
Automates restaurant reservations on OpenTable using visible Chrome automation.
"""

import argparse
import sys
from pathlib import Path

from config_parser import ReservationConfig
from opentable_bot import OpenTableBot


def main():
    parser = argparse.ArgumentParser(
        description='OpenTable Reservation Bot - Automate restaurant reservations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python reserve.py opentable_config.yaml
  python reserve.py opentable_config.yaml --dry-run
  python reserve.py my_config.yaml

Configuration YAML format:
  restaurant: "Restaurant Name"
  party_size: 2
  dates:
    - "2025-12-15"
    - "2025-12-16"
  preferred_time: "20:00"
  time_window:
    earliest: "19:00"
    latest: "21:00"
  booking_time: "00:00"
  result_dir: "./reservations"
        """
    )

    parser.add_argument(
        'config',
        type=str,
        help='Path to YAML configuration file'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run without actually booking (test mode)'
    )

    args = parser.parse_args()

    # Validate config file exists
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"❌ Error: Config file not found: {args.config}")
        sys.exit(1)

    try:
        # Load configuration
        print("📋 Loading configuration...")
        config = ReservationConfig(args.config)
        print("✅ Configuration loaded successfully\n")

        # Create and run bot
        bot = OpenTableBot(config, dry_run=args.dry_run)
        results = bot.run()

        # Exit with appropriate code
        successful = len([r for r in results if r.get('status') == 'success'])
        if successful > 0:
            sys.exit(0)  # Success
        else:
            sys.exit(1)  # No successful bookings

    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
        sys.exit(130)

    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
