"""Options flow analysis tool using yfinance."""
from datetime import datetime
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error
from openai import AsyncOpenAI
from app.config import Settings
import os


def analyze_mm_manipulation(stock, expiration_analysis, overall_pcr, total_call_vol, total_put_vol):
    """
    Analyze market maker positioning and potential price manipulation strategies.
    
    Based on options positioning, determine if MMs are likely to:
    1. Suppress price before expiration (keep calls OTM)
    2. Pump price after expiration (unload shares)
    3. Remain neutral
    """
    try:
        current_price = stock.info.get('currentPrice', 0)
        if current_price == 0:
            current_price = stock.info.get('regularMarketPrice', 0)
        
        analysis = {
            "current_price": current_price,
            "pcr": overall_pcr,
            "strategy": "UNKNOWN",
            "confidence": "Low",
            "reasoning": [],
            "price_targets": {},
            "timing": {},
            "risk_factors": []
        }
        
        if current_price == 0:
            analysis["strategy"] = "INSUFFICIENT_DATA"
            return analysis
        
        # Analyze strike concentrations across all expirations
        all_call_strikes = []
        all_put_strikes = []
        high_iv_strikes = []
        
        for exp_date, data in expiration_analysis.items():
            if 'top_call_strikes' in data:
                for strike_info in data['top_call_strikes']:
                    strike_info['expiration'] = exp_date
                    all_call_strikes.append(strike_info)
                    
                    # Check for lottery ticket calls (extremely OTM with high IV)
                    if strike_info.get('implied_volatility', 0) > 200 and strike_info['strike'] > current_price * 2:
                        high_iv_strikes.append(strike_info)
            
            if 'top_put_strikes' in data:
                for strike_info in data['top_put_strikes']:
                    strike_info['expiration'] = exp_date
                    all_put_strikes.append(strike_info)
        
        # Sort by volume
        all_call_strikes.sort(key=lambda x: x.get('volume', 0), reverse=True)
        all_put_strikes.sort(key=lambda x: x.get('volume', 0), reverse=True)
        
        # Determine MM strategy based on positioning
        suppression_score = 0
        pump_score = 0
        
        # Factor 1: Extreme PCR (< 0.7 means heavy call buying)
        if overall_pcr < 0.7:
            suppression_score += 3
            analysis["reasoning"].append(
                f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>show_chart</span> EXTREME Call Buying (PCR: {overall_pcr:.2f}) - MMs likely net short calls, incentivized to keep price DOWN"
            )
        elif overall_pcr > 1.5:
            pump_score += 2
            analysis["reasoning"].append(
                f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>show_chart</span> Heavy Put Buying (PCR: {overall_pcr:.2f}) - MMs may pump to make puts expire worthless"
            )
        
        # Factor 2: Check if calls are concentrated at OTM strikes
        otm_call_concentration = 0
        itm_call_concentration = 0
        
        for strike in all_call_strikes[:10]:  # Top 10 call strikes
            if strike['strike'] > current_price * 1.2:  # More than 20% OTM
                otm_call_concentration += strike['volume']
            elif strike['strike'] < current_price:  # ITM
                itm_call_concentration += strike['volume']
        
        if otm_call_concentration > itm_call_concentration * 2:
            suppression_score += 2
            analysis["reasoning"].append(
                f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>gps_fixed</span> Heavy OTM Call Concentration - MMs profit by keeping these worthless (suppress until expiry)"
            )
        
        # Factor 3: Lottery ticket detection (extreme OTM with insane IV)
        if len(high_iv_strikes) > 3:
            suppression_score += 2
            lottery_examples = [f"${s['strike']} ({s.get('implied_volatility', 0):.0f}% IV)" 
                              for s in high_iv_strikes[:3]]
            analysis["reasoning"].append(
                f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>casino</span> Lottery Ticket Calls Detected: {', '.join(lottery_examples)} - MMs selling hopium, want these to expire worthless"
            )
        
        # Factor 4: Volume vs Open Interest ratio
        for exp_date, data in expiration_analysis.items():
            if 'total_call_volume' in data and 'total_call_oi' in data and data['total_call_oi'] > 0:
                vol_oi_ratio = data['total_call_volume'] / data['total_call_oi']
                if vol_oi_ratio > 1.0:  # High ratio = new positions opening
                    suppression_score += 1
                    analysis["reasoning"].append(
                        f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>trending_up</span> {exp_date}: High Call Vol/OI ({vol_oi_ratio:.2f}) - Fresh retail FOMO, MMs selling aggressively"
                    )
        
        # Factor 5: Analyze top strikes for manipulation zones
        if all_call_strikes:
            top_strike = all_call_strikes[0]['strike']
            analysis["price_targets"]["mm_pain_point"] = top_strike
            
            if top_strike > current_price * 1.5:
                suppression_score += 1
                analysis["reasoning"].append(
                    f"<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>warning</span> Highest Call OI at ${top_strike} ({top_strike/current_price:.1f}x current price) - Extreme OTM suggests retail speculation"
                )
        
        # Determine final strategy
        if suppression_score > pump_score + 2:
            analysis["strategy"] = "SUPPRESS_UNTIL_EXPIRY"
            analysis["confidence"] = "High" if suppression_score >= 6 else "Medium"
            analysis["price_targets"]["expected_range_low"] = round(current_price * 0.85, 2)
            analysis["price_targets"]["expected_range_high"] = round(current_price * 1.05, 2)
            analysis["timing"]["pre_expiry"] = "Price likely suppressed or sideways to maximize call decay"
            analysis["timing"]["post_expiry"] = "Natural market forces resume, no MM incentive to pump"
            analysis["risk_factors"] = [
                "<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>trending_down</span> MMs have strong incentive to keep price below high-volume call strikes",
                "<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>schedule</span> Maximum pain for call buyers = price stays flat or drops into expiration",
                "<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>attach_money</span> MMs already collected massive premiums on high IV options",
                "<span class='material-icons' style='font-size: 16px; vertical-align: middle;'>check_circle</span> After expiry: MMs have won, no reason to manipulate further"
            ]
        elif pump_score > suppression_score:
            analysis["strategy"] = "POTENTIAL_PUMP_POST_EXPIRY"
            analysis["confidence"] = "Medium"
            analysis["price_targets"]["expected_range_low"] = round(current_price * 0.95, 2)
            analysis["price_targets"]["expected_range_high"] = round(current_price * 1.15, 2)
            analysis["timing"]["pre_expiry"] = "MMs may allow gradual rise"
            analysis["timing"]["post_expiry"] = "Potential pump to unload hedged shares"
        else:
            analysis["strategy"] = "NEUTRAL"
            analysis["confidence"] = "Low"
            analysis["reasoning"].append("Mixed signals - no clear MM manipulation pattern detected")
        
        # Add summary
        analysis["summary"] = generate_mm_summary(analysis, overall_pcr, suppression_score, pump_score)
        
        return analysis
        
    except Exception as e:
        return {
            "strategy": "ERROR",
            "error": str(e),
            "reasoning": ["Unable to analyze MM positioning"]
        }


