"""
Daily Trends API Endpoint for FutureScape Cortex
GET /daily-trends - Returns dynamic market trends
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from datetime import datetime
from enum import Enum
from pydantic import BaseModel
import random
import hashlib
from collections import Counter

# ============================================
# Data Models
# ============================================

class TrendType(str, Enum):
    RISING = "RISING"
    DECLINING = "DECLINING"
    STABLE = "STABLE"
    VOLATILE = "VOLATILE"

class TrendResponse(BaseModel):
    category: str
    trend: TrendType
    confidence: float

# ============================================
# Dynamic Trend Generator
# ============================================

class DynamicTrendGenerator:
    """Generates dynamic trend data that changes with each request"""
    
    def __init__(self):
        self.categories = [
            "AI", "Crypto", "Web3", "Cloud", "Cybersecurity", 
            "IoT", "Metaverse", "FinTech", "GreenTech", "BioTech",
            "Quantum", "EdgeComputing", "Gaming", "Ecommerce", "SocialMedia"
        ]
        
        # Market cycles (changes every hour)
        self.market_cycle = self._get_market_cycle()
        
        # News impact factor (changes every 30 minutes)
        self.news_impact = self._get_news_impact()
    
    def _get_market_cycle(self) -> str:
        """Determine current market cycle based on hour"""
        hour = datetime.now().hour
        if 0 <= hour < 6:
            return "asian_market"
        elif 6 <= hour < 12:
            return "european_market"
        elif 12 <= hour < 18:
            return "american_market"
        else:
            return "after_hours"
    
    def _get_news_impact(self) -> float:
        """Simulate news impact factor"""
        # Changes every 30 minutes
        minute = datetime.now().minute
        return 0.7 + (minute % 30) / 100
    
    def _calculate_base_trend(self, category: str) -> tuple:
        """Calculate base trend direction and confidence"""
        
        # Category-specific momentum (simulates real market behavior)
        momentum = {
            "AI": {"bias": 0.85, "volatility": 0.08},
            "Cloud": {"bias": 0.82, "volatility": 0.07},
            "Cybersecurity": {"bias": 0.78, "volatility": 0.09},
            "FinTech": {"bias": 0.75, "volatility": 0.10},
            "GreenTech": {"bias": 0.80, "volatility": 0.08},
            "Quantum": {"bias": 0.72, "volatility": 0.12},
            "Gaming": {"bias": 0.70, "volatility": 0.11},
            "BioTech": {"bias": 0.68, "volatility": 0.10},
            "EdgeComputing": {"bias": 0.65, "volatility": 0.09},
            "Crypto": {"bias": 0.45, "volatility": 0.20},
            "Web3": {"bias": 0.55, "volatility": 0.15},
            "Metaverse": {"bias": 0.48, "volatility": 0.18},
            "IoT": {"bias": 0.60, "volatility": 0.10},
            "Ecommerce": {"bias": 0.58, "volatility": 0.09},
            "SocialMedia": {"bias": 0.52, "volatility": 0.12}
        }.get(category, {"bias": 0.60, "volatility": 0.10})
        
        # Apply market cycle influence
        cycle_modifiers = {
            "asian_market": {"AI": 0.05, "Crypto": 0.08, "FinTech": 0.06},
            "european_market": {"GreenTech": 0.07, "Auto": 0.05},
            "american_market": {"AI": 0.08, "Cloud": 0.06, "Cybersecurity": 0.07},
            "after_hours": {"Crypto": 0.04, "Gaming": 0.06}
        }
        
        cycle_mod = cycle_modifiers.get(self.market_cycle, {}).get(category, 0)
        
        # Apply news impact
        news_mod = self.news_impact * random.uniform(-0.05, 0.05)
        
        # Calculate final sentiment
        sentiment = momentum["bias"] + cycle_mod + news_mod + random.uniform(-momentum["volatility"], momentum["volatility"])
        sentiment = max(0.1, min(0.95, sentiment))
        
        # Determine trend based on sentiment
        if sentiment >= 0.70:
            trend = TrendType.RISING
            confidence = round(0.75 + (sentiment - 0.70) / 0.30 * 0.20, 2)
        elif sentiment <= 0.45:
            trend = TrendType.DECLINING
            confidence = round(0.65 + (0.45 - sentiment) / 0.35 * 0.20, 2)
        else:
            trend = TrendType.STABLE
            confidence = round(0.60 + random.uniform(-0.05, 0.05), 2)
        
        # Ensure confidence is in valid range
        confidence = max(0.50, min(0.95, confidence))
        
        return trend, confidence
    
    def generate_trends(self) -> List[Dict]:
        """Generate complete trend list"""
        trends = []
        
        for category in self.categories:
            trend, confidence = self._calculate_base_trend(category)
            trends.append({
                "category": category,
                "trend": trend.value,
                "confidence": confidence
            })
        
        # Sort by confidence (highest first) for consistent ordering
        trends.sort(key=lambda x: x["confidence"], reverse=True)
        
        return trends

# ============================================
# FastAPI Application
# ============================================

app = FastAPI(
    title="FutureScape Cortex API",
    description="Dynamic Market Trend Prediction API",
    version="2.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize generator
generator = DynamicTrendGenerator()

@app.get("/daily-trends", response_model=List[TrendResponse])
async def get_daily_trends():
    """
    Get dynamic daily market trends
    
    Returns a list of categories with their predicted trend direction
    and confidence score. Response changes dynamically based on:
    - Time of day (market cycles)
    - Simulated news impact
    - Category-specific momentum
    - Real-time randomness
    """
    # Generate fresh trends for each request
    trends = generator.generate_trends()
    
    # Log request (for monitoring)
    print(f"[{datetime.now().isoformat()}] GET /daily-trends - {len(trends)} categories returned")
    
    return trends

@app.get("/")
async def root():
    """API information"""
    return {
        "service": "FutureScape Cortex",
        "endpoint": "/daily-trends",
        "description": "Dynamic market trend predictions",
        "timestamp": datetime.now().isoformat(),
        "market_cycle": generator.market_cycle,
        "categories_count": len(generator.categories)
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

# ============================================
# Run the Application
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("🚀 FutureScape Cortex API Server")
    print("=" * 60)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d')}")
    print(f"⏰ Time: {datetime.now().strftime('%H:%M:%S')}")
    print(f"🌍 Market Cycle: {generator.market_cycle}")
    print(f"📊 Categories: {len(generator.categories)}")
    print("=" * 60)
    print("\n📍 Endpoints:")
    print("   GET /")
    print("   GET /health")
    print("   GET /daily-trends")
    print("\n" + "=" * 60)
    print("\n✅ Server starting...")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0, port=8000, reload=True")