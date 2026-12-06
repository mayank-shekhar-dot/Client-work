"""Indian GST helpers shared by account and invoice validation."""

from __future__ import annotations

import re


GST_STATES = [
    ("01", "Jammu and Kashmir"), ("02", "Himachal Pradesh"), ("03", "Punjab"),
    ("04", "Chandigarh"), ("05", "Uttarakhand"), ("06", "Haryana"),
    ("07", "Delhi"), ("08", "Rajasthan"), ("09", "Uttar Pradesh"),
    ("10", "Bihar"), ("11", "Sikkim"), ("12", "Arunachal Pradesh"),
    ("13", "Nagaland"), ("14", "Manipur"), ("15", "Mizoram"),
    ("16", "Tripura"), ("17", "Meghalaya"), ("18", "Assam"),
    ("19", "West Bengal"), ("20", "Jharkhand"), ("21", "Odisha"),
    ("22", "Chhattisgarh"), ("23", "Madhya Pradesh"), ("24", "Gujarat"),
    ("26", "Dadra and Nagar Haveli and Daman and Diu"), ("27", "Maharashtra"),
    ("28", "Andhra Pradesh"), ("29", "Karnataka"), ("30", "Goa"),
    ("31", "Lakshadweep"), ("32", "Kerala"), ("33", "Tamil Nadu"),
    ("34", "Puducherry"), ("35", "Andaman and Nicobar Islands"),
    ("36", "Telangana"), ("37", "Andhra Pradesh"), ("38", "Ladakh"),
    ("97", "Other Territory"),
]
STATE_BY_CODE = dict(GST_STATES)
CODE_BY_STATE = {name: code for code, name in GST_STATES}
GSTIN_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_checksum_valid(gstin: str) -> bool:
    """Validate the GSTIN checksum, in addition to its structural format."""
    if not GSTIN_PATTERN.fullmatch(gstin):
        return False
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = 0
    for index, char in enumerate(gstin[:-1]):
        value = chars.index(char)
        factor = 1 if index % 2 == 0 else 2
        product = value * factor
        total += product // 36 + product % 36
    check = (36 - (total % 36)) % 36
    return chars[check] == gstin[-1]


def validate_gstin(gstin: str, state_code: str | None = None) -> str | None:
    """Return an error message, or None when the GSTIN is mathematically valid."""
    if not GSTIN_PATTERN.fullmatch(gstin):
        return "GSTIN must contain 15 characters in the standard format."
    if gstin[:2] not in STATE_BY_CODE:
        return "GSTIN contains an invalid state code."
    if state_code and gstin[:2] != state_code:
        return "GSTIN state code does not match the selected state."
    if not gstin_checksum_valid(gstin):
        return "GSTIN checksum is invalid; please check the number."
    return None
