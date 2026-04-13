"""
Daily Trends API Endpoint for FutureScape Cortex
GET /daily-trends - Returns dynamic trend predictions
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
from datetime import datetime
from enum import Enum
from pydantic import BaseModel
import random
import math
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
# Dynamic Data Generator
# ============================================

class DynamicTrendGenerator:
    """Generates dynamic trend data based on real-time factors"""
    
    def __init__(self):
        self.categories = [
            "AI", "Crypto", "Web3", "Cloud", "Cybersecurity", 
            "IoT", "Metaverse", "FinTech", "GreenTech", "BioTech",
            "Quantum", "EdgeComputing", "Gaming", "Ecommerce", "SocialMedia"
        ]
        
        # Market context based on time of day
        self.time_context = self._get_time_context()
        
        # Day of week influence
        self.day_context = self._get_day_context()
        
        # Simulated real-time sentiment from external sources
        self.real_time_signals = self._generate_real_time_signals()
    
    def _get_time_context(self) -> str:
        """Get market context based on time of day"""
        hour = datetime.now().hour
        if 6 <= hour < 12:
            return "asia_market_open"
        elif 12 <= hour < 16:
            return "europe_active"
        elif 16 <= hour < 21:
            return "us_market_open"
        else:
            return "off_hours"
    
    def _get_day_context(self) -> Dict:
        """Get day-specific market characteristics"""
        day = datetime.now().weekday()
        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        day_name = days[day]
        
        # Different dynamics for each day
        day_patterns = {
            "monday": {"volatility": 1.2, "sentiment_shift": 0.05},
            "tuesday": {"volatility": 1.0, "sentiment_shift": 0.02},
            "wednesday": {"volatility": 1.0, "sentiment_shift": 0.00},
            "thursday": {"volatility": 1.1, "sentiment_shift": -0.02},
            "friday": {"volatility": 1.3, "sentiment_shift": -0.05},
            "saturday": {"volatility": 0.8, "sentiment_shift": -0.03},
            "sunday": {"volatility": 0.7, "sentiment_shift": 0.03}
        }
        
        return day_patterns.get(day_name, {"volatility": 1.0, "sentiment_shift": 0.0})
    
    def _generate_real_time_signals(self) -> Dict[str, float]:
        """Simulate real-time market signals"""
        signals = {}
        for category in self.categories:
            # Base sentiment influenced by time and day
            base_sentiment = random.uniform(0.3, 0.8)
            
            # Apply day context shift
            base_sentiment += self.day_context["sentiment_shift"]
            
            # Add volatility
            volatility = self.day_context["volatility"] * random.uniform(-0.15, 0.15)
            sentiment = max(0.1, min(0.95, base_sentiment + volatility))
            
            signals[category] = sentiment
        
        return signals
    
    def calculate_frequency_score(self, category: str) -> float:
        """Calculate dynamic frequency based on real-world patterns"""
        # Simulated news/social media frequency
        base_frequency = {
            "AI": 0.85, "Crypto": 0.75, "Web3": 0.65, "Cloud": 0.70,
            "Cybersecurity": 0.60, "IoT": 0.45, "Metaverse": 0.40, "FinTech": 0.68,
            "GreenTech": 0.55, "BioTech": 0.50, "Quantum": 0.35, "EdgeComputing": 0.42,
            "Gaming": 0.62, "Ecommerce": 0.48, "SocialMedia": 0.52
        }.get(category, 0.50)
        
        # Apply time-based modifier
        time_modifiers = {
            "asia_market_open": {"AI": 0.1, "Crypto": 0.15, "FinTech": 0.12},
            "europe_active": {"GreenTech": 0.15, "Auto": 0.12},
            "us_market_open": {"AI": 0.12, "Cloud": 0.1, "Cybersecurity": 0.15},
            "off_hours": {"Crypto": 0.08, "Gaming": 0.12}
        }
        
        modifier = time_modifiers.get(self.time_context, {}).get(category, 0)
        frequency = min(1.0, base_frequency + modifier + random.uniform(-0.05, 0.05))
        
        return frequency
    
    def calculate_sentiment_score(self, category: str) -> float:
        """Calculate dynamic sentiment based on real-time signals"""
        base_sentiment = self.real_time_signals.get(category, 0.5)
        
        # Add trending momentum (simulated)
        momentum = random.uniform(-0.08, 0.12)
        sentiment = max(0.1, min(0.95, base_sentiment + momentum))
        
        return sentiment
    
    def determine_trend(self, frequency: float, sentiment: float) -> tuple:
        """Determine trend based on frequency and sentiment"""
        # RISING: High frequency + positive sentiment
        if frequency > 0.65 and sentiment > 0.65:
            trend = TrendType.RISING
            confidence = round((frequency * 0.4 + sentiment * 0.6), 2)
            confidence = min(0.95, confidence)
        
        # DECLINING: Low frequency OR negative sentiment
        elif frequency < 0.35 or sentiment < 0.35:
            trend = TrendType.DECLINING
            if frequency < 0.35 and sentiment < 0.35:
                confidence = round(0.7 + (0.35 - frequency) + (0.35 - sentiment), 2)
            elif frequency < 0.35:
                confidence = round(0.55 + (0.35 - frequency), 2)
            else:
                confidence = round(0.6 + (0.35 - sentiment), 2)
            confidence = min(0.85, max(0.40, confidence))
        
        # STABLE: Medium frequency and sentiment
        elif 0.35 <= frequency <= 0.65 and 0.35 <= sentiment <= 0.65:
            trend = TrendType.STABLE
            confidence = round(0.65 + random.uniform(-0.05, 0.05), 2)
        
        # VOLATILE: High frequency but mixed sentiment
        elif frequency > 0.65 and 0.35 <= sentiment <= 0.65:
            trend = TrendType.VOLATILE
            confidence = round(0.70 + random.uniform(-0.05, 0.05), 2)
        
        else:
            trend = TrendType.STABLE
            confidence = 0.55
        
        return trend, confidence
    
    def generate_trends(self) -> List[Dict]:
        """Generate complete trend list dynamically"""
        trends = []
        
        for category in self.categories:
            # Calculate metrics
            frequency = self.calculate_frequency_score(category)
            sentiment = self.calculate_sentiment_score(category)
            
            # Determine trend
            trend, confidence = self.determine_trend(frequency, sentiment)
            
            trends.append({
                "category": category,
                "trend": trend.value,
                "confidence": confidence,
                "_debug": {  # Internal debugging (remove in production)
                    "frequency": round(frequency, 2),
                    "sentiment": round(sentiment, 2)
                }
            })
        
        # Sort by confidence (highest first)
        trends.sort(key=lambda x: x["confidence"], reverse=True)
        
        # Remove debug info before returning
        for trend in trends:
            trend.pop("_debug", None)
        
        return trends

# ============================================
# FastAPI Application
# ============================================

app = FastAPI(
    title="FutureScape Cortex API",
    description="Market Trend Prediction API",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global generator instance
trend_generator = DynamicTrendGenerator()

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "FutureScape Cortex",
        "endpoints": {
            "/daily-trends": "GET - Get daily market trends",
            "/health": "GET - Health check"
        },
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "categories_available": len(trend_generator.categories)
    }

@app.get("/daily-trends", response_model=List[TrendResponse])
async def get_daily_trends():
    """
    Get dynamic daily market trends
    
    Returns a list of categories with their predicted trend direction
    and confidence score.
    
    Trends are dynamically calculated based on:
    - Real-time market signals
    - Time of day context
    - Day of week patterns
    - Simulated sentiment analysis
    - Category frequency
    """
    try:
        # Generate fresh trends for each request
        trends = trend_generator.generate_trends()
        
        # Log for monitoring
        print(f"[{datetime.now().isoformat()}] Daily trends generated: {len(trends)} categories")
        
        return trends
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate trends: {str(e)}")

@app.get("/daily-trends/{category}")
async def get_category_trend(category: str):
    """
    Get trend for a specific category
    
    Args:
        category: Category name (e.g., AI, Crypto, Web3)
    """
    trends = trend_generator.generate_trends()
    
    for trend in trends:
        if trend["category"].lower() == category.lower():
            return trend
    
    raise HTTPException(status_code=404, detail=f"Category '{category}' not found")

@app.get("/trends/summary")
async def get_trends_summary():
    """Get summary statistics of current trends"""
    trends = trend_generator.generate_trends()
    
    rising = [t for t in trends if t["trend"] == "RISING"]
    declining = [t for t in trends if t["trend"] == "DECLINING"]
    stable = [t for t in trends if t["trend"] == "STABLE"]
    volatile = [t for t in trends if t["trend"] == "VOLATILE"]
    
    return {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_categories": len(trends),
            "rising_count": len(rising),
            "declining_count": len(declining),
            "stable_count": len(stable),
            "volatile_count": len(volatile),
            "avg_confidence": round(sum(t["confidence"] for t in trends) / len(trends), 2)
        },
        "top_rising": rising[:3],
        "top_declining": declining[:3]
    }

# ============================================
# Run the application
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("FutureScape Cortex API Server")
    print("=" * 60)
    print(f"Server starting at: {datetime.now().isoformat()}")
    print(f"Categories tracked: {len(trend_generator.categories)}")
    print(f"Time context: {trend_generator.time_context}")
    print(f"Day context: {trend_generator.day_context}")
    print("=" * 60)
    print("\nAvailable endpoints:")
    print("  GET /")
    print("  GET /health")
    print("  GET /daily-trends")
    print("  GET /daily-trends/{category}")
    print("  GET /trends/summary")
    print("\n" + "=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)