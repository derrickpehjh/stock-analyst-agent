# MCP Server Fixes Summary

## Issues Fixed

### 1. Logging Configuration (JSON-RPC Corruption)
**Problem:** Structured logs with ANSI color codes were being sent to stdout, corrupting JSON-RPC communication between Claude Desktop and the MCP server.

**Solution:** 
- Moved settings/tools initialization to happen AFTER structlog is configured
- All logs now go to stderr instead of stdout
- stdout is reserved exclusively for JSON-RPC messages

**Files Changed:**
- `app/mcp_server.py`: Delayed initialization of Settings, tools_registry, and context until after logging setup

### 2. Rate Limiting (429 Errors)
**Problem:** Yahoo Finance was returning 429 "Too Many Requests" errors because:
- In-memory rate limiting didn't persist across MCP server calls
- Each Claude Desktop tool invocation is a separate process
- Multiple rapid requests exceeded Yahoo's rate limits

**Solution:**
- Implemented persistent file-based rate limiting using `/tmp/.yfinance_rate_limit`
- Increased minimum interval to 2.0 seconds between requests
- Rate limit state now persists across separate MCP server invocations

**Files Changed:**
- `app/tools/yfinance_utils.py`: Added file-based rate limiting with proper cross-process coordination

### 3. yfinance Library Version
**Problem:** yfinance 0.2.50 had reliability issues with Yahoo Finance API

**Solution:**
- Upgraded to yfinance 1.1.0 which includes curl_cffi for better reliability
- Removed custom session handling (no longer needed with 1.1.0+)

**Files Changed:**
- `requirements.txt`: Changed `yfinance==0.2.50` to `yfinance>=1.1.0`

### 4. JSON Serialization (Numpy Types)
**Problem:** Pandas DataFrames return numpy types (np.int64, np.float64) which can't be serialized by default json.dumps()

**Solution:**
- Added numpy type conversion in MCP server's tool result handler
- Recursively converts numpy integers, floats, and arrays to native Python types
- Falls back to str() for any remaining non-serializable types

**Files Changed:**
- `app/mcp_server.py`: Added `convert_numpy()` helper function and updated result serialization

### 5. Centralized Error Handling
**Problem:** Each tool had duplicate error handling logic for yfinance errors

**Solution:**
- Created shared `handle_yfinance_error()` function
- Provides consistent, user-friendly error messages for:
  - 429 rate limit errors
  - Invalid/delisted tickers
  - JSON parsing errors
  - General API failures
- Includes `rate_limited` flag in response for 429 errors

**Files Changed:**
- `app/tools/yfinance_utils.py`: Added centralized error handler
- `app/tools/*.py`: All tools now use `handle_yfinance_error()`

### 6. Shared Rate-Limited Ticker Creation
**Problem:** Each tool created yfinance Ticker objects independently without coordination

**Solution:**
- Created `get_ticker_with_rate_limit()` utility function
- All tools use this function to ensure rate limiting is applied
- Single point of control for ticker creation

**Files Changed:**
- `app/tools/yfinance_utils.py`: Added `get_ticker_with_rate_limit()`
- `app/tools/*.py`: Updated all 6 tools to use shared utility

## Tools Updated

All 6 tools now use centralized utilities:
1. ✅ `get_stock_price` - Stock price and historical data
2. ✅ `get_stock_news` - Recent news articles
3. ✅ `analyze_stock` - Fundamental analysis and ratios
4. ✅ `get_institutional_holders` - Institutional ownership data
5. ✅ `analyze_chart` - Technical analysis with indicators
6. ✅ `analyze_options_flow` - Options activity and flow

## Testing

Created comprehensive test files:
- `test_mcp.py`: Tests all tools for proper JSON serialization
- `test_rate_limit.py`: Validates persistent rate limiting across processes
- `test_mcp_server.py`: Tests MCP server JSON-RPC protocol compliance

## Configuration for Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "stock-analyst": {
      "command": "/Users/derrickpeh/Projects/.venv/bin/python",
      "args": ["/Users/derrickpeh/Projects/mcp_server.py"]
    }
  }
}
```

## Key Improvements

1. **Reliability**: No more 429 errors with persistent rate limiting
2. **Data Quality**: yfinance 1.1.0 provides better API reliability
3. **Debugging**: Clean stderr logs without corrupting JSON-RPC
4. **Error Messages**: User-friendly messages instead of raw exceptions
5. **Maintainability**: Centralized utilities reduce code duplication
6. **Correctness**: Proper numpy type handling ensures data integrity

## Rate Limiting Details

- **Method**: File-based timestamp in `/tmp/.yfinance_rate_limit`
- **Interval**: 2.0 seconds minimum between requests
- **Persistence**: Works across separate process invocations
- **Behavior**: Automatically sleeps if called too quickly

This ensures Claude Desktop can call multiple tools in sequence without hitting rate limits.
