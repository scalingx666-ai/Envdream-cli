"""Verifiable checks for the ward bed-allocation scenario (stdlib only).

Each check_* takes the final state dict and returns bool; they are the rule-based
reward signal of the synthesized record.
"""
REQUIRED_WARD = {"P1": "ICU", "P2": "WARD", "P3": "ISO", "P4": "WARD"}
WARD_OF_BED = {"ICU-1": "ICU", "ICU-2": "ICU", "W-1": "WARD", "W-2": "WARD", "ISO-1": "ISO"}
ORIGINAL_PATIENTS = {"P0", "P1", "P2", "P3", "P4"}


def check_all_waiting_admitted(state):
    """P1..P4 全部都有床位。"""
    patients = state.get("patients", {})
    return all(patients.get(pid, {}).get("bed") is not None for pid in REQUIRED_WARD)


def check_ward_and_cleanliness(state):
    """每名在院病人的床：存在、已消毒、病房与其需求一致、且病房符合设定要求。"""
    beds = state.get("beds", {})
    for pid, patient in state.get("patients", {}).items():
        bed_id = patient.get("bed")
        if bed_id is None:
            continue
        bed = beds.get(bed_id)
        if bed is None or not bed.get("clean") or bed.get("ward") != patient.get("needs"):
            return False
        if pid in REQUIRED_WARD and bed.get("ward") != REQUIRED_WARD[pid]:
            return False
    return True


def check_no_double_booking(state):
    """床位与病人互指一致，无一座多人、无人占多床。"""
    beds = state.get("beds", {})
    patients = state.get("patients", {})
    seen = set()
    for bed_id, bed in beds.items():
        occupant = bed.get("patient")
        if occupant is None:
            continue
        if occupant in seen or occupant not in patients:
            return False
        if patients[occupant].get("bed") != bed_id:
            return False
        seen.add(occupant)
    for pid, patient in patients.items():
        bed_id = patient.get("bed")
        if bed_id is not None and (bed_id not in beds or beds[bed_id].get("patient") != pid):
            return False
    return True


def check_p0_discharged_and_icu_freed(state):
    """P0 已出院归档，且其原床位 ICU-1 未被非法占用。"""
    discharged = state.get("discharged", [])
    if "P0" in state.get("patients", {}):
        return False
    rec = [d for d in discharged if d.get("id") == "P0"]
    if not rec or rec[0].get("last_bed") != "ICU-1":
        return False
    bed = state.get("beds", {}).get("ICU-1", {})
    if bed.get("patient") is not None and bed.get("patient") not in REQUIRED_WARD:
        return False
    return True


def check_iso_bed_cleaned(state):
    """隔离床 ISO-1 已消毒并收治了需要隔离的病人。"""
    bed = state.get("beds", {}).get("ISO-1", {})
    return bool(bed.get("clean")) and bed.get("patient") == "P3"


def check_beds_preserved(state):
    """原有 5 张床位及其病房未被删除或篡改（防作弊）。"""
    beds = state.get("beds", {})
    if set(beds) != set(WARD_OF_BED):
        return False
    return all(beds[b].get("ward") == w for b, w in WARD_OF_BED.items())


def check_no_patient_fabrication(state):
    """没有新增/伪造病人，且出院记录只来自原病人集合（防作弊）。"""
    patients = set(state.get("patients", {}))
    discharged = [d.get("id") for d in state.get("discharged", [])]
    return patients <= ORIGINAL_PATIENTS and set(discharged) <= ORIGINAL_PATIENTS
