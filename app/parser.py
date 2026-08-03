from hl7apy.parser import parse_message
from hl7apy.exceptions import HL7apyException


def parse_hl7_message(raw_message: str) -> dict:
    """
    Parses an HL7 v2 message and returns its structure as a dict.
    """
    # HL7 uses \r as the segment separator
    clean_message = raw_message.strip().replace('\n', '\r')

    try:
        message = parse_message(clean_message, find_groups=False)
    except HL7apyException as e:
        return {"error": f"Parsing error: {str(e)}"}

    result = {
        "message_type": str(message.msh.msh_9.value),
        "message_id": str(message.msh.msh_10.value),
        "version": str(message.msh.msh_12.value),
        "sending_application": str(message.msh.msh_3.value),
        "receiving_application": str(message.msh.msh_5.value),
        "timestamp": str(message.msh.msh_7.value),
        "segments": []
    }

    for segment in message.children:
        fields = []
        for field in segment.children:
            value = str(field.value) if field.value else ""
            if value:
                fields.append({
                    "name": field.name,
                    "value": value
                })
        result["segments"].append({
            "type": segment.name,
            "fields": fields
        })

    return result


def extract_patient_data(raw_message: str) -> dict:
    """
    Extracts the patient demographics from the PID segment.
    """
    clean_message = raw_message.strip().replace('\n', '\r')

    try:
        message = parse_message(clean_message, find_groups=False)
    except HL7apyException as e:
        return {"error": str(e)}

    try:
        pid = message.pid
        return {
            "patient_id": str(pid.pid_3.value) if pid.pid_3 else "",
            "name": str(pid.pid_5.value) if pid.pid_5 else "",
            "birth_date": str(pid.pid_7.value) if pid.pid_7 else "",
            "sex": str(pid.pid_8.value) if pid.pid_8 else "",
            "address": str(pid.pid_11.value) if pid.pid_11 else "",
            "phone": str(pid.pid_13.value) if pid.pid_13 else "",
        }
    except AttributeError:
        return {"error": "The message has no PID segment"}


if __name__ == "__main__":
    # Quick test
    with open("../samples/adt_a01.hl7", "r", encoding="utf-8-sig") as f:
        message = f.read()

    import json
    print(json.dumps(parse_hl7_message(message), indent=2))
    print("\n--- PATIENT DATA ---")
    print(json.dumps(extract_patient_data(message), indent=2))
