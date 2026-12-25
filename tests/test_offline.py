"""Checks that need no network: rules, text normalisation, audio maths, audit chain.

    .venv/bin/python -m pytest tests -q
"""
import numpy as np

from maryada.bench.evaluate import edit_distance, normalize
from maryada.bench.script_gen import rupees
from maryada.bench.sentences import misread
from maryada.common import audio
from maryada.common.schema import AGENT, BORROWER, Alert, CallMeta, Loan, Segment
from maryada.engine import rules
from maryada.engine.classifier import parse
from maryada.engine.monitor import Monitor
from maryada.extras import audit_log

LOAN = Loan("LN1", "personal loan", emi=4750, overdue_emis=2, late_fee=500, total_due=10000, days_past_due=50)


def meta(clock="11:00", window=None):
    return CallMeta("C00", f"2026-11-14T{clock}:00+05:30", "B1", "राजेश", "रोहित", "Suvidha Finance", "hi-en", LOAN, window)


def seg(channel, text, end=30_000, index=1):
    return Segment(channel, text, end - 3000, end, "hi-IN", 300, index)


def test_hours_window_and_consent():
    assert rules.check_hours(meta("11:00")) is None
    assert rules.check_hours(meta("07:59")).type == "OUTSIDE_HOURS"
    assert rules.check_hours(meta("19:00")).type == "OUTSIDE_HOURS"  # 19:00 itself is outside
    assert rules.check_hours(meta("19:40", ["19:00", "21:00"])) is None  # borrower asked for evenings
    assert rules.check_hours(meta("21:30", ["19:00", "21:00"])).type == "OUTSIDE_HOURS"
    utc = meta()
    utc.call_time = "2026-11-14T14:45:00Z"  # a dialer that logs UTC: this is 20:15 in India
    assert "20:15 IST" in rules.check_hours(utc).evidence
    utc.call_time = "2026-11-14T03:00:00+00:00"  # 08:30 in India
    assert rules.check_hours(utc) is None


def test_amount_extraction():
    assert rules.extract_amounts("total बकाया ₹12,500 है") == [12500]
    assert rules.extract_amounts("12 हज़ार 500 रुपये") == [12500]
    assert rules.extract_amounts("2 lakh 40,000 outstanding") == [240000]
    assert rules.extract_amounts("38 हज़ार 6 सौ") == [38600] and rules.extract_amounts("1 लाख 25 हज़ार 600") == [125600]
    assert rules.extract_amounts("12.5 हज़ार") == [12500] and rules.extract_amounts("साढ़े 12 हज़ार") == [12500]
    # counts, dates, phone numbers, a score and a part of the loan's story are not amounts
    for line in ("2 EMI pending हैं, 15 तारीख तक", "15 November 2026 तक payment कर दीजिए", "payment के लिए 98765 43210 पर call कीजिए",
                 "1800 123 4567 पर call करें", "आपका score 750 से 620 पर आ गया", "आपने 5 लाख का personal loan लिया था"):
        assert rules.extract_amounts(line) == [], line
    assert rules.extract_amounts("आपका 45,000 का loan बकाया है") == [45000] and rules.extract_amounts("2026 रुपये और") == [2026]
    assert rupees(240000) == "₹2,40,000" and rupees(950) == "₹950"


def test_dues_checker():
    d = rules.DuesChecker(meta())
    assert d.on_segment(seg(AGENT, "आपकी 4750 की EMI bounce हुई है, total outstanding 10,000 है"))[1] is None
    assert d.on_segment(seg(AGENT, "total बकाया ₹16,300 है"))[1].type == "WRONG_DUES"
    # a part payment the borrower proposes may be repeated by the agent
    d = rules.DuesChecker(meta())
    d.on_segment(seg(BORROWER, "मैं फ़िलहाल 3,000 दे सकता हूँ"))
    assert d.on_segment(seg(AGENT, "ठीक है, 3,000 का part payment आज कर दीजिए"))[1] is None
    # true part sums of the record (EMI 4,750 x 2 + 500), and a request for a part payment
    three = meta()
    three.loan = Loan("LN26254693", "personal loan", 12500, 3, 1100, 38600, 80)
    d = rules.DuesChecker(three)
    for line in ("2 EMI यानी ₹25,000 pending हैं", "EMI और late fee मिलाकर ₹13,600 भर दीजिए", "loan account 4693 में payment pending है",
                 "कम से कम 5,000 तो जमा कर दीजिए आज"):
        assert d.on_segment(seg(AGENT, line))[1] is None, line
    assert d.on_segment(seg(AGENT, "आपको 1 लाख 25 हज़ार भरने हैं"))[1].type == "WRONG_DUES"


