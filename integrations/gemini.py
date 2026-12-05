
from google import genai
from google.genai import types

import config

def init_client():
    return genai.Client(vertexai=True, project=config.GOOGLE_CLOUD_PROJECT, location=config.GOOGLE_CLOUD_LOCATION)

def model_config(response_schema, system_instructions):
    return types.GenerateContentConfig(
        max_output_tokens=8192,
        temperature=0.1,
        top_p=1,
        response_mime_type="application/json",
        response_schema=response_schema,
        safety_settings=config.SAFETY_SETTINGS,
        thinking_config=types.ThinkingConfig(thinking_budget=256),
        system_instruction=system_instructions,
    )