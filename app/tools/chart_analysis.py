"""Stock chart and technical analysis tool using yfinance."""
from app.types import AgentContext, ToolDefinition
from app.tools.yfinance_utils import get_ticker_with_rate_limit, handle_yfinance_error


def get_tool() -> tuple[ToolDefinition, callable]:
    definition = ToolDefinition(
        name="analyze_chart",
        description="Analyze stock charts across multiple timeframes (1hr, 4hr, 1day) with technical indicators including moving averages, RSI, MACD, trends, and determine bullish/bearish signals for each timeframe.",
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
            
            # Analyze multiple timeframes
            timeframes = {
                "1hr": ("5d", "1h"),    # 5 days of 1-hour data (~120 bars)
                "4hr": ("1mo", "1h"),   # 1 month of hourly data, will resample to 4hr (~180 bars)
                "1day": ("3mo", "1d"),  # 3 months of daily data
            }
            
            analysis_results = {}
            
            for tf_name, (period, interval) in timeframes.items():
                try:
                    # Get historical data
                    hist = stock.history(period=period, interval=interval)
                    
                    if hist.empty:
                        analysis_results[tf_name] = {"error": "No data available"}
                        continue
                    
                    # For 4hr, we need to resample 1hr data
                    if tf_name == "4hr":
                        hist = hist.resample('4h').agg({
                            'Open': 'first',
                            'High': 'max',
                            'Low': 'min',
                            'Close': 'last',
                            'Volume': 'sum'
                        }).dropna()
                    
                    if len(hist) < 2:
                        analysis_results[tf_name] = {"error": "Insufficient data"}
                        continue
                    
                    # Analyze this timeframe
                    tf_analysis = analyze_timeframe(hist, tf_name)
                    analysis_results[tf_name] = tf_analysis
                    
                except Exception as e:
                    analysis_results[tf_name] = {"error": str(e)}
            
            # Get current price
            current_price = None
            for tf_data in analysis_results.values():
                if "current_price" in tf_data:
                    current_price = tf_data["current_price"]
                    break
            
            # Determine overall sentiment
            bullish_count = sum(1 for tf in analysis_results.values() 
                              if tf.get("sentiment") == "Bullish")
            bearish_count = sum(1 for tf in analysis_results.values() 
                              if tf.get("sentiment") == "Bearish")
            
            if bullish_count >= 2:
                overall_sentiment = "BULLISH - Multiple timeframes confirm upward momentum"
            elif bearish_count >= 2:
                overall_sentiment = "BEARISH - Multiple timeframes confirm downward pressure"
            else:
                overall_sentiment = "MIXED - Conflicting signals across timeframes"
            
            return {
                "ticker": ticker,
                "current_price": current_price,
                "timeframe_analysis": analysis_results,
                "overall_sentiment": overall_sentiment,
                "bullish_timeframes": bullish_count,
                "bearish_timeframes": bearish_count,
            }
            
        except Exception as e:
            return handle_yfinance_error(ticker, e)

    return definition, handler


def analyze_timeframe(hist, timeframe_name):
    """Analyze a single timeframe and return technical indicators."""
    closes = hist['Close']
    highs = hist['High']
    lows = hist['Low']
    
    if len(closes) < 2:
        return {"error": "Insufficient data"}
    
    current_price = closes.iloc[-1]
    
    # Calculate Moving Averages
    ma_periods = {
        "1hr": [9, 20, 50],
        "4hr": [12, 26, 50],
        "1day": [20, 50, 200]
    }
    
    periods = ma_periods.get(timeframe_name, [20, 50, 200])
    
    mas = {}
    for period in periods:
        if len(closes) >= period:
            mas[f"ma_{period}"] = round(closes.rolling(window=period).mean().iloc[-1], 2)
        else:
            mas[f"ma_{period}"] = None
    
    # Calculate RSI
    def calculate_rsi(data, periods=14):
        if len(data) < periods + 1:
            return None
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=periods).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=periods).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return round(rsi.iloc[-1], 2)
    
    rsi = calculate_rsi(closes)
    
    # Calculate MACD
    def calculate_macd(data):
        if len(data) < 26:
            return None, None, None
        ema_12 = data.ewm(span=12, adjust=False).mean()
        ema_26 = data.ewm(span=26, adjust=False).mean()
        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        histogram = macd_line - signal_line
        return (round(macd_line.iloc[-1], 2), 
                round(signal_line.iloc[-1], 2), 
                round(histogram.iloc[-1], 2))
    
    macd, signal, histogram = calculate_macd(closes)
    
    # Calculate Stochastic Oscillator
    def calculate_stochastic(high, low, close, period=14):
        if len(close) < period:
            return None, None
        lowest_low = low.rolling(window=period).min()
        highest_high = high.rolling(window=period).max()
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=3).mean()
        return round(k_percent.iloc[-1], 2), round(d_percent.iloc[-1], 2)
    
    stoch_k, stoch_d = calculate_stochastic(highs, lows, closes)
    
    # Calculate ATR (Average True Range) for volatility
    def calculate_atr(high, low, close, period=14):
        if len(close) < period + 1:
            return None
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return round(atr.iloc[-1], 2)
    
    import pandas as pd
    atr = calculate_atr(highs, lows, closes)
    
    # Determine trend based on MAs
    trend = "Neutral"
    ma_values = [v for v in mas.values() if v is not None]
    if len(ma_values) >= 2:
        if current_price > ma_values[0] > ma_values[1]:
            trend = "Strong Uptrend"
        elif current_price > ma_values[0]:
            trend = "Uptrend"
        elif current_price < ma_values[0] < ma_values[1]:
            trend = "Strong Downtrend"
        elif current_price < ma_values[0]:
            trend = "Downtrend"
    
    # Generate signals
    signals = []
    bullish_signals = 0
    bearish_signals = 0
    
    # RSI Signals
    if rsi:
        if rsi < 30:
            signals.append("RSI Oversold (<30) - Bullish signal")
            bullish_signals += 2
        elif rsi < 40:
            signals.append("RSI Low (30-40) - Mildly bullish")
            bullish_signals += 1
        elif rsi > 70:
            signals.append("RSI Overbought (>70) - Bearish signal")
            bearish_signals += 2
        elif rsi > 60:
            signals.append("RSI High (60-70) - Mildly bearish")
            bearish_signals += 1
        else:
            signals.append(f"RSI Neutral ({rsi})")
    
    # MACD Signals
    if macd and signal and histogram:
        if histogram > 0:
            signals.append("MACD Bullish - Histogram positive")
            bullish_signals += 1
        else:
            signals.append("MACD Bearish - Histogram negative")
            bearish_signals += 1
        
        # Check for MACD crossover
        if len(closes) >= 2:
            prev_hist = (closes.ewm(span=12, adjust=False).mean().iloc[-2] - 
                        closes.ewm(span=26, adjust=False).mean().iloc[-2])
            prev_signal = (closes.ewm(span=12, adjust=False).mean() - 
                          closes.ewm(span=26, adjust=False).mean()).ewm(span=9, adjust=False).mean().iloc[-2]
            prev_histogram = prev_hist - prev_signal
            
            if histogram > 0 and prev_histogram <= 0:
                signals.append("MACD Bullish Crossover - Strong buy signal")
                bullish_signals += 2
            elif histogram < 0 and prev_histogram >= 0:
                signals.append("MACD Bearish Crossover - Strong sell signal")
                bearish_signals += 2
    
    # Moving Average Signals
    if len(ma_values) >= 2:
        if ma_values[0] > ma_values[1]:
            signals.append(f"Short MA > Long MA - Bullish")
            bullish_signals += 1
        else:
            signals.append(f"Short MA < Long MA - Bearish")
            bearish_signals += 1
    
    # Stochastic Signals
    if stoch_k and stoch_d:
        if stoch_k < 20 and stoch_d < 20:
            signals.append("Stochastic Oversold - Bullish")
            bullish_signals += 1
        elif stoch_k > 80 and stoch_d > 80:
            signals.append("Stochastic Overbought - Bearish")
            bearish_signals += 1
    
    # Price vs MA signals
    if ma_values:
        if current_price > ma_values[0]:
            bullish_signals += 1
        else:
            bearish_signals += 1
    
    # Determine sentiment
    if bullish_signals > bearish_signals + 1:
        sentiment = "Bullish"
        confidence = min(round((bullish_signals / (bullish_signals + bearish_signals)) * 100, 1), 100)
    elif bearish_signals > bullish_signals + 1:
        sentiment = "Bearish"
        confidence = min(round((bearish_signals / (bullish_signals + bearish_signals)) * 100, 1), 100)
    else:
        sentiment = "Neutral"
        confidence = 50.0
    
    return {
        "current_price": round(current_price, 2),
        "trend": trend,
        "sentiment": sentiment,
        "confidence": confidence,
        "technical_indicators": {
            "moving_averages": mas,
            "rsi": rsi,
            "macd": {
                "macd_line": macd,
                "signal_line": signal,
                "histogram": histogram,
            },
            "stochastic": {
                "k": stoch_k,
                "d": stoch_d,
            },
            "atr": atr,
        },
        "signals": signals,
        "signal_count": {
            "bullish": bullish_signals,
            "bearish": bearish_signals,
        },
    }
