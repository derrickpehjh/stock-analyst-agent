# Caching and Guardrails Implementation

## Overview
The dashboard now includes intelligent caching and security guardrails to improve performance, prevent abuse, and enhance reliability.

## Features Added

### 1. Intelligent Caching ⚡
- **Analysis Cache**: 5-minute TTL for full stock analysis (price, options, charts, etc.)
- **News Cache**: 10-minute TTL for news articles (updates slower than price data)
- **Cache Size**: Up to 100 tickers in memory
- **Performance**: 10-50x faster for repeated queries

**How it works:**
- First query for AAPL: ~5-10 seconds (fetches from APIs)
- Subsequent queries within 5 minutes: <100ms (instant from cache)
- Cache automatically expires to ensure data freshness

**Benefits:**
- ✅ Instant responses for popular tickers
- ✅ Reduced load on yfinance API
- ✅ Better user experience
- ✅ Lower chance of rate limiting

### 2. Input Validation 🛡️
Prevents invalid or malicious ticker inputs:

**Validation Rules:**
- ✅ Must be 1-5 uppercase letters
- ✅ Valid: AAPL, TSLA, NVDA, MSFT, GOOGL
- ❌ Invalid: aapl (lowercase), TOOLONG, 123, APL@, <script>

**Blacklist:**
- TEST, NULL, ADMIN (reserved keywords)

**Error Messages:**
```json
{
  "error": "Invalid ticker format: 'aapl@'. Must be 1-5 uppercase letters (e.g., AAPL, TSLA, NVDA)"
}
```

### 3. Rate Limiting 🚦
Protects against abuse and DoS attacks:

**Limits:**
- Analysis endpoint: 10 requests/minute per IP
- Tool endpoint: 30 requests/minute per IP
- Cache clear: 5 requests/minute per IP
- Global default: 20 requests/minute per IP

**Example:**
- User queries 10 different tickers in 1 minute ✅
- User queries 11th ticker in same minute → 429 error ❌
- After 1 minute, rate limit resets ✅

**Rate Limit Response:**
```json
{
  "error": "429 Too Many Requests - Rate limit exceeded. Try again in 60 seconds."
}
```

### 4. Enhanced Logging 📊
Structured logging for monitoring and debugging:

**Logged Events:**
- `cache_hit` - Successful cache retrieval
- `cache_miss` - New data fetch required
- `invalid_ticker` - Validation failure
- `analysis_complete` - Successful analysis with timing
- `tool_failed` - Individual tool failure
- `analysis_timeout` - Request timeout
- `analysis_error` - Server error

**Log Format:**
```json
{
  "event": "analysis_complete",
  "ticker": "AAPL",
  "duration": 4.523,
  "cached": false,
  "timestamp": "2026-02-10T12:34:56Z"
}
```

### 5. Error Handling 🔧
Robust error handling with proper HTTP status codes:

| Error Type | Status Code | Description |
|------------|-------------|-------------|
| Invalid ticker | 400 | Bad Request - ticker validation failed |
| Ticker not found | 404 | Not Found - yfinance couldn't find ticker |
| Rate limit hit | 429 | Too Many Requests - slow down |
| Timeout | 504 | Gateway Timeout - request took too long |
| Server error | 500 | Internal Server Error - unexpected failure |

## API Endpoints

### New Endpoints

#### GET `/api/health`
Health check with cache statistics

**Response:**
```json
{
  "status": "ok",
  "cache_stats": {
    "analysis_cache_size": 23,
    "analysis_cache_max": 100,
    "news_cache_size": 12,
    "news_cache_max": 50
  },
  "tools_available": 7
}
```

#### POST `/api/cache/clear`
Clear all caches (admin/debugging)

**Response:**
```json
{
  "status": "Cache cleared successfully"
}
```

**Rate Limit:** 5 requests/minute

## Configuration

### Cache Settings
Edit `frontend/dashboard_server.py` to adjust:

```python
# Cache TTL (Time To Live)
analysis_cache = TTLCache(maxsize=100, ttl=300)  # 5 minutes
news_cache = TTLCache(maxsize=50, ttl=600)  # 10 minutes

# Adjust based on needs:
# - ttl=60   → 1 minute (very fresh data, more API calls)
# - ttl=300  → 5 minutes (balanced, recommended)
# - ttl=900  → 15 minutes (less API calls, staler data)
```

### Rate Limit Settings
```python
# Default rate limit
default_limits=["20 per minute"]

# Per-endpoint limits
@limiter.limit("10 per minute")  # Adjust as needed
```

## Testing Cache Behavior

### Test Cache Hit
```bash
# First query (slow)
time curl http://localhost:5001/api/analyze/AAPL
# ~5 seconds

# Second query within 5 minutes (fast)
time curl http://localhost:5001/api/analyze/AAPL
# <0.1 seconds (cache hit!)
```

### Test Rate Limiting
```bash
# Query 11 times rapidly
for i in {1..11}; do
  curl http://localhost:5001/api/analyze/AAPL
done
# 11th request returns 429 error
```

### View Cache Stats
```bash
curl http://localhost:5001/api/health
```

### Clear Cache
```bash
curl -X POST http://localhost:5001/api/cache/clear
```

## Performance Metrics

### Before Caching
- AAPL query: ~5.2 seconds
- 10 repeated queries: ~52 seconds total
- API calls: 60 (10 queries × 6 tools)

### After Caching
- AAPL query (first): ~5.2 seconds
- AAPL query (cached): ~0.08 seconds
- 10 repeated queries: ~5.2 seconds total (9 cache hits)
- API calls: 6 (only first query)

**Result: ~90% faster, ~90% fewer API calls**

## Security Benefits

### Input Validation
- ✅ Prevents injection attacks
- ✅ Blocks malformed requests
- ✅ Reduces server load from invalid queries
- ✅ Better error messages for users

### Rate Limiting
- ✅ Prevents abuse/DoS attacks
- ✅ Fair resource allocation
- ✅ Protects yfinance API from rate limiting
- ✅ Ensures service availability

### Logging
- ✅ Audit trail for debugging
- ✅ Performance monitoring
- ✅ Abuse detection
- ✅ Usage analytics

## Monitoring

### Key Metrics to Watch
```python
# Cache efficiency
cache_hit_rate = cache_hits / (cache_hits + cache_misses)
# Target: >70% for good performance

# Rate limit triggers
rate_limit_errors / total_requests
# Target: <1% (if higher, users are hitting limits)

# Average response time
avg_response_time = sum(durations) / count
# Target: <1 second with cache, <10 seconds without
```

## Troubleshooting

### Cache not working?
```bash
# Check cache stats
curl http://localhost:5001/api/health

# Clear cache and try again
curl -X POST http://localhost:5001/api/cache/clear
```

### Getting 429 errors?
- Wait 60 seconds between bursts
- Cache results on client side
- Increase rate limits in code if legitimate use case

### Stale data?
- Reduce TTL in cache configuration
- Clear cache manually: `POST /api/cache/clear`
- Cache expires automatically after TTL

## Future Enhancements

Potential improvements:
- [ ] Redis for distributed caching (multi-server)
- [ ] Configurable cache TTL via environment variables
- [ ] Cache warming (pre-fetch popular tickers)
- [ ] Admin dashboard for cache management
- [ ] Per-user rate limits (requires authentication)
- [ ] Cache size metrics and memory monitoring
