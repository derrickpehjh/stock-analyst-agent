"""Stock news retrieval tool using yfinance."""
from datetime import datetime
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="get_stock_news",
        description="Get recent news articles and updates for a specific stock ticker symbol from Yahoo Finance.",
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
            
            # Get news
            news = stock.news
            
            if not news:
                return {
                    "ticker": ticker,
                    "news_count": 0,
                    "articles": [],
                    "note": "No recent news available for this ticker",
                }
            
            articles = []
            for item in news:
                # Handle nested content structure
                content = item.get("content", item)
                
                # Get title
                title = content.get("title", "No title")
                
                # Get publisher
                provider = content.get("provider", {})
                publisher = provider.get("displayName", "Unknown")
                
                # Get link
                canonical_url = content.get("canonicalUrl", {})
                link = canonical_url.get("url", "") if isinstance(canonical_url, dict) else content.get("link", "")
                
                # Get publish date
                pub_date = content.get("pubDate", "")
                if pub_date:
                    try:
                        from dateutil import parser
                        published_at = parser.parse(pub_date).isoformat()
                    except:
                        published_at = pub_date
                else:
                    published_at = "Unknown"
                
                article = {
                    "headline": title,
                    "publisher": publisher,
                    "link": link,
                    "published_at": published_at,
                }
                
                # Add thumbnail if available
                thumbnail = content.get("thumbnail", {})
                if thumbnail and isinstance(thumbnail, dict):
                    resolutions = thumbnail.get("resolutions")
                    if resolutions and len(resolutions) > 0:
                        article["thumbnail"] = resolutions[0].get("url", "")
                
                articles.append(article)
            
            return {
                "ticker": ticker,
                "news_count": len(articles),
                "articles": articles,
                "retrieved_at": datetime.now().isoformat(),
            }
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler

