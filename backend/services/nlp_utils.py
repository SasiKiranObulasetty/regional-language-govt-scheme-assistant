"""Bilingual English + Telugu (Unicode & transliterated) NLP normalization utilities."""

from __future__ import annotations

import re
from typing import Literal

TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")
TOKEN_RE = re.compile(r"[\w\u0C00-\u0C7F]+", re.UNICODE)

STOPWORDS_EN = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been",
    "to", "of", "for", "in", "on", "at", "by", "with", "from", "as",
    "and", "or", "if", "what", "which", "who", "whom", "how", "when",
    "where", "why", "can", "could", "should", "would", "do", "does",
    "did", "i", "my", "me", "we", "our", "you", "your", "this", "that",
    "tell", "about", "get", "give", "please", "explain", "details",
}

STOPWORDS_TE = {
    "ఏమిటి", "ఎంత", "ఎలా", "ఎవరు", "ఎప్పుడు", "ఎక్కడ", "కోసం", "మరియు",
    "గురించి", "వివరాలు", "చెప్పండి", "ఉంది", "ఉన్నాయి", "కి", "లో", "నుండి",
    "ద్వారా", "నాకు", "మాకు", "ఈ", "ఆ", "ఒక", "అవుతుంది", "కావాలి",
}

# Non-proper-noun Romanized Telugu vocabulary (clearly indicates transliterated Telugu)
TRANSLIT_VOCAB = {
    "panta", "sahayam", "vaidyam", "aasupatri", "illu", "gruha", "nirmanam",
    "pinchanu", "vruddhapya", "vidhava", "viklangula", "vyaparam", "runam",
    "swayam", "upadhi", "parisrama", "chaduvu", "badi", "aadayam", "arhata",
    "bhoomi", "ekaralu", "koulu", "patralu", "dabbulu", "padhakam", "pathakam",
    "vayasu", "hajaru", "vidyarthi", "musali", "entha", "emiti", "ela",
    "cheppandi", "kavali", "raithu", "arogyasri", "raitubharosa",
}

# Scheme proper-noun terms that frequently appear inside English questions
SCHEME_PROPER_NOUNS = {
    "rythu", "bharosa", "annadata", "sukhibhava", "vidya", "deevena", "vasathi",
    "aarogyasri", "indlu", "indiramma", "aasara", "cheyutha", "talliki",
    "vandanam", "amma", "vodi",
}

ENGLISH_FRAME_WORDS = {
    "what", "who", "how", "when", "where", "which", "why", "is", "are",
    "does", "do", "can", "could", "would", "should", "the", "a", "an",
    "for", "about", "limit", "amount", "gets", "provide", "coverage",
    "eligible", "eligibility", "tiers", "subsidy", "grant", "scheme",
}

