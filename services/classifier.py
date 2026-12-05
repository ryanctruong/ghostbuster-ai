import json
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict

import config
import utils.prompt_loader as prompt_loader

PROMPT = prompt_loader.load_prompt("classifier.md")
class ClassificationResult(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    company_name: str
    classification: Literal["Rejected", "Interview", "Recruiter Screen", "Offer", "N/A"]

def init_client():
    return genai.Client(vertexai=True, project=config.GOOGLE_CLOUD_PROJECT, location=config.GOOGLE_CLOUD_LOCATION)

def _validate_response(response) -> ClassificationResult:
    if not isinstance(response.text, str) or not response.text.strip():
        raise ValueError("Classifier returned an empty response")

    return ClassificationResult.model_validate_json(response.text)

def classify_email(client, email_metadata) -> ClassificationResult:

    model_config = types.GenerateContentConfig(
        max_output_tokens=8192,
        temperature=0.1,
        top_p=1,
        response_mime_type="application/json",
        response_schema=ClassificationResult,
        safety_settings=config.SAFETY_SETTINGS,
        thinking_config=types.ThinkingConfig(thinking_budget=256),
        system_instruction=PROMPT,
    )

    response = client.models.generate_content(
        model=config.MODEL,
        contents=(
            email_metadata
            if isinstance(email_metadata, str)
            else json.dumps(email_metadata, ensure_ascii=False)
        ),
        config=model_config,
    )

    return _validate_response(response)
