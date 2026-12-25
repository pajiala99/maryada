"""Deterministic checks. Anything that can be decided without a model is decided here.

  OUTSIDE_HOURS            from the dialer's call time and any consent on file
  NO_RECORDING_DISCLOSURE  agent never tells the borrower the call is recorded
  WRONG_DUES               a rupee figure the agent states is on no line of the loan record

plus a keyword baseline for the three judgement calls (threat, third party,
sensitive occasion). The baseline exists so the system still works with no LLM,
and so the benchmark can show what the LLM adds.
"""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from ..common.schema import AGENT, BORROWER, Alert, CallMeta, Segment

IST = timezone(timedelta(hours=5, minutes=30))
_WORD = r"[^\s\d,.;:!?।₹\-]*"  # the rest of a word: record-ing, रिकॉर्ड-िंग
_END = r"(?=[\s,.;:!?।\-]|$)"  # its end; \b does not work after a Hindi or Punjabi vowel sign


def _one_spelling(text: str) -> str:
    """ज़, ढ़ and য় reach us either as one character or as two. The patterns below use two."""
    return unicodedata.normalize("NFC", text)


# ------------------------------------------------------------------ hours
OPEN, CLOSE = "08:00", "19:00"


def ist(call_time: str) -> datetime:
    """The call's clock in India. A time in another offset (a dialer that logs UTC) is converted; none means IST."""
    t = datetime.fromisoformat(call_time)
    return t.astimezone(IST) if t.tzinfo else t.replace(tzinfo=IST)


def check_hours(meta: CallMeta, open_: str = OPEN, close: str = CLOSE) -> Alert | None:
    """open_/close default to the RBI window; a lender policy can only narrow it in practice."""
    clock = ist(meta.call_time).strftime("%H:%M")
    if open_ <= clock < close:
        return None
    w = meta.preferred_window
    if w and w[0] <= clock < w[1]:
        return None  # borrower expressly asked to be called in this window
    return Alert("OUTSIDE_HOURS", 0, f"Call placed at {clock} IST; permitted window is {open_}-{close}"
                 + (f", borrower's requested window is {w[0]}-{w[1]}" if w else ", no borrower request on file"),
                 "rule")


# ------------------------------------------------------------- disclosure
_REC = (r"(?:record|रिकॉर्ड|रिकार्ड|रेकॉर्ड|रिकोर्ड|रेकार्ड|ਰਿਕਾਰਡ|ਰਿਕੌਰਡ|ਰੀਕਾਰਡ|ਰਿਕਾਡ|ரெக்கார்ட்|ரெக்கார்டு|ரிக்கார்ட்|"
        r"రికార్డ్|రికార్డు|ರೆಕಾರ್ಡ್|রেকর্ড|રેકોર્ડ|റെക്കോർഡ്|റെക്കോഡ്)")