def generate_mm_summary(analysis, pcr, supp_score, pump_score):
    """Generate AI-powered human-readable summary of MM strategy"""
    
    # Prepare data for LLM
    data_summary = {
        "strategy": analysis["strategy"],
        "confidence": analysis["confidence"],
        "pcr": pcr,
        "suppression_score": supp_score,
        "pump_score": pump_score,
        "current_price": analysis.get("current_price", 0),
        "price_targets": analysis.get("price_targets", {}),
        "reasoning": analysis.get("reasoning", []),
        "timing": analysis.get("timing", {}),
        "risk_factors": analysis.get("risk_factors", [])
    }
    
    # Run async code in a new thread to avoid event loop conflicts
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    import functools
    
    def run_async_in_thread():
        """Run async function in a separate thread with its own event loop"""
        new_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(new_loop)
        try:
            return new_loop.run_until_complete(_generate_llm_summary(data_summary))
        finally:
            new_loop.close()
    
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(run_async_in_thread)
            return future.result(timeout=30)  # 30 second timeout
    except Exception as e:
        # If LLM fails, return minimal error info
        return f"<strong>Unable to generate analysis:</strong> {str(e)}<br><br>Data: PCR={pcr:.2f}, Suppression Score={supp_score}, Pump Score={pump_score}"


