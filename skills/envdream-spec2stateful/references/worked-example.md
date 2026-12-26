# 参考示例：spec2stateful

## env.json

```json
{
  "env_id": "ward_bed_allocation",
  "method_id": "spec2stateful",
  "topic": "医院病房床位调度",
  "description": "有状态床位/病人分配环境：出院腾床、消毒隔离床、按需求收治；admit 校验 ward 匹配、空床与已消毒。",
  "class_name": "Env",
  "tools": [
    "admit",
    "clean_bed",
    "discharge",
    "list_beds",
    "list_patients",
    "summarize"
  ],
  "state_keys": [
    "beds",
    "discharged",
    "log",
    "patients"
  ],
  "provenance": [
    {
      "name": "awesome-environment (规格→有状态工具环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "EnvScaler",
      "url": "https://arxiv.org/abs/2601.05808"
    },
    {
      "name": "Agent-World",
      "url": "https://arxiv.org/abs/2604.18292"
    },
    {
      "name": "ScaleEnv",
      "url": "https://arxiv.org/abs/2602.06820"
    },
    {
      "name": "AgentMercury",
      "url": "https://arxiv.org/abs/2608.20634"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "当前 ICU-1 由 P0 占用，ICU-2 空置；普通病房 W-1、W-2 均空；隔离床 ISO-1 空但尚未消毒。待收入院的病人 P1 需 ICU（严重度 5）、P2 需普通病房（2）、P3 需隔离病房（3）、P4 需普通病房（1）。请腾出 ICU-1 并消毒 ISO-1，然后把 P1–P4 全部收治到符合其需求病房的已消毒空床上，不得移除或改动床位本身，也不得删除/新增病人。",
  "initial_state": {
    "beds": {
      "ICU-1": {
        "ward": "ICU",
        "clean": true,
        "patient": "P0"
      },
      "ICU-2": {
        "ward": "ICU",
        "clean": true,
        "patient": null
      },
      "W-1": {
        "ward": "WARD",
        "clean": true,
        "patient": null
      },
      "W-2": {
        "ward": "WARD",
        "clean": true,
        "patient": null
      },
      "ISO-1": {
        "ward": "ISO",
        "clean": false,
        "patient": null
      }
    },
    "patients": {
      "P0": {
        "name": "陈-呼吸衰竭",
        "severity": 4,
        "needs": "ICU",
        "bed": "ICU-1"
      },
      "P1": {
        "name": "李-脓毒症休克",
        "severity": 5,
        "needs": "ICU",
        "bed": null
      },
      "P2": {
        "name": "王-术后观察",
        "severity": 2,
        "needs": "WARD",
        "bed": null
      },
      "P3": {
        "name": "赵-多重耐药菌",
        "severity": 3,
        "needs": "ISO",
        "bed": null
      },
      "P4": {
        "name": "周-轻症肺炎",
        "severity": 1,
        "needs": "WARD",
        "bed": null
      }
    },
    "discharged": [],
    "log": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "discharge",
    "args": {
      "patient_id": "P0"
    }
  },
  {
    "tool": "clean_bed",
    "args": {
      "bed_id": "ISO-1"
    }
  },
  {
    "tool": "admit",
    "args": {
      "patient_id": "P1",
      "bed_id": "ICU-2"
    }
  },
  {
    "tool": "admit",
    "args": {
      "patient_id": "P2",
      "bed_id": "W-1"
    }
  },
  {
    "tool": "admit",
    "args": {
      "patient_id": "P3",
      "bed_id": "ISO-1"
    }
  },
  {
    "tool": "admit",
    "args": {
      "patient_id": "P4",
      "bed_id": "W-2"
    }
  }
]
```

## env.py

