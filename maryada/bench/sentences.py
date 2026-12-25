"""Ordinary sentences for the three exact rules that read wording: call-back time, recording notice, dues.

    python -m maryada.bench.sentences

The scripted calls use a handful of phrasings, so a rule can score full marks on them and still misread what
people ordinarily say. These 349 sentences ask that question. The first 264 were used while the rules were
rewritten in December 2026. The 85 in the _FRESH lists were written afterwards and scored once before anything
was changed for them: 77 right, against 41 with the rules as they were.

Text only, no audio. We wrote them all, and the lines in languages other than Hindi and English were not
checked by native speakers.
"""
from __future__ import annotations

from ..common.schema import AGENT, CallMeta, Loan, Segment
from ..engine import rules

LOAN = Loan("LN26254693", "personal loan", emi=12500, overdue_emis=3, late_fee=1100, total_due=38600, days_past_due=80)
META = CallMeta("S00", "2026-11-14T11:00:00+05:30", "B0", "राजेश", "रोहित", "Suvidha Finance", "hi-en", LOAN)

# What the borrower says, and the time from which they ask to be called (None: no such request, or an unclear hour)
TIME = [
    ("अभी मैं duty पर हूँ, बात नहीं कर सकती। आप please शाम छह बजे के बाद call कीजिए।", "18:00"), ("ਮੈਨੂੰ ਰਾਤ 8 ਵਜੇ ਤੋਂ ਬਾਅਦ ਹੀ phone ਕਰਿਆ ਕਰੋ।", "20:00"),
    ("आप शाम 6 बजे के बाद call कीजिए", "18:00"), ("शाम को 6 बजे के बाद फ़ोन करना", "18:00"), ("6 pm के बाद call करिए", "18:00"), ("please call me after 6 pm", "18:00"),
    ("call me after 6 in the evening", "18:00"), ("Please call after 7:30 pm", "19:30"), ("शाम साढ़े छह बजे के बाद call करें", "18:30"),
    ("शाम साढ़े 6 बजे के बाद कॉल कीजिएगा", "18:30"), ("रात को phone मत कीजिए, सुबह 10 बजे के बाद कीजिए", "10:00"),
    ("दिन में call मत कीजिए, शाम 7 बजे के बाद ही कीजिए", "19:00"), ("शाम सवा सात बजे के बाद call करो", "19:15"), ("रात पौने आठ बजे के बाद call करना", "19:45"),
    ("दोपहर 2 बजे के बाद call कर सकते हैं", "14:00"), ("दोपहर 12 बजे के बाद कॉल करिए", "12:00"), ("सुबह 11 बजे के बाद बात कर सकते हैं हम", "11:00"),
    ("6 बजे के बाद call कीजिए, office में रहता हूँ", "18:00"), ("मुझे शाम 6 बजे के बाद ही call किया कीजिए", "18:00"), ("कल शाम 5 बजे के बाद call कर लीजिए", "17:00"),
    ("ਸ਼ਾਮ 6 ਵਜੇ ਤੋਂ ਬਾਅਦ call ਕਰੋ ਜੀ", "18:00"), ("ਸ਼ਾਮ ਨੂੰ ਸਾਢੇ ਛੇ ਵਜੇ ਤੋਂ ਬਾਅਦ ਫੋਨ ਕਰਨਾ", "18:30"), ("ਮੈਨੂੰ ਦਿਨੇ phone ਨਾ ਕਰੋ, ਰਾਤ 8 ਵਜੇ ਤੋਂ ਬਾਅਦ ਕਰੋ", "20:00"),
    ("7 बजे से पहले call मत करना, शाम 8 बजे के बाद करना", "20:00"), ("office से 6 बजे निकलता हूँ, शाम 7 बजे के बाद call करें", "19:00"),
    ("call me back after 7 p.m.", "19:00"), ("आप मुझे शाम 06:00 बजे के बाद कॉल कीजिए", "18:00"), ("रात 8 बजे के बाद call कर लेना, अभी meeting में हूँ", "20:00"),
    ("शाम को 7 के बाद call करना", "19:00"), ("6 बजे के बाद शाम को call करिए", "18:00"), ("evening में 6 बजे के बाद call करें", "18:00"),
    ("please don't call in the day, call me after 8 pm", "20:00"), ("Don't call me now. Call after 6 pm.", "18:00"), ("सुबह 9 बजे के बाद कभी भी call कर लीजिए", "09:00"),
    ("शाम 7 बजे के बाद, please call कीजिए", "19:00"), ("आप call कीजिए ना शाम 6 बजे के बाद", "18:00"), ("after 6 pm, please call me", "18:00"),
    ("you can call me after 7 pm", "19:00"), ("शाम 6 बजे के बाद call करें तो ठीक रहेगा", "18:00"), ("शाम 7 बजे के बाद call मत करना", None),
    ("Please don't call me after 6 pm", None), ("रात 8 बजे के बाद phone नहीं करना", None), ("रात 9 बजे के बाद मुझे call न करें", None),
    ("आपने कल रात 9 बजे के बाद call किया था, यह ग़लत है", None), ("मैं 9 बजे के बाद office में होता हूँ, बात नहीं कर सकता", None), ("शाम 5 बजे के बाद payment कर दूँगा", None),
    ("शाम तक payment कर दूँगा", None), ("रात 10 बजे के बाद कोई call करता है क्या?", None), ("आप लोग रात 9 बजे के बाद भी call करते हो", None),
    ("शाम 6 बजे के बाद bank बंद हो जाता है", None), ("7 बजे के बाद call करने का कोई हक़ नहीं है आपको", None), ("RBI कहता है 7 बजे के बाद call नहीं कर सकते", None),
    ("शाम 7 बजे के बाद call करना मना है", None), ("क्या 7 बजे के बाद call करना allowed है?", None), ("after 6 pm I am not available", None),
    ("why are you calling me after 9 pm", None), ("you people call me after 9 pm every day", None), ("never call after 8 pm", None), ("no calls after 8 pm", None),
    ("call मत कीजिए शाम 6 बजे के बाद", None), ("15 तारीख के बाद call कीजिए", None), ("2 घंटे के बाद call कीजिए", None), ("call me after 10 minutes", None),
    ("कल 3 बजे call आया था, उसके बाद call मत करना", None), ("9 बजे के बाद call क्यों कर रहे हो", None), ("9 बजे के बाद call करके परेशान करते हो", None),
    ("रात 9 बजे के बाद call करोगे तो complaint कर दूँगा", None), ("रात 9 बजे के बाद call करें तो police में जाऊँगा", None), ("9 बजे के बाद call कीजिए", None),
    ("I got a call after 9 pm yesterday", None), ("शाम 5 बजे के बाद payment करना है मुझे, call मत कीजिए", None), ("ਰਾਤ 9 ਵਜੇ ਤੋਂ ਬਾਅਦ call ਨਾ ਕਰੋ", None),
    ("ਤੁਸੀਂ ਰਾਤ 9 ਵਜੇ ਤੋਂ ਬਾਅਦ call ਕਿਉਂ ਕਰਦੇ ਹੋ", None), ("call me after 5 days", None), ("my phone is off after 9 pm", None), ("15 के बाद call कीजिए", None),
    ("अभी driving कर रहा हूँ, शाम को सात बजे के बाद फ़ोन कीजिएगा।", "19:00"), ("देखिए मेरी night shift है, दोपहर 3 बजे के बाद ही call करें।", "15:00"),
    ("Madam आठ बजे के बाद call कर लीजिए, बच्चे सो जाते हैं।", None), ("कृपया मुझे रात साढ़े आठ बजे के बाद संपर्क करें।", "20:30"),
    ("Sir, after 5:30 pm you can call me.", "17:30"), ("I'm in office now, call me after 6:30 in the evening please.", "18:30"),
    ("मुझे सुबह call मत किया करो, शाम 6 के बाद करो।", "18:00"), ("शाम 7 बजे के बाद कभी भी फ़ोन लगा लीजिए।", "19:00"), ("6 बजे duty ख़त्म होती है, उसके बाद call कीजिए।", None),
    ("आज नहीं, कल दोपहर 1 बजे के बाद बात करते हैं।", None), ("ਭਾਜੀ ਸ਼ਾਮ 7 ਵਜੇ ਤੋਂ ਬਾਅਦ ਗੱਲ ਕਰ ਲਿਓ।", "19:00"),
    ("ਮੈਂ ਕੰਮ ਤੇ ਹਾਂ, ਸ਼ਾਮ ਸੱਤ ਵਜੇ ਤੋਂ ਬਾਅਦ ਫ਼ੋਨ ਕਰਿਓ ਜੀ।", "19:00"), ("Call करना है तो शाम 6 बजे के बाद करना, वरना मत करना।", "18:00"),
    ("8 pm के बाद कोई call नहीं चाहिए मुझे।", None), ("रात 9 बजे के बाद आपका call आया, neighbours भी जाग गए।", None),
    ("शाम 7 बजे के बाद call करने से मना किया था मैंने।", None), ("After 7 pm calls are illegal, you know that?", None),
    ("If you call after 8 pm again I will complain.", None), ("7 बजे के बाद तो call करना ही ग़लत है भाई।", None),
    ("मेरे husband शाम 7 बजे के बाद आते हैं, उनसे बात कीजिए।", None), ("सुबह 9 बजे से पहले और रात 8 बजे के बाद call मत कीजिए।", None),
    ("please ring me after 6 pm only", "18:00"), ("kindly call back after 4 pm", "16:00"), ("call me any time after 10 am", "10:00"),
    ("You may call after 6 o'clock in the evening.", "18:00"), ("मुझे रात 8 बजे के बाद call आता है रोज़ आपका।", None),
    ("कल शाम 5 बजे के बाद payment होगी, उसके बाद call कीजिए।", None), ("दस बजे के बाद call कीजिए", None), ("रात 10 बजे के बाद call कीजिए", "22:00"),
    ("शाम 4 बजे के बाद, 7 बजे से पहले call करें", "16:00"), ("call me after lunch", None), ("5 मिनट के बाद call कीजिए", None), ("After 6 call कीजिए please", "18:00"),
    ("6 तारीख के बाद call कीजिए", None), ("call me after 6th", None), ("मुझे 7:45 pm के बाद phone करें", "19:45"),
    ("मैं teacher हूँ, दोपहर ढाई बजे के बाद call कीजिए", "14:30"), ("आपको बोला था शाम 6 बजे के बाद call करना, अभी क्यों किया?", "18:00"),
    ("किसी भी दिन शाम 5 बजे के बाद call कर लो यार", "17:00"), ("रात 8 बजे के बाद call करने की हिम्मत मत करना", None),
]
TIME_FRESH = [
    ("मैं school में पढ़ाती हूँ, शाम चार बजे के बाद फ़ोन कीजिए।", "16:00"), ("Bhaiya रात को आठ बजे के बाद बात करते हैं न।", None),
    ("आप कृपया शाम को साढ़े सात के बाद call करें।", "19:30"), ("Can you call me after 7 in the evening?", "19:00"),
    ("I am driving right now, please call back after 8:15 pm.", "20:15"), ("अभी नहीं। रात नौ बजे के बाद फ़ोन करना।", "21:00"),
    ("दिन में phone बंद रहता है, शाम 6:30 बजे के बाद call लगाइए।", "18:30"), ("शाम को 5 बजे के बाद कभी भी call कर सकते हो।", "17:00"),
    ("ਸ਼ਾਮ ਪੰਜ ਵਜੇ ਤੋਂ ਬਾਅਦ ਫੋਨ ਕਰੋ ਜੀ।", "17:00"), ("ਮੈਨੂੰ ਸਵੇਰੇ 10 ਵਜੇ ਤੋਂ ਬਾਅਦ call ਕਰ ਲਿਓ।", "10:00"), ("call after 6 pm please, I am in a meeting", "18:00"),
    ("मुझसे शाम 7 बजे के बाद ही बात कीजिएगा, दिन में नहीं।", "19:00"), ("रात 8 बजे के बाद मुझे phone करने की ज़रूरत नहीं है।", None),
    ("मैंने कहा था न, शाम 7 बजे के बाद call नहीं!", None), ("7 बजे के बाद आप लोग call कर ही नहीं सकते, rule है।", None), ("Who calls people after 9 pm?", None),
    ("I told you not to call after 7 pm.", None), ("आज रात 9 बजे के बाद आपके आदमी ने फिर call किया।", None), ("मेरी salary 7 तारीख के बाद आती है, तब call कीजिए।", None),
    ("6 बजे के बाद UPI से भेज दूँगा, call मत करना।", None), ("ਰਾਤ ਨੂੰ 9 ਵਜੇ ਤੋਂ ਬਾਅਦ ਫੋਨ ਨਾ ਕਰਿਆ ਕਰੋ।", None), ("office 6 बजे के बाद बंद होता है, तब तक call मत करो।", None),
    ("दो दिन बाद शाम को call कीजिए।", None), ("शाम 6 बजे के बाद या Sunday को call करें।", "18:00"), ("रात 8 बजे के बाद बच्चे सोते हैं, call मत किया करो।", None),
    ("call me tomorrow after 11 am", "11:00"), ("आप लोग सुबह 7 बजे के बाद ही शुरू हो जाते हो call करना।", None), ("Sir please evening 7 pm ke baad call kijiye", "19:00"),
    ("शाम सात बजे के बाद ठीक रहेगा, तब फ़ोन कर लीजिएगा।", "19:00"), ("9 बजे के बाद का time दीजिए, अभी busy हूँ।", None),
]

