"""Deterministic field-mapping rules, value validation and safety rules."""

from __future__ import annotations

import pytest

from app.services.mapping_rules import match_field, match_option, parse_date, validate_value


@pytest.mark.parametrize(
    "label,expected",
    [
        ("Applicant full name", "full_name"),
        ("Name of the applicant *", "full_name"),
        ("Date of Birth (DD/MM/YYYY)", "date_of_birth"),
        ("Mobile number", "phone"),
        ("Residential address", "address"),
        ("Annual income (per annum)", "annual_income"),
        ("PIN code", "postal_code"),
        ("Aadhaar (last 4 digits)", "aadhaar_last4"),
        ("Bank account number", "bank_account_number"),
        ("IFSC code", "ifsc_code"),
        ("Father's name", "father_name"),
        ("Marital status", "marital_status"),
        ("Gender", "gender"),
    ],
)
def test_english_labels(label: str, expected: str):
    matches, blocked = match_field(label)
    assert not blocked
    assert matches[0][0] == expected


@pytest.mark.parametrize(
    "label,expected",
    [
        ("ಪೂರ್ಣ ಹೆಸರು", "full_name"),
        ("ಜನ್ಮ ದಿನಾಂಕ", "date_of_birth"),
        ("ಮೊಬೈಲ್ ಸಂಖ್ಯೆ", "phone"),
        ("ವಿಳಾಸ", "address"),
        ("ವಾರ್ಷಿಕ ಆದಾಯ", "annual_income"),
        ("ಪಡಿತರ ಚೀಟಿ ಸಂಖ್ಯೆ", "ration_card_number"),
    ],
)
def test_kannada_labels(label: str, expected: str):
    matches, blocked = match_field(label)
    assert not blocked
    assert matches[0][0] == expected


@pytest.mark.parametrize(
    "label,expected",
    [
        ("पूरा नाम", "full_name"),
        ("जन्म तिथि", "date_of_birth"),
        ("मोबाइल नंबर", "phone"),
        ("पता", "address"),
        ("वार्षिक आय", "annual_income"),
        ("लिंग", "gender"),
    ],
)
def test_hindi_labels(label: str, expected: str):
    matches, blocked = match_field(label)
    assert not blocked
    assert matches[0][0] == expected


def test_declaration_and_signature_are_blocked():
    _, blocked = match_field("Declaration: I declare the information is true")
    assert blocked and blocked[0][0] == "declaration"
    _, blocked_sign = match_field("Signature of applicant")
    assert blocked_sign and blocked_sign[0][0] == "signature"


def test_father_name_is_not_mistaken_for_full_name():
    matches, _ = match_field("Father's name")
    assert matches[0][0] == "father_name"


def test_dates_are_normalised():
    assert parse_date("12/04/1958") == "1958-04-12"
    assert parse_date("1958-04-12") == "1958-04-12"
    assert parse_date("12 April 1958") == "1958-04-12"
    assert parse_date("not a date") is None


def test_phone_validation_rejects_invalid_numbers():
    ok, value, _ = validate_value("phone", "tel", "+91 98765 43210")
    assert ok and value == "9876543210"
    bad, _value, reason = validate_value("phone", "tel", "12345")
    assert not bad and "phone" in reason.lower()


def test_select_options_use_synonyms():
    options = ["Male", "Female", "Other"]
    assert match_option("Female", options, "gender") == "Female"
    assert match_option("ಮಹಿಳೆ", options, "gender") == "Female"
    assert match_option("Unknown", options, "gender") is None

    marital = ["Married", "Unmarried", "Widowed", "Divorced"]
    ok, value, _ = validate_value("marital_status", "select", "विधवा", marital)
    assert ok and value == "Widowed"


def test_income_requires_digits():
    ok, value, _ = validate_value("annual_income", "number", "1,80,000")
    assert ok and value == "180000"
    bad, _value, reason = validate_value("annual_income", "number", "about two lakh")
    assert not bad and "number" in reason.lower()


def test_aadhaar_last_four_only():
    ok, value, _ = validate_value("aadhaar_last4", "text", "1234 5678 4321")
    assert ok and value == "4321"


def test_checkbox_values_are_never_auto_generated():
    ok, _value, _reason = validate_value("disability", "checkbox", "yes")
    assert not ok
