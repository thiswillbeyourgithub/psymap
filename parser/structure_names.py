"""
Normalized structure names and the kinds read from them: CMP or full-time
hospitalisation unit. One definition for the parsers (CMP first in a
sector, FINESS matching), the tests and the web app, which reads the kind
tag_kinds writes into the data file ("kd").

Kept apart from finess_parser.py, which needs PyMuPDF, so the light fetch
scripts can import it.
"""

from __future__ import annotations

import re
import unicodedata


def norm(text: str) -> str:
    """
    Upper case ASCII words, for the patterns.

    >>> norm("CMP Enfants-Ado l'Étoile"), norm("quai d’Asnières")
    ('CMP ENFANTS ADO L ETOILE', 'QUAI D ASNIERES')
    """
    # The typographic apostrophe has no ASCII form: a space, not nothing.
    ascii_ = unicodedata.normalize("NFKD", text.replace("’", " ")).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", " ", ascii_.upper()).strip()


# A CMP named by its acronym or spelled out, on a norm() name (is_cmp_name).
CMP_NAME = re.compile(r"\bCMP(P|E|A|I|IJ|EA|S|PE)?\d?\b|\bC M P\b|\bMEDICO PSYCH(O|IATRIQUE)")


def is_cmp_name(name: str) -> bool:
    """
    Whether a structure is a CMP, the usual first contact of a sector: CMP,
    CMPP, CMPE, CMPA, CMPI, CMPIJ, CMPEA (CMP-EA), CMPS, CMPPE, numbered
    (« CMP1 de Metz »), dotted (« C.M.P. ») or spelled out (« Centre
    médico-psychologique », « Ctre Medico Psycho », « Centre
    médico-psychiatrique »), not a « Centre médico-social ». tag_kinds writes it into the data file, so the
    web app and the tests use this one definition.

    >>> [is_cmp_name(n) for n in ("CMP Achères", "Centre médico-psychologique", "CMPEA Rambouillet", "CMP-EA Tours", "CMPIJ Oyonnax", "CMPP Pichon-Rivière")]
    [True, True, True, True, True, True]
    >>> [is_cmp_name(n) for n in ("CMP1 de Metz", "C.M.P. pour Adultes de Sarreguemines", "CMPS de Locminé", "CMPPE « A petits pas » Langon", "Centre Médico-Psychiatrique « Les Embruns »")]
    [True, True, True, True, True]
    >>> [is_cmp_name(n) for n in ("Unité de préparation à la sortie (UPS)", "HJ Centre médico-social Cévennes Labrador", "CATTP Rochefort")]
    [False, False, False]
    >>> is_cmp_name("Unité Médico-Psychologique pour Adolescents (UMPA), hospitalisation complète")
    False
    """
    return CMP_NAME.search(norm(name)) is not None and not is_hospital_unit(name)


def is_hospital_unit(name: str) -> bool:
    """
    Whether a structure is a full-time hospitalisation unit: its name says
    « hospitalisation » (or UHTP, unité d'hospitalisation temps plein), not
    « hospitalisation de jour » nor « à domicile » (HAD). tag_kinds writes
    it into the data file for the web app.

    >>> is_hospital_unit("Unité d’hospitalisation Rosa Parks"), is_hospital_unit("UNITÉ D'HOSPITALISATION 1 - CHSF"), is_hospital_unit("UHTP La Nacelle")
    (True, True, True)
    >>> is_hospital_unit("Hospitalisation de jour Les Lilas"), is_hospital_unit("Hospitalisation à domicile Coulommiers")
    (False, False)
    >>> is_hospital_unit("HAD - Hospitalisation à Domicile"), is_hospital_unit("CMP Javel")
    (False, False)
    """
    n = f" {norm(name)} "
    return (" HOSPITALISATION " in n or " UHTP " in n) and " HAD " not in n and not re.search(r" HOSPITALISATION (DE JOUR|A DOMICILE) ", n)


def tag_kinds(records: list[dict]) -> int:
    """
    Write the kind of each structure into it: "kd" "cmp" (is_cmp_name) or
    "hosp" (is_hospital_unit), omitted for the others. The sector cards of
    the web app show the CMP and the full-time units and fold the rest, and
    its search ranks the CMP first, without a JavaScript copy of these
    rules.

    Parameters
    ----------
    records : list[dict]
        Sectors and units, each with "st" structures, changed in place.

    Returns
    -------
    int
        Structures tagged.

    Examples
    --------
    >>> rec = {"st": [{"n": "CMP Javel"}, {"n": "Unité d’hospitalisation Rosa Parks"}, {"n": "CATTP", "kd": "cmp"}]}
    >>> tag_kinds([rec]), [s.get("kd") for s in rec["st"]]
    (2, ['cmp', 'hosp', None])
    """
    tagged = 0
    for rec in records:
        for s in rec.get("st", []):
            s.pop("kd", None)
            if is_cmp_name(s["n"]):
                s["kd"] = "cmp"
            elif is_hospital_unit(s["n"]):
                s["kd"] = "hosp"
            tagged += "kd" in s
    return tagged