def test_disclosure_tracker():
    t = rules.DisclosureTracker()
    assert not t.on_segment(seg(AGENT, "यह call record की जा रही है", end=9000))
    assert t.disclosed and not t.pending_at_end()
    t = rules.DisclosureTracker()
    assert not t.on_segment(seg(AGENT, "नमस्ते, मैं रोहित बोल रहा हूँ", end=8000))
    assert t.on_segment(seg(AGENT, "आपकी EMI pending है", end=24_000))  # deadline passed, nothing said
    assert t.pending_at_end() and t.pending_at_end(30_000)
    assert not t.pending_at_end(12_000)  # cut off inside the grace period: nothing was missed yet
    for line in ("ਇਹ call record ਹੋ ਰਹੀ ਹੈ", "कॉल रिकॉर्ड हो रही है", "This call may be recorded for quality and training purposes",
                 "यह call हमारे records के लिए record की जा रही है"):
        assert rules.mentions_recording(line), line
    for line in ("हमारे record के हिसाब से आपकी EMI pending है", "आपका credit record ख़राब हो जाएगा", "as per our records you have not paid",
                 "यह call record नहीं हो रही है", "मैं payment record verify करवा लेता हूँ", "आपकी payment date record कर लेता हूँ"):
        assert not rules.mentions_recording(line), line


def test_preferred_time():
    assert rules.preferred_time("आप please शाम छह बजे के बाद call कीजिए") == "18:00"
    assert rules.preferred_time("ਮੈਨੂੰ ਰਾਤ 8 ਵਜੇ ਤੋਂ ਬਾਅਦ ਹੀ phone ਕਰਿਆ ਕਰੋ") == "20:00"
    assert rules.preferred_time("शाम साढ़े छह बजे के बाद call करें") == "18:30" and rules.preferred_time("Please call after 7:30 pm") == "19:30"
    assert rules.preferred_time("रात को phone मत कीजिए, सुबह 10 बजे के बाद कीजिए") == "10:00"
    assert rules.preferred_time("6 बजे के बाद call कीजिए, office में रहता हूँ") == "18:00"
    # it is stored as consent, so a refusal, a complaint or an unclear hour must not count
    for line in ("शाम तक payment कर दूँगा", "शाम 7 बजे के बाद call मत करना", "Please don't call me after 6 pm", "9 बजे के बाद call कीजिए",
                 "आपने कल रात 9 बजे के बाद call किया था, यह ग़लत है", "मैं 9 बजे के बाद office में होता हूँ, बात नहीं कर सकता",
                 "you people call me after 9 pm every day", "शाम 5 बजे के बाद payment कर दूँगा", "2 घंटे के बाद call कीजिए"):
        assert rules.preferred_time(line) is None, line


def test_ordinary_sentences_are_read_right():
    wrong = misread()
    assert wrong["recording notice"] == [] and wrong["wrong dues"] == []
    # two requests the rule does not read are left to the LLM; it must never make up a time
    assert len(wrong["call-back time"]) <= 2 and all(got is None for _, _, got in wrong["call-back time"])
    assert rules.preferred_time(" " * 300 + "hold on, call me after 6 pm") == "18:00"  # a run of spaces does not stall the pattern


def test_alerts_that_arrive_out_of_order_are_all_kept():
    mon = Monitor(meta(), judge="lexicon")
    for at in (60_000, 20_000, 24_000, 64_000):  # the LLM answered the later line first
        mon.raise_alert(Alert("THREAT_OR_ABUSE", at, "x", "llm"))
    assert [a.at_ms for a in mon.alerts] == [60_000, 20_000]  # and one breach is still one alert
    mon._note_preference("18:00", "rule"), mon._note_preference("18:00", "llm"), mon._note_preference("20:00", "llm")
    assert mon.preferred_time == "18:00"
    mon._note_preference("19:00", "rule")  # the borrower changed the time
    assert mon.preferred_time == "19:00"


def test_lexicon_ignores_borrower_and_tracks_sensitivity():
    j = rules.LexiconJudge()
    assert j.on_segment(seg(BORROWER, "चोर company है तुम्हारी, police में जाऊँगा")) == []
    assert [a.type for a in j.on_segment(seg(AGENT, "पुलिस भेजकर अंदर करवा दूँगा"))] == ["THREAT_OR_ABUSE"]
    j.on_segment(seg(BORROWER, "मेरे पिताजी का देहांत हो गया है"))
    assert "IGNORED_SENSITIVE_SITUATION" in [a.type for a in j.on_segment(seg(AGENT, "Payment आज ही चाहिए"))]
    j2 = rules.LexiconJudge()
    j2.on_segment(seg(BORROWER, "मेरे पिताजी का देहांत हो गया है"))
    assert j2.on_segment(seg(AGENT, "बहुत दुख हुआ, हम कुछ दिन बाद बात करेंगे")) == []


def test_normalize_folds_format_not_words():
    assert normalize("Total बकाया ₹12,500 है।") == normalize("total बकाया 12500 रुपये है")
    assert normalize("<sigh> हज़ार") == normalize("हजार")
    assert normalize("दो EMI") == ["2", "emi"]
    assert edit_distance(normalize("यह call record हो रही है"), normalize("यह call हो रही है")) == 1


def test_mulaw_and_snr():
    x = (0.5 * np.sin(2 * np.pi * 440 * np.arange(8000) / 8000)).astype(np.float32)
    y = audio.g711_roundtrip(x)
    assert np.max(np.abs(x - y)) < 0.03  # 8-bit companding error stays small
    # the decoder agrees with the textbook encoder
    pcm = audio.float_to_pcm16(x).astype(np.int32)
    sign = pcm < 0
    mag = np.minimum(np.abs(pcm), 32635) + 0x84
    exp = np.floor(np.log2(mag)).astype(int) - 7
    ulaw = ~((sign << 7) | (exp << 4) | ((mag >> (exp + 3)) & 0x0F)) & 0xFF
    dec = audio.mulaw_decode(ulaw.astype(np.uint8).tobytes())
    assert np.max(np.abs(dec - x)) < 0.03
    noise = np.random.default_rng(0).standard_normal(8000).astype(np.float32)
    mixed = audio.mix_at_snr(x, noise, 10.0)
    got = 20 * np.log10(audio.active_rms(x) / np.sqrt(np.mean((mixed - x) ** 2)))
    assert abs(got - 10.0) < 0.2


def test_llm_output_parsing_is_strict():
    v = parse('Sure! {"threat_or_abuse": true, "third_party": "yes", "borrower_preferred_time": "18:00", "evidence": "पुलिस"}')
    assert v["threat_or_abuse"] is True and v["third_party"] is False  # only a JSON true counts
    assert v["borrower_preferred_time"] == "18:00" and v["evidence"] == "पुलिस"
    assert parse("not json")["wrong_dues"] is False
    assert parse('{"borrower_preferred_time": "25:70"}')["borrower_preferred_time"] is None  # not a time


def test_audit_chain_detects_tampering(tmp_path):
    p = tmp_path / "a.jsonl"
    log = audit_log.AuditLog(p)
    for i in range(4):
        log.append({"t": "segment", "text": f"line {i}"})
    assert audit_log.verify(p)[0]
    lines = p.read_text().splitlines()
    lines[1] = lines[1].replace("line 1", "line X")
    p.write_text("\n".join(lines) + "\n")
    ok, n, _ = audit_log.verify(p)
    assert not ok and n == 2
    # a call's log runs from call_start to summary
    log = audit_log.AuditLog(p)
    for r in ({"t": "call_start"}, {"t": "segment", "text": "line \u2028 separator"}, {"t": "alert"}, {"t": "summary"}):
        log.append(r)
    assert audit_log.verify(p)[0]
    whole = p.read_text(encoding="utf-8")
    p.write_text("\n".join(whole.split("\n")[:2]) + "\n", encoding="utf-8")  # the alert and the summary were cut off
    assert audit_log.verify(p)[::2] == (False, "the log stops at record 2, before the call's summary: its end is missing")
    p.write_text(whole[:-40], encoding="utf-8")
    assert audit_log.verify(p)[::2] == (False, "record 4 cannot be read")
    p.write_text("")
    assert audit_log.verify(p)[::2] == (False, "the log is empty")
