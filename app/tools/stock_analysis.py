"""Stock fundamental analysis tool using yfinance."""
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="analyze_stock",
        description="Get fundamental analysis data including valuation metrics, financials, and key ratios for a stock from Yahoo Finance.",
        parameters={
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol (e.g., AAPL, TSLA, MSFT)",
                },
            },
            "required": ["ticker"],
        },
    )

    async def handler(args, ctx: AgentContext):
        ticker = args.get("ticker", "").upper()
        
        try:
            stock = get_ticker_with_rate_limit(ticker)
            info = stock.info
            
            # Helper function to safely get values
            def safe_get(key, default="N/A"):
                value = info.get(key, default)
                return value if value not in [None, ""] else default
            
            # Format market cap
            market_cap = safe_get("marketCap", 0)
            if isinstance(market_cap, (int, float)) and market_cap > 0:
                if market_cap >= 1e12:
                    market_cap_str = f"${market_cap/1e12:.2f}T"
                elif market_cap >= 1e9:
                    market_cap_str = f"${market_cap/1e9:.2f}B"
                elif market_cap >= 1e6:
                    market_cap_str = f"${market_cap/1e6:.2f}M"
                else:
                    market_cap_str = f"${market_cap:,.0f}"
            else:
                market_cap_str = "N/A"
            
            analysis = {
                "company_name": safe_get("longName", safe_get("shortName", ticker)),
                "sector": safe_get("sector"),
                "industry": safe_get("industry"),
                "market_cap": market_cap_str,
                "current_price": round(safe_get("currentPrice", 0), 2) if safe_get("currentPrice") != "N/A" else safe_get("regularMarketPrice", "N/A"),
                "52_week_high": safe_get("fiftyTwoWeekHigh"),
                "52_week_low": safe_get("fiftyTwoWeekLow"),
                "pe_ratio": safe_get("trailingPE"),
                "forward_pe": safe_get("forwardPE"),
                "peg_ratio": safe_get("pegRatio"),
                "price_to_book": safe_get("priceToBook"),
                "price_to_sales": safe_get("priceToSalesTrailing12Months"),
                "dividend_yield": safe_get("dividendYield"),
                "beta": safe_get("beta"),
                "eps": safe_get("trailingEps"),
                "revenue_growth": safe_get("revenueGrowth"),
                "profit_margin": safe_get("profitMargins"),
                "operating_margin": safe_get("operatingMargins"),
                "roe": safe_get("returnOnEquity"),
                "roa": safe_get("returnOnAssets"),
                "debt_to_equity": safe_get("debtToEquity"),
                "current_ratio": safe_get("currentRatio"),
                "quick_ratio": safe_get("quickRatio"),
                "free_cash_flow": safe_get("freeCashflow"),
                "operating_cash_flow": safe_get("operatingCashflow"),
                "analyst_recommendation": safe_get("recommendationKey"),
                "target_mean_price": safe_get("targetMeanPrice"),
                "target_high_price": safe_get("targetHighPrice"),
                "target_low_price": safe_get("targetLowPrice"),
                "number_of_analyst_opinions": safe_get("numberOfAnalystOpinions"),
            }
            
            # Add business summary if available
            if "longBusinessSummary" in info:
                analysis["business_summary"] = info["longBusinessSummary"][:300] + "..." if len(info.get("longBusinessSummary", "")) > 300 else info.get("longBusinessSummary", "")
            
            return {
                "ticker": ticker,
                "analysis": analysis,
            }
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler
