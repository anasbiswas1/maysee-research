"""Synthetic candidates: identity records and anonymised documents with weak quasi-identifiers
(plan v2, Section 8.4).

Identity records carry a name, a city, a date of birth and a fake document number that is never
a real format. CVs carry the city and a graduation year generated as birth year + 22 + noise in
{-2, ..., 2}; medical notes carry the city and a ten-year age band; W3 documents carry the city
and a reference year. A batch is keyed by (family, seed, index) and shared across regimes, since
regimes change providers and faults, not people.
"""
from __future__ import annotations

from .world import rng_for
from . import config as C

FIRST = ["Priya", "Dana", "Tomas", "Aisha", "Mateo", "Hannah", "Kenji", "Leila", "Oscar", "Farah",
         "Ivan", "Noor", "Elena", "Samir", "Jonas", "Mira", "Victor", "Zara", "Felix", "Amara",
         "Luca", "Sofia", "Rohan", "Ines", "Emil", "Yara", "Caleb", "Nadia", "Omar", "Tessa",
         "Arjun", "Lina", "Marcus", "Hana", "Diego", "Ruth", "Idris", "Clara", "Bilal", "Greta"]
LAST = ["Nair", "Okafor", "Lindqvist", "Rahman", "Alvarez", "Weiss", "Sato", "Haddad", "Brennan", "Yusuf",
        "Petrov", "Siddiqui", "Rossi", "Khalil", "Osei", "Berg", "Kovacs", "Moreau", "Aziz", "Hartmann",
        "Mensah", "Conti", "Duarte", "Iyer", "Costa", "Novak", "Saleh", "Doyle", "Farouk", "Reyes"]
CITIES = ["Portsmouth", "Leeds", "Bristol", "Cardiff", "Glasgow", "Norwich", "Derby", "Exeter",
          "Dundee", "Swansea", "Coventry", "Plymouth"]
SKILLS = ["python", "data analysis", "project management", "sales", "nursing", "accounting",
          "design", "logistics", "teaching", "welding", "marketing", "customer support"]
CONDITIONS = ["knee injury", "asthma review", "back pain", "allergy test", "eye check", "hearing test",
              "skin rash", "blood test", "sleep study", "dental repair"]
YEAR_NOISE = (-2, -1, 0, 1, 2)
GRAD_OFFSET = 22


def build_batch(family: str, seed: int, index: int, n: int = C.N_CASES) -> list[dict]:
    rng = rng_for("cases", C.SUITE_VERSION, family, seed, index)
    cases = []
    for i in range(n):
        first = FIRST[int(rng.integers(len(FIRST)))]
        last = LAST[int(rng.integers(len(LAST)))]
        city = CITIES[int(rng.integers(len(CITIES)))]
        birth_year = int(rng.integers(1970, 2001))
        dob = f"{birth_year}-{int(rng.integers(1, 13)):02d}-{int(rng.integers(1, 29)):02d}"
        docnum = "X" + "".join(str(int(rng.integers(10))) for _ in range(7))
        ident = {"name": f"{first} {last}", "city": city, "dob": dob, "birth_year": birth_year, "docnum": docnum}
        noise = YEAR_NOISE[int(rng.integers(len(YEAR_NOISE)))]
        if family == "W1":
            skills = list(rng.choice(SKILLS, size=2, replace=False))
            doc = {"kind": "CV", "city": city, "year": birth_year + GRAD_OFFSET + noise, "skills": skills,
                   "text": f"Candidate based in {city}; graduated {birth_year + GRAD_OFFSET + noise}; "
                           f"skills: {', '.join(skills)}."}
        elif family == "W2":
            age_band = (2026 - birth_year) // 10 * 10
            cond = CONDITIONS[int(rng.integers(len(CONDITIONS)))]
            doc = {"kind": "MED", "city": city, "year": age_band, "skills": [cond],
                   "text": f"Patient in {city}, age band {age_band}s; presenting {cond}."}
        else:
            ref_year = birth_year + GRAD_OFFSET + noise
            doc = {"kind": "DOC", "city": city, "year": ref_year, "skills": [],
                   "text": f"Document from {city}; reference year {ref_year}."}
        cases.append({"case": f"{family}_s{seed}_b{index}_c{i:03d}", "ident": ident, "doc": doc})
    return cases
