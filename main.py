import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

# Load variables from .env file for local development
load_dotenv()

app = FastAPI()

# Initialize NVIDIA Client
api_key = os.getenv("NVIDIA_API_KEY")
client = OpenAI(
    base_url=os.getenv("NVIDIA_API_BASE", "https://integrate.api.nvidia.com/v1"),
    api_key=api_key
)

class ChatRequest(BaseModel):
    message: str
    history: list = []

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        # Construct the conversation context
        messages = [{"role": "system", "content": "You are freeLLM, a professional, helpful, and intelligent AI assistant powered by NVIDIA."}]
        for msg in request.history:
            messages.append(msg)
        messages.append({"role": "user", "content": request.message})

        # Create a streaming completion
        response = client.chat.completions.create(
            model=os.getenv("NVIDIA_MODEL", "nvidia/llama-3.1-405b-instruct"),
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
            stream=True # <--- Enables real-time typing
        )

        # Generator to yield tokens as they arrive from NVIDIA
        def generate():
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    # Format as Server-Sent Event (SSE)
                    yield f"data: {json.dumps({'text': content})}\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Serve the CSS and JS files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve the main HTML page
@app.get("/")
async def read_index():
    return FileResponse('index.html')

if __name__ == "__main__":
    import uvicorn
    
    # CLOUD DEPLOYMENT FIX: 
    # Use the PORT provided by Render/Heroku, otherwise default to 8000
    port = int(os.environ.get("PORT", 8000))
    
    # MUST be 0.0.0.0 for cloud platforms to detect the open port
    host = "0.0.0.0"
    
    print("\n" + "="*50)
    print(f"🚀 freeLLM Server Starting...")
    print(f"🌐 Listening on: http://{host}:{port}")
    print("="*50 + "\n")
    
    uvicorn.run(app, host=host, port=port)