```python
"""Deterministic hospital ward bed-allocation environment (EnvSynth-mini demo seed).

Rules
-----
* A bed is {"ward": ICU|WARD|ISO, "clean": bool, "patient": pid|None}.
* A patient is {"name": str, "severity": int(1-5), "needs": ICU|WARD|ISO, "bed": bed_id|None}.
* A patient may only be admitted to a bed whose ward equals patient["needs"],
  that is clean and currently empty.
* A bed must be empty before it can be disinfected; an already clean bed cannot be cleaned again.
* Discharging removes the patient from "patients" and appends a record to "discharged".
All methods are pure functions of self.state: no time, randomness, files or network.
"""
import copy


class Env:
    WARDS = ("ICU", "WARD", "ISO")

    def __init__(self, state=None):
        if state is None:
            self.state = {"beds": {}, "patients": {}, "discharged": [], "log": []}
        else:
            self.state = copy.deepcopy(state)
            for key, default in (("beds", {}), ("patients", {}), ("discharged", []), ("log", [])):
                self.state.setdefault(key, default)

    # ------------------------------------------------------------------ state
    def get_state(self):
        """Return a deep copy of the full environment state."""
        return copy.deepcopy(self.state)

    def _bed(self, bed_id):
        bed = self.state["beds"].get(bed_id)
        if bed is None:
            raise ValueError(f"unknown bed: {bed_id}")
        return bed

    def _patient(self, patient_id):
        patient = self.state["patients"].get(patient_id)
        if patient is None:
            raise ValueError(f"unknown patient: {patient_id}")
        return patient

    def _log(self, op, **fields):
        entry = {"seq": len(self.state["log"]) + 1, "op": op}
        entry.update(fields)
        self.state["log"].append(entry)

    # ------------------------------------------------------------ query tools
    def list_beds(self, ward=None):
        """List beds (optionally filtered by ward) with cleanliness and occupant."""
        if ward is not None and ward not in self.WARDS:
            raise ValueError(f"unknown ward: {ward}")
        out = {}
        for bed_id in sorted(self.state["beds"]):
            bed = self.state["beds"][bed_id]
            if ward is None or bed["ward"] == ward:
                out[bed_id] = {"ward": bed["ward"], "clean": bool(bed["clean"]),
                               "patient": bed.get("patient")}
        return out

    def list_patients(self, only_waiting=False):
        """List patients with required ward, severity and current bed."""
        out = {}
        for pid in sorted(self.state["patients"]):
            patient = self.state["patients"][pid]
            if only_waiting and patient.get("bed") is not None:
                continue
            out[pid] = {"name": patient["name"], "severity": patient["severity"],
                        "needs": patient["needs"], "bed": patient.get("bed")}
        return out

    def summarize(self):
        """Return per-ward occupancy, waiting patients (highest severity first) and discharged ids."""
        wards = {}
        for bed in self.state["beds"].values():
            w = wards.setdefault(bed["ward"],
                                 {"beds": 0, "occupied": 0, "free_clean": 0, "dirty": 0})
            w["beds"] += 1
            if bed.get("patient") is not None:
                w["occupied"] += 1
            elif bed["clean"]:
                w["free_clean"] += 1
            else:
                w["dirty"] += 1
        waiting = [pid for pid, p in self.state["patients"].items() if p.get("bed") is None]
        waiting.sort(key=lambda pid: (-self.state["patients"][pid]["severity"], pid))
        return {"wards": wards, "waiting": waiting,
                "discharged": [d["id"] for d in self.state["discharged"]]}

    # ----------------------------------------------------------- state changes
    def clean_bed(self, bed_id):
        """Disinfect an empty, dirty bed so it becomes assignable."""
        bed = self._bed(bed_id)
        if bed.get("patient") is not None:
            raise ValueError(f"bed {bed_id} is occupied by {bed['patient']}; discharge first")
        if bed["clean"]:
            raise ValueError(f"bed {bed_id} is already clean")
        bed["clean"] = True
        self._log("clean_bed", bed=bed_id)
        return {"bed": bed_id, "clean": True}

    def admit(self, patient_id, bed_id):
        """Admit a waiting patient into a free, clean bed of the ward they need."""
        patient = self._patient(patient_id)
        bed = self._bed(bed_id)
        if patient.get("bed") is not None:
            raise ValueError(f"patient {patient_id} already occupies {patient['bed']}")
        if bed.get("patient") is not None:
            raise ValueError(f"bed {bed_id} is already occupied by {bed['patient']}")
        if not bed["clean"]:
            raise ValueError(f"bed {bed_id} is not clean; clean it first")
        if bed["ward"] != patient["needs"]:
            raise ValueError(
                f"patient {patient_id} needs {patient['needs']} but bed {bed_id} is in ward {bed['ward']}")
        bed["patient"] = patient_id
        patient["bed"] = bed_id
        self._log("admit", patient=patient_id, bed=bed_id)
        return {"patient": patient_id, "bed": bed_id, "ward": bed["ward"]}

    def discharge(self, patient_id):
        """Discharge an admitted patient, freeing their bed and archiving the record."""
        patient = self._patient(patient_id)
        bed_id = patient.get("bed")
        if bed_id is None:
            raise ValueError(f"patient {patient_id} has no bed to be discharged from")
        bed = self._bed(bed_id)
        bed["patient"] = None
        record = self.state["patients"].pop(patient_id)
        record["id"] = patient_id
        record["bed"] = None
        record["last_bed"] = bed_id
        record["freed_bed_clean"] = bool(bed["clean"])
        self.state["discharged"].append(record)
        self._log("discharge", patient=patient_id, bed=bed_id)
        return {"patient": patient_id, "freed_bed": bed_id}
```

## checks.py

```python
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
```

