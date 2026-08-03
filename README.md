# HL7 v2 Parser and FHIR Converter

A web tool to parse, validate and convert HL7 v2 messages into FHIR R4 resources.

Built to demonstrate healthcare interoperability skills relevant to NHS and health tech integration roles.

## Features

- Parse HL7 v2 messages (ADT, ORM, ORU) into structured data
- Validate message structure, required segments and critical fields
- Convert HL7 v2 to FHIR R4 Bundle (Patient and Observation resources)
- Extract patient demographics
- Interactive web interface with sample messages
- Auto-generated API documentation (Swagger)

## Tech Stack

- Python 3.11
- FastAPI
- hl7apy
- pytest
- Vanilla JavaScript frontend

## Interoperability Standards

- HL7 v2.5 message parsing
- FHIR R4 resource generation
- Field level mapping between both standards

## Project Structure

    app/
      main.py             FastAPI application and endpoints
      parser.py           HL7 v2 message parsing
      validator.py        Structure and field validation
      fhir_converter.py   HL7 v2 to FHIR R4 transformation
    static/
      index.html          Web interface
    samples/              Example HL7 messages
    tests/                Unit tests

## Setup

1. Clone the repository
2. Create a virtual environment: python -m venv venv
3. Activate it: venv\Scripts\activate
4. Install dependencies: pip install -r requirements.txt
5. Run the app: cd app then uvicorn main:app --reload
6. Open http://127.0.0.1:8000

## API Endpoints

    POST /api/parse       Parse an HL7 v2 message
    POST /api/validate    Validate message structure
    POST /api/to-fhir     Convert to FHIR R4 Bundle
    POST /api/patient     Extract patient demographics
    GET  /api/samples     List sample messages
    GET  /docs            Interactive API documentation

## Testing

Run the test suite with: pytest tests/ -v

## Example Transformation

HL7 v2 input:

    PID|1||123456789^^^HOSPITAL^MR||SMITH^JOHN^A||19800315|M

FHIR R4 output:

    {
      "resourceType": "Patient",
      "identifier": [{"value": "123456789"}],
      "name": [{"family": "SMITH", "given": ["JOHN", "A"]}],
      "birthDate": "1980-03-15",
      "gender": "male"
    }

## Author

Victor Diaz - Clinical Imaging Professional transitioning into Health Informatics
