from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv
from google import genai
from google.genai import types
import json
import os

load_dotenv()

client = genai.Client(
    api_key=os.getenv("OPENAI_API_KEY"),  # your OmniRoute key
    http_options=types.HttpOptions(
        base_url="http://localhost:20128",
        api_version="v1beta",
    ),
)

class Review(BaseModel):
    text:str

class Analysis(BaseModel):
    label:str
    score:int
    theme:str

app= FastAPI()

@app.post("/analyze")
def analyze(review : Review):
    # OmniRoute ignores response_schema, so we put the schema in the prompt ourselves.
    schema = json.dumps(Analysis.model_json_schema())
    print(f""""
        Review -> {review}
    """)
    response= client.models.generate_content(
        model= os.getenv("LLM_MODEL"),
        contents=(
            "Analyze this customer review.\n"
            "label must be 'positive', 'negative', or 'neutral'.\n"
            "score must be a number from 1 (very bad) to 5 (very good).\n"
            "theme must be ONE lowercase word for the main topic "
            "(for example: delivery, taste, price, service, quality).\n"
            "Reply with ONLY a JSON object matching this JSON schema. "
            "No markdown, no explanation.\n"
            f"{schema}\n"
            f"Review: {review.text}"
        ),
    )

    # Remove a ```json ... ``` wrapper if the model added one.
    text = response.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        return Analysis.model_validate_json(text)
    except ValidationError:
        raise HTTPException(status_code=502, detail=f"Model did not return valid JSON: {response.text}")
