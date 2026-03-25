#!/usr/bin/env python3
"""Command-line interface for the AI Stock Analyst."""
import asyncio
import json
import logging
import sys
from pathlib import Path

import click
import structlog

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from app.agent import Agent
from app.config import Settings
from app.tools.stock_price import get_tool as stock_price_tool
from app.tools.stock_news import get_tool as stock_news_tool
from app.tools.stock_analysis import get_tool as stock_analysis_tool
from app.tools.institutional_holders import get_tool as institutional_holders_tool
from app.types import AgentContext

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.WARNING),
    logger_factory=structlog.PrintLoggerFactory(),
)


def print_json(data):
    """Pretty print JSON data."""
    print(json.dumps(data, indent=2))


def print_section(title):
    """Print a section header."""
    click.echo(f"\n{'='*60}")
    click.echo(f"  {title}")
    click.echo('='*60)


@click.group()
def cli():
    """AI Stock Analyst - Natural language stock analysis powered by AI."""
    pass


@cli.command()
@click.argument('query')
@click.option('--model', help='Override default LLM model')
def ask(query, model):
    """Ask the AI agent a question about stocks (natural language)."""
    async def run():
        settings = Settings()
        agent = Agent(settings)
        
        click.echo(f"\n🤖 Analyzing: {query}\n")
        
        try:
            response = await agent.run(query, model=model)
            
            click.echo("─" * 60)
            click.secho("📊 Analysis:", fg="cyan", bold=True)
            click.echo("─" * 60)
            click.echo(response.reply)
            
            if response.used_tools:
                click.echo("\n" + "─" * 60)
                click.secho(f"🔧 Tools used: {', '.join(response.used_tools)}", fg="blue", dim=True)
            
            click.echo()
            
        except Exception as e:
            click.echo(f"❌ Error: {str(e)}", err=True)
            if "API key" in str(e):
                click.echo("\n💡 Tip: Set MOCK_MODE=true in .env to test without API keys", err=True)
    
    asyncio.run(run())


