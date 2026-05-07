"""Scheduled watching mode module.

Polls the inbox directory at a configurable interval for new CSV files
and triggers processing. Handles graceful shutdown on SIGINT.
"""

import signal
import sys
import time
from pathlib import Path

# Minimum polling interval in seconds
MIN_INTERVAL = 5

# Default polling interval in seconds
DEFAULT_INTERVAL = 30


class Watcher:
    """Polls inbox for new CSV files and triggers a processing callback.

    Attributes:
        inbox: Path to the inbox directory.
        interval: Polling interval in seconds.
        process_fn: Callable that processes all CSV files in the inbox.
                    Signature: process_fn() -> dict with 'processed' and 'failed' counts.
        running: Whether the watcher is currently running.
        total_processed: Running count of processed files across all cycles.
        total_failed: Running count of failed files across all cycles.
    """

    def __init__(self, inbox="inbox", interval=DEFAULT_INTERVAL, process_fn=None):
        """Initialize the watcher.

        Args:
            inbox: Path to the inbox directory.
            interval: Polling interval in seconds (clamped to MIN_INTERVAL minimum).
            process_fn: Callable to invoke each cycle. If None, a no-op is used.
        """
        self.inbox = Path(inbox)
        self.interval = max(interval, MIN_INTERVAL)
        self.process_fn = process_fn or (lambda: {"processed": 0, "failed": 0, "duplicates": 0})
        self.running = False
        self.total_processed = 0
        self.total_failed = 0
        self.total_duplicates = 0
        self._cycle_count = 0

    def _has_csv_files(self):
        """Check if inbox contains any CSV files.

        Returns:
            bool: True if CSV files exist in inbox.
        """
        if not self.inbox.is_dir():
            return False
        return any(self.inbox.glob("*.csv"))

    def _handle_signal(self, signum, frame):
        """Handle SIGINT for graceful shutdown."""
        self.running = False

    def run(self):
        """Start the watching loop.

        Polls the inbox at the configured interval. Exits gracefully on SIGINT.
        """
        self.running = True

        # Register signal handler for graceful shutdown
        original_handler = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, self._handle_signal)

        print(f"Watching inbox/ every {self.interval}s (Ctrl+C to stop)...")

        try:
            while self.running:
                self._cycle_count += 1

                if not self.inbox.is_dir():
                    print(f"Warning: Inbox directory not found, waiting...")
                elif self._has_csv_files():
                    print(f"\n--- Cycle {self._cycle_count} ---")
                    try:
                        result = self.process_fn()
                        self.total_processed += result.get("processed", 0)
                        self.total_failed += result.get("failed", 0)
                        self.total_duplicates += result.get("duplicates", 0)
                    except Exception as e:
                        print(f"Error during processing cycle: {e}", file=sys.stderr)
                else:
                    print(f"[Cycle {self._cycle_count}] No new files, waiting...")

                # Sleep in small increments to allow signal handling
                sleep_remaining = self.interval
                while sleep_remaining > 0 and self.running:
                    chunk = min(sleep_remaining, 1.0)
                    time.sleep(chunk)
                    sleep_remaining -= chunk

        finally:
            # Restore original signal handler
            signal.signal(signal.SIGINT, original_handler)

        # Print shutdown summary
        print()
        print("=" * 50)
        print("Watcher Shutdown Summary")
        print("=" * 50)
        print(f"Total cycles:     {self._cycle_count}")
        print(f"Total processed:  {self.total_processed}")
        print(f"Total failed:     {self.total_failed}")
        print(f"Total duplicates: {self.total_duplicates}")


def parse_interval(value):
    """Parse and validate an interval value.

    Args:
        value: String or int interval value.

    Returns:
        int interval in seconds (clamped to MIN_INTERVAL minimum).

    Raises:
        ValueError: If value is not a valid number.
    """
    try:
        interval = int(value)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid interval value: {value!r} (must be an integer)")
    return max(interval, MIN_INTERVAL)
