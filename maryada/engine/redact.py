"""Mask personal details before any text reaches the LLM judge.

The exact rules and the evidence log see the words as Prisma heard them; only the copy sent to the
LLM endpoint is masked. Names come from the call record and are compared by sound, word by word, so
a record that says "Pooja Sharma" also masks पूजा, ਪੂਜਾ and "Pooja ji". Phone, account and ID numbers
are found by pattern. Rupee amounts are left alone: the judge needs them.

    from maryada.engine.redact import Redactor
    r = Redactor(meta); r("नमस्ते पूजा जी, account LN71087484") -> "नमस्ते [BORROWER] जी, account [ACCOUNT]"
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

from ..common.schema import CallMeta

# Ten digits, grouped the ways people write them: 98765 43210, 987 654 3210, 98 76 54 32 10, 9 8 7 6 ...
PHONE = re.compile(r"(?<![\d₹])(?:\+?91[\s-]?)?[6-9](?:\d{4}[\s-]?\d{5}|\d{2}[\s-]\d{3}[\s-]\d{4}|\d{3}[\s-]\d{3}[\s-]\d{3}|"
                   r"\d{2}[\s-]\d{4}[\s-]\d{3}|\d(?:[\s-]\d{2}){4}|(?:[\s-]\d){9})(?!\d)")
ACCOUNT = re.compile(r"\b[A-Z]{2,4}\d{6,}\b")
LONG_NUMBER = re.compile(r"(?<![\d₹,])\d{9,}(?![\d,])")  # IDs and card-like numbers; amounts are shorter
_TAG = re.compile(r"\[(ACCOUNT|AGENT|BORROWER|NUMBER|PHONE)\]")

# ---------------------------------------------------------- names, by sound
# The Indian scripts in Unicode share one layout, so one table (place in the block -> sound) reads them all.
# Long and short vowels sound alike here, and so do t and th; kh, gh, dh, bh and ph are capitals, sh is S, and an
# s in Latin letters is z, because it may stand for either (Srinivas, श्रीनिवास). ə is a vowel that is not written.
_CONSONANTS = dict(zip(range(0x15, 0x3A), "kKgGnccjJnttdDnttdDnnpPbBmyrrlllvSSsh"))
_VOWELS = {0x05: "a", 0x06: "a", 0x07: "i", 0x08: "i", 0x09: "u", 0x0A: "u", 0x0B: "ri", 0x0D: "e", 0x0E: "e", 0x0F: "e", 0x10: "ai",
           0x11: "o", 0x12: "o", 0x13: "o", 0x14: "au", 0x4E: "t",  # Bengali ৎ
           0x7A: "n", 0x7B: "n", 0x7C: "r", 0x7D: "l", 0x7E: "l", 0x7F: "k"}  # Malayalam consonants without a vowel
_SIGNS = {0x3E: "a", 0x3F: "i", 0x40: "i", 0x41: "u", 0x42: "u", 0x43: "ri", 0x45: "e", 0x46: "e", 0x47: "e", 0x48: "ai",
          0x49: "o", 0x4A: "o", 0x4B: "o", 0x4C: "au", 0x4D: ""}
_VIRAMA, _NUKTA, _NASALS = 0x4D, 0x3C, (0x01, 0x02, 0x70)
_WORD = re.compile(r"[A-Za-z]+|[\u0900-\u0963\u0971-\u0D7F\u200c\u200d]+")
DEVANAGARI, BENGALI, GURMUKHI, GUJARATI, _, TAMIL, TELUGU, KANNADA, MALAYALAM = range(9)  # the blocks, in order
_LATIN = [(re.compile(old), new) for old, new in [
    ("chh?", "c"), ("s", "z"), ("zh", "S"), ("kh", "K"), ("gh", "G"), ("jh", "J"), ("dh", "D"), ("bh", "B"), ("ph|f", "P"), ("th", "t"),
    ("ck|q", "k"), ("x", "kz"), ("w", "v"), ("ee", "i"), ("oo", "u"), ("ou", "au"), (r"(?<=[^aeiou])y$", "i")]]
_SAME = {"z": "[zsS]", "s": "[sz]", "S": "[Sz]"}
_HARD = str.maketrans("gKGdDbBPcjJzS", "kkkttpppsssss")  # Tamil has one letter for each of these groups
# Endings that stick to a name: पूजाजी, રાજેશભાઈ, రాజేష్‌గారు, রুমাকে
_ENDINGS = {None: "ji", DEVANAGARI: "ji ne la na ci ce ca Si", BENGALI: "ke rə erə da di", GURMUKHI: "ji", GUJARATI: "Bay ben ne ni no nu",
            TAMIL: "ku ay in", TELUGU: "garu gari ki ni to", KANNADA: "ge na", MALAYALAM: "ne ku yude"}
_TITLES = {"mr", "mrs", "ms", "dr", "shri", "smt", "श्री", "श्रीमती", "ਸ਼੍ਰੀ"}
# Everyday words that sound like Das, Sharma, Malik, Khanna, Puri, Pal, Mann, Karan, Bina, Mala, Jay, Amar, Ekta, Rakhi, Tara, Rupa and Geeta
_ORDINARY = set("दस ਦਸ দশ દસ ਦੱਸ शर्म शरम ਸ਼ਰਮ শরম શરમ मालिक ਮਾਲਿਕ মালিক માલિક खाना पूरी ਪੂਰੀ પૂરી पल मन कारण बिना मला જાય আমার একটা রাখি তার രൂപ கிட்ட".split())


def _block(word: str) -> int | None:
    return next(((ord(ch) - 0x900) // 0x80 for ch in word if "\u0900" <= ch <= "\u0D7F"), None)


def sound(word: str) -> str:
    """'Rajesh', 'राजेश', 'ਰਾਜੇਸ਼' -> 'rajeS'; 'Pooja', 'पूजा' -> 'puja'."""
    block = _block(word)
    if block is None:
        s = word.lower()
        for old, new in _LATIN:
            s = old.sub(new, s)
    else:
        places = [(ord(ch) - 0x900) % 0x80 for ch in unicodedata.normalize("NFC", word) if "\u0900" <= ch <= "\u0D7F"]
        places = [p for p in places if p != _NUKTA]
        s = ""
        for p, following in zip(places, places[1:] + [0]):
            if p in _CONSONANTS:
                s += _CONSONANTS[p] + "ə"
            elif p in _SIGNS:
                s = s.removesuffix("ə") + _SIGNS[p]
            elif p in _NASALS:  # संपत is "sampat", संजय "sanjay", माँ "ma", రాం "ram"
                s += "m" if 0x2A <= following <= 0x2E or not following and block >= TELUGU else "n" if following else "ng" if block == BENGALI else ""
            else:
                s += _VOWELS.get(p, "")
        if block in (DEVANAGARI, GURMUKHI, GUJARATI) and places[-2:-1] != [_VIRAMA]:
            s = s.removesuffix("ə")  # राज is "raj", but कृष्ण "krishna"
        s = s.replace("jn", "gy")  # ज्ञान is "Gyan"
        s = re.sub("inhə?$", "ing", s)  # सिंह is "Singh"
    return re.sub(r"(.)\1+", r"\1", s.replace("ai", "ay").replace("nG", "ng"))


def _pattern(s: str, latin: bool) -> str:
    """Matches sound(word) for the same name in any script."""
    out = ""
    for c, following in zip(s, s[1:] + " "):
        if c == "ə" or c == "e" and following == "r":  # जसविंदर, "Jaswinder"
            out += "[aeə]?" if following == "r" else "[aə]?"
        elif c == "a" and latin:
            out += "[aə]"
        else:
            out += _SAME.get(c, c) + ("" if c in "aeiou" else "ə?")
    return out


class Redactor:
    def __init__(self, meta: CallMeta):
        names = [(n, tag) for n, tag in ((meta.borrower_name, "[BORROWER]"), (meta.agent_name, "[AGENT]")) if n]
        self.exact = [(re.compile(re.escape(i)), "[ACCOUNT]") for i in (meta.loan.account, meta.borrower_id) if i]
        # as written on the record, whatever ending is glued on; राम is not masked inside आराम, nor Raj inside Rajasthan
        self.exact += [(re.compile(r"(?<![A-Za-z\u0900-\u0963\u0971-\u0D7F])" + re.escape(n) + (r"(?![A-Za-z])" if n[-1].isascii() else "")), tag)
                       for n, tag in names]
        self.sounds = []
        for name, tag in names:
            for part in _WORD.findall(name):
                s, latin = sound(part), part.isascii()
                if (n := len(s.replace("ə", ""))) > 2 and part.lower() not in _TITLES:  # a shorter one sounds like ordinary words
                    self.sounds.append((_pattern(s, latin), _pattern(s.translate(_HARD), latin), _block(part) == TAMIL, n > 3, tag))
        self.counts: Counter[str] = Counter()
        self._seen: dict[str, str] = {}

    def _name(self, m: re.Match[str]) -> str:
        word = m.group()
        if word in _ORDINARY:
            return word
        s, block = sound(word), _block(word)
        for plain, hard, tamil, endings, tag in self.sounds:
            pattern, heard = (hard, s.translate(_HARD)) if tamil or block == TAMIL else (plain, s)
            if re.fullmatch(pattern, heard) or endings and any(re.fullmatch(pattern + e, heard) for e in _ENDINGS.get(block, "").split()):
                return tag
        return word

    def __call__(self, text: str) -> str:
        """Masked copy of text. Each distinct line is counted once, however often it is re-sent."""
        if text in self._seen:
            return self._seen[text]
        masked = text
        for pattern, tag in self.exact:
            masked = pattern.sub(tag, masked)
        masked = re.sub(r"(\[[A-Z]+\])(?:\s+\1)+", r"\1", _WORD.sub(self._name, masked))  # first name and surname
        for pattern, tag in ((PHONE, "[PHONE]"), (ACCOUNT, "[ACCOUNT]"), (LONG_NUMBER, "[NUMBER]")):
            masked = pattern.sub(tag, masked)
        self.counts.update(tag.lower() for tag in _TAG.findall(masked))
        self._seen[text] = masked
        return masked

    def summary(self) -> dict[str, int]:
        return dict(sorted(self.counts.items()))
