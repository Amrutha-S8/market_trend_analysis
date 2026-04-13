# Add to your existing main.py

from fastapi import Query
from typing import List, Dict
import random
from datetime import datetime, timedelta

# Store historical data in memory (in production, use a database)
historical_cache: Dict[str, List[Dict]] = {}

@app.get("/trends/historical/{category}")
async def get_historical_trends(
    category: str,
    days: int = Query(7, ge=1, le=30)
):
    """Get historical trend data for a specific category"""
    
    # Generate or retrieve historical data
    if category not in historical_cache or len(historical_cache[category]) < days:
        # Generate realistic historical data
        history = []
        base_value = 0.5
        
        for i in range(days):
            date = datetime.now() - timedelta(days=days - i)
            
            # Create realistic price movement with trend
            momentum = random.uniform(-0.1, 0.15)
            base_value += momentum
            base_value = max(0.2, min(0.9, base_value))
            
            # Add daily variation
            value = base_value + random.uniform(-0.05, 0.05)
            value = max(0.1, min(1.0, value))
            
            # Confidence score for that day
            confidence = 0.5 + random.uniform(0, 0.4)
            
            history.append({
                "timestamp": date.isoformat(),
                "value": round(value, 3),
                "confidence": round(confidence, 2)
            })
        
        historical_cache[category] = history
    
    # Return requested number of days
    return historical_cache[category][-days:]

@app.get("/trends/historical/bulk")
async def get_bulk_historical_data(
    categories: str = Query(..., description="Comma-separated category names")
):
    """Get historical data for multiple categories"""
    category_list = categories.split(',')
    result = {}
    
    for category in category_list:
        history = await get_historical_trends(category, days=7)
        result[category] = history
    
    return result

# Update existing /daily-trends endpoint to include more dynamic data
@app.get("/daily-trends", response_model=List[TrendResponse])
async def get_daily_trends():
    """Get dynamic daily market trends with historical context"""
    
    trends = generator.generate_trends()
    
    # Store current trends for historical tracking
    for trend in trends:
        if trend["category"] not in historical_cache:
            historical_cache[trend["category"]] = []
        
        # Add current data point to history
        current_point = {
            "timestamp": datetime.now().isoformat(),
            "value": trend["confidence"],
            "confidence": trend["confidence"]
        }
        
        historical_cache[trend["category"]].append(current_point)
        
        # Keep only last 30 days
        if len(historical_cache[trend["category"]]) > 30:
            historical_cache[trend["category"]] = historical_cache[trend["category"]][-30:]
    
    return trends