async def _generate_llm_summary(data):
    """Generate natural language summary using OpenAI"""
    settings = Settings()
    
    # Check if API key is available
    if not settings.openai_api_key:
        raise ValueError("OpenAI API key not configured. Set openai_api_key in .env file or OPENAI_API_KEY environment variable.")
    
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    
    # Strip HTML tags from reasoning and risk factors for cleaner prompt
    import re
    reasoning_text = [re.sub('<[^<]+?>', '', r) for r in data['reasoning'][:8]]
    risk_text = [re.sub('<[^<]+?>', '', r) for r in data['risk_factors'][:5]]
    
    prompt = f"""Based on the options flow analysis below, answer this question:

"Do you think based on the call options positioning, the market maker will try to liquidate the call buyers by suppressing the price before expiration, and then pump the price after option expiration?"

## Options Data:
- **Current Price:** ${data['current_price']:.2f}
- **Put/Call Ratio:** {data['pcr']:.2f}
- **Strategy Detected:** {data['strategy']}
- **Confidence Level:** {data['confidence']}
- **Analysis Scores:** Suppression={data['suppression_score']} | Pump={data['pump_score']}

## Key Evidence:
{chr(10).join(f"• {r}" for r in reasoning_text)}

## Expected Price Targets:
{chr(10).join(f"• {k}: {v}" for k, v in data.get('price_targets', {}).items())}

## Timing Analysis:
{chr(10).join(f"• {k}: {v}" for k, v in data.get('timing', {}).items())}

## Risk Factors:
{chr(10).join(f"• {r}" for r in risk_text)}

---

Provide a comprehensive, conversational analysis (400-600 words) in the style of an experienced options trader explaining market maker behavior.

CRITICAL: You MUST format your response EXACTLY like this HTML example:

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">Market Maker Positioning Analysis</strong><br><br>
Your analysis of MM positioning goes here. Explain what the data reveals...
</div>

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">Evidence Analysis</strong><br><br>
Break down key indicators:<br>
• Point 1 about PCR<br>
• Point 2 about strike concentration<br>
• Point 3 about IV levels
</div>

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">The Market Maker's Ideal Scenario</strong><br><br>
<strong>Before Expiration:</strong> What MMs want to happen...<br><br>
<strong>After Expiration:</strong> What happens next...
</div>

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">Counter-Arguments</strong><br><br>
When would the opposite scenario make sense? Explain here...
</div>

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">Assessment</strong><br><br>
<strong>Most Likely Scenario:</strong> Your analysis...<br><br>
<strong>Less Likely Scenario:</strong> Alternative possibility...
</div>

<div style="margin-bottom: 20px;">
<strong style="font-size: 16px; color: #8b5cf6;">What to Watch</strong><br><br>
• Signal 1 to monitor<br>
• Signal 2 to monitor<br>
• Signal 3 to monitor
</div>

<div style="margin-bottom: 16px;">
<strong style="font-size: 16px; color: #8b5cf6;">Bottom Line</strong><br><br>
Clear, actionable conclusion here...
</div>

FORMATTING RULES:
- Every section MUST be wrapped in <div style="margin-bottom: 20px;">
- Section headers MUST use <strong style="font-size: 16px; color: #8b5cf6;">
- Use <br><br> for paragraph breaks (NOT just plain text paragraphs)
- Use <br> for bullet point line breaks
- Use <strong> for emphasis on key terms within text
- NO plain text paragraphs - everything must have HTML tags
- NO markdown formatting
- Make it readable on dark backgrounds"""

    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": "You are an expert options trader and market maker analyst. Explain complex market dynamics in clear, educational language. Focus on the incentive structures that drive market maker behavior based on their Greek exposure (delta, gamma, vega) and premium collection strategies."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.4,
        max_tokens=1200
    )
    
    return response.choices[0].message.content.strip()


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="analyze_options_flow",
        description="Analyze options flow and activity for a stock including put/call ratio, unusual activity, open interest, implied volatility, and sentiment indicators. Helps identify potential market maker activity and institutional trading patterns.",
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
            
            # Get available expiration dates
            expirations = stock.options
            
            if not expirations or len(expirations) == 0:
                return {
                    "error": f"No options data available for {ticker}",
                    "ticker": ticker,
                }
            
            # Analyze near-term options (first 3 expirations)
            analysis_expirations = expirations[:min(3, len(expirations))]
            
            all_calls = []
            all_puts = []
            expiration_analysis = {}
            
            for exp_date in analysis_expirations:
                try:
                    opt_chain = stock.option_chain(exp_date)
                    calls = opt_chain.calls
                    puts = opt_chain.puts
                    
                    # Filter for liquid options (volume > 0)
                    calls_active = calls[calls['volume'] > 0].copy() if 'volume' in calls.columns else calls.copy()
                    puts_active = puts[puts['volume'] > 0].copy() if 'volume' in puts.columns else puts.copy()
                    
                    # Calculate metrics for this expiration
                    total_call_volume = calls['volume'].sum() if 'volume' in calls.columns else 0
                    total_put_volume = puts['volume'].sum() if 'volume' in puts.columns else 0
                    total_call_oi = calls['openInterest'].sum() if 'openInterest' in calls.columns else 0
                    total_put_oi = puts['openInterest'].sum() if 'openInterest' in puts.columns else 0
                    
                    # Put/Call Ratio
                    pcr_volume = total_put_volume / total_call_volume if total_call_volume > 0 else 0
                    pcr_oi = total_put_oi / total_call_oi if total_call_oi > 0 else 0
                    
                    # Find unusual activity (volume > 2x open interest)
                    unusual_calls = []
                    unusual_puts = []
                    
                    if 'volume' in calls_active.columns and 'openInterest' in calls_active.columns:
                        for idx, row in calls_active.iterrows():
                            if row['openInterest'] > 0 and row['volume'] > (2 * row['openInterest']):
                                unusual_calls.append({
                                    'strike': float(row['strike']),
                                    'volume': int(row['volume']),
                                    'open_interest': int(row['openInterest']),
                                    'implied_volatility': round(float(row['impliedVolatility']) * 100, 2) if 'impliedVolatility' in row else None,
                                    'last_price': float(row['lastPrice']) if 'lastPrice' in row else None,
                                })
                    
                    if 'volume' in puts_active.columns and 'openInterest' in puts_active.columns:
                        for idx, row in puts_active.iterrows():
                            if row['openInterest'] > 0 and row['volume'] > (2 * row['openInterest']):
                                unusual_puts.append({
                                    'strike': float(row['strike']),
                                    'volume': int(row['volume']),
                                    'open_interest': int(row['openInterest']),
                                    'implied_volatility': round(float(row['impliedVolatility']) * 100, 2) if 'impliedVolatility' in row else None,
                                    'last_price': float(row['lastPrice']) if 'lastPrice' in row else None,
                                })
                    
                    # Find highest volume strikes
                    top_call_strikes = []
                    top_put_strikes = []
                    
                    if 'volume' in calls_active.columns and len(calls_active) > 0:
                        top_calls = calls_active.nlargest(5, 'volume')
                        for idx, row in top_calls.iterrows():
                            top_call_strikes.append({
                                'strike': float(row['strike']),
                                'volume': int(row['volume']),
                                'open_interest': int(row['openInterest']) if 'openInterest' in row else 0,
                                'implied_volatility': round(float(row['impliedVolatility']) * 100, 2) if 'impliedVolatility' in row else None,
                            })
                    
                    if 'volume' in puts_active.columns and len(puts_active) > 0:
                        top_puts = puts_active.nlargest(5, 'volume')
                        for idx, row in top_puts.iterrows():
                            top_put_strikes.append({
                                'strike': float(row['strike']),
                                'volume': int(row['volume']),
                                'open_interest': int(row['openInterest']) if 'openInterest' in row else 0,
                                'implied_volatility': round(float(row['impliedVolatility']) * 100, 2) if 'impliedVolatility' in row else None,
                            })
                    
                    expiration_analysis[exp_date] = {
                        'total_call_volume': int(total_call_volume),
                        'total_put_volume': int(total_put_volume),
                        'total_call_oi': int(total_call_oi),
                        'total_put_oi': int(total_put_oi),
                        'pcr_volume': round(pcr_volume, 2),
                        'pcr_oi': round(pcr_oi, 2),
                        'unusual_calls': unusual_calls[:10],  # Top 10
                        'unusual_puts': unusual_puts[:10],
                        'top_call_strikes': top_call_strikes,
                        'top_put_strikes': top_put_strikes,
                    }
                    
                    all_calls.append(calls)
                    all_puts.append(puts)
                    
                except Exception as e:
                    expiration_analysis[exp_date] = {"error": str(e)}
            
            # Calculate overall metrics
            total_call_vol = sum(exp.get('total_call_volume', 0) for exp in expiration_analysis.values() if 'total_call_volume' in exp)
            total_put_vol = sum(exp.get('total_put_volume', 0) for exp in expiration_analysis.values() if 'total_put_volume' in exp)
            overall_pcr = total_put_vol / total_call_vol if total_call_vol > 0 else 0
            
            # Determine sentiment based on Put/Call Ratio
            # PCR < 0.7 = Bullish (more calls than puts)
            # PCR 0.7-1.0 = Neutral
            # PCR > 1.0 = Bearish (more puts than calls)
            if overall_pcr < 0.7:
                sentiment = "BULLISH - Heavy call buying"
                confidence = "High"
            elif overall_pcr < 1.0:
                sentiment = "NEUTRAL - Balanced options activity"
                confidence = "Medium"
            else:
                sentiment = "BEARISH - Heavy put buying"
                confidence = "High" if overall_pcr > 1.5 else "Medium"
            
            # Market maker detection signals
            mm_signals = []
            for exp_date, data in expiration_analysis.items():
                if 'unusual_calls' in data and len(data['unusual_calls']) > 5:
                    mm_signals.append(f"Unusual call activity in {exp_date} - Potential market maker hedging")
                if 'unusual_puts' in data and len(data['unusual_puts']) > 5:
                    mm_signals.append(f"Unusual put activity in {exp_date} - Potential market maker hedging")
                
                # High volume relative to open interest suggests new positioning
                if 'total_call_volume' in data and 'total_call_oi' in data:
                    if data['total_call_oi'] > 0 and data['total_call_volume'] / data['total_call_oi'] > 0.5:
                        mm_signals.append(f"{exp_date}: High call volume/OI ratio - New bullish positions")
                
                if 'total_put_volume' in data and 'total_put_oi' in data:
                    if data['total_put_oi'] > 0 and data['total_put_volume'] / data['total_put_oi'] > 0.5:
                        mm_signals.append(f"{exp_date}: High put volume/OI ratio - New bearish positions or protection")
            
            # Insider trading indicators
            insider_signals = []
            for exp_date, data in expiration_analysis.items():
                if 'unusual_calls' in data:
                    for call in data['unusual_calls']:
                        if call['volume'] > 1000:  # Large block trades
                            insider_signals.append(
                                f"Large call block: Strike ${call['strike']} - {call['volume']} contracts (Exp: {exp_date})"
                            )
                
                if 'unusual_puts' in data:
                    for put in data['unusual_puts']:
                        if put['volume'] > 1000:
                            insider_signals.append(
                                f"Large put block: Strike ${put['strike']} - {put['volume']} contracts (Exp: {exp_date})"
                            )
            
            # Market Maker Manipulation Analysis
            mm_manipulation = analyze_mm_manipulation(
                stock, expiration_analysis, overall_pcr, total_call_vol, total_put_vol
            )
            
            return {
                "ticker": ticker,
                "analyzed_expirations": list(analysis_expirations),
                "overall_metrics": {
                    "total_call_volume": int(total_call_vol),
                    "total_put_volume": int(total_put_vol),
                    "put_call_ratio": round(overall_pcr, 2),
                    "sentiment": sentiment,
                    "confidence": confidence,
                },
                "expiration_details": expiration_analysis,
                "market_maker_signals": mm_signals[:10],  # Top 10 signals
                "potential_insider_activity": insider_signals[:10],  # Top 10 signals
                "mm_manipulation_analysis": mm_manipulation,
                "interpretation": {
                    "pcr_analysis": f"Put/Call Ratio of {round(overall_pcr, 2)} indicates {sentiment.split('-')[0].strip()} sentiment",
                    "unusual_activity": f"Found {len(mm_signals)} potential market maker signals",
                    "large_blocks": f"Detected {len(insider_signals)} large block trades that may indicate institutional or insider activity",
                }
            }
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler
