from copy import deepcopy
from hashlib import sha256

def build_metadata(email_metadata, *, stage, model, prompt, **context):
    if stage not in {"matching", "classification"}:
        raise ValueError(f"Unknown prediction stage: {stage}")
    return {
        "schema_version": 1,
        "email": deepcopy(email_metadata),
        stage: {
            "model": model,
            "prompt_hash": f"sha256:{sha256(prompt.encode('utf-8')).hexdigest()}",
            **deepcopy(context),
        },
    }
