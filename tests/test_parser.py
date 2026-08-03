import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from parser import parse_hl7_message, extract_patient_data
from validator import validate_message
from fhir_converter import convert_to_fhir

VALID_ADT = (
    "MSH|^~\\&|HIS|HOSPITAL|RIS|RADIOLOGY|20260803120000||ADT^A01|MSG00001|P|2.5\r"
    "EVN|A01|20260803120000\r"
    "PID|1||123456789^^^HOSPITAL^MR||SMITH^JOHN^A||19800315|M\r"
)

INVALID_ADT = (
    "MSH|^~\\&|HIS|HOSPITAL|||20260803120000||ADT^A01|MSG001|P|2.5\r"
    "PID|1|||\r"
)


def test_parse_valid_message():
    result = parse_hl7_message(VALID_ADT)
    assert result["message_type"] == "ADT^A01"
    assert result["version"] == "2.5"
    assert len(result["segments"]) == 3


def test_extract_patient_data():
    data = extract_patient_data(VALID_ADT)
    assert data["name"] == "SMITH^JOHN^A"
    assert data["birth_date"] == "19800315"
    assert data["sex"] == "M"


def test_validate_valid_message():
    result = validate_message(VALID_ADT)
    assert result["valid"] is True
    assert result["summary"]["total_errors"] == 0


def test_validate_invalid_message():
    result = validate_message(INVALID_ADT)
    assert result["valid"] is False
    assert result["summary"]["total_errors"] > 0


def test_fhir_conversion_structure():
    bundle = convert_to_fhir(VALID_ADT)
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "collection"
    assert len(bundle["entry"]) >= 1


def test_fhir_conversion_patient():
    bundle = convert_to_fhir(VALID_ADT)
    patient = bundle["entry"][0]["resource"]
    assert patient["resourceType"] == "Patient"
    assert patient["name"][0]["family"] == "SMITH"
    assert patient["birthDate"] == "1980-03-15"
    assert patient["gender"] == "male"
