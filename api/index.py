# api/index.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import json
import statistics

app = FastAPI()

# Enable CORS for POST requests from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

@app.post("/")
async def telemetry_endpoint(request: Request):
    # Parse the JSON body
    body = await request.json()
    regions = body.get("regions", [])
    threshold_ms = body.get("threshold_ms", 180)
    
    # Load the telemetry data from the bundled JSON file
    # Assumes q-vercel-latency.json is in the same directory or accessible
    # For Vercel serverless, we'll embed sample data or read from a known location
    # In practice, you'd have this file in your repo and read it
    try:
        with open("q-vercel-latency.json", "r") as f:
            telemetry_data = json.load(f)
    except FileNotFoundError:
        # Fallback: return empty result if file not found (for testing)
        return {region: {
            "avg_latency": 0,
            "p95_latency": 0,
            "avg_uptime": 0,
            "breaches": 0
        } for region in regions}
    
    # Process per-region metrics
    result = {}
    for region in regions:
        # Filter records for this region
        region_records = [
            record for record in telemetry_data
            if record.get("region") == region
        ]
        
        if not region_records:
            result[region] = {
                "avg_latency": 0,
                "p95_latency": 0,
                "avg_uptime": 0,
                "breaches": 0
            }
            continue
        
        # Extract latency and uptime values
        latencies = [record.get("latency_ms", 0) for record in region_records]
        uptimes = [record.get("uptime", 0) for record in region_records]
        
        # Calculate metrics
        avg_latency = statistics.mean(latencies) if latencies else 0
        p95_latency = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies) if latencies else 0
        avg_uptime = statistics.mean(uptimes) if uptimes else 0
        breaches = sum(1 for latency in latencies if latency > threshold_ms)
        
        result[region] = {
            "avg_latency": round(avg_latency, 2),
            "p95_latency": round(p95_latency, 2),
            "avg_uptime": round(avg_uptime, 4),
            "breaches": breaches
        }
    
    return result