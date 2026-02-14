from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field, HttpUrl

from availability_checker.checker import UrlStatus, check_url_status, is_page_available


app = FastAPI(title="availability-checker", version="0.1.0")


class CheckRequest(BaseModel):
    url: HttpUrl
    timeout_s: float = Field(default=10.0, ge=1.0, le=60.0)
    max_redirects: int = Field(default=3, ge=0, le=10)


class CheckResponse(BaseModel):
    available: bool
    status_code: int | None
    final_url: str
    snippet: str
    error: str | None = None


@app.post("/check", response_model=CheckResponse)
def check(req: CheckRequest) -> CheckResponse:
    status: UrlStatus = check_url_status(
        str(req.url), timeout_s=req.timeout_s, max_redirects=req.max_redirects
    )
    available = is_page_available(status)
    d = status.as_dict()
    return CheckResponse(available=available, **d)
