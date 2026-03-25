"""Shared utilities for yfinance API calls with rate limiting."""
import time
import yfinance as yf
import os
from pathlib import Path

# Use a file to persist rate limit state across MCP server calls
RATE_LIMIT_FILE = Path("/tmp/.yfinance_rate_limit")
MIN_REQUEST_INTERVAL = 2.0  # Increased to 2 seconds to avoid 429 errors


def rate_limit():
    """Ensure minimum time between API requests to avoid 429 errors.
    
    Uses a file-based timestamp to persist rate limiting across
    separate MCP server invocations.
    """
    current_time = time.time()
    
    # Read last request time from file
    last_request_time = 0
    if RATE_LIMIT_FILE.exists():
        try:
            last_request_time = float(RATE_LIMIT_FILE.read_text().strip())
        except (ValueError, IOError):
            pass
    
    # Calculate required wait time
    time_since_last = current_time - last_request_time
    if time_since_last < MIN_REQUEST_INTERVAL:
        wait_time = MIN_REQUEST_INTERVAL - time_since_last
        time.sleep(wait_time)
        current_time = time.time()
    
    # Write current time to file
    try:
        RATE_LIMIT_FILE.write_text(str(current_time))
    except IOError:
        pass  # If we can't write, continue anyway


def get_ticker_with_rate_limit(ticker: str) -> yf.Ticker:
    """Get a yfinance Ticker object with rate limiting applied.
    
    Note: yfinance 1.1.0+ uses curl_cffi internally for better reliability.
    We don't need to provide a custom session anymore.
    """
    rate_limit()
    return yf.Ticker(ticker)


def handle_yfinance_error(ticker: str, error: Exception) -> dict:
    """Provide user-friendly error messages for common yfinance errors."""
    error_msg = str(error)
    
    if "429" in error_msg or "Too Many Requests" in error_msg:
        return {
            "error": f"Yahoo Finance rate limit exceeded for {ticker}. Please wait a few seconds and try again.",
            "ticker": ticker,
            "rate_limited": True,
        }
    elif "No data found" in error_msg or "not found" in error_msg.lower():
        return {
            "error": f"Ticker '{ticker}' not found. Please verify the symbol is correct.",
            "ticker": ticker,
        }
    elif "Expecting value" in error_msg:
        return {
            "error": f"Unable to fetch data for '{ticker}'. The ticker may be delisted, invalid, or Yahoo Finance is temporarily unavailable.",
            "ticker": ticker,
        }
    else:
        return {
            "error": f"Failed to fetch data for {ticker}: {error_msg}",
            "ticker": ticker,
        }
