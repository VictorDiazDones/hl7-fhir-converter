from hl7apy.parser import parse_message
from hl7apy.exceptions import HL7apyException
from datetime import datetime
import uuid


def format_hl7_date(hl7_date: str) -> str:
    """Converts YYYYMMDD to YYYY-MM-DD (FHIR format)."""
    if not hl7_date or len(hl7_date) < 8:
        return None
    return f"{hl7_date[0:4]}-{hl7_date[4:6]}-{hl7_date[6:8]}"


def format_hl7_datetime(hl7_dt: str) -> str:
    """Converts YYYYMMDDHHMMSS to ISO 8601 (FHIR format)."""
    if not hl7_dt or len(hl7_dt) < 8:
        return None
    date = f"{hl7_dt[0:4]}-{hl7_dt[4:6]}-{hl7_dt[6:8]}"
    if len(hl7_dt) >= 14:
        return f"{date}T{hl7_dt[8:10]}:{hl7_dt[10:12]}:{hl7_dt[12:14]}Z"
    return date


def map_gender(hl7_gender: str) -> str:
    """Maps an HL7 v2 sex code to FHIR administrativeGender."""
    mapping = {"M": "male", "F": "female", "O": "other", "U": "unknown", "A": "other", "N": "unknown"}
    return mapping.get(hl7_gender.upper() if hl7_gender else "", "unknown")


def convert_pid_to_patient(message) -> dict:
    """Converts a PID segment to a FHIR Patient resource."""
    try:
        pid = message.pid
    except AttributeError:
        return None

    patient = {
        "resourceType": "Patient",
        "id": str(uuid.uuid4()),
    }

    # Identifiers (PID-3)
    if pid.pid_3.value:
        id_parts = str(pid.pid_3.value).split("^")
        patient["identifier"] = [{
            "use": "usual",
            "system": f"urn:oid:{id_parts[3]}" if len(id_parts) > 3 and id_parts[3] else "urn:hospital:mrn",
            "value": id_parts[0]
        }]

    # Name (PID-5): FAMILY^GIVEN^MIDDLE
    if pid.pid_5.value:
        name_parts = str(pid.pid_5.value).split("^")
        fhir_name = {"use": "official"}
        if len(name_parts) > 0 and name_parts[0]:
            fhir_name["family"] = name_parts[0]
        given = [p for p in name_parts[1:3] if p]
        if given:
            fhir_name["given"] = given
        patient["name"] = [fhir_name]

    # Date of birth (PID-7)
    if pid.pid_7.value:
        date = format_hl7_date(str(pid.pid_7.value))
        if date:
            patient["birthDate"] = date

    # Sex (PID-8)
    if pid.pid_8.value:
        patient["gender"] = map_gender(str(pid.pid_8.value))

    # Address (PID-11): STREET^^CITY^STATE^POSTCODE^COUNTRY
    if pid.pid_11.value:
        address_parts = str(pid.pid_11.value).split("^")
        address = {"use": "home"}
        if len(address_parts) > 0 and address_parts[0]:
            address["line"] = [address_parts[0]]
        if len(address_parts) > 2 and address_parts[2]:
            address["city"] = address_parts[2]
        if len(address_parts) > 4 and address_parts[4]:
            address["postalCode"] = address_parts[4]
        if len(address_parts) > 5 and address_parts[5]:
            address["country"] = address_parts[5]
        patient["address"] = [address]

    # Phone (PID-13)
    if pid.pid_13.value:
        phone = str(pid.pid_13.value).split("^")[0]
        if phone:
            patient["telecom"] = [{
                "system": "phone",
                "value": phone,
                "use": "home"
            }]

    return patient


def convert_obx_to_observation(obx, patient_id: str, obr=None) -> dict:
    """Converts an OBX segment to a FHIR Observation resource."""
    observation = {
        "resourceType": "Observation",
        "id": str(uuid.uuid4()),
        "status": "final",
        "subject": {"reference": f"Patient/{patient_id}"}
    }

    # Observation code (OBX-3): CODE^TEXT^SYSTEM
    if obx.obx_3.value:
        parts = str(obx.obx_3.value).split("^")
        code = {"coding": [{"code": parts[0]}]}
        if len(parts) > 1 and parts[1]:
            code["coding"][0]["display"] = parts[1]
            code["text"] = parts[1]
        if len(parts) > 2 and parts[2]:
            code["coding"][0]["system"] = parts[2]
        observation["code"] = code

    # Value (OBX-5)
    if obx.obx_5.value:
        value_type = str(obx.obx_2.value) if obx.obx_2.value else "ST"
        value = str(obx.obx_5.value)
        if value_type in ["NM"]:
            try:
                observation["valueQuantity"] = {"value": float(value)}
                if obx.obx_6.value:
                    observation["valueQuantity"]["unit"] = str(obx.obx_6.value)
            except ValueError:
                observation["valueString"] = value
        else:
            observation["valueString"] = value

    # Date (OBX-14 or from OBR)
    if obx.obx_14.value:
        date = format_hl7_datetime(str(obx.obx_14.value))
        if date:
            observation["effectiveDateTime"] = date
    elif obr and obr.obr_7.value:
        date = format_hl7_datetime(str(obr.obr_7.value))
        if date:
            observation["effectiveDateTime"] = date

    return observation


def convert_to_fhir(raw_message: str) -> dict:
    """
    Converts an HL7 v2 message to a FHIR R4 Bundle.
    """
    clean_message = raw_message.strip().replace('\n', '\r')

    try:
        message = parse_message(clean_message, find_groups=False)
    except HL7apyException as e:
        return {"error": f"Parsing error: {str(e)}"}

    bundle = {
        "resourceType": "Bundle",
        "id": str(uuid.uuid4()),
        "type": "collection",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "entry": []
    }

    # Patient
    patient = convert_pid_to_patient(message)
    if patient:
        bundle["entry"].append({
            "fullUrl": f"urn:uuid:{patient['id']}",
            "resource": patient
        })
        patient_id = patient["id"]
    else:
        return {"error": "The message has no PID segment, it cannot be converted"}

    # Observations (from OBX segments)
    obr = None
    for segment in message.children:
        if segment.name == "OBR":
            obr = segment
        elif segment.name == "OBX":
            observation = convert_obx_to_observation(segment, patient_id, obr)
            bundle["entry"].append({
                "fullUrl": f"urn:uuid:{observation['id']}",
                "resource": observation
            })

    bundle["total"] = len(bundle["entry"])
    return bundle


if __name__ == "__main__":
    import json

    print("=== ADT -> FHIR ===")
    with open("../samples/adt_a01.hl7", "r", encoding="utf-8-sig") as f:
        print(json.dumps(convert_to_fhir(f.read()), indent=2))

    print("\n=== ORU -> FHIR ===")
    with open("../samples/oru_r01.hl7", "r", encoding="utf-8-sig") as f:
        print(json.dumps(convert_to_fhir(f.read()), indent=2))
