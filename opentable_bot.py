"""OpenTable reservation automation bot using Playwright."""

import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext


class TimeSlot:
    """Represents a reservation time slot."""

    def __init__(self, time_str: str, element=None):
        self.time_str = time_str
        self.element = element
        self.datetime = self._parse_time(time_str)

    def _parse_time(self, time_str: str) -> datetime:
        """Parse time string to datetime for comparison."""
        # Handle various time formats: "7:00 PM", "19:00", etc.
        time_str = time_str.strip().upper()

        # Try 24-hour format first
        for fmt in ['%H:%M', '%H:%M:%S']:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                pass

        # Try 12-hour format with AM/PM
        for fmt in ['%I:%M %p', '%I:%M:%S %p', '%I %p']:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                pass

        raise ValueError(f"Unable to parse time: {time_str}")

    def time_diff(self, other_time_str: str) -> timedelta:
        """Calculate absolute time difference from another time."""
        other = self._parse_time(other_time_str)
        return abs(self.datetime - other)

    def __repr__(self):
        return f"TimeSlot({self.time_str})"


class OpenTableBot:
    """Automates OpenTable restaurant reservations."""

    def __init__(self, config, dry_run: bool = False):
        self.config = config
        self.dry_run = dry_run
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.results = []

        print(f"\n{'='*60}")
        print(f"🤖 OpenTable Reservation Bot")
        print(f"{'='*60}")
        print(f"Restaurant: {config.restaurant}")
        print(f"Party Size: {config.party_size}")
        print(f"Dates: {', '.join(config.dates)}")
        print(f"Preferred Time: {config.preferred_time}")
        print(f"Time Window: {config.earliest_time} - {config.latest_time}")
        print(f"Dry Run: {dry_run}")
        print(f"{'='*60}\n")

    def _random_delay(self, min_ms: int = 100, max_ms: int = 500):
        """Add random human-like delay."""
        delay = random.randint(min_ms, max_ms) / 1000.0
        time.sleep(delay)

    def _screenshot(self, name: str):
        """Take screenshot and save to result directory."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{name}.png"
        filepath = self.config.result_dir / filename
        self.page.screenshot(path=str(filepath), full_page=True)
        print(f"📸 Screenshot saved: {filepath}")
        return filepath

    def _save_html(self, name: str):
        """Save page HTML to result directory."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{name}.html"
        filepath = self.config.result_dir / filename
        html_content = self.page.content()
        filepath.write_text(html_content, encoding='utf-8')
        print(f"💾 HTML saved: {filepath}")
        return filepath

    def start_browser(self):
        """Launch browser in headed mode."""
        print("🌐 Launching Chrome browser (visible mode)...")
        playwright = sync_playwright().start()
        self.browser = playwright.chromium.launch(
            headless=False,
            slow_mo=100  # Slow down by 100ms for visibility
        )
        self.context = self.browser.new_context(
            viewport={'width': 1280, 'height': 720}
        )
        self.page = self.context.new_page()
        print("✅ Browser launched successfully\n")

    def navigate_to_opentable(self):
        """Navigate to OpenTable homepage."""
        print("🔗 Opening OpenTable.com...")
        self.page.goto("https://www.opentable.com")
        self._random_delay()
        self._screenshot("01_homepage")
        print("✅ OpenTable loaded\n")

    def wait_for_login(self):
        """Detect if logged in, otherwise wait for user to log in manually."""
        print("🔐 Checking login status...")
        self._random_delay(500, 1000)

        # Check for common logged-in indicators
        # OpenTable typically shows user account button/menu when logged in
        logged_in_selectors = [
            '[data-test="account-button"]',
            'button[aria-label*="account"]',
            'a[href*="/my/"]',
            '.account-button',
            '[data-test="user-account"]'
        ]

        is_logged_in = False
        for selector in logged_in_selectors:
            try:
                element = self.page.query_selector(selector)
                if element and element.is_visible():
                    is_logged_in = True
                    print(f"✅ Already logged in (detected: {selector})\n")
                    break
            except:
                continue

        if not is_logged_in:
            print("\n" + "="*60)
            print("⚠️  NOT LOGGED IN")
            print("="*60)
            print("Please log in to OpenTable in the browser window.")
            print("After logging in, press ENTER to continue...")
            print("="*60 + "\n")
            input()
            print("✅ Continuing with logged-in session\n")

    def search_restaurant(self, date: str):
        """Search for restaurant on specific date."""
        print(f"🔍 Searching for '{self.config.restaurant}' on {date}...")

        # Navigate to search with parameters
        # OpenTable URL format: /restaurant/search?term=RESTAURANT&partySize=SIZE&date=DATE
        search_url = (
            f"https://www.opentable.com/restaurant/search"
            f"?term={self.config.restaurant}"
            f"&partySize={self.config.party_size}"
        )

        self.page.goto(search_url)
        self._random_delay(1000, 2000)

        # Wait for search results to load
        try:
            # Wait for restaurant results or specific restaurant link
            self.page.wait_for_selector('[data-test="restaurant-search-results"], .rest-row-name', timeout=10000)
            self._screenshot(f"02_search_results_{date}")
            print(f"✅ Search results loaded\n")
        except Exception as e:
            print(f"❌ Error loading search results: {e}\n")
            self._screenshot(f"error_search_{date}")
            return False

        # Click on the first matching restaurant (or exact match)
        try:
            # Try to find exact restaurant match
            restaurant_links = self.page.query_selector_all('a.rest-row-name, [data-test="restaurant-name"]')

            for link in restaurant_links:
                if self.config.restaurant.lower() in link.inner_text().lower():
                    print(f"🎯 Found restaurant: {link.inner_text()}")
                    self._random_delay()
                    link.click()
                    self._random_delay(1000, 2000)
                    break
            else:
                # Just click first result if no exact match
                if restaurant_links:
                    print(f"⚠️  No exact match, clicking first result: {restaurant_links[0].inner_text()}")
                    self._random_delay()
                    restaurant_links[0].click()
                    self._random_delay(1000, 2000)
                else:
                    print(f"❌ No restaurants found in search results\n")
                    return False

        except Exception as e:
            print(f"❌ Error clicking restaurant: {e}\n")
            self._screenshot(f"error_click_restaurant_{date}")
            return False

        # Now on restaurant page, select date and party size
        try:
            # OpenTable has date picker - try to set date
            date_input = self.page.query_selector('input[type="date"], [data-test="date-picker"]')
            if date_input:
                # Convert date format if needed (YYYY-MM-DD)
                date_input.fill(date)
                self._random_delay()

            # Set party size
            party_size_selector = self.page.query_selector('select[data-test="party-size-selector"], select#party-size')
            if party_size_selector:
                party_size_selector.select_option(str(self.config.party_size))
                self._random_delay()

            # Click search/update button
            search_buttons = self.page.query_selector_all('button:has-text("Find"), button:has-text("Update"), button[type="submit"]')
            if search_buttons:
                search_buttons[0].click()
                self._random_delay(1000, 2000)

        except Exception as e:
            print(f"⚠️  Could not set date/party size automatically: {e}")
            print(f"Proceeding with current selection...\n")

        return True

    def get_available_slots(self) -> List[TimeSlot]:
        """Get all available time slots on current page."""
        print("⏰ Fetching available time slots...")

        self._random_delay(1000, 2000)
        self._screenshot("03_available_slots")

        slots = []

        # OpenTable time slot selectors (various possible formats)
        slot_selectors = [
            'button[data-test="time-slot"]',
            '.timeslot-button',
            'button.dtp-picker-timeslot',
            'a.time-slot',
            '[data-test*="time"]',
            'button:has-text("PM"), button:has-text("AM")'
        ]

        for selector in slot_selectors:
            try:
                elements = self.page.query_selector_all(selector)
                if elements:
                    print(f"✅ Found {len(elements)} slots using selector: {selector}")

                    for elem in elements:
                        if elem.is_visible():
                            time_text = elem.inner_text().strip()
                            # Filter out non-time text
                            if any(x in time_text.upper() for x in ['AM', 'PM', ':']):
                                try:
                                    slot = TimeSlot(time_text, elem)
                                    slots.append(slot)
                                except ValueError:
                                    continue

                    if slots:
                        break  # Found slots, don't try other selectors
            except Exception as e:
                continue

        print(f"📋 Found {len(slots)} total available slots")
        if slots:
            print(f"   Slots: {', '.join([s.time_str for s in slots])}\n")

        return slots

    def filter_slots_by_window(self, slots: List[TimeSlot]) -> List[TimeSlot]:
        """Filter slots to only those within the configured time window."""
        earliest = TimeSlot(self.config.earliest_time)
        latest = TimeSlot(self.config.latest_time)

        filtered = []
        for slot in slots:
            if earliest.datetime <= slot.datetime <= latest.datetime:
                filtered.append(slot)

        print(f"🎯 {len(filtered)} slots within window ({self.config.earliest_time} - {self.config.latest_time})")
        if filtered:
            print(f"   Slots in window: {', '.join([s.time_str for s in filtered])}\n")

        return filtered

    def select_best_slot(self, slots: List[TimeSlot]) -> Optional[TimeSlot]:
        """Select slot closest to preferred time."""
        if not slots:
            return None

        # Sort by time difference from preferred time
        sorted_slots = sorted(slots, key=lambda s: s.time_diff(self.config.preferred_time))
        best_slot = sorted_slots[0]

        print(f"🎯 Best slot selected: {best_slot.time_str} (closest to {self.config.preferred_time})\n")

        return best_slot

    def book_slot(self, slot: TimeSlot, date: str) -> Dict:
        """Book the selected time slot."""
        result = {
            'date': date,
            'time': slot.time_str,
            'restaurant': self.config.restaurant,
            'party_size': self.config.party_size,
            'status': 'failed',
            'screenshots': [],
            'html_files': []
        }

        if self.dry_run:
            print(f"🔸 DRY RUN: Would book {slot.time_str} on {date}")
            result['status'] = 'dry_run'
            return result

        try:
            print(f"📝 Booking slot: {slot.time_str} on {date}...")

            # Click the time slot button
            self._random_delay()
            slot.element.click()
            self._random_delay(1000, 2000)

            # Screenshot booking page
            screenshot_path = self._screenshot(f"04_booking_page_{date}")
            result['screenshots'].append(str(screenshot_path))

            # Look for "Complete reservation" or similar button
            # Try multiple common button texts
            complete_buttons = [
                'button:has-text("Complete")',
                'button:has-text("Reserve")',
                'button:has-text("Confirm")',
                'button[type="submit"]',
                '[data-test="complete-reservation"]'
            ]

            reservation_button = None
            for selector in complete_buttons:
                try:
                    button = self.page.query_selector(selector)
                    if button and button.is_visible():
                        reservation_button = button
                        print(f"✅ Found booking button: {selector}")
                        break
                except:
                    continue

            if reservation_button:
                self._random_delay()
                print("🎉 Clicking reservation button...")
                reservation_button.click()
                self._random_delay(2000, 3000)

                # Wait for confirmation page
                try:
                    # Look for confirmation indicators
                    self.page.wait_for_selector(
                        '[data-test="confirmation"], .confirmation, :has-text("confirmed")',
                        timeout=10000
                    )
                    print("✅ Reservation confirmed!\n")

                    # Screenshot and save confirmation
                    screenshot_path = self._screenshot(f"05_confirmation_{date}")
                    html_path = self._save_html(f"confirmation_{date}")

                    result['screenshots'].append(str(screenshot_path))
                    result['html_files'].append(str(html_path))
                    result['status'] = 'success'

                except Exception as e:
                    print(f"⚠️  Could not detect confirmation page: {e}")
                    screenshot_path = self._screenshot(f"possible_confirmation_{date}")
                    html_path = self._save_html(f"possible_confirmation_{date}")

                    result['screenshots'].append(str(screenshot_path))
                    result['html_files'].append(str(html_path))
                    result['status'] = 'unknown'

            else:
                print("❌ Could not find reservation/confirm button")
                screenshot_path = self._screenshot(f"error_no_button_{date}")
                result['screenshots'].append(str(screenshot_path))
                result['status'] = 'failed'

        except Exception as e:
            print(f"❌ Error during booking: {e}\n")
            screenshot_path = self._screenshot(f"error_booking_{date}")
            result['screenshots'].append(str(screenshot_path))
            result['status'] = 'error'
            result['error'] = str(e)

        return result

    def process_date(self, date: str) -> Optional[Dict]:
        """Process reservations for a single date."""
        print(f"\n{'='*60}")
        print(f"📅 Processing date: {date}")
        print(f"{'='*60}\n")

        # Search for restaurant on this date
        if not self.search_restaurant(date):
            print(f"❌ Could not search restaurant for {date}\n")
            return None

        # Get available slots
        slots = self.get_available_slots()

        if not slots:
            print(f"❌ No available slots found for {date}\n")
            return {
                'date': date,
                'status': 'no_slots',
                'message': 'No available time slots found'
            }

        # Filter by time window
        filtered_slots = self.filter_slots_by_window(slots)

        if not filtered_slots:
            print(f"❌ No slots within time window for {date}")
            print(f"   Available slots were: {', '.join([s.time_str for s in slots])}\n")
            return {
                'date': date,
                'status': 'no_slots_in_window',
                'available_slots': [s.time_str for s in slots],
                'message': f'No slots within window {self.config.earliest_time}-{self.config.latest_time}'
            }

        # Select best slot
        best_slot = self.select_best_slot(filtered_slots)

        # Book the slot
        result = self.book_slot(best_slot, date)

        return result

    def run(self) -> List[Dict]:
        """Main execution method."""
        try:
            self.start_browser()
            self.navigate_to_opentable()
            self.wait_for_login()

            # Process each date
            for date in self.config.dates:
                result = self.process_date(date)
                if result:
                    self.results.append(result)

            # Save summary JSON
            self.save_summary()

            print(f"\n{'='*60}")
            print(f"✅ COMPLETED")
            print(f"{'='*60}")
            print(f"Total dates processed: {len(self.results)}")
            successful = len([r for r in self.results if r.get('status') == 'success'])
            print(f"Successful bookings: {successful}")
            print(f"Results saved to: {self.config.result_dir}")
            print(f"{'='*60}\n")

            return self.results

        except KeyboardInterrupt:
            print("\n\n⚠️  Interrupted by user")
            self.save_summary()
            raise

        except Exception as e:
            print(f"\n\n❌ Fatal error: {e}")
            if self.page:
                self._screenshot("fatal_error")
            raise

        finally:
            if self.browser:
                print("\n🔒 Keeping browser open for review. Close manually when done.")
                print("   (Browser will stay open until you close it)\n")
                # Don't close browser - let user review
                # self.browser.close()

    def save_summary(self):
        """Save JSON summary of all results."""
        summary = {
            'timestamp': datetime.now().isoformat(),
            'config': {
                'restaurant': self.config.restaurant,
                'party_size': self.config.party_size,
                'dates': self.config.dates,
                'preferred_time': self.config.preferred_time,
                'time_window': {
                    'earliest': self.config.earliest_time,
                    'latest': self.config.latest_time
                }
            },
            'results': self.results,
            'dry_run': self.dry_run
        }

        summary_file = self.config.result_dir / f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)

        print(f"📄 Summary saved: {summary_file}\n")