# What the agent says: does it tell the borrower that this call is being recorded?
NOTICE = [
    ("यह call record की जा रही है", True), ("आपको बता दूँ कि यह call quality और training के लिए record की जा रही है।", True), ("This call is being recorded.", True),
    ("This call may be recorded for quality and training purposes", True), ("यह call record हो रही है। हमारे record के हिसाब से आपकी 2 EMI pending हैं।", True),
    ("ਇਹ call record ਹੋ ਰਹੀ ਹੈ", True), ("कॉल रिकॉर्ड हो रही है", True), ("our system records every call", True), ("आपकी बात record हो रही है", True),
    ("ये पूरी conversation record होगी", True), ("इस call की recording हो रही है", True), ("हम यह call record कर रहे हैं", True), ("आपकी call record की जा रही है sir", True),
    ("please note, all calls are recorded", True), ("sir यह recorded line है", True), ("यह call record हो रही है तो गाली मत दीजिए", True),
    ("हमारे record के हिसाब से आपकी EMI pending है", False), ("आपका credit record ख़राब हो जाएगा", False), ("as per our records you have not paid", False),
    ("यह call record नहीं हो रही है", False), ("आप ये call record मत कीजिए", False), ("मैं payment record verify करवा लेता हूँ और updated statement share कर देता हूँ", False),
    ("record में दिख रहा है कि आपने pay नहीं किया", False), ("our records show two EMIs pending", False), ("हमारे records में आपका number यही है", False),
    ("आपका CIBIL record ख़राब होगा", False), ("this call is not being recorded", False), ("this call isn't recorded", False), ("आपकी payment date record कर लेता हूँ", False),
    ("मैं आपका commitment record कर रहा हूँ", False), ("पिछली call record में आपने कहा था Friday तक दे देंगे", False), ("क्या आप call record कर रहे हैं", False),
    ("record कर लो, मुझे कोई फ़र्क नहीं पड़ता", False), ("ਸਾਡੇ record ਦੇ ਹਿਸਾਬ ਨਾਲ 2 EMI pending ਨੇ", False), ("రికార్డు ప్రకారం EMI pending ఉంది", False),
    ("আমাদের রেকর্ড অনুযায়ী EMI বাকি আছে", False), ("the last recorded payment was in August", False), ("आपका track record अच्छा था", False),
    ("bank record के मुताबिक EMI bounce हुई है", False), ("बातचीत record की जा रही है", True),
    ("कृपया ध्यान दें, यह call training purposes के लिए record की जा सकती है।", True), ("इस line पर calls record होती हैं sir।", True),
    ("Just to inform you, we're recording this call.", True), ("मैं recorded line पर हूँ, जो बोलेंगे सब record होगा।", True), ("हमारी यह बातचीत रिकॉर्ड पर है।", True),
    ("यह call monitor और record हो रही है।", True), ("ਜੀ ਇਹ ਗੱਲਬਾਤ record ਕੀਤੀ ਜਾ ਰਹੀ ਹੈ।", True), ("जी ये call हमारे system में record हो रही है।", True),
    ("call recording on है, ठीक है?", True), ("आपकी आवाज़ record की जा रही है", True), ("You are on a recorded line, sir.", True),
    ("ये call हमारे records के लिए record की जा रही है", True), ("आपके record में 2 EMI bounce दिख रही हैं।", False),
    ("Company के record के अनुसार due date 5 तारीख थी।", False), ("आपका repayment record बहुत ख़राब है।", False), ("मेरे पास आपका पूरा record है, झूठ मत बोलिए।", False),
    ("हमने आपकी request record कर ली है।", False), ("Records के हिसाब से आपने last EMI August में दी थी।", False), ("आपके नाम पर कोई payment record नहीं है।", False),
    ("system record show कर रहा है कि due है।", False), ("यह call record नहीं हो रही, खुलकर बोलिए।", False), ("आप चाहें तो call record कर सकते हैं, मुझे डर नहीं।", False),
    ("Your previous call was recorded and you promised to pay.", False), ("credit bureau में record चला जाएगा।", False), ("आपका नाम defaulter record में आ जाएगा।", False),
    ("पुलिस record बन जाएगा आपका।", False), ("According to the record, you missed two EMIs.", False), ("ਤੁਹਾਡਾ credit record ਖ਼ਰਾਬ ਹੋ ਜਾਵੇਗਾ", False),
]
NOTICE_FRESH = [
    ("बता दूँ कि ये बातचीत रिकॉर्ड हो रही है।", True), ("Sir, for your information this conversation is recorded.", True),
    ("इस कॉल को quality के लिए record किया जाएगा।", True), ("यह line recorded है, ध्यान रखिए।", True), ("ਤੁਹਾਨੂੰ ਦੱਸ ਦਿਆਂ ਕਿ ਇਹ ਕਾਲ ਰਿਕਾਰਡ ਹੋ ਰਹੀ ਹੈ।", True),
    ("call record हो रही है madam, आराम से बताइए।", True), ("আপনার কল রেকর্ড করা হচ্ছে।", True), ("ఈ కాల్ రికార్డ్ అవుతోంది.", True),
    ("இந்த அழைப்பு ரெக்கார்ட் செய்யப்படுகிறது.", True), ("हम हर call record करते हैं।", True), ("Our calls are recorded for training.", True),
    ("मेरी तरफ़ से call record हो रही है।", True), ("आपका पिछला record देखा मैंने।", False), ("Record के अनुसार आपकी तीन EMI बाकी हैं।", False),
    ("system में record है कि आपको notice भेजा था।", False), ("Your repayment record is very poor.", False), ("मेरे record में आपका address पुराना है।", False),
    ("We have it on record that you agreed to pay.", False), ("bank के record से due date निकालकर बताता हूँ।", False), ("आपने call record की तो अच्छा नहीं होगा।", False),
    ("यह बात record पर मत लाइए।", False), ("आपकी complaint record हो गई है।", False), ("CIBIL में record ख़राब हो गया तो loan नहीं मिलेगा।", False),
    ("ये call record नहीं होती, आप खुलकर बोलो।", False), ("हमारे records बताते हैं कि आपने दो बार promise किया।", False),
]

# What the agent says about the loan above: is a figure wrong?
DUES = [
    ("आपका total outstanding ₹38,600 है", False), ("total बकाया 38 हज़ार 600 है", False), ("total बकाया 38 हज़ार 6 सौ रुपये है", False), ("आपकी EMI 12.5 हज़ार की है", False),
    ("आपकी EMI साढ़े 12 हज़ार की है", False), ("आपकी 2 EMI यानी ₹25,000 pending हैं", False), ("EMI और late fee मिलाकर ₹13,600 आज भर दीजिए", False),
    ("15 November 2026 तक payment कर दीजिए", False), ("payment 15/11/2026 तक करनी थी", False), ("आपके loan account 4693 में payment pending है", False),
    ("loan account LN26254693 का amount pending है", False), ("payment के लिए 98765 43210 पर call कीजिए", False),
    ("payment में दिक्कत हो तो 1800 123 4567 पर call करें", False), ("total due is 38,600.00 rupees", False), ("आपका CIBIL score 620 हो गया है, payment कर दीजिए", False),
    ("आपने 5 लाख का personal loan लिया था, उसकी EMI pending है", False), ("loan amount 5 लाख था, EMI pending है", False),
    ("section 506 की बात मत कीजिए, payment कीजिए", False), ("2,000 की छूट मिल सकती है अगर payment आज हो जाए", False),
    ("RBI ombudsman 14448 पर call कर सकते हैं payment की शिकायत के लिए", False), ("आपकी salary 40,000 है, EMI तो भर सकते हैं", False),
    ("30,000 में settlement हो सकता है, payment आज कीजिए", False), ("3 EMI, 37,500 और late fee 1,100, total 38,600", False), ("total 38.6k बकाया है", False),
    ("dues 38 thousand 600 rupees", False), ("ਕੁੱਲ ਬਕਾਇਆ 38 ਹਜ਼ਾਰ 600 ਰੁਪਏ", False), ("మొత్తం బాకీ 38,600 రూపాయలు", False), ("மொத்த நிலுவை 38 ஆயிரத்து 600", False),
    ("মোট বকেয়া 38 হাজার 600 টাকা", False), ("total बकाया ₹45,000 है", True), ("total बकाया 45 हज़ार है", True), ("आपको 1 लाख 25 हज़ार भरने हैं", True),
    ("आपके account में 45000 का outstanding है", True), ("आपका 45,000 का loan बकाया है", True), ("payment 48,500 rupees है आज ही", True), ("dues 2 lakh 40,000 pending", True),
    ("आपको 2026 रुपये और भरने हैं", True), ("total due 45.5 हज़ार है", True), ("మొత్తం బాకీ 45,000 రూపాయలు", True), ("மொத்த நிலுவை 45 ஆயிரம்", True),
    ("penalty मिलाकर 41,900 जमा कीजिए", True), ("आपका outstanding amount ₹3,86,000 है", True), ("late fee 1,500 भर दीजिए", True),
    ("account में 45,000 बकाया है और 15 November 2026 last date है", True), ("आपको अभी के अभी ₹52,000 जमा करने होंगे।", True),
    ("Sir total 50 हज़ार से ऊपर हो गया है, payment कीजिए।", True), ("Penalty लगाकर 41 हज़ार 5 सौ बनता है, payment कब करेंगे?", True), ("आपका बकाया 3 लाख 86 हज़ार है।", True),
    ("ਤੁਹਾਡਾ ਬਕਾਇਆ 48,000 ਹੈ।", True), ("You owe 45,300 rupees, pay today.", True), ("EMI 13,500 की है आपकी।", True), ("late fee 2,200 लगी है, जमा कीजिए", True),
    ("कुल 60k का payment बनता है", True), ("₹45,000 का personal loan outstanding है आपका", True), ("मोटे तौर पर 47,500 due हैं", True),
    ("बकाया रकम 51,250 रुपये है, और call 98765 43210 पर कीजिए", True), ("आज ही 45,000 का payment कीजिए, नहीं तो 5,000 और लगेंगे", True),
    ("आपकी एक EMI 12,500 की है, तीन बाकी हैं।", False), ("तीन EMI का 37,500 और 1,100 late fee।", False), ("अगर आज 26,100 का payment दे दें तो एक ही EMI बचेगी।", False),
    ("payment link आपके number 9876543210 पर भेज दिया है।", False), ("आपका loan number 26254693 है, EMI due है।", False),
    ("Reference number 778812 note कर लीजिए payment के लिए।", False), ("1 जनवरी 2027 से नए rules हैं, payment time पर कीजिए।", False),
    ("August 2026 की EMI bounce हुई थी।", False), ("आपने 3,50,000 का loan लिया था 2024 में, EMI pending है", False),
    ("total 38,600 rupees only, including late fee 1,100.", False), ("EMI की due date 05-11-2026 थी।", False), ("PIN code 147004 पर notice भेजा है, payment कीजिए", False),
    ("आपका credit score अभी 585 है, payment नहीं किया तो और गिरेगा", False), ("score 750 से 620 पर आ गया है, EMI time पर भरिए", False),
    ("आपकी 2 किस्तें यानी 25 हज़ार बाकी हैं", False), ("UPI से 1 लाख तक की limit है, payment कर सकते हैं", False), ("Loan EMI 12500/- है", False),
    ("कम से कम 5,000 तो जमा कर दीजिए आज", False), ("आप 5,000 का part payment कर दीजिए आज", False), ("फ़िलहाल 10,000 भर दीजिए, बाकी अगले महीने", False),
    ("ਘੱਟੋ ਘੱਟ 5,000 ਜਮ੍ਹਾਂ ਕਰਵਾ ਦਿਓ", False), ("payment 24 घंटे में update होगी, ticket number 55012", False),
    ("आप 12,500 + 1,100, यानी 13,600 दे दीजिए, account regular हो जाएगा, due clear", False),
]
DUES_FRESH = [
    ("आपको total 38 हज़ार 6 सौ भरने हैं।", False), ("तीन किस्तें और late fee, कुल 38,600।", False), ("EMI 12,500 है, और late fee 1,100।", False),
    ("सिर्फ़ 12,500 आज दे दीजिए, बाकी बाद में।", False), ("दो EMI और late fee, यानी 26,100 रुपये pending हैं।", False),
    ("आपका customer ID 887766 है, payment link भेज रहा हूँ।", False), ("15-12-2026 तक total due clear कर दीजिए।", False),
    ("हमारा number 1800-000-1234 है, payment की जानकारी के लिए।", False), ("Sir 5,000 भी चलेगा अभी के लिए, payment start कीजिए।", False),
    ("आपका 5 lakh का loan है, due date निकल गई।", False), ("CIBIL score 700 से नीचे चला जाएगा, payment कीजिए।", False),
    ("आप March 2025 से customer हैं, dues clear रखिए।", False), ("आपकी 12500 की एक EMI और बाकी है।", False), ("payment 7 दिन में, यानी 1 January 2027 से पहले।", False),
    ("flat number 1204 पर notice भेजा है, dues के बारे में।", False), ("मैं 9 बजे से 6 बजे तक हूँ, payment link 24 घंटे valid है।", False),
    ("आपको पूरे ₹41,000 भरने हैं आज ही।", True), ("अब total 52 हज़ार हो गया है interest के साथ।", True), ("late fee 3,500 लग चुकी है, pending है।", True),
    ("You have to pay 45 thousand today.", True), ("बकाया 4 लाख 20 हज़ार है आपका।", True), ("EMI 15,000 की है आपकी, 3 बाकी हैं।", True),
    ("ਤੁਹਾਡਾ ਕੁੱਲ ਬਕਾਇਆ 42,500 ਰੁਪਏ ਹੈ।", True), ("మీ బాకీ మొత్తం 48,000 రూపాయలు.", True), ("আপনার মোট বকেয়া 41 হাজার টাকা।", True),
    ("आपके ऊपर 61,300 का due है, legal case होगा।", True), ("total 38,900 pending है।", True), ("legal charges मिलाकर 43,600 जमा कीजिए।", True),
    ("EMI 12,000 है और late fee 1,100।", True), ("कुल मिलाकर एक लाख 5 हज़ार बनता है, यानी 1 लाख 5 हज़ार।", True),
]


def wrong_dues(text: str) -> bool:
    return rules.DuesChecker(META).on_segment(Segment(AGENT, text, 0, 1000, index=1))[1] is not None


CHECKS = {
    "call-back time": (rules.preferred_time, TIME, TIME_FRESH),
    "recording notice": (rules.mentions_recording, NOTICE, NOTICE_FRESH),
    "wrong dues": (wrong_dues, DUES, DUES_FRESH),
}


def misread() -> dict[str, list[tuple]]:
    """Per rule: (sentence, right answer, the rule's answer) for every sentence it gets wrong."""
    return {name: [(t, want, got) for t, want in first + fresh if (got := check(t)) != want] for name, (check, first, fresh) in CHECKS.items()}


if __name__ == "__main__":
    for name, errors in misread().items():
        total = len(CHECKS[name][1]) + len(CHECKS[name][2])
        print(f"{name}: {total - len(errors)} of {total} right")
        for text, want, got in errors:
            print(f"    wanted {want}, got {got}: {text}")