@cli.command()
@click.argument('ticker')
@click.option('--period', default='1mo', help='Historical period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def price(ticker, period, json_output):
    """Get current stock price and historical data."""
    async def run():
        _, handler = stock_price_tool()
        ctx = AgentContext()
        result = await handler({"ticker": ticker.upper(), "period": period}, ctx)
        
        if json_output:
            print_json(result)
        else:
            if "error" in result:
                click.echo(f"❌ {result['error']}", err=True)
                return
            
            print_section(f"{result['ticker']} - Stock Price")
            price_data = result['price_data']
            
            change_symbol = "📈" if price_data['change'] >= 0 else "📉"
            change_color = "green" if price_data['change'] >= 0 else "red"
            
            click.echo(f"\n💰 Current Price: ${price_data['current_price']}")
            click.secho(f"{change_symbol} Change: ${price_data['change']} ({price_data['change_percent']}%)", fg=change_color, bold=True)
            click.echo(f"\n📊 Today's Range:")
            click.echo(f"   Open:   ${price_data['open']}")
            click.echo(f"   High:   ${price_data['high']}")
            click.echo(f"   Low:    ${price_data['low']}")
            click.echo(f"   Volume: {price_data['volume']:,}")
            
            if 'historical_summary' in result:
                hist = result['historical_summary']
                click.echo(f"\n📅 {hist['period'].upper()} Summary:")
                click.echo(f"   High: ${hist['period_high']}")
                click.echo(f"   Low:  ${hist['period_low']}")
                click.echo(f"   Avg Volume: {hist['avg_volume']:,}")
            
            click.echo()
    
    asyncio.run(run())


@cli.command()
@click.argument('ticker')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def news(ticker, json_output):
    """Get latest news for a stock."""
    async def run():
        _, handler = stock_news_tool()
        ctx = AgentContext()
        result = await handler({"ticker": ticker.upper()}, ctx)
        
        if json_output:
            print_json(result)
        else:
            if "error" in result:
                click.echo(f"❌ {result['error']}", err=True)
                return
            
            print_section(f"{result['ticker']} - Latest News")
            
            if result['news_count'] == 0:
                click.echo("\n📰 No recent news available")
                return
            
            click.echo(f"\n📰 Found {result['news_count']} articles:\n")
            
            for i, article in enumerate(result['articles'][:10], 1):
                click.echo(f"{i}. {article['headline']}")
                click.secho(f"   Publisher: {article['publisher']}", fg='blue')
                click.secho(f"   Published: {article['published_at']}", fg='blue')
                if article.get('link'):
                    click.secho(f"   Link: {article['link']}", fg='cyan', dim=True)
                click.echo()
    
    asyncio.run(run())


@cli.command()
@click.argument('ticker')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def analyze(ticker, json_output):
    """Get fundamental analysis for a stock."""
    async def run():
        _, handler = stock_analysis_tool()
        ctx = AgentContext()
        result = await handler({"ticker": ticker.upper()}, ctx)
        
        if json_output:
            print_json(result)
        else:
            if "error" in result:
                click.echo(f"❌ {result['error']}", err=True)
                return
            
            analysis = result['analysis']
            print_section(f"{result['ticker']} - Fundamental Analysis")
            
            click.echo(f"\n🏢 {analysis.get('company_name', 'N/A')}")
            click.echo(f"   Sector: {analysis.get('sector', 'N/A')}")
            click.echo(f"   Industry: {analysis.get('industry', 'N/A')}")
            
            click.echo(f"\n💼 Valuation:")
            click.echo(f"   Market Cap: {analysis.get('market_cap', 'N/A')}")
            click.echo(f"   Price: ${analysis.get('current_price', 'N/A')}")
            click.echo(f"   52W High: ${analysis.get('52_week_high', 'N/A')}")
            click.echo(f"   52W Low: ${analysis.get('52_week_low', 'N/A')}")
            
            click.echo(f"\n📊 Ratios:")
            click.echo(f"   P/E Ratio: {analysis.get('pe_ratio', 'N/A')}")
            click.echo(f"   Forward P/E: {analysis.get('forward_pe', 'N/A')}")
            click.echo(f"   PEG Ratio: {analysis.get('peg_ratio', 'N/A')}")
            click.echo(f"   Price/Book: {analysis.get('price_to_book', 'N/A')}")
            click.echo(f"   Price/Sales: {analysis.get('price_to_sales', 'N/A')}")
            
            click.echo(f"\n💰 Profitability:")
            click.echo(f"   Profit Margin: {analysis.get('profit_margin', 'N/A')}")
            click.echo(f"   Operating Margin: {analysis.get('operating_margin', 'N/A')}")
            click.echo(f"   ROE: {analysis.get('roe', 'N/A')}")
            click.echo(f"   ROA: {analysis.get('roa', 'N/A')}")
            
            click.echo(f"\n📈 Growth & Risk:")
            click.echo(f"   Revenue Growth: {analysis.get('revenue_growth', 'N/A')}")
            click.echo(f"   Beta: {analysis.get('beta', 'N/A')}")
            click.echo(f"   Debt/Equity: {analysis.get('debt_to_equity', 'N/A')}")
            
            if analysis.get('dividend_yield') not in ['N/A', None]:
                click.echo(f"\n💵 Dividend Yield: {analysis.get('dividend_yield', 'N/A')}")
            
            if analysis.get('analyst_recommendation') not in ['N/A', None]:
                click.echo(f"\n🎯 Analyst Recommendation: {analysis.get('analyst_recommendation', 'N/A').upper()}")
                click.echo(f"   Target Price: ${analysis.get('target_mean_price', 'N/A')}")
                click.echo(f"   Analysts: {analysis.get('number_of_analyst_opinions', 'N/A')}")
            
            if analysis.get('business_summary'):
                click.echo(f"\n📝 Business Summary:")
                click.echo(f"   {analysis['business_summary']}")
            
            click.echo()
    
    asyncio.run(run())


@cli.command()
@click.argument('ticker')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def holders(ticker, json_output):
    """Get institutional holders information."""
    async def run():
        _, handler = institutional_holders_tool()
        ctx = AgentContext()
        result = await handler({"ticker": ticker.upper()}, ctx)
        
        if json_output:
            print_json(result)
        else:
            if "error" in result:
                click.echo(f"❌ {result['error']}", err=True)
                return
            
            print_section(f"{result['ticker']} - Institutional Holders")
            
            if result.get('major_holders_summary'):
                click.echo("\n📊 Ownership Summary:")
                for key, value in result['major_holders_summary'].items():
                    click.echo(f"   {key}: {value}")
            
            if result.get('institutional_holders'):
                click.echo(f"\n🏦 Top Institutional Holders ({result.get('total_holders_shown', 0)}):\n")
                
                for i, holder in enumerate(result['institutional_holders'][:15], 1):
                    click.echo(f"{i}. {holder['name']}")
                    click.echo(f"   Shares: {holder['shares']:,}")
                    if holder.get('percent_out') != 'N/A':
                        click.echo(f"   % Outstanding: {holder['percent_out']}")
                    if holder.get('value'):
                        value_formatted = f"${holder['value']:,}"
                        click.echo(f"   Value: {value_formatted}")
                    click.echo(f"   Date Reported: {holder['date_reported']}")
                    click.echo()
            else:
                click.echo("\n📝 No institutional holder data available")
            
            click.echo()
    
    asyncio.run(run())


@cli.command()
@click.argument('ticker')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def full(ticker, json_output):
    """Get comprehensive analysis (price, news, fundamentals, holders)."""
    async def run():
        ctx = AgentContext()
        ticker = ticker.upper()
        
        if json_output:
            _, price_handler = stock_price_tool()
            _, news_handler = stock_news_tool()
            _, analysis_handler = stock_analysis_tool()
            _, holders_handler = institutional_holders_tool()
            
            result = {
                "ticker": ticker,
                "price": await price_handler({"ticker": ticker}, ctx),
                "news": await news_handler({"ticker": ticker}, ctx),
                "analysis": await analysis_handler({"ticker": ticker}, ctx),
                "institutional_holders": await holders_handler({"ticker": ticker}, ctx),
            }
            print_json(result)
        else:
            click.echo(f"\n🔍 Comprehensive Analysis for {ticker}\n")
            
            # Price
            _, price_handler = stock_price_tool()
            price_result = await price_handler({"ticker": ticker, "period": "1mo"}, ctx)
            
            if "error" not in price_result:
                price_data = price_result['price_data']
                change_symbol = "📈" if price_data['change'] >= 0 else "📉"
                change_color = "green" if price_data['change'] >= 0 else "red"
                
                print_section("Current Price")
                click.echo(f"💰 ${price_data['current_price']}")
                click.secho(f"{change_symbol} ${price_data['change']} ({price_data['change_percent']}%)", fg=change_color, bold=True)
            
            # Quick analysis
            _, analysis_handler = stock_analysis_tool()
            analysis_result = await analysis_handler({"ticker": ticker}, ctx)
            
            if "error" not in analysis_result:
                analysis = analysis_result['analysis']
                print_section("Key Metrics")
                click.echo(f"P/E Ratio: {analysis.get('pe_ratio', 'N/A')}")
                click.echo(f"Market Cap: {analysis.get('market_cap', 'N/A')}")
                click.echo(f"52W Range: ${analysis.get('52_week_low', 'N/A')} - ${analysis.get('52_week_high', 'N/A')}")
            
            # Top 5 news
            _, news_handler = stock_news_tool()
            news_result = await news_handler({"ticker": ticker}, ctx)
            
            if "error" not in news_result and news_result.get('news_count', 0) > 0:
                print_section("Latest News")
                for i, article in enumerate(news_result['articles'][:5], 1):
                    click.echo(f"{i}. {article['headline']}")
                    click.secho(f"   {article['publisher']} - {article['published_at']}", fg='blue', dim=True)
            
            click.echo(f"\n💡 For detailed analysis, use:")
            click.echo(f"   stock-analyst analyze {ticker}")
            click.echo(f"   stock-analyst holders {ticker}")
            click.echo()
    
    asyncio.run(run())


if __name__ == '__main__':
    cli()
