from hl7apy.parser import parse_message
from hl7apy.exceptions import HL7apyException

# Required segments per message type
REQUIRED_SEGMENTS = {
    "ADT": ["MSH", "EVN", "PID"],
    "ORM": ["MSH", "PID", "ORC", "OBR"],
    "ORU": ["MSH", "PID", "OBR", "OBX"],
}

# Critical fields that cannot be empty
CRITICAL_FIELDS = {
    "MSH": ["MSH_3", "MSH_7", "MSH_9", "MSH_10", "MSH_12"],
    "PID": ["PID_3", "PID_5"],
}


def validate_message(raw_message: str) -> dict:
    """
    Validates an HL7 v2 message: structure, required segments and critical fields.
    """
    clean_message = raw_message.strip().replace('\n', '\r')

    result = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "summary": {}
    }

    # 1. Check that the message can be parsed
    try:
        message = parse_message(clean_message, find_groups=False)
    except HL7apyException as e:
        result["valid"] = False
        result["errors"].append(f"Message cannot be parsed: {str(e)}")
        return result

    # 2. Identify the message type
    try:
        full_type = str(message.msh.msh_9.value)
        base_type = full_type.split("^")[0]
    except AttributeError:
        result["valid"] = False
        result["errors"].append("Cannot determine the message type (MSH-9)")
        return result

    result["summary"]["message_type"] = full_type
    result["summary"]["version"] = str(message.msh.msh_12.value)

    # 3. Validate required segments
    present_segments = [seg.name for seg in message.children]
    result["summary"]["segments_found"] = present_segments

    required = REQUIRED_SEGMENTS.get(base_type, ["MSH"])
    for segment in required:
        if segment not in present_segments:
            result["valid"] = False
            result["errors"].append(
                f"Missing required segment '{segment}' for message type {base_type}"
            )

    # 4. Validate critical fields
    for segment in message.children:
        critical = CRITICAL_FIELDS.get(segment.name, [])
        for field_name in critical:
            try:
                field = getattr(segment, field_name.lower())
                if not field.value or str(field.value).strip() == "":
                    result["valid"] = False
                    result["errors"].append(
                        f"Required field is empty: {field_name}"
                    )
            except AttributeError:
                result["valid"] = False
                result["errors"].append(
                    f"Required field is missing: {field_name}"
                )

    # 5. Warnings (do not invalidate the message, but are good practice)
    try:
        version = str(message.msh.msh_12.value)
        if version not in ["2.3", "2.3.1", "2.4", "2.5", "2.5.1"]:
            result["warnings"].append(
                f"HL7 version '{version}' is uncommon or not widely supported"
            )
    except AttributeError:
        pass

    if "PID" in present_segments:
        try:
            pid = message.pid
            if not pid.pid_7.value:
                result["warnings"].append("Date of birth (PID-7) not provided")
            if not pid.pid_8.value:
                result["warnings"].append("Patient sex (PID-8) not provided")
        except AttributeError:
            pass

    result["summary"]["total_errors"] = len(result["errors"])
    result["summary"]["total_warnings"] = len(result["warnings"])

    return result


if __name__ == "__main__":
    import json

    print("=== VALIDATING ADT ===")
    with open("../samples/adt_a01.hl7", "r", encoding="utf-8-sig") as f:
        print(json.dumps(validate_message(f.read()), indent=2))

    print("\n=== VALIDATING ORU ===")
    with open("../samples/oru_r01.hl7", "r", encoding="utf-8-sig") as f:
        print(json.dumps(validate_message(f.read()), indent=2))

    print("\n=== VALIDATING BROKEN MESSAGE ===")
    broken_message = "MSH|^~\\&|HIS|HOSPITAL|||20260803120000||ADT^A01|MSG001|P|2.5\rPID|1|||"
    print(json.dumps(validate_message(broken_message), indent=2))
