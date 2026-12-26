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
