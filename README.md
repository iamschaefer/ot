# OpenTable Reservation Bot 🍽️

Automated OpenTable restaurant reservation tool using visible Chrome automation with Playwright.

## Features

- **Visible Chrome automation** - Watch the bot work in real-time (headed mode)
- **Manual login support** - Pause for user login when needed
- **Smart slot selection** - Books time closest to your preferred time within a configurable window
- **Multiple dates** - Iterate through multiple reservation dates automatically
- **Human-like behavior** - Random delays (100-500ms) between actions
- **Comprehensive logging** - See exactly what the bot is doing with chatty console output
- **Screenshot capture** - Screenshots at every major step for debugging
- **HTML archival** - Saves confirmation pages as HTML
- **JSON summaries** - Complete booking summary in JSON format
- **Dry-run mode** - Test without actually booking

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup

1. Clone or download this repository

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Configuration

Create a YAML configuration file (example: `opentable_config.yaml`):

```yaml
# Restaurant and party details
restaurant: "Carbone"
party_size: 2

# Dates to check (YYYY-MM-DD format)
dates:
  - "2025-12-15"
  - "2025-12-16"

# Preferred reservation time
preferred_time: "20:00"

# Time window (bot will only book within this range)
time_window:
  earliest: "19:00"
  latest: "21:00"

# When reservations open (for future scheduling)
booking_time: "00:00"

# Directory to save results
result_dir: "./reservations"
```

### Configuration Fields

| Field | Type | Description |
|-------|------|-------------|
| `restaurant` | string | Restaurant name to search for |
| `party_size` | integer | Number of people (2, 4, etc.) |
| `dates` | list | List of dates in YYYY-MM-DD format |
| `preferred_time` | string | Ideal reservation time (HH:MM, 24-hour) |
| `time_window.earliest` | string | Earliest acceptable time |
| `time_window.latest` | string | Latest acceptable time |
| `booking_time` | string | When reservations open (for scheduling) |
| `result_dir` | string | Directory to save screenshots and results |

## Usage

### Basic Usage

```bash
python reserve.py opentable_config.yaml
```

### Dry Run (Test Mode)

Test the bot without actually booking:

```bash
python reserve.py opentable_config.yaml --dry-run
```

### Help

```bash
python reserve.py --help
```

## How It Works

1. **Launch Browser** - Opens Chrome in visible mode
2. **Navigate to OpenTable** - Goes to opentable.com
3. **Login Detection** - Checks if you're logged in
   - If not logged in: pauses and asks you to log in manually
   - Press ENTER after logging in to continue
4. **Search Restaurant** - Searches for your restaurant
5. **Iterate Dates** - For each configured date:
   - Load available time slots
   - Filter slots within your time window
   - Select slot closest to preferred time
   - Book the reservation (uses card on file)
   - Screenshot confirmation page
   - Save HTML of confirmation
6. **Save Summary** - Writes JSON summary of all bookings

## Slot Selection Logic

The bot selects the time slot that minimizes the absolute difference from your preferred time:

```python
best_slot = min(available_slots, key=lambda s: abs(s.time - preferred_time))
```

**Example:**
- Preferred time: `20:00`
- Available slots: `19:00`, `19:30`, `20:15`, `21:00`
- Window: `19:00` - `21:00`
- **Selected:** `20:15` (15 minutes from preferred vs 30+ minutes for others)

## Output

All results are saved to the configured `result_dir`:

### Screenshots
- `{timestamp}_01_homepage.png` - OpenTable homepage
- `{timestamp}_02_search_results_{date}.png` - Restaurant search results
- `{timestamp}_03_available_slots.png` - Available time slots
- `{timestamp}_04_booking_page_{date}.png` - Booking form
- `{timestamp}_05_confirmation_{date}.png` - Confirmation page

### HTML Files
- `{timestamp}_confirmation_{date}.html` - Full confirmation page HTML

### JSON Summary
- `summary_{timestamp}.json` - Complete booking summary

Example JSON:
```json
{
  "timestamp": "2025-11-17T04:30:00",
  "config": {
    "restaurant": "Carbone",
    "party_size": 2,
    "dates": ["2025-12-15", "2025-12-16"],
    "preferred_time": "20:00"
  },
  "results": [
    {
      "date": "2025-12-15",
      "time": "20:15",
      "status": "success",
      "screenshots": ["..."],
      "html_files": ["..."]
    }
  ]
}
```

## Console Output

The bot provides detailed, real-time console output:

```
🤖 OpenTable Reservation Bot
============================================================
Restaurant: Carbone
Party Size: 2
Dates: 2025-12-15, 2025-12-16
Preferred Time: 20:00
Time Window: 19:00 - 21:00
============================================================

🌐 Launching Chrome browser (visible mode)...
✅ Browser launched successfully

🔗 Opening OpenTable.com...
✅ OpenTable loaded

🔐 Checking login status...
⚠️  NOT LOGGED IN
Please log in to OpenTable in the browser window.
After logging in, press ENTER to continue...

============================================================
📅 Processing date: 2025-12-15
============================================================

🔍 Searching for 'Carbone' on 2025-12-15...
✅ Search results loaded

🎯 Found restaurant: Carbone - New York
⏰ Fetching available time slots...
📋 Found 8 total available slots
   Slots: 18:30, 19:00, 19:30, 20:00, 20:15, 20:30, 21:00, 21:30

🎯 5 slots within window (19:00 - 21:00)
   Slots in window: 19:00, 19:30, 20:00, 20:15, 20:30

🎯 Best slot selected: 20:00 (closest to 20:00)

📝 Booking slot: 20:00 on 2025-12-15...
✅ Found booking button: button:has-text("Complete")
🎉 Clicking reservation button...
✅ Reservation confirmed!

============================================================
✅ COMPLETED
============================================================
Total dates processed: 2
Successful bookings: 2
Results saved to: ./reservations
============================================================
```

## Troubleshooting

### "Could not find reservation button"
- The OpenTable UI may have changed
- Check screenshot `error_no_button_{date}.png` to see what's on screen
- You may need to update button selectors in `opentable_bot.py`

### "No available slots found"
- Restaurant may be fully booked
- Try different dates or wider time window
- Check screenshot `03_available_slots.png` to verify page loaded

### Browser doesn't close
- This is intentional! The browser stays open so you can review results
- Close the browser window manually when done

### Login detection fails
- Just press ENTER when prompted, even if already logged in
- The bot will continue either way

## Security Notes

- **Never commit your OpenTable credentials** to version control
- The bot uses your existing logged-in session
- Payment information is not handled - uses card on file
- All data stays local (screenshots, HTML, JSON)

## Development

### Project Structure

```
ot/
├── reserve.py              # CLI entry point
├── opentable_bot.py        # Core automation logic
├── config_parser.py        # YAML config parser
├── requirements.txt        # Python dependencies
├── opentable_config.yaml   # Example configuration
├── README.md              # This file
└── reservations/          # Output directory (created automatically)
    ├── screenshots/
    ├── html/
    └── summary.json
```

### Extending

To customize behavior, edit `opentable_bot.py`:

- **Slot selectors** - Update in `get_available_slots()`
- **Login detection** - Modify `wait_for_login()`
- **Booking flow** - Adjust `book_slot()`
- **Delays** - Change `_random_delay()` parameters

## License

MIT

## Disclaimer

This tool is for educational purposes. Always respect website terms of service and rate limits. Use responsibly and ethically.
