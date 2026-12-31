"""
Normalized structure names and the kinds read from them (CMP, full-time
hospitalisation unit, day hospital, CATTP...: STRUCTURE_KINDS). One
definition for the parsers (CMP first in a sector, FINESS matching), the
tests and the web app, which reads the kind tag_kinds writes into the data
file ("kd") and the labels written into its meta record ("stkinds").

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
CMP_NAME = re.compile(r"\bCMP(P|E|A|I|IJ|EA|S|PE)?\d?\b|\bC M P\b|(?<!URGENCE )\bMEDICO PSYCH(O|IATRIQUE)(?!\w* REGIONAL)")


def is_cmp_name(name: str) -> bool:
    """
    Whether a structure is a CMP, the usual first contact of a sector: CMP,
    CMPP, CMPE, CMPA, CMPI, CMPIJ, CMPEA (CMP-EA), CMPS, CMPPE, numbered
    (« CMP1 de Metz »), dotted (« C.M.P. ») or spelled out (« Centre
    médico-psychologique », « Ctre Medico Psycho », « Centre
    médico-psychiatrique »), not a « Centre médico-social », a CUMP
    (« cellule d'urgence médico-psychologique ») nor an SMPR (« service
    médico-psychologique régional », in a prison). tag_kinds writes it
    into the data file, so the web app and the tests use this one
    definition.

    >>> [is_cmp_name(n) for n in ("CMP Achères", "Centre médico-psychologique", "CMPEA Rambouillet", "CMP-EA Tours", "CMPIJ Oyonnax", "CMPP Pichon-Rivière")]
    [True, True, True, True, True, True]
    >>> [is_cmp_name(n) for n in ("CMP1 de Metz", "C.M.P. pour Adultes de Sarreguemines", "CMPS de Locminé", "CMPPE « A petits pas » Langon", "Centre Médico-Psychiatrique « Les Embruns »")]
    [True, True, True, True, True]
    >>> [is_cmp_name(n) for n in ("Unité de préparation à la sortie (UPS)", "HJ Centre médico-social Cévennes Labrador", "CATTP Rochefort")]
    [False, False, False]
    >>> is_cmp_name("Unité Médico-Psychologique pour Adolescents (UMPA), hospitalisation complète")
    False
    >>> is_cmp_name("CUMP (cellule d'urgence médico-psychologique) 77"), is_cmp_name("SMPR (service médico-psychologique régional)")
    (False, False)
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