# Bidirectional domain glossary mapping Telugu Unicode / transliteration roots to English equivalents
BILINGUAL_SYNONYMS: dict[str, tuple[str, ...]] = {
    # Farmer / Agriculture
    "రైతు": ("farmer", "rythu", "kisan", "agriculture", "cultivator"),
    "రైతులకు": ("farmer", "rythu", "kisan", "agriculture"),
    "రైతుల": ("farmer", "rythu", "kisan"),
    "భరోసా": ("bharosa", "rythu bharosa", "annadata", "support"),
    "అన్నదాత": ("annadata", "rythu bharosa", "farmer"),
    "కిసాన్": ("kisan", "pm-kisan", "farmer"),
    "పంట": ("crop", "kharif", "rabi", "farmer", "panta"),
    "కౌలు": ("tenant farmer", "ccrc", "koulu"),
    "భూమి": ("land", "landholding", "acres", "bhoomi"),
    "ఎకరాల": ("acres", "landholding"),
    "rythu": ("farmer", "pm-kisan", "annadata", "రైతు", "భరోసా"),
    "raithu": ("farmer", "rythu", "pm-kisan", "రైతు"),
    "panta": ("crop", "farmer", "agriculture", "పంట"),
    "bhoomi": ("land", "landholding", "acres", "భూమి"),
    "koulu": ("tenant farmer", "ccrc", "కౌలు"),
    # Scholarships / Education
    "విద్యా": ("vidya", "scholarship", "tuition", "education"),
    "దీవెన": ("deevena", "reimbursement", "scholarship"),
    "విద్యార్థి": ("student", "vidyarthi", "college"),
    "విద్యార్థులకు": ("student", "scholarship", "hostel"),
    "చదువు": ("education", "scholarship", "college", "school"),
    "వసతి": ("vasathi", "hostel", "boarding", "mess"),
    "భోజన": ("boarding", "mess", "hostel"),
    "తల్లికి": ("talliki vandanam", "mother", "school"),
    "వందనం": ("talliki vandanam", "amma vodi", "school"),
    "అమ్మ": ("amma vodi", "talliki vandanam", "mother"),
    "ఒడి": ("amma vodi", "school"),
    "పాఠశాల": ("school", "class 1 to 12", "talliki vandanam"),
    "బడి": ("school", "badi", "talliki vandanam"),
    "ఫీజు": ("tuition fee", "reimbursement", "scholarship"),
    "vidya": ("scholarship", "tuition fee", "విద్యా", "దీవెన"),
    "deevena": ("scholarship", "reimbursement", "దీవెన"),
    "vasathi": ("hostel", "boarding", "వసతి"),
    "chaduvu": ("education", "scholarship", "student", "చదువు"),
    "badi": ("school", "talliki vandanam", "amma vodi", "పాఠశాల"),
    "talliki": ("talliki vandanam", "mother", "school", "తల్లికి"),
    # Healthcare
    "ఆరోగ్యశ్రీ": ("aarogyasri", "healthcare", "cashless", "hospital", "surgery"),
    "ఆరోగ్య": ("health", "aarogyasri", "medical"),
    "వైద్యం": ("medical", "treatment", "hospital", "cashless", "aarogyasri"),
    "ఆసుపత్రి": ("hospital", "empanelled", "aarogyasri"),
    "శస్త్రచికిత్స": ("surgery", "medical", "aarogyasri"),
    "క్యాన్సర్": ("cancer", "aarogyasri"),
    "గుండె": ("cardiac", "surgery", "aarogyasri"),
    "కిడ్నీ": ("dialysis", "renal", "aarogyasri"),
    "aarogyasri": ("healthcare", "cashless", "hospital", "ఆరోగ్యశ్రీ"),
    "arogyasri": ("aarogyasri", "healthcare", "hospital", "ఆరోగ్యశ్రీ"),
    "vaidyam": ("medical", "hospital", "healthcare", "aarogyasri", "వైద్యం"),
    "aasupatri": ("hospital", "aarogyasri", "ఆసుపత్రి"),
    # Housing
    "ఇల్లు": ("house", "housing", "pucca", "indiramma", "pmay"),
    "ఇండ్లు": ("housing", "indiramma indlu", "pmay"),
    "గృహ": ("housing", "pmay", "indiramma"),
    "నిర్మాణ": ("construction", "housing", "pucca house"),
    "ఇందిరమ్మ": ("indiramma indlu", "housing", "pmay"),
    "illu": ("house", "housing", "indiramma", "pmay", "ఇల్లు"),
    "indlu": ("housing", "indiramma indlu", "pmay", "ఇండ్లు"),
    "gruha": ("housing", "pmay", "గృహ"),
    # MSME Loans
    "ముద్రా": ("mudra", "pmmy", "shishu", "kishore", "tarun", "loan"),
    "రుణ": ("loan", "credit", "mudra", "pmegp"),
    "రుణం": ("loan", "credit", "mudra", "pmegp"),
    "రుణాలు": ("loan", "credit", "mudra", "pmegp"),
    "వ్యాపార": ("business", "enterprise", "msme", "mudra"),
    "వ్యాపారులు": ("shopkeeper", "business", "msme", "mudra"),
    "పరిశ్రమ": ("manufacturing", "enterprise", "pmegp", "msme"),
    "సబ్సిడీ": ("subsidy", "margin money", "pmegp", "housing"),
    "ఉపాధి": ("employment", "pmegp", "self-employed"),
    "vyaparam": ("business", "msme", "mudra", "వ్యాపార"),
    "runam": ("loan", "credit", "mudra", "pmegp", "రుణం"),
    "parisrama": ("manufacturing", "pmegp", "msme", "పరిశ్రమ"),
    # Pension
    "పింఛను": ("pension", "ntr bharosa", "aasara", "atal pension"),
    "పెన్షన్": ("pension", "atal pension", "ntr bharosa", "aasara"),
    "పింఛన్": ("pension", "ntr bharosa", "aasara"),
    "వృద్ధాప్య": ("old age", "senior citizen", "pension", "60"),
    "వృద్ధులకు": ("senior citizen", "old age", "pension"),
    "వితంతువు": ("widow", "pension"),
    "వితంతువులకు": ("widow", "pension"),
    "దివ్యాంగులకు": ("disability", "sadarem", "pension"),
    "ఆసరా": ("aasara", "pension", "ntr bharosa"),
    "అటల్": ("atal pension", "apy", "unorganized"),
    "pinchanu": ("pension", "ntr bharosa", "aasara", "apy", "పింఛను"),
    "vruddhapya": ("old age", "senior citizen", "pension", "వృద్ధాప్య"),
    # Eligibility / Rules / Income / Documents
    "అర్హత": ("eligibility", "eligible", "criteria", "rules"),
    "అర్హతలు": ("eligibility", "criteria", "rules"),
    "ఆదాయం": ("income", "annual income", "aadayam"),
    "ఆదాయ": ("income", "annual income"),
    "వయస్సు": ("age", "years", "vayasu"),
    "పత్రాలు": ("documents", "aadhaar", "ekyc", "passbook"),
    "హాజరు": ("attendance", "75%"),
    "aadayam": ("income", "annual income", "ఆదాయం"),
    "arhata": ("eligibility", "criteria", "అర్హత"),
    "vayasu": ("age", "years", "వయస్సు"),
    "patralu": ("documents", "aadhaar", "పత్రాలు"),
    # English -> Telugu boost
    "farmer": ("రైతు", "rythu", "kisan", "annadata"),
    "scholarship": ("విద్యా", "దీవెన", "వసతి", "vidya"),
    "hostel": ("వసతి", "vasathi", "boarding"),
    "hospital": ("ఆరోగ్యశ్రీ", "వైద్యం", "aarogyasri"),
    "healthcare": ("ఆరోగ్యశ్రీ", "వైద్యం", "aarogyasri"),
    "housing": ("ఇండ్లు", "ఇల్లు", "గృహ", "indiramma"),
    "loan": ("రుణం", "ముద్రా", "mudra", "pmegp"),
    "msme": ("ముద్రా", "వ్యాపార", "పరిశ్రమ", "pmegp"),
    "pension": ("పింఛను", "పెన్షన్", "వయస్సు", "pinchanu"),
    "mother": ("తల్లికి", "అమ్మ", "talliki vandanam"),
    "school": ("పాఠశాల", "తల్లికి", "talliki vandanam"),
}