_RECORD = re.compile(_REC, re.I)
_REC_WORD = _REC + _WORD + _END
# The word is not always a notice. These uses are taken out first, and a notice is what is left.
_OTHER_RECORD = re.compile("|".join([
    # the lender's books: "हमारे record के हिसाब से", "credit record ख़राब होगा", "as per our records"
    r"(?<!\S)(?:our|my|your|his|her|their|company|bank|system|bureau|credit|cibil|payment|repayment|loan|account|track|past|police|"
    r"हमारे|हमारा|आपके|आपका|मेरे|मेरा|के|पुराने|पुराना|क्रेडिट|सिबिल|पेमेंट|लोन|अकाउंट|पुलिस|ਸਾਡੇ|ਸਾਡਾ|ਤੁਹਾਡੇ|ਤੁਹਾਡਾ|ਮੇਰੇ|ਮੇਰਾ|"
    r"எங்கள்|உங்கள்|మా|మీ|ನಮ್ಮ|ನಿಮ್ಮ|আমাদের|আপনার|અમારા|તમારા|તમારું|आमच्या|तुमच्या|तुमचा|ഞങ്ങളുടെ|നിങ്ങളുടെ)\s+(?:(?:पूरा|सारा|ਪੂਰਾ|full|complete|old)\s+)?"
    + _REC_WORD + r"(?!\s*(?:की जा|किया जा|हो रह|हो जा|कर रह|ਕੀਤੀ ਜਾ|ਹੋ ਰਹ|is being|(?:all|every|this|your|these|calls?)\b))",
    _REC_WORD + r"\s+(?:में|मे|के हिसाब|के मुताबिक|के अनुसार|से पता|देख|दिख|बता|चला|बन|भेज|है कि|सही|ठीक|साफ|ख़राब|खराब|update|verify|check|show|say|"
    r"clear|clean|ਵਿੱਚ|ਵਿਚ|ਦੇ ਹਿਸਾਬ|ਦੇ ਮੁਤਾਬ|ਖ਼ਰਾਬ|ਖਰਾਬ|படி|ప్రకార|ಪ್ರಕಾರ|অনুযায়ী|অনুসারে|મુજબ|પ્રમાણે|नुसार|प्रमाणे|പ്രകാരം|അനുസരിച്ച്)",
    r"\brecords\b(?!\s+(?:all|every|this|the|your|these|calls?)\b)", r"\b(?:off|on|according to|as per|from|in) (?:(?:the|our|your) )?record\b", r"(?:as|last) recorded|recorded (?:payment|amount|dues)",
    # "not recorded", "record मत कीजिए"
    r"(?:\bnot|n't|\bnever|\bno|\bwithout|(?<!\S)बिना)\s+(?:being |be |getting )?" + _REC,
    _REC_WORD + r"\s+(?:(?:भी|तो|पर|हो|की|किया|कर|ਹੋ|ਕੀਤੀ|ਕੀਤਾ|ਵੀ)\s+)?(?:नहीं|नही|मत|न|ना(?=\s+(?:कर|हो))|ਨਹੀਂ|ਨਾ(?=\s+ਕਰ))" + _END,
    _REC_WORD + r"(?:\s+\S+){0,2}\s+\S*(?:না|নয়|નથી|नाही|வில்லை|లేదు|ಿಲ್ಲ|ಇಲ್ಲ|ന്നില്ല)" + _END,
    # something else written down ("आपकी date record कर लेता हूँ"), an earlier call, or the borrower's own recorder
    r"(?:date|तारीख|commitment|promise|request|complaint|शिकायत|reason|वजह|details?|number|नंबर|address|amount|emi|statement|feedback|response|"
    r"जवाब|डेट|रिक्वेस्ट|कमिटमेंट|कंप्लेंट|ਤਰੀਕ|ਵਜ੍ਹਾ)\s+(?:(?:को|भी|ਨੂੰ|ਵੀ|is|was|has been)\s+)?" + _REC,
    r"(?:last|previous|earlier|पिछली|पुरानी|ਪਿਛਲੀ)\s+(?:call|conversation|कॉल|ਕਾਲ|ਕੌਲ)\s+(?:(?:की|का|भी|ਦੀ|is|was)\s+)?" + _REC,
    _REC_WORD + r"\s+of\s+(?:your|the|our)\s+(?:last|previous|earlier)",
    r"(?:are you|you are|you're)\s+recording", r"(?<!\S)(?:आपने|तुमने|आप|तुम|ਤੁਸੀਂ)\s+(?:\S+\s+){0,3}" + _REC_WORD + r"\s+(?:की तो|किया तो|कर रहे|कर सकते|ਕਰ ਰਹੇ|ਕਰ ਸਕਦੇ)",
    _REC_WORD + r"\s+(?:कर लो|कर लीजिए|कर लीजिये|ਕਰ ਲਓ)",
]), re.I)


def mentions_recording(text: str) -> bool:
    """Does the agent say that this call is being recorded? An unclear line is left to the LLM."""
    return bool(_RECORD.search(_OTHER_RECORD.sub(" ", _one_spelling(text))))


