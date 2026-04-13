from fastapi import FastAPI
import random
from datetime import datetime

app = FastAPI()

@app.get("/daily-trends")
async def get_daily_trends():
    categories = ['AI', 'Crypto', 'Web3', 'Cloud', 'Cybersecurity', 'IoT', 'Metaverse', 'FinTech']
    trends = ['RISING', 'DECLINING', 'STABLE', 'VOLATILE']
    
    result = []
    for category in categories:
        confidence = round(random.uniform(0.5, 1.0), 2)
        
        if confidence > 0.8:
            trend = 'RISING' if random.random() > 0.2 else 'DECLINING'
        elif confidence < 0.65:
            trend = 'DECLINING' if random.random() > 0.6 else 'STABLE'
        else:
            trend = random.choice(trends)
        
        result.append({
            "category": category,
            "trend": trend,
            "confidence": confidence
        })
    
    # Optional: add timestamp to show it's dynamic
    return result