"""Flask web server for Stock Analysis Dashboard."""
import asyncio
import os
import re
import time
import hashlib
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from cachetools import TTLCache
import structlog
from app.config import Settings
from app.tools.registry import list_tools
from app.types import AgentContext

logger = structlog.get_logger("dashboard")

app = Flask(__name__, template_folder='.')
CORS(app)

# Rate limiting - 20 requests per minute per IP
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["20 per minute"],
    storage_uri="memory://"
)

# Caching - TTL of 5 minutes for stock data, 10 minutes for news
analysis_cache = TTLCache(maxsize=100, ttl=300)  # 5 minutes
news_cache = TTLCache(maxsize=50, ttl=600)  # 10 minutes

# Initialize tools
settings = Settings()
tools_registry = list_tools(settings.disabled_tools)
context = AgentContext()

# Ticker validation - only allow 1-5 uppercase letters
VALID_TICKER_PATTERN = re.compile(r'^[A-Z]{1,5}$')

def validate_ticker(ticker: str) -> tuple[bool, str]:
    """Validate ticker format and return (is_valid, error_message)."""
    if not ticker:
        return False, "Ticker is required"
    
    ticker = ticker.strip().upper()
    
    if not VALID_TICKER_PATTERN.match(ticker):
        return False, f"Invalid ticker format: '{ticker}'. Must be 1-5 uppercase letters (e.g., AAPL, TSLA, NVDA)"
    
    # Additional blacklist for known invalid patterns
    if ticker in ['TEST', 'NULL', 'ADMIN']:
        return False, f"Invalid ticker: '{ticker}'"
    
    return True, ticker

def get_cache_key(ticker: str, tool_name: str = None) -> str:
    """Generate cache key for ticker analysis."""
    if tool_name:
        return f"{ticker}:{tool_name}"
    return f"{ticker}:full_analysis"


async def call_tool_async(tool_name: str, args: dict):
    """Call a tool asynchronously."""
    if tool_name not in tools_registry:
        return {"error": f"Tool '{tool_name}' not found"}
    
    _, handler = tools_registry[tool_name]
    result = await handler(args, context)
    return result


@app.route('/')
def index():
    """Serve the dashboard HTML."""
    return render_template('stock_dashboard.html')


@app.route('/api/analyze/<ticker>')
@limiter.limit("10 per minute")
def analyze_stock(ticker):
    """Get comprehensive stock analysis with caching and validation."""
    start_time = time.time()
    
    # Validate ticker format
    is_valid, result = validate_ticker(ticker)
    if not is_valid:
        logger.warning("invalid_ticker", ticker=ticker, error=result)
        return jsonify({"error": result}), 400
    
    ticker = result  # Use validated ticker
    cache_key = get_cache_key(ticker)
    
    # Check cache first
    if cache_key in analysis_cache:
        logger.info("cache_hit", ticker=ticker, duration=time.time() - start_time)
        return jsonify(analysis_cache[cache_key])
    
    logger.info("cache_miss", ticker=ticker)
    
    async def get_all_data():
        # Call all tools in parallel
        results = await asyncio.gather(
            call_tool_async('get_stock_price', {'ticker': ticker, 'period': '6mo'}),
            call_tool_async('get_stock_news', {'ticker': ticker}),
            call_tool_async('analyze_stock', {'ticker': ticker}),
            call_tool_async('analyze_chart', {'ticker': ticker}),
            call_tool_async('analyze_options_flow', {'ticker': ticker}),
            call_tool_async('get_institutional_holders', {'ticker': ticker}),
            return_exceptions=True
        )
        
        return {
            'price': results[0],
            'news': results[1],
            'analysis': results[2],
            'chart': results[3],
            'options': results[4],
            'holders': results[5]
        }
    
    try:
        # Run async function with timeout
        data = asyncio.run(get_all_data())
        
        # Check if any critical data failed
        if isinstance(data.get('price'), dict) and 'error' in data['price']:
            logger.error("tool_failed", ticker=ticker, tool="get_stock_price", error=data['price']['error'])
            return jsonify({"error": f"Failed to fetch data for {ticker}: {data['price']['error']}"}), 404
        
        # Cache successful result
        analysis_cache[cache_key] = data
        
        duration = time.time() - start_time
        logger.info("analysis_complete", ticker=ticker, duration=duration, cached=False)
        
        return jsonify(data)
    
    except asyncio.TimeoutError:
        logger.error("analysis_timeout", ticker=ticker)
        return jsonify({"error": "Request timed out. Please try again."}), 504
    except Exception as e:
        logger.error("analysis_error", ticker=ticker, error=str(e))
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@app.route('/api/tool/<tool_name>', methods=['POST'])
@limiter.limit("30 per minute")
def call_tool_endpoint(tool_name):
    """Call a specific tool."""
    args = request.json or {}
    
    # Validate ticker if present in args
    if 'ticker' in args:
        is_valid, result = validate_ticker(args['ticker'])
        if not is_valid:
            return jsonify({"error": result}), 400
        args['ticker'] = result
    
    result = asyncio.run(call_tool_async(tool_name, args))
    return jsonify(result)


@app.route('/api/health')
def health():
    """Health check endpoint with cache statistics."""
    return jsonify({
        "status": "ok",
        "cache_stats": {
            "analysis_cache_size": len(analysis_cache),
            "analysis_cache_max": analysis_cache.maxsize,
            "news_cache_size": len(news_cache),
            "news_cache_max": news_cache.maxsize
        },
        "tools_available": len(tools_registry)
    })


@app.route('/api/cache/clear', methods=['POST'])
@limiter.limit("5 per minute")
def clear_cache():
    """Clear all caches (for debugging/admin use)."""
    analysis_cache.clear()
    news_cache.clear()
    logger.info("cache_cleared")
    return jsonify({"status": "Cache cleared successfully"})


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    print("🚀 Starting Stock Analysis Dashboard...")
    print(f"📊 Open http://localhost:{port} in your browser")
    app.run(debug=True, host='0.0.0.0', port=port)
