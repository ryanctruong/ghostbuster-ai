import json
from typing import Literal

from google.genai import types
from pydantic import BaseModel, ConfigDict

import config
import utils.prompt_loader as prompt_loader
import integrations.gemini as gemini

SYSTEM_INSTRUCTION = prompt_loader.load_prompt("classifier.md")
class ClassificationResult(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    company_name: str
    classification: Literal["Rejected", "Interview", "Recruiter Screen", "Offer", "N/A"]

def _validate_response(response) -> ClassificationResult:
    if not isinstance(response.text, str) or not response.text.strip():
        raise ValueError("Classifier returned an empty response")

    return ClassificationResult.model_validate_json(response.text)

def classify_email(client, email_metadata) -> ClassificationResult:
    response = client.models.generate_content(
        model=config.MODEL,
        contents=(
            email_metadata
            if isinstance(email_metadata, str)
            else json.dumps(email_metadata, ensure_ascii=False)
        ),
        config=gemini.model_config(ClassificationResult, SYSTEM_INSTRUCTION),
    )

    return _validate_response(response)
