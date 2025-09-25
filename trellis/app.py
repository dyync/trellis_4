# trellis/app/backend.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from datetime import datetime
import logging
import torch
import numpy as np
import imageio
from PIL import Image
import os
import shutil
import tempfile
from typing import *
import redis

# Trellis imports
os.environ['SPCONV_ALGO'] = 'native'
from easydict import EasyDict as edict
from trellis.pipelines import TrellisImageTo3DPipeline
from trellis.representations import Gaussian, MeshExtractResult
from trellis.utils import render_utils, postprocessing_utils

# Initialize FastAPI app
app = FastAPI()
pipeline = None
MAX_SEED = np.iinfo(np.int32).max

# Redis connection
redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'redis'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    decode_responses=True
)

# Create temporary directory for file storage
TEMP_DIR = "/tmp/trellis"
os.makedirs(TEMP_DIR, exist_ok=True)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://frontend:7860", "http://localhost:7860", "http://127.0.0.1:7860"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=TEMP_DIR), name="static")

def initialize_pipeline():
    """Initialize the Trellis pipeline"""
    global pipeline
    try:
        if pipeline is None:
            print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] [START] Initializing Trellis pipeline...')
            pipeline = TrellisImageTo3DPipeline.from_pretrained("JeffreyXiang/TRELLIS-image-large")
            pipeline.cuda()
            # Preload rembg
            pipeline.preprocess_image(Image.fromarray(np.zeros((512, 512, 3), dtype=np.uint8)))
            redis_client.set("pipeline_status", "loaded")
            print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] [START] Trellis pipeline initialized!')
        return {"status": "success", "message": "Pipeline initialized"}
    except Exception as e:
        print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] [START] Failed to initialize pipeline: {e}')
        redis_client.set("pipeline_status", "error")
        return {"status": "error", "message": str(e)}

@app.on_event("startup")
async def startup_event():
    """Initialize pipeline on startup"""
    initialize_pipeline()

@app.get("/")
async def root():
    return {"message": "Trellis 3D Backend Service"}

@app.get("/status")
async def status():
    pipeline_status = redis_client.get("pipeline_status") or "unknown"
    return JSONResponse({
        "result_status": 200, 
        "result_data": {
            "service": "trellis-backend",
            "status": "running",
            "pipeline_status": pipeline_status,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    })

@app.post("/generate")
async def generate_3d_endpoint(request: Request):
    """Generate 3D asset from image"""
    try:
        req_data = await request.json()
        
        # Your existing generate_3d_asset function implementation
        # ... (include the full implementation from previous code)
        
        return JSONResponse({"result_status": 200, "result_data": result})
        
    except Exception as e:
        return JSONResponse({"result_status": 500, "result_data": {"status": "error", "message": str(e)}})

if __name__ == "__main__":
    import uvicorn
    host = os.getenv('TRELLIS_HOST', '0.0.0.0')
    port = int(os.getenv('TRELLIS_PORT', 1377))
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting Trellis backend on {host}:{port}")
    uvicorn.run(app, host=host, port=port)