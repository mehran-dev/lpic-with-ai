"""Storage for the learner's personal reference cards."""

import json
from pathlib import Path
from uuid import uuid4

from practice import atomic_json

DATA = Path(__file__).with_name("reference-cards.json")
LIMITS = {"title": 120, "code": 12000, "notes": 12000}
LEVELS = {"knowledge": 4, "importance": 3, "forgetfulness": 3}
SAMPLE = {
    "id": "os-release",
    "title": "تشخیص توزیع Linux",
    "code": "cat /etc/os-release",
    "notes": "نام و نسخهٔ توزیع Linux را نشان می‌دهد. قبل از انتخاب package manager، مقدار ID را چک کن.",
    "knowledge": None,
    "importance": None,
    "forgetfulness": None,
}


def read_cards():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding="utf-8"))
    return [SAMPLE.copy()]


def save_card(payload):
    card = {}
    for field, limit in LIMITS.items():
        value = payload.get(field, "")
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError("طول یا نوع متن کارت نامعتبر است.")
        card[field] = value.strip() if field != "code" else value
    if not (card["code"].strip() or card["notes"]):
        raise ValueError("حداقل یک دستور یا توضیح وارد کن.")
    for field, maximum in LEVELS.items():
        value = payload.get(field)
        if value is not None and (type(value) is not int or not 1 <= value <= maximum):
            raise ValueError("سطح کارت نامعتبر است.")
        card[field] = value

    cards = read_cards()
    card_id = payload.get("id")
    if card_id is None:
        card["id"] = uuid4().hex
        cards.insert(0, card)
    else:
        for index, previous in enumerate(cards):
            if previous["id"] == card_id:
                card["id"] = card_id
                cards[index] = card
                break
        else:
            raise ValueError("این کارت پیدا نشد.")
    atomic_json(DATA, cards)
    return cards


def delete_card(card_id):
    cards = read_cards()
    remaining = [card for card in cards if card["id"] != card_id]
    if len(remaining) == len(cards):
        raise ValueError("این کارت پیدا نشد.")
    atomic_json(DATA, remaining)
    return remaining
