import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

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
        messages = [{"role": "system", "content": "You are freeLLM, a helpful and professional AI assistant powered by NVIDIA."}]
        for msg in request.history:
            messages.append(msg)
        messages.append({"role": "user", "content": request.message})

        # Enable streaming=True
        response = client.chat.completions.create(
            model=os.getenv("NVIDIA_MODEL", "nvidia/llama-3.1-405b-instruct"),
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
            stream=True  # <--- KEY CHANGE
        )

        # Generator function to stream tokens to the frontend
        def generate():
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    # We wrap the content in a JSON format for the frontend to parse easily
                    yield f"data: {json.dumps({'text': content})}\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse('index.html')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)