# The kinds of structure tag_kinds writes into the data ("kd"): stable key ->
# (French label, pattern on the norm() name). Order is precedence, the first
# match wins: CMP and full-time units first, with their own rules (pattern
# None), so a « CMP-CATTP » stays a CMP and an « Unité d'hospitalisation
# post-urgences » a full-time unit; then urgent care before day care
# (« Psychiatrie de liaison et d'urgence »), addiction care before the day
# hospital it may run (« HJ addictologie »), the day hospital before the
# CATTP it often shares a name with (« Centre de jour (HDJ et CATTP) »), and
# the plain « Consultations » last. Not tagged: names saying none of these
# (« Centre de jour », « Atelier thérapeutique », establishments). Ambiguous
# acronyms are left out: CAP (centre d'accueil psychiatrique, or Cap
# emploi), EMP (externat médico-pédagogique, not équipe mobile); MAS must
# not follow « Le » (CH Le Mas Careiron). The labels go into the meta of the
# data files (output_files.split_files), which the web app reads.
STRUCTURE_KINDS: dict[str, tuple[str, re.Pattern | None]] = {
    "cmp": ("CMP", None),
    "hosp": ("Hospitalisation complète", None),
    "urgence": ("Urgences et crise", re.compile(r"\bURGENCES?\b|\bCRISE\b|\bCAC\b|\bCPOA\b|\bSAU\b|\bCRUP\b|\bCENTRE D ACCUEIL (PSYCHIATRIQUE|PERMANENT)\b")),
    "had": ("Hospitalisation à domicile", re.compile(r"\bHAD\b|\bHOSPITALISATION (PSYCHIATRIQUE )?A DOMICILE\b")),
    "addicto": ("Addictologie", re.compile(r"\bCSAPA\b|\bELSA\b|\bCJC\b|\bCAARUD\b|ADDICTO|ALCOOLO|\bJEUNES CONSOMMATEURS\b")),
    "hdj": ("Hôpital de jour", re.compile(r"\bHDJ|\bHJ\b|\bH D J\b|\bHOPITA(L|UX) DE JOUR\b|\bHOSPITALISATION DE JOUR\b")),
    "cattp": ("CATTP ou CATTG", re.compile(r"\bCATT[PG]\b|\bC A T T P\b|\bTEMPS PARTIEL\b|\bACCUEIL THERAPEUTIQUE\b|\bACTIVITES THERAPEUTIQUES\b")),
    "mobile": ("Équipe mobile", re.compile(r"\bMOBILES?\b|\bEMPP\b|\bEMPSA\b|\bEMPPA\b|\bEMAPSY\b")),
    "liaison": ("Psychiatrie de liaison", re.compile(r"\bLIAISON\b")),
    "rehab": ("Réhabilitation et postcure", re.compile(r"POSTCURE|\bPOST CURE\b|\bAPPARTEMENTS? THERAPEUTIQUES?\b|\bREHABILITATION\b|\bREMEDIATION\b")),
    "aft": ("Accueil familial thérapeutique", re.compile(r"\bAFT\b|\bACCUEIL FAMILIAL THERAPEUTIQUE\b")),
    "jeunes": ("Accueil des adolescents et des jeunes", re.compile(r"\bMAISONS? DES ADO(LESCENT)?S?\b|\bMDA\b|\bPAEJ\b|\bPOINT ACCUEIL (ECOUTE|SANTE) JEUNES?\b|\bESPACE SANTE JEUNES?\b|\bCASA\b(?! NOVA)")),
    "medsoc": ("Médico-social et entraide", re.compile(r"\bESAT\b|\bSESSAD\b|\bSAVS\b|\bSAMSAH\b|\bFAM\b|(?<!\bLE )\bMAS\b|\bIME\b|\bIMPRO\b|\bD?ITEP\b|\bCAMSP\b|\bEHPAD\b|\bFV\b|\bFHTH\b|\bFOYER (DE VIE|D HEBERGEMENT)\b|\bMAISON RELAIS\b|\bRESIDENCE ACCUEIL\b|\bPENSION DE FAMILLE\b|\bGEM\b|\bENTRAIDE MUTUELLE\b|\bSAJ\b|\bCHRS\b|\bPCPE\b|\bEMPLOI ACCOMPAGNE\b")),
    "consult": ("Consultations", re.compile(r"\bCONSULTATIONS?\b")),
}


