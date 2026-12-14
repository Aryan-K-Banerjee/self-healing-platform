from fastapi import FastAPI, HTTPException
import time
import random

from app.config import APP_VERSION, INSTANCE_ID, ERROR_RATE, LATENCY_MS, CRASH_ON_STARTUP, READY

#Error in App initialization
if CRASH_ON_STARTUP:
    raise RuntimeError("Simulate startup failure")

app = FastAPI()

@app.get("/")
def read_root():
    #Simulated Latency
    time.sleep(LATENCY_MS/1000)
    #Simulated Error Rate
    if random.random() < ERROR_RATE:
        raise HTTPException(status_code=500, detail="Simulated Failure")
    return{"Hello" : "World"}

@app.get("/version")
def get_version():
    return {"version": APP_VERSION, "instance_id": INSTANCE_ID}

@app.get("/health")
def get_health():
    return {"status": "healthy"}

@app.get("/ready")
def get_ready():
    #Simulated not ready
    if not READY:
        raise HTTPException(status_code=503, detail="Simulated not Ready")
    return {"status": "ready"}