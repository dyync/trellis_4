# frontend/app/frontend.py
import gradio as gr
import requests
import json
import base64
import os
from datetime import datetime
from PIL import Image
import numpy as np

# Backend configuration
TRELLIS_HOST = os.getenv('TRELLIS_HOST', 'trellis')
TRELLIS_PORT = os.getenv('TRELLIS_PORT', '1377')
BACKEND_URL = f"http://{TRELLIS_HOST}:{TRELLIS_PORT}"

def call_backend(endpoint, data=None):
    """Helper function to call backend API"""
    try:
        url = f"{BACKEND_URL}/{endpoint}"
        if data is None:
            response = requests.get(url, timeout=30)
        else:
            response = requests.post(url, json=data, timeout=120)
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"result_status": response.status_code, "result_data": f"HTTP Error: {response.status_code}"}
    except Exception as e:
        return {"result_status": 500, "result_data": f"Connection error: {str(e)}"}

def check_backend_status():
    """Check if backend is running"""
    return call_backend("status")

def update_status():
    """Update status display"""
    status_result = check_backend_status()
    if status_result["result_status"] == 200:
        status_data = status_result["result_data"]
        return f"✅ Backend Status: {status_data['status']}\n🤖 Pipeline Status: {status_data['pipeline_status']}\n🕐 Last Update: {status_data['timestamp']}"
    else:
        return f"❌ Backend Status: Offline\nError: {status_result['result_data']}"

# Create the Gradio interface
with gr.Blocks(theme=gr.themes.Soft(), title="Trellis 3D Frontend") as demo:
    gr.Markdown("""
    # 🎨 Trellis 3D Generation Frontend
    *Running in Docker container - Connected to Trellis backend*
    """)
    
    with gr.Row():
        with gr.Column():
            image_input = gr.Image(label="Upload Image", type="pil")
            generate_btn = gr.Button("Generate 3D Model", variant="primary")
        
        with gr.Column():
            status_display = gr.Textbox(label="System Status", value=update_status, lines=3)
            output_video = gr.Video(label="Generated 3D Animation")
    
    # Status updates
    demo.load(update_status, outputs=status_display)
    
    generate_btn.click(
        fn=lambda: "Generation started...",
        outputs=status_display
    ).then(
        fn=update_status,
        outputs=status_display
    )

if __name__ == "__main__":
    host = os.getenv('FRONTEND_HOST', '0.0.0.0')
    port = int(os.getenv('FRONTEND_PORT', 7860))
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting frontend on {host}:{port}")
    demo.launch(server_name=host, server_port=port, share=False)