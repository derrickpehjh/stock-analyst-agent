"""Stock price and historical data tool using yfinance."""
from datetime import datetime
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="get_stock_price",
        description="Get current stock price, daily performance, and recent historical price data from Yahoo Finance.",
        parameters={
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol (e.g., AAPL, TSLA, MSFT)",
                },
                "period": {
                    "type": "string",
                    "description": "Historical data period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max (default: 1mo)",
                    "default": "1mo",
                },
            },
            "required": ["ticker"],
        },
    )

    async def handler(args, ctx: AgentContext):
        ticker = args.get("ticker", "").upper()
        period = args.get("period", "1mo")
        
        try:
            stock = get_ticker_with_rate_limit(ticker)
            
            # Get historical data first (more reliable than info)
            hist = stock.history(period=period)
            
            if hist.empty:
                return {
                    "error": f"No data found for ticker {ticker}. Please verify the ticker symbol is correct.",
                    "ticker": ticker,
                }
            
            # Get latest trading day data
            latest = hist.iloc[-1]
            previous = hist.iloc[-2] if len(hist) > 1 else latest
            
            current_price = latest['Close']
            previous_close = previous['Close']
            change = current_price - previous_close
            change_percent = (change / previous_close) * 100
            
            result = {
                "ticker": ticker,
                "timestamp": datetime.now().isoformat(),
                "price_data": {
                    "current_price": round(current_price, 2),
                    "open": round(latest['Open'], 2),
                    "high": round(latest['High'], 2),
                    "low": round(latest['Low'], 2),
                    "volume": int(latest['Volume']),
                    "change": round(change, 2),
                    "change_percent": round(change_percent, 2),
                    "previous_close": round(previous_close, 2),
                },
                "historical_summary": {
                    "period": period,
                    "data_points": len(hist),
                    "period_high": round(hist['High'].max(), 2),
                    "period_low": round(hist['Low'].min(), 2),
                    "avg_volume": int(hist['Volume'].mean()),
                },
            }
            
            # Add recent historical data (last 10 days)
            recent_history = []
            for date, row in hist.tail(10).iterrows():
                recent_history.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "open": round(row['Open'], 2),
                    "high": round(row['High'], 2),
                    "low": round(row['Low'], 2),
                    "close": round(row['Close'], 2),
                    "volume": int(row['Volume']),
                })
            
            result["recent_history"] = recent_history
            
            return result
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler
