import json
from google import genai
from google.genai import types

import config
import utils.prompt_loader as prompt_loader

PROMPT = prompt_loader.load_prompt("classifier.md")

def init_client():
    return genai.Client(vertexai=True, project=config.GOOGLE_CLOUD_PROJECT, location=config.GOOGLE_CLOUD_LOCATION)

def classify_email(client, email_metadata):

    model_config = types.GenerateContentConfig(
        max_output_tokens=8192,
        temperature=0.1,
        top_p=1,
        response_mime_type="application/json",
        safety_settings=config.SAFETY_SETTINGS,
        thinking_config=types.ThinkingConfig(thinking_budget=256),
        system_instructions=PROMPT,
    )

    return client.models.generate_content(
        model=config.MODEL,
       contents=(
            email_metadata
            if isinstance(email_metadata, str)
            else json.dumps(email_metadata, ensure_ascii=False)
        ),
        generate_content_config=model_config
    )