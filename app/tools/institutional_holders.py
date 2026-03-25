"""Institutional holders information tool using yfinance."""
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="get_institutional_holders",
        description="Get information about major institutional investors holding a stock from Yahoo Finance, including ownership percentages.",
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
            
            # Get institutional holders
            institutional_holders = stock.institutional_holders
            major_holders = stock.major_holders
            
            result = {
                "ticker": ticker,
                "institutional_holders": [],
                "major_holders_summary": {},
            }
            
            # Parse major holders summary if available
            if major_holders is not None and not major_holders.empty:
                try:
                    for idx, row in major_holders.iterrows():
                        if len(row) >= 2:
                            result["major_holders_summary"][row[1]] = row[0]
                except Exception:
                    pass
            
            # Parse institutional holders
            if institutional_holders is not None and not institutional_holders.empty:
                holders_list = []
                
                for idx, row in institutional_holders.iterrows():
                    holder = {
                        "name": row.get("Holder", "Unknown"),
                        "shares": int(row.get("Shares", 0)) if row.get("Shares") else 0,
                        "date_reported": str(row.get("Date Reported", "N/A")),
                        "percent_out": row.get("% Out", "N/A"),
                        "value": int(row.get("Value", 0)) if row.get("Value") else 0,
                    }
                    holders_list.append(holder)
                
                result["institutional_holders"] = holders_list
                result["total_holders_shown"] = len(holders_list)
            else:
                result["note"] = "No institutional holder data available for this ticker"
            
            return result
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler

    async def handler(args, ctx: AgentContext):
        ticker = args.get("ticker", "").upper()
        limit = args.get("limit", 10)
        
        # Mock institutional holder data - in production, integrate with SEC EDGAR, FinancialModelingPrep, or similar
        holders_data = {
            "AAPL": [
                {"name": "Vanguard Group Inc", "shares": 1285420000, "percentage": 8.24, "value_usd": "238.2B", "change_shares": 2145000, "change_percentage": 0.17},
                {"name": "BlackRock Inc", "shares": 1065382000, "percentage": 6.83, "value_usd": "197.5B", "change_shares": 1856000, "change_percentage": 0.17},
                {"name": "Berkshire Hathaway Inc", "shares": 915560000, "percentage": 5.87, "value_usd": "169.7B", "change_shares": 0, "change_percentage": 0.0},
                {"name": "State Street Corp", "shares": 642789000, "percentage": 4.12, "value_usd": "119.1B", "change_shares": -412000, "change_percentage": -0.06},
                {"name": "FMR LLC (Fidelity)", "shares": 398456000, "percentage": 2.55, "value_usd": "73.8B", "change_shares": 3245000, "change_percentage": 0.82},
                {"name": "Geode Capital Management", "shares": 287234000, "percentage": 1.84, "value_usd": "53.2B", "change_shares": 1123000, "change_percentage": 0.39},
                {"name": "Price T Rowe Associates", "shares": 245678000, "percentage": 1.57, "value_usd": "45.5B", "change_shares": -892000, "change_percentage": -0.36},
                {"name": "Northern Trust Corp", "shares": 189345000, "percentage": 1.21, "value_usd": "35.1B", "change_shares": 234000, "change_percentage": 0.12},
                {"name": "Norges Bank", "shares": 176234000, "percentage": 1.13, "value_usd": "32.7B", "change_shares": 8934000, "change_percentage": 5.34},
                {"name": "Morgan Stanley", "shares": 165432000, "percentage": 1.06, "value_usd": "30.6B", "change_shares": 567000, "change_percentage": 0.34},
            ],
            "TSLA": [
                {"name": "Vanguard Group Inc", "shares": 238450000, "percentage": 7.52, "value_usd": "57.7B", "change_shares": 3456000, "change_percentage": 1.47},
                {"name": "BlackRock Inc", "shares": 209876000, "percentage": 6.62, "value_usd": "50.8B", "change_shares": 2134000, "change_percentage": 1.03},
                {"name": "State Street Corp", "shares": 123456000, "percentage": 3.89, "value_usd": "29.9B", "change_shares": 789000, "change_percentage": 0.64},
                {"name": "Geode Capital Management", "shares": 89234000, "percentage": 2.81, "value_usd": "21.6B", "change_shares": 1234000, "change_percentage": 1.40},
                {"name": "Price T Rowe Associates", "shares": 76543000, "percentage": 2.41, "value_usd": "18.5B", "change_shares": -456000, "change_percentage": -0.59},
                {"name": "Capital Research Global", "shares": 67890000, "percentage": 2.14, "value_usd": "16.4B", "change_shares": 2345000, "change_percentage": 3.58},
                {"name": "FMR LLC (Fidelity)", "shares": 54321000, "percentage": 1.71, "value_usd": "13.2B", "change_shares": 123000, "change_percentage": 0.23},
                {"name": "Northern Trust Corp", "shares": 45678000, "percentage": 1.44, "value_usd": "11.1B", "change_shares": 890000, "change_percentage": 1.99},
                {"name": "Invesco Ltd", "shares": 38765000, "percentage": 1.22, "value_usd": "9.4B", "change_shares": -234000, "change_percentage": -0.60},
                {"name": "Charles Schwab Corp", "shares": 34567000, "percentage": 1.09, "value_usd": "8.4B", "change_shares": 456000, "change_percentage": 1.34},
            ],
            "MSFT": [
                {"name": "Vanguard Group Inc", "shares": 856234000, "percentage": 8.67, "value_usd": "355.5B", "change_shares": 1234000, "change_percentage": 0.14},
                {"name": "BlackRock Inc", "shares": 678901000, "percentage": 6.87, "value_usd": "281.9B", "change_shares": 2345000, "change_percentage": 0.35},
                {"name": "State Street Corp", "shares": 456789000, "percentage": 4.62, "value_usd": "189.6B", "change_shares": 567000, "change_percentage": 0.12},
                {"name": "FMR LLC (Fidelity)", "shares": 345678000, "percentage": 3.50, "value_usd": "143.5B", "change_shares": 789000, "change_percentage": 0.23},
                {"name": "Geode Capital Management", "shares": 234567000, "percentage": 2.37, "value_usd": "97.4B", "change_shares": 456000, "change_percentage": 0.20},
                {"name": "Price T Rowe Associates", "shares": 198765000, "percentage": 2.01, "value_usd": "82.5B", "change_shares": -123000, "change_percentage": -0.06},
                {"name": "Capital Research Global", "shares": 187654000, "percentage": 1.90, "value_usd": "77.9B", "change_shares": 1234000, "change_percentage": 0.66},
                {"name": "Northern Trust Corp", "shares": 156789000, "percentage": 1.59, "value_usd": "65.1B", "change_shares": 234000, "change_percentage": 0.15},
                {"name": "Norges Bank", "shares": 145678000, "percentage": 1.47, "value_usd": "60.5B", "change_shares": 7890000, "change_percentage": 5.73},
                {"name": "Bank of New York Mellon", "shares": 134567000, "percentage": 1.36, "value_usd": "55.9B", "change_shares": 345000, "change_percentage": 0.26},
            ],
        }
        
        # Get holders for ticker or use generic template
        holders = holders_data.get(ticker, [
            {"name": "Vanguard Group Inc", "shares": 50000000, "percentage": 5.0, "value_usd": "5.0B", "change_shares": 100000, "change_percentage": 0.20},
            {"name": "BlackRock Inc", "shares": 45000000, "percentage": 4.5, "value_usd": "4.5B", "change_shares": 50000, "change_percentage": 0.11},
            {"name": "State Street Corp", "shares": 30000000, "percentage": 3.0, "value_usd": "3.0B", "change_shares": -25000, "change_percentage": -0.08},
            {"name": "FMR LLC (Fidelity)", "shares": 25000000, "percentage": 2.5, "value_usd": "2.5B", "change_shares": 75000, "change_percentage": 0.30},
            {"name": "Geode Capital Management", "shares": 20000000, "percentage": 2.0, "value_usd": "2.0B", "change_shares": 30000, "change_percentage": 0.15},
        ])
        
        top_holders = holders[:limit]
        total_institutional_ownership = sum(h["percentage"] for h in top_holders)
        
        return {
            "ticker": ticker,
            "total_holders_shown": len(top_holders),
            "total_institutional_ownership_percentage": round(total_institutional_ownership, 2),
            "holders": top_holders,
            "note": "Data represents top institutional holders. Recent changes shown are from last quarter.",
        }

    return definition, handler
