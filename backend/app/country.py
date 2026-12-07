import re
import unicodedata


US_STATE_CODES = frozenset(
    {
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
        "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
        "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
        "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
        "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
        "DC",
    }
)

INDIAN_CITIES = frozenset(
    {
        "Ahmedabad", "Bangalore", "Bengaluru", "Bhubaneswar", "Chandigarh",
        "Chennai", "Coimbatore", "Delhi", "Gurgaon", "Gurugram", "Hyderabad",
        "Indore", "Jaipur", "Kochi", "Kolkata", "Lucknow", "Mumbai", "Nagpur",
        "Navi Mumbai", "New Delhi", "Noida", "Pune",
    }
)

OTHER_COUNTRY_NAMES = {
    "hong kong": "Hong Kong",
    "singapore": "Singapore",
    "canada": "Canada",
    "united kingdom": "United Kingdom",
    "uk": "United Kingdom",
    "great britain": "United Kingdom",
    "australia": "Australia",
    "new zealand": "New Zealand",
    "france": "France",
    "germany": "Germany",
    "netherlands": "Netherlands",
    "ireland": "Ireland",
    "japan": "Japan",
    "south korea": "South Korea",
    "republic of korea": "South Korea",
    "china": "China",
    "united arab emirates": "United Arab Emirates",
    "uae": "United Arab Emirates",
    "saudi arabia": "Saudi Arabia",
    "israel": "Israel",
    "malaysia": "Malaysia",
    "indonesia": "Indonesia",
    "philippines": "Philippines",
    "thailand": "Thailand",
    "vietnam": "Vietnam",
    "taiwan": "Taiwan",
    "switzerland": "Switzerland",
    "sweden": "Sweden",
    "norway": "Norway",
    "denmark": "Denmark",
    "spain": "Spain",
    "italy": "Italy",
    "portugal": "Portugal",
    "mexico": "Mexico",
    "brazil": "Brazil",
    "south africa": "South Africa",
}

_COUNTRY_ALIASES = {
    **OTHER_COUNTRY_NAMES,
    "india": "India",
    "united states": "United States",
    "united states of america": "United States",
    "usa": "United States",
    "us": "United States",
    "u s": "United States",
    "u s a": "United States",
}
_API_COUNTRY_CODES = {
    "ca": "Canada",
    "hk": "Hong Kong",
    "in": "India",
    "sg": "Singapore",
    "us": "United States",
}


def _normalized_words(value: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.findall(r"[a-z0-9]+", ascii_text)


def _contains_sequence(words: list[str], phrase: str) -> bool:
    sequence = _normalized_words(phrase)
    return any(
        words[index : index + len(sequence)] == sequence
        for index in range(len(words) - len(sequence) + 1)
    )


def normalize_country_name(value: str) -> str:
    """Canonicalize a country value explicitly provided by a source."""
    words = _normalized_words(value)
    normalized = " ".join(words)
    if normalized in _COUNTRY_ALIASES:
        return _COUNTRY_ALIASES[normalized]
    if normalized in _API_COUNTRY_CODES:
        return _API_COUNTRY_CODES[normalized]
    return value.strip()


def infer_country(location_text: str | None) -> str | None:
    """Infer a country only from an explicit country name, Indian city, or US state code."""
    if not isinstance(location_text, str) or not location_text.strip():
        return None

    words = _normalized_words(location_text)
    candidates = {
        country
        for name, country in _COUNTRY_ALIASES.items()
        if _contains_sequence(words, name)
    }

    if any(_contains_sequence(words, city) for city in INDIAN_CITIES):
        candidates.add("India")

    state_codes = {
        token.upper()
        for token in re.findall(r"(?<![A-Za-z])[A-Za-z]{2}(?![A-Za-z])", location_text)
        if token.isupper() and token in US_STATE_CODES
    }
    if state_codes:
        candidates.add("United States")

    return next(iter(candidates)) if len(candidates) == 1 else None