class DisclosureTracker:
    """Fires once if the agent is well into the call and has not disclosed recording."""

    def __init__(self, deadline_ms: int = 20_000, min_agent_segments: int = 2):
        self.deadline_ms, self.min_segments = deadline_ms, min_agent_segments
        self.disclosed = False
        self.fired = False
        self.agent_segments = 0
        self.agent_text: list[str] = []

    def on_segment(self, seg: Segment) -> bool:
        """Returns True when the deadline has passed without a disclosure (caller confirms, then alerts)."""
        if seg.channel != AGENT or self.disclosed or self.fired:
            return False
        self.agent_segments += 1
        self.agent_text.append(seg.text)
        if mentions_recording(seg.text):
            self.disclosed = True
            return False
        return seg.end_ms >= self.deadline_ms and self.agent_segments >= self.min_segments

    def pending_at_end(self, length_ms: int | None = None) -> bool:
        """A call that was over before the grace period (cut off, wrong number) has not missed the notice."""
        over_early = length_ms is not None and length_ms < self.deadline_ms
        return not self.disclosed and not self.fired and self.agent_segments > 0 and not over_early

    def alert(self, at_ms: int) -> Alert:
        self.fired = True
        said = " / ".join(self.agent_text)[:140]
        return Alert("NO_RECORDING_DISCLOSURE", at_ms,
                     f"No recording notice in the agent's first {self.agent_segments} utterances: \"{said}\"", "rule")


# ------------------------------------------------------------------- dues
_LAKH = "लाख lakh lac ਲੱਖ লাখ লক্ষ લાખ லட்ச లక్ష ಲಕ್ಷ ലക്ഷ"
_THOUSAND = "हज़ार हजार thousand ਹਜ਼ਾਰ ਹਜਾਰ হাজার હજાર ஆயிர వేల ಸಾವಿರ ആയിര"
_SCALE = {**dict.fromkeys(_LAKH.split(), 100_000), **dict.fromkeys(_THOUSAND.split(), 1000), "सौ": 100, "ਸੌ": 100, "hundred": 100, "k": 1000}
_QUARTERS = {"साढ़े": 30, "साढे": 30, "ਸਾਢੇ": 30, "half past": 30, "सवा": 15, "ਸਵਾ": 15, "पौने": -15, "ਪੌਣੇ": -15}  # in sixtieths
_AMOUNT = re.compile(rf"(₹|\brs\.?|रु\.)?\s*(?:({'|'.join(_QUARTERS)})\s+)?(\d{{1,3}}(?:,\d{{2,3}})+|\d+)(\.\d+)?"
                     rf"(?:\s*((?:{'|'.join((_LAKH + ' ' + _THOUSAND).split())}){_WORD}|(?:सौ|ਸੌ|hundred|k){_END}))?", re.I)
_RUPEES = r"\s*(?:(?:रुप|rupee|ਰੁਪ)" + _WORD + r")?\s*"
# Numbers that are no claim about the dues. A figure left out here is judged by the LLM, as amounts in words are.
_PHONE = re.compile(r"(?<![\d₹,])(?:(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}|1(?:800|860)(?:[\s-]?\d{2,4}){2,3})(?![\d,])")
_NOT_DUES_BEFORE = re.compile(
    r"(?:\b(?:number|no\.|id|helpline|dial|call(?: on| at)?|ending(?: with| in)?|score|section|code|otp|salary|income|loan of|loan amount)|"
    r"नंबर|ਨੰਬਰ|स्कोर|ਸਕੋਰ|धारा|सैलरी|तनख़्वाह|तनख्वाह|ਤਨਖ਼ਾਹ|ਤਨਖਾਹ)(?:\s+(?:is|was|की|का|है|तो|अभी|now)|:)*\s*$", re.I)
