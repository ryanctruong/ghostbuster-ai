import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator

import config
import utils.prompt_loader as prompt_loader
import integrations.gemini as gemini

SYSTEM_INSTRUCTION = prompt_loader.load_prompt("company_matcher.md")

class CompanyMatchResult(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    company_name: str = Field(min_length=1)
    match_status: Literal["matched", "no_match", "ambiguous"]
    row_number: int | None = Field(ge=1)

    @model_validator(mode="after")
    def validate_match(self, info: ValidationInfo):
        if self.match_status == "matched":
            if self.row_number is None or self.company_name.strip() in {"", "Unknown"}:
                raise ValueError("Matched results require a known company and row")
            if info.context is None or "allowed_rows" not in info.context:
                raise ValueError("Matched results require allowed_rows validation context")
            if self.row_number not in info.context["allowed_rows"]:
                raise ValueError("Matched row_number is not in the supplied company list")
        elif self.row_number is not None:
            raise ValueError("Unmatched results must have row_number=null")

        return self

def _validate_response(response, company_list) -> CompanyMatchResult:
    if not isinstance(response.text, str) or not response.text.strip():
        raise ValueError("Response text is empty or not a string")
    
    return CompanyMatchResult.model_validate_json(
        response.text,
        context={"allowed_rows": {company["row_number"] for company in company_list}},
    )

def match_company(client, email_metadata, company_list) -> CompanyMatchResult:
    response = client.models.generate_content(
        model=config.MODEL,
        contents=json.dumps(
            {"email": email_metadata, "companies": company_list},
            ensure_ascii=False,
        ),
        config=gemini.model_config(CompanyMatchResult, SYSTEM_INSTRUCTION)
    )

    return _validate_response(response, company_list)
