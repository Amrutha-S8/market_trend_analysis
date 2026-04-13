# Add to your FastAPI main.py
from fastapi import BackgroundTasks
import asyncio
from collections import deque

# Store real-time update history
update_history = deque(maxlen=100)

@app.get("/trends/latest-update")
async def get_latest_update():
    """Get the latest market update information"""
    if update_history:
        return update_history[-1]
    return {
        "timestamp": datetime.now().isoformat(),
        "changes": 0,
        "mostChanged": "None"
    }

@app.get("/trends/stream")
async def stream_trends():
    """Server-Sent Events endpoint for real-time updates"""
    async def event_stream():
        while True:
            trends = generator.generate_trends()
            yield f"data: {json.dumps(trends)}\n\n"
            await asyncio.sleep(30)  # Send update every 30 seconds
    
    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*"
        }
    )