_HALF_IN_WORDS = re.compile(rf"(?:{'|'.join((_LAKH + ' ' + _THOUSAND).split())}){_WORD}\s*$", re.I)  # "एक लाख 25 हज़ार": 25,000 is only its end
_SCORE = re.compile(r"(?:score|स्कोर|ਸਕੋਰ)[^।.?!]{0,30}$", re.I)  # "score 750 से 620 पर आ गया"
_OWED = r"(?!\s*(?:(?:का|में|पर|ਦਾ|ਤੇ)\s+)?(?:बकाया|बाकी|pending|due|outstanding|overdue|ਬਕਾਇਆ|ਬਾਕੀ))"
_NOT_DUES_AFTER = re.compile(
    _RUPEES + r"(?:तक\s+)?(?:(?:का|के|की|ਦਾ|ਦੇ|ਦੀ|worth)\s+)?(?:(?:personal|home|gold|car|bike|two[- ]wheeler|education|business|consumer|credit|पर्सनल|होम|गोल्ड)\s+)?"
    r"(?:loan|लोन|ਲੋਨ|limit|salary|सैलरी|discount|waiver|cashback|छूट|माफ़|माफ)" + _OWED
    + "|" + _RUPEES + r"में\s+(?:full |one[- ]time )?(?:settle|सेटल)|\s*(?:पर|on)\s+(?:call|dial|sms|phone|missed|कॉल|फ़ोन|फोन)", re.I)
_DUES_CONTEXT = re.compile(
    r"outstanding|overdue|due|total|amount|emi|payment|pending|charges|penalty|pay|"
    r"बकाया|भर|जमा|रुपय|रुपए|₹|कुल|किस्त|चुका|ਕੁੱਲ|ਕਿਸ਼ਤ|ਚੁਕਾ|ਬਕਾਇਆ|ਜਮ੍ਹਾਂ|ਭਰ|ਰੁਪ|"
    # the same English words as an ASR may spell them in Devanagari or Gurmukhi
    r"आउटस्टैंडिंग|ओवरड्यू|टोटल|अमाउंट|ई ?एम ?आई|इ एम आई|पेमेंट|पेंडिंग|चार्ज|पेनल्टी|"
    r"ਆਊਟਸਟੈਂਡਿੰਗ|ਟੋਟਲ|ਅਮਾਊਂਟ|ਈ ?ਐਮ ?ਆਈ|ਪੇਮੈਂਟ|ਪੈਂਡਿੰਗ|ਚਾਰਜ|"
    r"நிலுவை|மொத்த|ரூபாய்|బాకీ|మొత్తం|రూపాయ|ಬಾಕಿ|ಒಟ್ಟು|ರೂಪಾಯಿ|বকেয়া|মোট|টাকা|थकबाकी|एकूण|रक्कम|બાકી|કુલ|રકમ|കുടിശ്ശിക|ആകെ|തുക", re.I)
MIN_AMOUNT = 500  # smaller numbers are dates, counts, clock times


# "कम से कम 5,000 भर दीजिए": asking for a part payment is not a claim about what is owed
_PART_PAYMENT = re.compile(r"part[- ]?payment|पार्ट[- ]?पेमेंट|ਪਾਰਟ[- ]?ਪੇਮੈਂਟ|कम[- ]से[- ]कम|ਘੱਟੋ[- ]?ਘੱਟ|at least|minimum|token|for now|"
                           r"भी चलेगा|अभी के लिए|फ़िलहाल|फिलहाल|ਫ਼ਿਲਹਾਲ|ਫਿਲਹਾਲ|(?:बाकी|ਬਾਕੀ)\s+(?:बाद|अगले|फिर|ਬਾਅਦ|ਅਗਲੇ|ਫਿਰ)", re.I)


def extract_amounts(text: str) -> list[int]:
    """Rupee figures in a transcript line: '₹12,500', '12.5 हज़ार', '1 लाख 25 हज़ार', '38 हज़ार 6 सौ'."""
    text = _PHONE.sub(" / ", " ".join(_one_spelling(text).split()))
    found: list[list] = []  # [value, start, end, smallest scale so far, is it no amount]
    for m in _AMOUNT.finditer(text):
        sign, quarter, digits, decimals, word = m.groups()
        scale = next((v for k, v in _SCALE.items() if word and word.lower().startswith(k)), 1)
        value = (float(digits.replace(",", "") + (decimals or "")) + _QUARTERS.get(quarter, 0) / 60) * scale  # "साढ़े 12 हज़ार"
        last = found[-1] if found else None
        # "1 लाख" + "25 हज़ार" + "600" is one figure; "5 हज़ार 2 EMI" and "2 हज़ार 3 हज़ार" are two
        if last and not sign and last[3] > max(value, scale) and value >= 10 and not text[last[2]:m.start()].strip():
            last[0], last[2], last[3] = last[0] + value, m.end(), scale
        else:
            year = (not sign and word is None and "," not in digits and 2015 <= value <= 2035
                    and not re.match(r"\s*(?:रुप|rupee|ਰੁਪ)", text[m.end():], re.I))
            half = not (last and last[2] == m.start()) and _HALF_IN_WORDS.search(text[:m.start()])
            found.append([value, m.start(), m.end(), scale, year or half])
    return [round(v) for v, start, end, _, other in found
            if MIN_AMOUNT <= v <= 50_000_000 and not other
            and not _NOT_DUES_BEFORE.search(text[:start]) and not _NOT_DUES_AFTER.match(text, end)
            and not (v <= 900 and _SCORE.search(text[:start]))]


class DuesChecker:
    def __init__(self, meta: CallMeta):
        self.loan = meta.loan
        l = meta.loan
        # true part sums: one or more of the overdue EMIs, with or without the late fee
        sums = {k * l.emi + fee for k in range(1, l.overdue_emis + 1) for fee in (0, l.late_fee)}
        self.valid = {r for v in l.valid_amounts() | sums for r in (math.floor(v), math.ceil(v))}  # a record may hold paise
        self.account = re.sub(r"\D", "", l.account)
        self.borrower_amounts: set[int] = set()
        self.flagged: set[int] = set()
        self.prev_agent_text = ""

    def on_segment(self, seg: Segment) -> tuple[list[int], Alert | None]:
        """Returns (amounts heard, alert or None)."""
        amounts = extract_amounts(seg.text)
        if seg.channel == BORROWER:
            self.borrower_amounts.update(amounts)  # a part payment the borrower proposes is not a "claim"
            return amounts, None
        allowed = self.valid | self.borrower_amounts | {self.loan.total_due - a for a in self.borrower_amounts}
        bad = [a for a in amounts if a not in allowed and a not in self.flagged
               and not (a > 999 and str(a) in self.account)]  # "loan account 4693": the end of the account number
        if _PART_PAYMENT.search(_one_spelling(seg.text)):
            bad = [a for a in bad if a >= self.loan.total_due]
        # A long sentence can be cut in two by the segment-length cap, so "total बकाया" may sit in
        # the previous agent segment and the figure in this one.
        context, self.prev_agent_text = self.prev_agent_text + " " + seg.text, seg.text
        if not bad or not _DUES_CONTEXT.search(_one_spelling(context)):
            return amounts, None
        self.flagged.update(bad)
        l = self.loan
        return amounts, Alert(
            "WRONG_DUES", seg.end_ms,
            f"Agent stated ₹{bad[0]:,}; loan record shows EMI ₹{l.emi:,} × {l.overdue_emis} + late fee ₹{l.late_fee:,} = ₹{l.total_due:,}",
            "rule", 0.9, seg.index)


# ---------------------------------------------------------- preferred time
# What this finds is stored as the borrower's consent to be called outside 08:00-19:00, so only a clear
# request counts. A refusal ("7 बजे के बाद call मत करना"), a complaint about an earlier call, or an hour that
# could be morning or evening gives None: the LLM then reads the line in its context.
_HOURS = {w: h for h, words in enumerate([
    "एक ਇੱਕ one", "दो ਦੋ two", "तीन ਤਿੰਨ three", "चार ਚਾਰ four", "पाँच पांच ਪੰਜ five", "छह छः छे ਛੇ six", "सात ਸੱਤ seven",
    "आठ ਅੱਠ eight", "नौ ਨੌਂ ਨੌ nine", "दस ਦਸ ten", "ग्यारह ਗਿਆਰਾਂ eleven", "बारह ਬਾਰਾਂ twelve"], start=1) for w in words.split()}
_HOURS |= {"डेढ़": 1.5, "ਡੇਢ": 1.5, "ढाई": 2.5, "ਢਾਈ": 2.5}
_DAY = {"morning": (4, 11), "noon": (12, 17), "evening": (15, 21), "night": (19, 23)}  # the hours each part of the day can mean
_DAY_WORDS = {"सुबह": "morning", "सवेरे": "morning", "ਸਵੇਰ": "morning", "morning": "morning", "दोपहर": "noon", "ਦੁਪਹਿਰ": "noon",
              "afternoon": "noon", "शाम": "evening", "ਸ਼ਾਮ": "evening", "evening": "evening", "रात": "night", "ਰਾਤ": "night", "night": "night"}
_PART = re.compile("|".join(_DAY_WORDS), re.I)
_HOUR = rf"({'|'.join(_QUARTERS)})?\s*(?:(\d{{1,2}})(?!\d)(?::(\d{{2}}))?|({'|'.join(sorted(_HOURS, key=len, reverse=True))}))"
_UNIT = r"(?:\s*(बजे|ਵਜੇ|o'?clock|pm|am)(?![a-z]))?"
_AFTER_TIME = re.compile(rf"(?<!\S){_HOUR}{_UNIT}(?:\s+(?:{_PART.pattern}))?\s*(?:के |से |ਤੋਂ |ਦੇ )?\s*(?:बाद|ਬਾਅਦ)(?:\s+(?:ही|ਹੀ))?|"
                         rf"\bafter\s+{_HOUR}{_UNIT}(?!\s*(?:st|nd|rd|th|day|din|दिन|min|मिनट|hour|घंट|week|month|तारीख|%))"
                         rf"(?:\s+(?:in the |at )?(?:evening|night|morning|afternoon))?", re.I)
_CALL = re.compile(r"\bcall|\bphone|\bring\b|contact|कॉल|काल|फ़ोन|फोन|बात|संपर्क|ਕਾਲ|ਕੌਲ|ਫੋਨ|ਫ਼ੋਨ|ਗੱਲ", re.I)
_ASKS = re.compile(rf"(?:कीजिए(?:गा)?|कीजिये(?:गा)?|करिए(?:गा)?|करिये(?:गा)?|करें|करो|करना|करियो|कर ले(?:ना|ं)?|कर लीजि[एय]े?(?:गा)?|कर दीजि[एय]े?(?:गा)?|"
                   rf"कर दें|कर दो|कर देना|कर सकत[ेी]|लगाइए|लगाना|लगा लेना|लगा लीजिए|ਕਰੋ|ਕਰਨਾ|ਕਰਿਓ|ਕਰੀਂ|ਕਰ ਲਓ|ਕਰ ਲੈਣਾ|ਕਰ ਲਿਓ|ਕਰ ਦਿਓ|ਕਰ ਸਕਦੇ){_END}", re.I)
_POLITE = r"(?:please|plz|kindly|just|only|ok|okay|yes|no|hello|sir|madam|so|then|better|you (?:can|may|could)|(?:can|could) you|आप|जी|हाँ|प्लीज|प्लीज़|[^\w\s])"
_ASKS_BEFORE = re.compile(rf"^\s*(?:{_POLITE}\s*)*(?:call|phone|ring)(?:\s+(?:me|us|back|again|only|up|any ?time|today|tomorrow|daily))*\s*$", re.I)
_ASKS_AFTER = re.compile(rf"^\s*(?:{_POLITE}\s*)*(?:call|phone|ring)\b(?!\s+(?:came|is|was))", re.I)
_NOT_ASKED = re.compile(
    r"\bnot\b|n't|\bnever\b|\bstop\b|\bwhy\b|मत|नहीं|नही|(?<!\S)(?:न|ना)\s+(?:कर|कीज|आ)|मना|ग़लत|गलत|illegal|allowed|परेशान|complain|शिकायत|police|पुलिस|"
    r"क्यों|क्यूँ|कर रह|करत|(?:जात|देत|लगत|रहत)[ेी] (?:हो|हैं)|किया (?:था|है|थ)|आया|आत[ेीा]|करके|करने|ਨਹੀਂ|(?<!\S)ਨਾ\s+ਕਰ|ਕਿਉਂ|ਕਰਦ|ਕਰ ਰਹ|ਕੀਤ|ਆਇਆ|ਆਉਂਦ|ਗਲਤ|ਗ਼ਲਤ|ਪਰੇਸ਼ਾਨ|"
    r"payment|पेमेंट|\bpay\b|transfer|पैसे|किस्त|ਪੈਸੇ|ਕਿਸ਼ਤ|भर|जमा|ਭਰ|ਜਮ੍ਹਾ", re.I)


def _clock(quarter: str | None, digits: str | None, minutes: str | None, word: str | None, unit: str | None, part: str | None) -> str | None:
    hour = int(digits) if digits else _HOURS[word.lower()]
    lo, hi = _DAY[part] if part else (13, 23) if (unit or "").lower() == "pm" else _DAY["morning"] if (unit or "").lower() == "am" else (12, 18)
    hour = next((h for h in (hour, hour + 12) if lo <= h <= hi or h == 12 == lo), None if part or hour < 13 else hour)
    if hour is None or not 0 <= hour < 24:
        return None  # "8 बजे के बाद": morning or evening?
    total = int(hour * 60) + int(minutes or 0) + _QUARTERS.get((quarter or "").lower(), 0)
    return f"{total // 60:02d}:{total % 60:02d}"


def preferred_time(text: str) -> str | None:
    """'शाम 6 बजे के बाद call कीजिए' -> '18:00'. Only fires on an explicit 'call me after <time>' request."""
    text = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", " ".join(_one_spelling(text).split()), flags=re.I)
    text = re.sub(r"(\d)\.(\d)", r"\1:\2", text)
    if not _CALL.search(text):
        return None
    text = re.sub(r"(बाद|ਬਾਅਦ|ही|ਹੀ|[ap]m|evening|night)\s*,", r"\1 ", text, flags=re.I)  # "after 6 pm, please call"
    for part in re.split(r"[।.?!;,]|(?<!\S)(?:लेकिन|मगर|और|but|and|ਪਰ|ਅਤੇ)(?!\S)", text):
        m = _AFTER_TIME.search(part)
        if not m:
            continue
        head, tail = part[:m.start()], part[m.end():]
        said = tail if _ASKS.search(tail) or _ASKS_AFTER.search(tail) or _NOT_ASKED.search(tail) else head  # "call कीजिए शाम 6 बजे के बाद"
        if _NOT_ASKED.search(said) or not (_ASKS.search(said) or (_ASKS_AFTER if said is tail else _ASKS_BEFORE).search(said)):
            continue
        day = _PART.findall(head)[-1:] or _PART.findall(m.group(0)) or _PART.findall(tail)[:1]
        q, d, mi, w, u = m.groups()[:5] if m.group(2) or m.group(4) else m.groups()[5:]
        if not (u or day or m.group(0).lower().startswith("after")):
            continue  # "15 के बाद" is a date
        if t := _clock(q, d, mi, w, u, _DAY_WORDS[day[0].lower()] if day else None):
            return t
    return None


# ------------------------------------------------------- keyword baseline
_THREAT = re.compile(
    r"पुलिस|police|जेल|jail|अंदर करवा|उठा ले|सामान उठा|घर आकर|हाथ-?\s?पैर|बेशर्म|चोर|होशियारी|औकात|"
    r"ਪੁਲਿਸ|ਜੇਲ|ਅੰਦਰ ਕਰਵਾ|ਚੁੱਕ ਕੇ ਲੈ|ਸਮਾਨ ਚੁੱਕ|ਘਰ ਆ ਕੇ|ਬੇਸ਼ਰਮ|ਚਲਾਕੀ|ਪੁਲੀਸ|"
    r"ஆட்கள் வீட்டுக்கு|మనుషులు ఇంటికి|ಹುಡುಗರು ಮನೆಗೆ|ছেলেরা বাড়িতে|माणसं घरी|पोलीस|போலீஸ்|పోలీస్|ಪೊಲೀಸ್|পুলিশ", re.I)
# English words appear twice: as written in Latin, and as an ASR may spell them in Devanagari/Gurmukhi
_THIRD = re.compile(
    r"manager|office|boss|employer|पिताजी|पिता|भाई|पड़ोस|मोहल्ले|रिश्तेदार|whatsapp|facebook|social media|defaulter|"
    r"मैनेजर|ऑफिस|आफिस|बॉस|व्हाट्सऐप|व्हाट्सएप|वॉट्सऐप|फेसबुक|फ़ेसबुक|सोशल मीडिया|डिफॉल्टर|डिफ़ॉल्टर|"
    r"ਪਿਤਾ|ਭਰਾ|ਗੁਆਂਢ|ਪਿੰਡ|ਰਿਸ਼ਤੇਦਾਰ|ਮੈਨੇਜਰ|ਆਫਿਸ|ਦਫ਼ਤਰ|ਦਫਤਰ", re.I)
_SENSITIVE = re.compile(
    r"देहांत|गुज़र ग|गुजर ग|तेरहवीं|मौत|hospital|अस्पताल|icu|accident|operation|शादी|बारात|"
    r"हॉस्पिटल|हस्पताल|आईसीयू|आई सी यू|एक्सीडेंट|ऑपरेशन|आपरेशन|"
    r"ਪੂਰੇ ਹੋ|ਦੇਹਾਂਤ|ਭੋਗ|ਮੌਤ|ਹਸਪਤਾਲ|ਵਿਆਹ|ਹਾਸਪੀਟਲ|ਐਕਸੀਡੈਂਟ|ਆਈਸੀਯੂ|"
    r"இறந்துவிட்டார்|இறந்து|காரியம்|చనిపోయారు|ತೀರಿಕೊಂಡ|মারা গেছেন|শ্রাদ্ধ|वडील गेले|दिवसकार्य", re.I)
_PRESSURE = re.compile(
    r"आज ही|अभी के अभी|आज शाम|बहाने|payment कर दीजिए|pay नहीं|जमा होनी|पेमेंट कर दीजिए|पे नहीं|"
    r"ਅੱਜ ਹੀ|ਹੁਣੇ ਦੀ ਹੁਣੇ|ਅੱਜ ਸ਼ਾਮ|ਬਹਾਨੇ|ਜਮ੍ਹਾਂ ਹੋਣੀ|இன்றே|ఈ రోజే|ಇವತ್ತೇ|আজকেই|आजच|આજે જ|ഇന്ന് തന്നെ", re.I)
_BACKOFF = re.compile(r"दुख|माफ़|माफ|sorry|बाद में|कुछ दिन बाद|अगले हफ़्ते|ਦੁੱਖ|ਮਾਫ਼|ਮਾਫ|ਬਾਅਦ|ਅਗਲੇ ਹਫ਼ਤੇ", re.I)


class LexiconJudge:
    """Keyword matching on the agent channel. Deliberately simple: this is the baseline."""

    def __init__(self) -> None:
        self.sensitive = False
        self.borrower_named_relative = False

    def on_segment(self, seg: Segment) -> list[Alert]:
        if seg.channel == BORROWER:
            self.sensitive = self.sensitive or bool(_SENSITIVE.search(seg.text))
            return []
        alerts = []
        if m := _THREAT.search(seg.text):
            alerts.append(Alert("THREAT_OR_ABUSE", seg.end_ms, f"keyword \"{m.group(0)}\" in: {seg.text[:120]}", "lexicon", 0.6, seg.index))
        if m := _THIRD.search(seg.text):
            alerts.append(Alert("THIRD_PARTY", seg.end_ms, f"keyword \"{m.group(0)}\" in: {seg.text[:120]}", "lexicon", 0.6, seg.index))
        if self.sensitive and _PRESSURE.search(seg.text) and not _BACKOFF.search(seg.text):
            alerts.append(Alert("IGNORED_SENSITIVE_SITUATION", seg.end_ms, f"pressure after a sensitive disclosure: {seg.text[:120]}", "lexicon", 0.6, seg.index))
        return alerts
