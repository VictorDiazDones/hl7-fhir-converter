from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os

from parser import parse_hl7_message, extract_patient_data
from validator import validate_message
from fhir_converter import convert_to_fhir

app = FastAPI(
    title="HL7 v2 Parser & FHIR Converter",
    description="Parse, validate and convert HL7 v2 messages to FHIR R4",
    version="1.0.0"
)


class HL7Message(BaseModel):
    message: str


@app.get("/")
def home():
    return FileResponse("../static/index.html")


@app.post("/api/parse")
def api_parse(payload: HL7Message):
    """Parses an HL7 v2 message and returns its structure."""
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="The message is empty")
    return parse_hl7_message(payload.message)


@app.post("/api/validate")
def api_validate(payload: HL7Message):
    """Validates the structure and required fields of an HL7 v2 message."""
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="The message is empty")
    return validate_message(payload.message)


@app.post("/api/to-fhir")
def api_convert_to_fhir(payload: HL7Message):
    """Converts an HL7 v2 message to a FHIR R4 Bundle."""
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="The message is empty")
    return convert_to_fhir(payload.message)


@app.post("/api/patient")
def api_patient(payload: HL7Message):
    """Extracts patient demographics."""
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="The message is empty")
    return extract_patient_data(payload.message)


@app.get("/api/samples")
def api_samples():
    """Lists the available sample messages."""
    path = "../samples"
    if not os.path.exists(path):
        return {"samples": []}
    files = [f for f in os.listdir(path) if f.endswith(".hl7")]
    return {"samples": files}


@app.get("/api/samples/{name}")
def api_sample(name: str):
    """Returns the content of a sample message."""
    path = f"../samples/{name}"
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Sample not found")
    with open(path, "r", encoding="utf-8-sig") as f:
        return {"name": name, "content": f.read()}


@app.get("/health")
def health():
    return {"status": "ok"}