def detect_language(text: str) -> Literal["en", "te", "te_translit"]:
    """Detect Telugu Unicode script, Romanized Telugu transliteration, or English."""
    if TELUGU_CHAR_RE.search(text):
        return "te"
    tokens = {tok.lower() for tok in TOKEN_RE.findall(text)}
    if tokens & TRANSLIT_VOCAB:
        return "te_translit"
    if (tokens & SCHEME_PROPER_NOUNS) and not (tokens & ENGLISH_FRAME_WORDS):
        return "te_translit"
    return "en"


def tokenize(text: str) -> list[str]:
    """Extract lowercase content tokens preserving Telugu Unicode words."""
    tokens = [tok.lower() for tok in TOKEN_RE.findall(text)]
    return [
        tok
        for tok in tokens
        if len(tok) >= 2 and tok not in STOPWORDS_EN and tok not in STOPWORDS_TE
    ]


def expand_bilingual_query(query: str) -> tuple[str, list[str]]:
    """
    Expand a query with matched bilingual policy aliases.
    Returns (expanded_text_for_tfidf, normalized_query_tokens).
    Only known domain terms trigger expansion so out-of-scope queries stay unaffected.
    """
    raw_tokens = tokenize(query)
    expanded_terms: list[str] = list(raw_tokens)

    for tok in raw_tokens:
        if tok in BILINGUAL_SYNONYMS:
            expanded_terms.extend(BILINGUAL_SYNONYMS[tok])
        else:
            # Prefix match for Telugu agglutinative forms (e.g., రైతులకు -> రైతు)
            for root, syns in BILINGUAL_SYNONYMS.items():
                if len(root) >= 3 and (tok.startswith(root) or root.startswith(tok)):
                    expanded_terms.extend(syns)
                    break

    # Deduplicate preserving order
    seen: set[str] = set()
    unique_terms: list[str] = []
    for term in expanded_terms:
        for sub in TOKEN_RE.findall(term.lower()):
            if sub not in seen:
                seen.add(sub)
                unique_terms.append(sub)

    expanded_text = f"{query} {' '.join(unique_terms)}".strip()
    return expanded_text, unique_terms