def kind_of(name: str) -> str | None:
    """
    The kind of a structure, a key of STRUCTURE_KINDS (first match in its
    order), None when its name says none.

    >>> [kind_of(n) for n in ("CMP CATTP adultes Saint-Jacques", "Centre Médico-Psychologique Adultes Javel")]
    ['cmp', 'cmp']
    >>> kind_of("Unité d'hospitalisation temps plein Jean-Baptiste Pussin (CH Le Mas Careiron, Uzès)")
    'hosp'
    >>> [kind_of(n) for n in ("Service d’accueil des urgences (SAU) Hôpital Tenon", "Centre d’accueil et de crise (CAC) Ginette Amado", "Centre psychiatrique d’orientation et d’accueil (CPOA)", "Centre d’accueil psychiatrique (CAP) Bastille")]
    ['urgence', 'urgence', 'urgence', 'urgence']
    >>> [kind_of(n) for n in ("HOSPITALISATION À DOMICILE COULOMMIERS - GHEF", "HAD COULOMMIERS")]
    ['had', 'had']
    >>> [kind_of(n) for n in ("CSAPA Liberté", "Consultations externes d'addictologie ELSA (Équipe de Liaison et de Soins en Addictologie)", "HJ addictologie et psychiatrie")]
    ['addicto', 'addicto', 'addicto']
    >>> [kind_of(n) for n in ("HJ Montsouris", "HDJ LES MUREAUX - CHI MEULAN-LES-MUREAUX", "Hôpital de jour Les Lilas", "CATTP et hôpital de jour de Valognes « L'Estran »")]
    ['hdj', 'hdj', 'hdj', 'hdj']
    >>> [kind_of(n) for n in ("CATTP Rochefort", "CATTG de Bures-sur-Yvette (GHNE)", "Centre d'activités thérapeutiques de Villejuif")]
    ['cattp', 'cattp', 'cattp']
    >>> [kind_of(n) for n in ("Équipe mobile psychiatrie précarité (EMPP) Nord Est", "Empp Moyenne Vallee", "Équipe mobile et d’accueil psychiatrique (EMAPSY)")]
    ['mobile', 'mobile', 'mobile']
    >>> [kind_of(n) for n in ("Unité de psychiatrie de liaison", "PSYCHIATRIE DE LIAISON - HÔPITAL SIMONE VEIL")]
    ['liaison', 'liaison']
    >>> [kind_of(n) for n in ("Foyer post-cure EH Cateland", "SERVICE DE RÉHABILITATION PSYCHOSOCIALE - CENTRE HOSPITALIER DE PLAISIR")]
    ['rehab', 'rehab']
    >>> [kind_of(n) for n in ("Accueil familial thérapeutique intersectoriel (AFT)", "AFT - HÔPITAL NOVO SITE DE PONTOISE")]
    ['aft', 'aft']
    >>> [kind_of(n) for n in ("PAEJ Le Kiosque", "MDA 78 NORD", "Espace Santé Jeunes Guy Moquet", "CASA Meudon - 1er point de contact", "ASSOCIATION CASA NOVA - CHSF")]
    ['jeunes', 'jeunes', 'jeunes', 'jeunes', None]
    >>> [kind_of(n) for n in ("ESAT LE PETIT ROSNE - CAP DEVANT", "MAS Les deux Marronniers", "GEM Le Cap de bonne espérance", "Maison relais Duranton")]
    ['medsoc', 'medsoc', 'medsoc', 'medsoc']
    >>> [kind_of(n) for n in ("Consultation transculturelle La Pirogue", "CONSULTATIONS PSYCHOTRAUMATISME - CHSF")]
    ['consult', 'consult']
    >>> [kind_of(n) for n in ("Centre de Jour d'Erstein", "Atelier thérapeutique", "CAP EMPLOI 95", "CH Le Mas Careiron")]
    [None, None, None, None]
    """
    if is_cmp_name(name):
        return "cmp"
    if is_hospital_unit(name):
        return "hosp"
    n = norm(name)
    return next((k for k, (_, pattern) in STRUCTURE_KINDS.items() if pattern is not None and pattern.search(n)), None)


def tag_kinds(records: list[dict]) -> int:
    """
    Write the kind of each structure into it (kind_of, "kd"), omitted when
    its name says none. The sector cards of the web app show the CMP and the
    full-time units and fold the rest, and its search ranks the CMP first
    and finds a structure by the label of its kind (« hôpital de jour »
    finds « HJ Montsouris »), without a JavaScript copy of these rules.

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
    >>> rec = {"st": [{"n": "CMP Javel"}, {"n": "Unité d’hospitalisation Rosa Parks"}, {"n": "CATTP Rochefort"}, {"n": "Atelier thérapeutique", "kd": "cmp"}]}
    >>> tag_kinds([rec]), [s.get("kd") for s in rec["st"]]
    (3, ['cmp', 'hosp', 'cattp', None])
    """
    tagged = 0
    for rec in records:
        for s in rec.get("st", []):
            s.pop("kd", None)
            if kind := kind_of(s["n"]):
                s["kd"] = kind
            tagged += kind is not None
    return tagged
