"""Human real-life readings for verses that are not already hand-written.

The text stays with the verse summary. It does not rewrite the verse
and it does not speak as Krishna.
"""

from __future__ import annotations

import re

SPEAKER_HI = {
    "Dhritarashtra": "धृतराष्ट्र",
    "Sanjaya": "संजय",
    "Duryodhana": "दुर्योधन",
    "Arjuna": "अर्जुन",
    "Krishna": "कृष्ण",
    "Sanjaya, then Arjuna": "संजय, फिर अर्जुन",
    "Sanjaya, quoting Krishna": "संजय, कृष्ण के शब्द कहते हुए",
    "Sanjaya, quoting Arjuna": "संजय, अर्जुन के शब्द कहते हुए",
}

PRONOUNS = {
    "Dhritarashtra": ("he", "his", "him"),
    "Sanjaya": ("he", "his", "him"),
    "Duryodhana": ("he", "his", "him"),
    "Arjuna": ("he", "his", "him"),
    "Krishna": ("he", "his", "him"),
}


def speaker_name(speaker: str | None) -> str:
    raw = speaker or "The speaker"
    return raw.split(",")[0].replace(" quoting Krishna", "").replace(" quoting Arjuna", "").strip()


REPORTED_EN = {
    "How can I shoot arrows at the people I honor most?": "Arjuna asks how he can shoot arrows at the people he honors most.",
    "Arjuna: better to beg than to win by killing my teachers.": "Arjuna says it is better to beg than to win by harming his teachers.",
    '"I will not fight," says Arjuna, and falls silent.': "Arjuna says he will not fight, and falls silent.",
    "If understanding is better than action, why push me to fight?": "Arjuna asks why he is being pushed to fight if understanding is better than action.",
    "Your words confuse me: tell me the one sure way.": "Arjuna says the words confuse him and asks for one sure way.",
    "We have both been born many times; I remember, you don't.": "The verse says both have been born many times, and only one remembers.",
    "Arjuna objects: my mind is too restless for this.": "Arjuna objects that his mind is too restless for this.",
    "Even that is too simple: see my wondrous power.": "The verse asks the listener to look further, at a wondrous power.",
    "Arjuna asks: tell me all your divine glories.": "Arjuna asks to hear the divine glories.",
    "How should I think of you, and in what things?": "Arjuna asks how he should think of the divine, and in what things.",
    "Tell me again, in detail: I can never hear enough.": "Arjuna asks to hear it again, because he cannot hear enough.",
    "I have heard how beings arise and pass, and your lasting greatness.": "Arjuna says he has heard how beings arise and pass, and the lasting greatness.",
    "Show me, if you think I am able to see it.": "Arjuna asks to be shown, if he is able to see it.",
    "Krishna invites Arjuna: see my forms, by hundreds and thousands.": "Krishna invites Arjuna to see the forms, by hundreds and thousands.",
    "Your own eyes can't see this, so I give you a divine eye.": "The verse says ordinary eyes cannot see this, so a divine eye is given.",
    "In your body I see all the gods, Brahmā, the sages and the serpents.": "Arjuna says he sees all the gods, Brahma, the sages and the serpents.",
    "Seeing your vast, terrible form, the worlds shake, and so do I.": "Arjuna says the worlds shake at the vast form, and so does he.",
    "Seeing you, I am shaken inside and find no steadiness, no peace.": "Arjuna says he is shaken inside and finds no steadiness, no peace.",
    "I've lost my bearings and find no shelter: be kind to me.": "Arjuna says he has lost his bearings and asks for kindness.",
    "Krishna answers: I am Time, the destroyer of worlds.": "The verse shows Time gathering the worlds. No one stands outside change.",
    "Drona, Bhishma, Karna: already slain by me. Fight without fear.": "The verse says the great warriors are already claimed by Time, and asks for action without fear.",
    "Bear with me as a father with a son, a friend with a friend.": "Arjuna asks to be borne with, as a father bears with a son.",
    "Krishna: out of kindness I showed you what no one else has seen.": "The verse says the vast form was shown out of kindness.",
    "Don't be afraid or confused: see my familiar form again.": "The verse asks for the familiar form again, without fear or confusion.",
    "Not by scripture, austerity, gifts or ritual can I be seen this way.": "The verse says this vision does not come from scripture, austerity, gifts or ritual alone.",
    "By undivided devotion I can be known, seen and entered.": "The verse says undivided devotion is how this can be known, seen and entered.",
    "Work for me, live for me, love me, cling to nothing, hate no one.": "The verse asks for work, love, no clinging, and no hate.",
    "No sun, moon or fire lights that place; it is my highest home.": "The verse says that highest place is not lit by sun, moon or fire.",
    "Beyond the perishable and above the imperishable, I am the Supreme Person.": "The verse names the Supreme Person, beyond the perishable and above the imperishable.",
    "Whoever truly knows me as the highest gives me their whole being.": "Whoever truly knows the highest gives their whole being.",
    "Because you are dear to me, hear my last and most secret word.": "Because the listener is dear, the last and most secret word is spoken.",
    "Mind on me, love me, honor me: you will come to me, I promise.": "The verse asks for a mind set on the divine, with love and honor.",
    "Set down every dharma, come to me alone for refuge, and do not grieve.": "The verse asks a grieving person to set down the pile of duties, take refuge, and not despair.",
    "Arjuna: my confusion is gone, my doubts are cleared; I will do as you say.": "Arjuna says his confusion is gone, his doubts are cleared, and he will act.",
    "Sanjaya: I heard this wonderful dialogue, and it made my hair stand on end.": "Sanjaya says he heard this wonderful dialogue, and it made his hair stand on end.",
    "Better if they killed me, unarmed and not fighting back.": "Arjuna says it would be better if they struck him while he stood unarmed.",
}

REPORTED_HI = {
    "ये मुझे मार दें, तब भी मैं इन्हें नहीं मारूँगा, तीनों लोकों के लिए भी नहीं।": "अर्जुन कहते हैं कि वे मारे जाएँ तब भी वे इन्हें नहीं मारेंगे, तीनों लोकों के लिए भी नहीं।",
    "अच्छा हो कि वे मुझे मार दें, जब मैं बिना शस्त्र, बिना विरोध खड़ा रहूँ।": "अर्जुन कहते हैं कि अच्छा हो वे उन्हें मार दें, जब वे बिना शस्त्र खड़े रहें।",
    "जिनका मैं सबसे ज़्यादा आदर करता हूँ, उन पर बाण कैसे चलाऊँ?": "अर्जुन पूछते हैं कि जिनका वे सबसे ज़्यादा आदर करते हैं, उन पर बाण कैसे चलाएँ।",
    '"मैं युद्ध नहीं करूँगा," कहकर अर्जुन चुप हो जाते हैं।': "अर्जुन कहते हैं कि वे युद्ध नहीं करेंगे, और चुप हो जाते हैं।",
    "अर्जुन पूछते हैं: मैं आपका चिंतन कैसे और किन चीज़ों में करूँ?": "अर्जुन पूछते हैं कि वे चिंतन कैसे और किन चीज़ों में करें।",
    "मैंने प्राणियों का आना-जाना और आपकी अविनाशी महिमा सुनी है।": "अर्जुन कहते हैं कि उन्होंने प्राणियों का आना-जाना और अविनाशी महिमा सुनी है।",
    "अगर आप मानें कि मैं देख सकता हूँ, तो दिखाइए।": "अर्जुन कहते हैं कि अगर वे देख सकें, तो दिखाया जाए।",
    "तुम्हारी आँखें इसे नहीं देख सकतीं, इसलिए मैं तुम्हें दिव्य दृष्टि देता हूँ।": "श्लोक कहता है कि साधारण आँखें यह नहीं देख सकतीं, इसलिए दिव्य दृष्टि दी जाती है।",
    "आपके शरीर में मैं सब देवता, ब्रह्मा, ऋषि और दिव्य सर्प देखता हूँ।": "अर्जुन कहते हैं कि वे उस रूप में सब देवता, ब्रह्मा, ऋषि और दिव्य सर्प देखते हैं।",
    "आपका विशाल, भयानक रूप देखकर लोक काँपते हैं, और मैं भी।": "अर्जुन कहते हैं कि विशाल रूप देखकर लोक काँपते हैं, और वे भी।",
    "आपको देखकर मैं भीतर तक काँपता हूँ; न धीरज मिलता है, न शांति।": "अर्जुन कहते हैं कि वे भीतर तक काँपते हैं; न धीरज मिलता है, न शांति।",
    "मैं दिशा भूल गया हूँ, कहीं सहारा नहीं: मुझ पर कृपा कीजिए।": "अर्जुन कहते हैं कि वे दिशा भूल गए हैं और कृपा माँगते हैं।",
    "कृष्ण उत्तर देते हैं: मैं काल हूँ, लोकों का नाश करने वाला।": "यह श्लोक काल को लोकों को समेटते दिखाता है। कोई बदलाव से बाहर नहीं है।",
    "कृष्ण: प्रसन्न होकर मैंने तुम्हें वह दिखाया जो किसी और ने नहीं देखा।": "श्लोक कहता है कि वह रूप कृपा से दिखाया गया, जो किसी और ने नहीं देखा।",
    "अर्जुन: मेरा मोह गया, संशय दूर हुए; मैं आपकी बात मानूँगा।": "अर्जुन कहते हैं कि उनका मोह गया, संशय दूर हुए, और वे बात मानेंगे।",
    "संजय: मैंने यह अद्भुत संवाद सुना, और मेरे रोंगटे खड़े हो गए।": "संजय कहते हैं कि उन्होंने यह अद्भुत संवाद सुना, और उनके रोंगटे खड़े हो गए।",
    "अगर समझ कर्म से बड़ी है, तो मुझे युद्ध में क्यों धकेल रहे हो?": "अर्जुन पूछते हैं कि अगर समझ कर्म से बड़ी है, तो उन्हें युद्ध में क्यों भेजा जा रहा है।",
    "आपकी बातें मुझे उलझा रही हैं; मुझे एक पक्का रास्ता बताइए।": "अर्जुन कहते हैं कि बातें उन्हें उलझा रही हैं, और एक पक्का रास्ता माँगते हैं।",
    "अर्जुन कहते हैं: मुझे अपनी सब दिव्य विभूतियाँ बताइए।": "अर्जुन दिव्य विभूतियाँ विस्तार से सुनना चाहते हैं।",
    "जैसे पिता पुत्र को, मित्र मित्र को सह लेता है, वैसे मुझे सह लीजिए।": "अर्जुन कहते हैं कि जैसे पिता पुत्र को सहता है, वैसे उन्हें सहा जाए।",
}


def reported_en(text: str, speaker: str | None) -> str:
    raw = (text or "").strip()
    if raw in REPORTED_EN:
        return REPORTED_EN[raw].rstrip(".")
    cleaned = raw.rstrip(".")
    if re.search(r"\b(I|my|me)\b", cleaned) and speaker_name(speaker) == "Krishna":
        cleaned = re.sub(r"\bI am\b", "Krishna is", cleaned)
        cleaned = re.sub(r"\bI\b", "Krishna", cleaned)
        cleaned = re.sub(r"\bmy\b", "Krishna's", cleaned)
        cleaned = re.sub(r"\bme\b", "Krishna", cleaned)
    return cleaned


def reported_hi(text: str, speaker: str | None) -> str:
    raw = (text or "").strip()
    if raw in REPORTED_HI:
        return REPORTED_HI[raw].rstrip("।.")
    cleaned = raw.rstrip("।.")
    name = speaker_name(speaker)
    if name == "Krishna" or (speaker or "").endswith("Krishna"):
        cleaned = (
            cleaned.replace("मुझमें", "कृष्ण में")
            .replace("मुझे", "कृष्ण को")
            .replace("मेरा", "कृष्ण का")
            .replace("मेरे", "कृष्ण के")
            .replace("मैं", "कृष्ण")
        )
    return cleaned


THEMES = [
    {
        "keys": ["caste", "classes will mix", "four orders", "brāhma", "brahmana", "śūdra", "shudra", "vaiśya", "vaishya", "varna", "वर्ण", "शूद्र", "ब्राह्मण", "वैश्य", "क्षत्रिय"],
        "en": {
            "tail": "In a family today, the useful part is this: do your own work honestly, and do not look down on anyone else's work.",
            "try": "Thank the person whose work keeps the house running, even if that work looks small.",
            "today": "The cook, the cleaner, the student, and the parent each carry a real duty. Respect the work, not the label.",
        },
        "hi": {
            "tail": "आज के घर में काम की बात यह है: अपना काम ईमानदारी से करो, और किसी के काम को छोटा मत समझो।",
            "try": "जिसके काम से घर चलता है, उसका धन्यवाद करो, चाहे वह काम छोटा लगे।",
            "today": "रसोई, सफाई, पढ़ाई और कमाई, हर काम असली कर्तव्य है। लेबल नहीं, काम का आदर करो।",
        },
    },
    {
        "keys": ["tear", "grief", "despair", "lament", "sorrow", "grieve", "pity", "sank", "sinking", "शोक", "आँसू", "करुणा", "दुख"],
        "en": {
            "tail": "This is the moment someone you love is hurting. They need you near, not a speech.",
            "try": "Sit beside them. Let the tears finish. Advice can wait until they can breathe.",
            "today": "If a sibling or parent is crying after bad news, sit close. Ask what they need, then help with one small thing.",
        },
        "hi": {
            "tail": "घर में यह वह घड़ी है जब किसी को भाषण नहीं, साथ चाहिए।",
            "try": "जो दुखी है, उसके पास बैठो। सलाह बाद में देना।",
            "today": "बुरी खबर के बाद अगर भाई-बहन या माता-पिता रो रहे हों, पास बैठो। पूछो क्या चाहिए, फिर एक छोटा काम कर दो।",
        },
    },
    {
        "keys": ["fear", "panic", "lost heart", "waver", "coward", "डर", "हिम्मत", "डगमग"],
        "en": {
            "tail": "Fear gets loud just before a needed act. What helps is steadiness, and someone close who does not laugh at the fear.",
            "try": "Name the fear to one trusted person, then do the next small duty.",
            "today": "Before an exam or a hard talk at home, anxiety can make a prepared person feel empty. Breathe, then start.",
        },
        "hi": {
            "tail": "ज़रूरी काम से ठीक पहले डर तेज़ होता है। श्लोक दिखावे की बहादुरी नहीं, स्थिरता माँगता है।",
            "try": "भरोसे वाले व्यक्ति से डर कहो, फिर अगला छोटा काम करो।",
            "today": "परीक्षा या घर की कठिन बात से पहले चिंता तैयार व्यक्ति को भी खाली कर देती है। साँस लो, फिर शुरू करो।",
        },
    },
    {
        "keys": ["anger", "hate", "mock", "scorn", "resent", "क्रोध", "द्वेष", "निंदा", "मज़ाक"],
        "en": {
            "tail": "A hot reply feels strong for a minute and costs the house for a week.",
            "try": "Wait one breath before you answer. Say the true thing without the sting.",
            "today": "After a harsh comment at dinner, lower your voice. Ask what hurt, then decide the next fair step.",
        },
        "hi": {
            "tail": "गरम जवाब एक मिनट ताकतवर लगता है और हफ्ते भर घर को भारी करता है।",
            "try": "जवाब से पहले एक साँस रुको। सच कहो, ताना मत मारो।",
            "today": "रात के खाने पर कड़वी बात के बाद आवाज़ धीमी करो। पूछो क्या चुभा, फिर अगला न्याय वाला कदम चुनो।",
        },
    },
    {
        "keys": ["desire", "craving", "wanting", "greed", "clinging", "attachment", "कामना", "लोभ", "आसक्ति", "लालसा", "चाह"],
        "en": {
            "tail": "Wanting is not evil by itself. Trouble starts when the want starts driving the person.",
            "try": "Notice one want you are chasing today, and ask whether it is need, habit, or show.",
            "today": "One more video, one more comparison, one more win in a sibling fight: pause before the want chooses for you.",
        },
        "hi": {
            "tail": "चाह अपने आप बुरी नहीं। मुश्किल तब शुरू होती है जब चाह व्यक्ति को चलाने लगती है।",
            "try": "आज जिस चाह के पीछे भाग रहे हो, पूछो: यह ज़रूरत है, आदत है, या दिखावा?",
            "today": "एक और वीडियो, एक और तुलना, भाई-बहन से एक और जीत: चाह को फैसला करने से पहले रुक जाओ।",
        },
    },
    {
        "keys": ["fruit", "reward", "result", "success", "failure", "gain and loss", "let go of the result", "इनाम", "नतीजा", "फल की", "फल छोड़", "फल को", "सफलता", "असफल"],
        "en": {
            "tail": "The work is yours. The mark, the praise, and the outcome arrive later, and they are not fully yours to control.",
            "try": "Do today's duty as well as you can, then let the result come in its own time.",
            "today": "Revise because the chapter is yours to learn. Sleep. The paper will still be there in the morning.",
        },
        "hi": {
            "tail": "काम तुम्हारा है। अंक, तारीफ और नतीजा बाद में आते हैं, और वे पूरे तुम्हारे हाथ में नहीं।",
            "try": "आज का काम जितना अच्छा हो सके करो, फिर नतीजे को अपने समय पर आने दो।",
            "today": "अध्याय इसलिए पढ़ो कि सीखना तुम्हारा काम है। सो जाओ। सुबह पेपर वहीं होगा।",
        },
    },
    {
        "keys": ["mind", "steady", "restless", "wander", "focus", "yoga", "practice", "मन", "स्थिर", "चंचल", "अभ्यास", "योग"],
        "en": {
            "tail": "A scattered mind makes a small task feel huge. Practice is bringing the mind back, not scolding it.",
            "try": "When the mind runs off, bring it back to the one thing in front of you.",
            "today": "If the phone keeps pulling you, keep it in another room for twenty minutes and finish one page.",
        },
        "hi": {
            "tail": "बिखरा मन छोटे काम को भी बड़ा बना देता है। अभ्यास डाँट नहीं, मन को वापस लाना है।",
            "try": "मन भागे तो उसे सामने के एक काम पर वापस लाओ।",
            "today": "फोन खींचे तो उसे बीस मिनट दूसरे कमरे में रखो और एक पन्ना पूरा करो।",
        },
    },
    {
        "keys": ["duty", "fight", "work", "action", "karma", "कर्तव्य", "कर्म", "युद्ध"],
        "en": {
            "tail": "The battlefield here is ordinary life: a duty that is yours, even when you would rather hide.",
            "try": "Do the next needed act, even if the mood is not perfect.",
            "today": "The bag is packed, the apology is ready, the chore is waiting. Begin. Waiting forever is also a choice.",
        },
        "hi": {
            "tail": "यहाँ युद्ध साधारण जीवन है: वह कर्तव्य जो तुम्हारा है, भले ही छिपने का मन हो।",
            "try": "अगला ज़रूरी काम करो, भले ही मन तैयार न लगे।",
            "today": "बैग पैक है, माफी तैयार है, काम इंतज़ार कर रहा है। शुरू करो। हमेशा टालना भी एक चुनाव है।",
        },
    },
    {
        "keys": ["death", "die", "body", "born", "grief for", "mortal", "मृत्यु", "शरीर", "जन्म", "मर"],
        "en": {
            "tail": "Bodies change. Love stays responsible. The verse asks for courage with the people still here.",
            "try": "When loss or fear of loss rises, sit with the family, then do the next needed act.",
            "today": "After a hospital visit, a goodbye, or news about an elder, grief is real. Stay close, then help with one ordinary task.",
        },
        "hi": {
            "tail": "शरीर बदलते हैं। प्रेम जिम्मेदार रहता है। श्लोक बाकी लोगों के साथ हिम्मत माँगता है।",
            "try": "खोने का डर उठे तो परिवार के साथ बैठो, फिर अगला ज़रूरी काम करो।",
            "today": "अस्पताल, विदाई या किसी बुज़ुर्ग की खबर के बाद दुख सच है। पास रहो, फिर एक साधारण काम में हाथ बँटाओ।",
        },
    },
    {
        "keys": ["food", "eat", "sleep", "offering", "अन्न", "भोजन", "खाना", "नींद", "अर्पण", "दान"],
        "en": {
            "tail": "The way a family eats, shares, and rests is already a teaching.",
            "try": "Share the meal, the credit, or the last piece before you take yours.",
            "today": "At dinner, leave some for the person who cooked, and thank them before you pick up the phone.",
        },
        "hi": {
            "tail": "परिवार कैसे खाता, बाँटता और आराम करता है, यही पहले से एक सीख है।",
            "try": "अपना हिस्सा लेने से पहले भोजन, श्रेय या आखिरी टुकड़ा बाँटो।",
            "today": "रात के खाने पर पकाने वाले के लिए कुछ छोड़ो, और फोन उठाने से पहले धन्यवाद कहो।",
        },
    },
    {
        "keys": ["learn", "teacher", "knowledge", "doubt", "question", "wise", "सीख", "गुरु", "ज्ञान", "संशय", "प्रश्न"],
        "en": {
            "tail": "A good question is already a step. Pride that refuses to ask keeps a person stuck.",
            "try": "Ask one honest question of a parent, teacher, or elder, then listen to the whole answer.",
            "today": "If a chapter makes no sense, ask before the night before the exam. Asking is work, not weakness.",
        },
        "hi": {
            "tail": "ईमानदार सवाल अपने आप एक कदम है। पूछने से इनकार करने वाला घमंड व्यक्ति को अटकाए रखता है।",
            "try": "माता-पिता, शिक्षक या बुज़ुर्ग से एक सच्चा सवाल पूछो, फिर पूरा जवाब सुनो।",
            "today": "अध्याय समझ न आए तो परीक्षा से एक रात पहले नहीं, आज पूछो। पूछना कमजोरी नहीं, काम है।",
        },
    },
    {
        "keys": ["friend", "kind", "forgiv", "devot", "love", "compassion", "मित्र", "दया", "क्षमा", "भक्ति", "प्रेम"],
        "en": {
            "tail": "The verse is asking for a warmer house: less score-keeping, more simple care.",
            "try": "Offer one kindness today to someone you have been cold to.",
            "today": "A short message to a grandparent, or a shared chore with a sibling, is this teaching in ordinary clothes.",
        },
        "hi": {
            "tail": "श्लोक गर्म घर माँगता है: हिसाब कम, साधारण देखभाल ज़्यादा।",
            "try": "जिससे रूखे हो गए हो, आज उसके साथ एक छोटी दया करो।",
            "today": "दादा-दादी को छोटा संदेश, या भाई-बहन के साथ एक काम बाँटना, यही सीख साधारण कपड़ों में है।",
        },
    },
    {
        "keys": ["sense", "pleasure", "phone", "taste", "इंद्रिय", "भोग", "सुख"],
        "en": {
            "tail": "The senses shout. A steady person hears them and still chooses.",
            "try": "When a craving hits, wait ten minutes before you obey it.",
            "today": "The reel can wait. Drink water, stretch, then decide if you still want it.",
        },
        "hi": {
            "tail": "इंद्रियाँ चिल्लाती हैं। स्थिर व्यक्ति उन्हें सुनता है और फिर भी चुनता है।",
            "try": "लालसा आए तो मानने से पहले दस मिनट रुको।",
            "today": "रील रुक सकती है। पानी पियो, अंगड़ाई लो, फिर तय करो कि अभी भी चाहिए या नहीं।",
        },
    },
    {
        "keys": ["equal", "everyone", "all beings", "even mind", "same in", "सम", "समान", "सब प्राणी"],
        "en": {
            "tail": "The verse asks you to see the person, not the rank, the mood, or the useful role.",
            "try": "Speak to the quietest person in the room with the same care you give the loudest.",
            "today": "At a family gathering, sit with the elder or the child who is being skipped. Equal regard is a daily practice.",
        },
        "hi": {
            "tail": "श्लोक कहता है: पद, मूड या काम से नहीं, व्यक्ति को देखो।",
            "try": "कमरे में सबसे शांत व्यक्ति से वैसी ही सावधानी से बात करो जैसी सबसे ऊँची आवाज़ से करते हो।",
            "today": "पारिवारिक मिलन में उस बुज़ुर्ग या बच्चे के पास बैठो जिसे छोड़ा जा रहा है। समान भाव रोज़ का अभ्यास है।",
        },
    },
]


CHAPTER_FALLBACK_EN = {
    1: ("When a family is under strain, people still need the truth more than a side.", "Ask what actually happened before you gather my people.", "When relatives argue, keep the children out of the fight. Sit everyone down and listen first."),
    2: ("A confused heart needs one clear next step, not a pile of speeches.", "Name the confusion out loud, then do the next honest act.", "After bad news or a hard choice, sit still for a minute with someone you love, then do the duty in front of you."),
    3: ("A house runs on finished work, even on days when the feeling is not perfect.", "Do the chore or the chapter you have been avoiding.", "Help at home without waiting to be asked, and do it without keeping score."),
    4: ("Learning starts when pride sits down.", "Ask, practise, and try again after a mistake.", "If you got something wrong, correct it today instead of defending the old answer."),
    5: ("You can work hard and still not cling to the prize.", "Share the credit, and rest without guilt when the work is done.", "After a result, thank the people who helped, then return to ordinary kindness."),
    6: ("The mind can be trained the way a body is trained.", "Sit quietly for a few minutes, then return to the task.", "When the phone pulls you, put it down and finish the next ten minutes of real work."),
    7: ("Look past the surface of a busy day.", "Notice one thing that actually matters more than appearance.", "Ask a parent how their day really was, not only whether the work got done."),
    8: ("What you repeat becomes what you remember.", "Keep one good habit today, even if it is small.", "Before sleep, remember one person with care and one duty you kept."),
    9: ("Ordinary acts can be done with care, without showing off.", "Do one useful thing quietly and do not announce it.", "Help in the kitchen or with a younger sibling, then let the work be enough."),
    10: ("Strength in a family is often quiet and easy to miss.", "Thank someone for an ordinary gift you usually overlook.", "Notice a parent's skill, a sibling's effort, or a neighbour's help, and say so."),
    11: ("Some moments make a person feel small, and that can become humility.", "After success or shock, stay kind and do not boast.", "If something vast happened today, sit with the family before you post about it."),
    12: ("Steady kindness is a practice, not a mood.", "Be friendly without keeping score.", "Forgive one small slight at home, or at least do not feed it."),
    13: ("A mood is not the whole of you.", "Watch one thought come and go without becoming it.", "After a bad hour, do not call yourself a bad person. Drink water and start again."),
    14: ("Food, sleep, and company shape the day.", "Choose one clearer habit: earlier sleep, simpler food, or better company.", "If the day feels dull or restless, change one input before you blame yourself."),
    15: ("Habits feed the mind the way roots feed a tree.", "Cut one harmful pattern for today.", "Notice where a family habit comes from, and keep the part that still helps."),
    16: ("Courage and cruelty can wear similar clothes.", "Choose the cleaner path, even if the proud reply is ready.", "If you can win a fight by humiliating someone, leave that win alone."),
    17: ("Faith shows up in food, speech, and kept promises.", "Keep one small promise today.", "Speak one true, gentle sentence at dinner, and eat without rushing the person beside you."),
    18: ("The last teaching is practical: choose, act, and ask for help when you need it.", "Finish what you started, then release the rest.", "If you are stuck, think it over, choose the next right act, and tell one trusted person."),
}

CHAPTER_FALLBACK_HI = {
    1: ("तनाव वाले परिवार को पक्ष से ज़्यादा सच चाहिए।", "अपने लोगों का पक्ष लेने से पहले पूछो कि सच में क्या हुआ।", "रिश्तेदार झगड़ें तो बच्चों को लड़ाई से दूर रखो और पहले सबकी बात सुनो।"),
    2: ("उलझे मन को भाषणों का ढेर नहीं, एक साफ़ अगला कदम चाहिए।", "उलझन का नाम लो, फिर अगला ईमानदार काम करो।", "बुरी खबर या कठिन चुनाव के बाद एक मिनट स्थिर बैठो, फिर सामने का कर्तव्य करो।"),
    3: ("घर पूरे हुए काम से चलता है, पूरे मूड से नहीं।", "जो काम या अध्याय टाल रहे हो, उसे करो।", "बिना कहे घर में मदद करो, और हिसाब मत रखो।"),
    4: ("सीखना तब शुरू होता है जब घमंड बैठ जाता है।", "पूछो, अभ्यास करो, और गलती के बाद फिर कोशिश करो।", "कुछ गलत हुआ हो तो पुराने जवाब की रक्षा मत करो, आज सुधारो।"),
    5: ("मेहनत कर सकते हो और इनाम से चिपके बिना भी रह सकते हो।", "श्रेय बाँटो, और काम पूरा हो तो बिना अपराधबोध के आराम करो।", "नतीजे के बाद मदद करने वालों का धन्यवाद करो, फिर साधारण दया पर लौटो।"),
    6: ("मन को शरीर की तरह साधा जा सकता है।", "कुछ मिनट चुप बैठो, फिर काम पर लौटो।", "फोन खींचे तो उसे रखो और अगले दस मिनट असली काम पूरा करो।"),
    7: ("व्यस्त दिन की सतह से आगे देखो।", "दिखावे से ज़्यादा ज़रूरी एक बात पर ध्यान दो।", "माता-पिता से पूछो कि दिन सच में कैसा रहा, सिर्फ यह नहीं कि काम हुआ या नहीं।"),
    8: ("जो दोहराते हो, वही याद रह जाता है।", "आज एक अच्छी आदत रखो, भले ही छोटी हो।", "सोने से पहले एक व्यक्ति को स्नेह से याद करो और एक निभाया कर्तव्य याद करो।"),
    9: ("साधारण काम बिना दिखावे के सावधानी से हो सकते हैं।", "एक उपयोगी काम चुपचाप करो और उसका ऐलान मत करो।", "रसोई या छोटे भाई-बहन की मदद करो, फिर काम को ही काफ़ी मानो।"),
    10: ("परिवार की ताकत अक्सर शांत होती है और छूट जाती है।", "जिस साधारण उपहार को नज़रअंदाज़ करते हो, उसके लिए धन्यवाद कहो।", "माता-पिता की कुशलता, भाई-बहन की मेहनत या पड़ोसी की मदद देखो, और कह दो।"),
    11: ("कुछ पल व्यक्ति को छोटा महसूस कराते हैं, और वह विनम्रता बन सकती है।", "सफलता या सदमे के बाद दयालु रहो और डींग मत हाँको।", "आज कुछ बड़ा हुआ हो तो पोस्ट करने से पहले परिवार के साथ बैठो।"),
    12: ("स्थिर दया मूड नहीं, अभ्यास है।", "बिना हिसाब के मित्र भाव रखो।", "घर की एक छोटी चोट माफ करो, या कम से कम उसे मत पालो।"),
    13: ("मूड तुम्हारा पूरा रूप नहीं है।", "एक विचार को आते-जाते देखो, वह बन मत जाओ।", "बुरे घंटे के बाद खुद को बुरा मत कहो। पानी पियो और फिर शुरू करो।"),
    14: ("भोजन, नींद और संगति दिन को गढ़ते हैं।", "एक साफ़ आदत चुनो: जल्दी नींद, सादा भोजन, या बेहतर संगति।", "दिन सुस्त या बेचैन लगे तो खुद को दोष देने से पहले एक चीज़ बदलो।"),
    15: ("आदतें मन को वैसे पालती हैं जैसे जड़ें पेड़ को।", "आज एक नुकसानदेह पैटर्न काटो।", "देखो परिवार की आदत कहाँ से आई, और जो अब भी मदद करे उसे रखो।"),
    16: ("साहस और क्रूरता कभी एक जैसे कपड़े पहन लेते हैं।", "साफ़ रास्ता चुनो, भले ही घमंडी जवाब तैयार हो।", "अगर किसी को नीचा दिखाकर जीत सकते हो, तो वह जीत छोड़ दो।"),
    17: ("श्रद्धा भोजन, वाणी और निभाए वादे में दिखती है।", "आज एक छोटा वादा निभाओ।", "रात के खाने पर एक सच्चा, कोमल वाक्य बोलो, और पास वाले को जल्दी मत कराओ।"),
    18: ("आखिरी सीख व्यावहारिक है: चुनो, काम करो, और ज़रूरत हो तो मदद माँगो।", "शुरू किया काम पूरा करो, फिर बाकी छोड़ दो।", "अटक जाओ तो सोचो, अगला सही काम चुनो, और एक भरोसे वाले व्यक्ति को बताओ।"),
}


def match_theme(text: str) -> dict | None:
    hay = (text or "").lower()
    for theme in THEMES:
        if any(key.lower() in hay for key in theme["keys"]):
            return theme
    return None


def generated_en(item: dict) -> str:
    chapter = item["chapter"]
    speaker = speaker_name(item.get("speaker"))
    summary = reported_en(item.get("summary_english") or item.get("meaning_english") or "", item.get("speaker"))
    theme = match_theme(summary)
    if theme:
        tail = theme["en"]["tail"]
        try_line = theme["en"]["try"]
        today = theme["en"]["today"]
    else:
        tail, try_line, today = CHAPTER_FALLBACK_EN[chapter]
    lesson = f"Lesson: {summary}. {tail}"
    return f"{lesson}\n\nTry this: {try_line}\n\nToday: {today}"


def generated_hi(item: dict) -> str:
    chapter = item["chapter"]
    speaker = SPEAKER_HI.get(item.get("speaker") or "", speaker_name(item.get("speaker")))
    summary = reported_hi(item.get("summary_hindi") or item.get("meaning_hindi") or "", item.get("speaker"))
    theme = match_theme(f"{item.get('summary_english') or ''} {summary}")
    if theme:
        tail = theme["hi"]["tail"]
        try_line = theme["hi"]["try"]
        today = theme["hi"]["today"]
    else:
        tail, try_line, today = CHAPTER_FALLBACK_HI[chapter]
    lesson = f"पाठ: {summary}। {tail}"
    return f"{lesson}\n\nआजमाएँ: {try_line}\n\nआज: {today}"


EXTRA_HAND_EN = {
    "2.1": (
        "Lesson: Arjuna is crying, and nobody rushes to fix him. The teaching waits until his grief has been seen.\n\n"
        "Try this: if someone at home is crying, put the advice down. Sit close. Let them finish the tears.\n\n"
        "Today: your child comes home with a bad mark and a wet face. You do not need a speech. Sit beside them. Then ask what help they actually want."
    ),
    "2.2": (
        "Lesson: The question is why courage left at the moment it was needed.\n\n"
        "Try this: name the moment you went quiet, and ask what you were afraid to face.\n\n"
        "Today: freezing before a family talk or an exam is this same lost heart. Say \"I am stuck,\" then take one step."
    ),
    "2.3": (
        "Lesson: The weakness here is a moment, not a personality. The next act is to stand up.\n\n"
        "Try this: feel the fear, then do the next needed act anyway.\n\n"
        "Today: you can be scared of the result and still open the book. Standing up is a small movement."
    ),
    "2.4": (
        "Lesson: Arjuna asks how he can raise a weapon against the people he honors most. Love and duty are pulling in two directions.\n\n"
        "Try this: name both truths. You can honor someone and still do the hard right thing.\n\n"
        "Today: telling a parent a difficult truth can feel like betrayal. Speak with respect, and do not hide the fact."
    ),
    "2.5": (
        "Lesson: Arjuna would rather beg than win by harming his teachers. Despair is offering escape as if it were virtue.\n\n"
        "Try this: honor the teacher, and still ask what duty remains after the feeling.\n\n"
        "Today: quitting a hard course because a strict teacher hurt your pride is not the same as wisdom. Rest, then decide in daylight."
    ),
    "2.7": (
        "Lesson: Arjuna admits he is lost and asks to be taught. That honesty is the start of learning.\n\n"
        "Try this: say \"I do not know\" to someone you trust, then listen.\n\n"
        "Today: pretending you understand a chapter wastes the evening. Ask a parent, teacher, or sibling, and start again."
    ),
    "2.9": (
        "Lesson: Arjuna says he will not fight, and falls silent. Silence after a refusal still leaves the real question unanswered.\n\n"
        "Try this: if you say no, stay in the conversation long enough to hear the next honest question.\n\n"
        "Today: slamming a door after \"I won't\" ends the talk. Sit back down, even if you still disagree."
    ),
    "2.14": (
        "Lesson: Heat and cold, pleasure and pain come and go. A house that treats every mood as a crisis never rests.\n\n"
        "Try this: when a hard feeling arrives, name it, drink water, and wait before you shout or quit.\n\n"
        "Today: a low mark or a sharp word at dinner is real. Feel it, then do the next small duty. The feeling will move."
    ),
    "2.47": (
        "Lesson: The verse puts the claim on the work, not on the prize. You act fully, and you do not make the reward the reason to begin.\n\n"
        "Try this: do today's duty as well as you can, then let the mark, the praise, or the result arrive in its own time.\n\n"
        "Today: revise the chapter because it is yours to learn, not only because a rank is waiting. Then sleep. The paper will still be there in the morning."
    ),
    "2.62": (
        "Lesson: Dwelling on a thing becomes clinging, clinging becomes wanting, and wanting becomes anger when it is blocked.\n\n"
        "Try this: notice what you keep replaying in your head, and put it down for ten minutes.\n\n"
        "Today: refreshing a chat or a result again and again is this chain. Close it, walk, and come back later."
    ),
    "2.63": (
        "Lesson: Anger clouds the mind, memory slips, and judgment goes. A person can lose the evening in one hot minute.\n\n"
        "Try this: if anger rises, stop talking until your breath slows.\n\n"
        "Today: a fight in the family WhatsApp group can wait. Put the phone down before you send the sentence you cannot take back."
    ),
    "3.8": (
        "Lesson: Doing the needed work is better than sitting still and calling it peace.\n\n"
        "Try this: pick the chore or the chapter you have been avoiding and give it twenty honest minutes.\n\n"
        "Today: one finished page beats a night of worry. Start the work in front of you."
    ),
    "3.21": (
        "Lesson: Whatever the leading person does, others follow. In a house, the elder is already teaching by habit.\n\n"
        "Try this: if you want a calmer home, start with your own voice and your own phone.\n\n"
        "Today: children copy how adults argue. Lower the volume first, then ask for the same from everyone else."
    ),
    "3.35": (
        "Lesson: Your own path, done imperfectly, is better than copying someone else's path well.\n\n"
        "Try this: stop measuring your life only against a cousin, a classmate, or a neighbour.\n\n"
        "Today: you do not have to become the topper next door. Do your own work with care, and let that be enough for today."
    ),
    "4.7": (
        "Lesson: The verse says that when right fades and wrong rises, help comes to restore balance. In a family, that help often looks like one honest person standing up.\n\n"
        "Try this: when a joke or a habit in the house turns cruel, be the one who says \"this is not okay.\"\n\n"
        "Today: if a younger child is being mocked at dinner, interrupt kindly and change the talk. Repair starts with one clear no."
    ),
    "4.34": (
        "Lesson: Learn from those who know, with humility, questions, and service.\n\n"
        "Try this: ask an elder or teacher one real question, then help them with one small task.\n\n"
        "Today: sitting with a grandparent and asking how they handled a hard year is this verse at home."
    ),
    "6.26": (
        "Lesson: Each time the mind wanders, bring it back gently. The return is the practice.\n\n"
        "Try this: when you notice you have drifted, do not scold yourself. Come back to the page.\n\n"
        "Today: you will pick up the phone without meaning to. Put it down again. That second movement is the win."
    ),
    "6.34": (
        "Lesson: Arjuna says the mind is as hard to hold as the wind. He is telling the truth about ordinary restlessness.\n\n"
        "Try this: admit the mind is restless, then use one small tool: a timer, a quiet room, a written next step.\n\n"
        "Today: \"I cannot focus\" is common. Set ten minutes, keep the phone away, and do only the first question."
    ),
    "9.26": (
        "Lesson: A leaf, a flower, a fruit, or water, given with love, is enough.\n\n"
        "Try this: offer something small with full attention, not a grand gift with a distracted heart.\n\n"
        "Today: a glass of water for a tired parent, given without being asked, is this offering."
    ),
    "18.47": (
        "Lesson: Your own path, even with faults, is better than living someone else's path well.\n\n"
        "Try this: do the work that is yours today, and stop borrowing another person's race.\n\n"
        "Today: a cousin's career or a friend's marks can wait. Finish your own duty, then rest."
    ),
    "18.63": (
        "Lesson: After a long teaching, the listener is asked to think it over fully, then choose.\n\n"
        "Try this: do not rush a family decision. Hear it, sleep on it, then choose.\n\n"
        "Today: a college form, a sorry, or a hard no deserves a quiet hour, not a panicked yes."
    ),
    "18.65": (
        "Lesson: The verse asks for a mind set on the divine, with love and honor. In a house, that can look like remembering what is larger than today's mood.\n\n"
        "Try this: before a hard talk, sit quietly for one minute and choose the kinder true sentence.\n\n"
        "Today: a student can keep one small daily remembrance, then still do the homework in front of them."
    ),
    "18.78": (
        "Lesson: Where guidance and a willing learner stand together, fortune, victory, and right have room to grow.\n\n"
        "Try this: keep one wise voice and one honest effort in the same room.\n\n"
        "Today: a parent who listens and a child who tries can turn an ordinary evening into a steady house."
    ),
}

EXTRA_HAND_HI = {
    "1.4": (
        "पाठ: दुर्योधन दूसरी ओर के बड़े योद्धाओं के नाम गिनने लगता है। डर विरोधी की ताकत गिनता है और अपना कर्तव्य भूल जाता है।\n\n"
        "आजमाएँ: जब मन सिर्फ यह गिन रहा हो कि दूसरों के पास क्या है, अपने एक काम पर लौटो।\n\n"
        "आज: परीक्षा से पहले सहपाठी के अंक देखना यही गिनती है। सूची बंद करो और अपनी कॉपी खोलो।"
    ),
    "1.5": (
        "पाठ: सूची बढ़ती है: और राजा, और वीर। चिंतित मन नाम जोड़ता रहता है ताकि काम न करना पड़े।\n\n"
        "आजमाएँ: घबराहट के कारण इकट्ठा कर रहे हो तो एक तथ्य पर रुको और एक कदम उठाओ।\n\n"
        "आज: \"सब मुझसे ज़्यादा तैयार हैं\" एक भावना है, योजना नहीं। बैग रखो, बैठो, शुरू करो।"
    ),
    "1.6": (
        "पाठ: युवा राजकुमारों को भी महारथी कहा गया है। दुर्योधन दूसरी पीढ़ी से प्रभावित और बेचैन है।\n\n"
        "आजमाएँ: कोई छोटा अच्छा कर रहा हो तो सिकुड़ो मत। उसकी मेहनत से अपनी मेहनत बढ़ाओ।\n\n"
        "आज: छोटे भाई-बहन का आगे निकलना चुभ सकता है। बधाई दो, फिर अपना एक घंटा पढ़ो।"
    ),
    "1.7": (
        "पाठ: शत्रु को नापने के बाद दुर्योधन अपने सेनापतियों की बात करता है। वह गुरु को दोनों ओर का बोझ महसूस कराना चाहता है।\n\n"
        "आजमाएँ: समस्या बताते समय पूरी तस्वीर कहो, सिर्फ वह हिस्सा नहीं जो तुम्हें बचाए।\n\n"
        "आज: माता-पिता को सिर्फ दूसरे भाई-बहन की गलती बताना आधी कहानी है। अपना हिस्सा भी कहो।"
    ),
    "1.8": (
        "पाठ: दुर्योधन अपने वीरों के नाम लेता है, सबसे पहले द्रोण का। वह गुरु को याद दिला रहा है कि वे किस पक्ष के हैं।\n\n"
        "आजमाएँ: वफादारी पिंजरा नहीं है। शिक्षक या माता-पिता तुम्हें चाह सकते हैं और फिर भी सच कह सकते हैं।\n\n"
        "आज: कोच से अपने पक्ष की माँग करना यह दबाव है। निष्पक्ष मदद माँगो, झुका मैदान नहीं।"
    ),
    "1.9": (
        "पाठ: बहुत से वीर दुर्योधन के लिए जान देने को तैयार हैं। संख्या और साथ फिर भी उसका डर शांत नहीं करते।\n\n"
        "आजमाएँ: परिवार का साथ उपहार है। यह सबूत नहीं कि तुम सही हो।\n\n"
        "आज: ग्रुप चैट की वाहवाही गलत चुनाव छिपा सकती है। एक ईमानदार व्यक्ति से पूछो कि वे क्या देखते हैं।"
    ),
    "1.10": (
        "पाठ: दुर्योधन अपनी बड़ी सेना की तुलना छोटी पांडव सेना से करता है, फिर भी सुरक्षित महसूस नहीं करता।\n\n"
        "आजमाएँ: साधन ज़्यादा हों, फिर भी डगमगाता मन शांत नहीं होता।\n\n"
        "आज: नोट्स, ट्यूशन और समय होने पर भी अगर असली अभ्यास छूटा हो तो घबराहट आएगी। काम करो, फिर आराम करो।"
    ),
    "1.11": (
        "पाठ: दुर्योधन सबको डटे रहने और भीष्म की रक्षा का आदेश देता है। वह दूसरों को व्यवस्थित कर रहा है क्योंकि अपना डर नहीं सँभाल पा रहा।\n\n"
        "आजमाएँ: जहाँ ज़रूरत हो साफ़ मदद दो, और खुद को भी स्थिर करो।\n\n"
        "आज: घर के काम से पहले सब पर चिल्लाना अक्सर घबराहट होती है। पहले अपना काम करो।"
    ),
    "1.12": (
        "पाठ: भीष्म सिंह की तरह गरजते हैं और शंख बजाते हैं। बुज़ुर्ग की हिम्मत पूरी ओर को उठा सकती है, भले ही कारण मिला-जुला हो।\n\n"
        "आजमाएँ: बुज़ुर्ग की स्थिरता से शांत हो, और फिर भी पूछो कि लड़ाई सही है या नहीं।\n\n"
        "आज: जब दादा-दादी कहें \"हो जाएगा,\" हिम्मत लो, और समस्या का सच भी बताओ।"
    ),
    "1.13": (
        "पाठ: कौरव पक्ष शंख, नगाड़े और नरसिंघों से गूँज उठता है। शोर आत्मविश्वास जैसा दिख सकता है।\n\n"
        "आजमाएँ: आवाज़ को ताकत मत समझो। चुपचाप काम करने वाला अक्सर ज़्यादा स्थिर होता है।\n\n"
        "आज: घर में ऊँची बहस फैसला नहीं है। आवाज़ धीमी करो और असली ज़रूरत कहो।"
    ),
    "1.14": (
        "पाठ: कृष्ण और अर्जुन अपने रथ से शंख बजाकर उत्तर देते हैं। दूसरी ओर चुप नहीं रहती।\n\n"
        "आजमाएँ: दृढ़ उत्तर दे सकते हो, दूसरे के गुस्से की नकल किए बिना।\n\n"
        "आज: भाई-बहन चिल्लाएँ तो साफ़ बोल सकते हो। चिल्लाहट का जवाब चिल्लाहट से लड़ाई बढ़ाता है।"
    ),
    "1.15": (
        "पाठ: शंखों के नाम हैं। भीड़ में भी हर व्यक्ति की पुकार अलग है।\n\n"
        "आजमाएँ: परिवार में हर व्यक्ति की आवाज़ रहने दो। शांत व्यक्ति पर मत बोलो।\n\n"
        "आज: खाने पर उस बच्चे से पूछो जो अभी तक नहीं बोला। उसका जवाब काम का हो सकता है।"
    ),
    "1.16": (
        "पाठ: युधिष्ठिर और जुड़वाँ भाई शंख बजाते हैं। कोमल भाई भी समय आने पर अपनी जगह लेते हैं।\n\n"
        "आजमाएँ: दया गायब हो जाना नहीं है। जब अपनों को ज़रूरत हो, साथ खड़े हो।\n\n"
        "आज: शांत भाई-बहन भी चिढ़ाए जा रहे व्यक्ति के पास खड़ा हो सकता है। साथ होना भी साहस है।"
    ),
    "1.17": (
        "पाठ: साथी भी शंख बजाते हैं। कठिन दिन अकेले नहीं उठाया जाता।\n\n"
        "आजमाएँ: जो तुम्हारे साथ खड़े हैं, उनके नाम लो और धन्यवाद कहो।\n\n"
        "आज: साथ पढ़ने वाला दोस्त, या बुरे दिन के बाद फोन करने वाली बुआ, तुम्हारी ताकत का हिस्सा है।"
    ),
    "1.18": (
        "पाठ: द्रुपद, द्रौपदी के पुत्र और अभिमन्यु शंख बजाते हैं। अगली पीढ़ी पहले से परिवार की मुश्किल के बीच है।\n\n"
        "आजमाएँ: बच्चे जितना सोचते हैं उससे ज़्यादा सुनते हैं। जो लड़ाई उनकी नहीं, वह उन पर मत लादो।\n\n"
        "आज: रिश्तेदार बहस करें तो बच्चों को दूसरे कमरे में ले जाओ। पक्ष चुनना उनका काम नहीं।"
    ),
    "1.19": (
        "पाठ: पांडवों की गूँज धरती-आकाश हिला देती है और कौरवों के दिल चीर देती है। डर दूसरी ओर को असल से ऊँचा सुनता है।\n\n"
        "आजमाएँ: दूसरी ओर बहुत बड़ी लगे तो टूटने से पहले तथ्य जाँचो।\n\n"
        "आज: एक कड़वा संदेश लग सकता है कि पूरी दुनिया खिलाफ है। फोन रखो और एक सुरक्षित व्यक्ति से बात करो।"
    ),
    "1.20": (
        "पाठ: शस्त्र चलने ही वाले हैं, तभी अर्जुन धनुष उठाते हैं। बात खत्म है; अगला काम उनका है।\n\n"
        "आजमाएँ: सुन और तैयार होने के बाद शुरू करो। हमेशा इंतज़ार भी एक चुनाव है।\n\n"
        "आज: फॉर्म भरा है, बैग पैक है, माफी तैयार है। अब भेजो, पेपर दो, शब्द कहो।"
    ),
    "1.21": (
        "पाठ: अर्जुन कृष्ण से रथ को दोनों सेनाओं के बीच ले चलने को कहते हैं। काम से पहले मैदान साफ़ देखना चाहते हैं।\n\n"
        "आजमाएँ: कठिन चुनाव से पहले देखो कि कौन प्रभावित होगा, सिर्फ यह नहीं कि कौन जीतेगा।\n\n"
        "आज: परिवार के समूह में तीखा जवाब भेजने से पहले रुको और सोचो कि कौन-कौन पढ़ेगा।"
    ),
    "1.22": (
        "पाठ: अर्जुन उन लोगों को देखना चाहते हैं जिनसे लड़ना है। वे उन्हें धुंध नहीं मान रहे।\n\n"
        "आजमाएँ: सामने के असली व्यक्ति को देखो, वह भूमिका नहीं जो तुमने दे रखी है।\n\n"
        "आज: \"मेरे सख्त पिता\" या \"मेरा आलसी भाई\" थके इंसान को छिपा सकता है। फैसला करने से पहले फिर देखो।"
    ),
    "1.23": (
        "पाठ: अर्जुन देखना चाहते हैं कि दुर्योधन के लिए कौन लड़ने आया है। वे पूछ रहे हैं कि किसने यह पक्ष चुना, और क्यों।\n\n"
        "आजमाएँ: कोई खिलाफ खड़ा हो तो पूछो कि वे क्या बचा रहे हैं, सिर्फ यह नहीं कि उन्हें कैसे हराएँ।\n\n"
        "आज: चुप हो गया दोस्त समूह से डरा हो सकता है, अचानक खिलाफ नहीं। लिख देने से पहले पूछो।"
    ),
    "1.24": (
        "पाठ: कृष्ण रथ को दोनों सेनाओं के बीच ले जाते हैं। बीच का ठहराव ही देखने की शुरुआत है।\n\n"
        "आजमाएँ: आवेग और काम के बीच छोटी सी जगह बनाओ।\n\n"
        "आज: घर में चोट वाली बात के बाद जवाब से पहले एक साँस रुको। वह जगह शाम बचा सकती है।"
    ),
    "1.25": (
        "पाठ: रथ भीष्म और द्रोण के सामने रुकता है, और अर्जुन से कहा जाता है: देखो। सामने अपने बुज़ुर्ग और गुरु हैं।\n\n"
        "आजमाएँ: गुस्से में व्यक्ति को पूरा देखो, यह भी कि तुम पर उनका क्या हक है और उन पर तुम्हारा।\n\n"
        "आज: झगड़े के बाद माता-पिता से कटने से पहले याद करो कि उन्होंने कितने साल खिलाया, और फिर भी जो दुखा वह कहो।"
    ),
    "1.26": (
        "पाठ: अर्जुन देखते हैं: चाचा, दादा, गुरु, भाई और मित्र। युद्धभूमि उनका अपना परिवार है।\n\n"
        "आजमाएँ: हमारे सबसे कठिन कर्तव्य अक्सर अपनों के साथ होते हैं, अजनबियों के साथ नहीं।\n\n"
        "आज: जिससे ईमानदारी से बात करनी है, वह तुम्हारी ही मेज़ पर बैठा हो सकता है। सुरक्षित भीड़ का इंतज़ार मत करो।"
    ),
    "1.27": (
        "पाठ: दोनों सेनाओं में अर्जुन को अपने ही दिखते हैं। साफ़ \"वे\" नहीं बचता।\n\n"
        "आजमाएँ: रिश्तेदारों को मन में दुश्मन बनाने की आदत छोड़ो।\n\n"
        "आज: जायदाद की बात या शादी की बैठक चचेरे भाइयों को विरोधी बना सकती है। मुद्दे से बड़ा व्यक्ति रखो।"
    ),
    "1.28": (
        "पाठ: करुणा से भरे अर्जुन बोलने लगते हैं। दर्शन से पहले भाव आता है।\n\n"
        "आजमाएँ: भाव का नाम लेने दो। छिपाने से कोई मज़बूत नहीं होता।\n\n"
        "आज: परिवार की बात से पहले गला रुँधे तो कहो \"यह मेरे लिए कठिन है,\" फिर सच्ची बात कहो।"
    ),
    "1.29": (
        "पाठ: अर्जुन का शरीर जवाब दे देता है: अंग ढीले, मुँह सूखा, काँपता शरीर। शोक और डर पहले शरीर में दिखते हैं।\n\n"
        "आजमाएँ: शरीर काँपे तो बैठो, पानी पियो, और अभी भाषण मत दो।\n\n"
        "आज: नतीजे या अस्पताल से पहले मुँह सूखना साधारण है। शरीर स्थिर करो, फिर अगला कदम लो।"
    ),
    "1.30": (
        "पाठ: धनुष हाथ से फिसलता है, अर्जुन खड़े नहीं रह पाते, मन चकराता है। वे ठीक होने का नाटक नहीं कर पा रहे।\n\n"
        "आजमाएँ: काम न सँभले तो उसे सुरक्षित रख दो और एक मिनट माँगो।\n\n"
        "आज: परीक्षा हॉल में मन खाली हो जाए तो पानी माँगकर फिर शुरू किया जा सकता है। गिरना संकेत है, फैसला नहीं।"
    ),
    "1.31": (
        "पाठ: अर्जुन को अपशकुन दिखते हैं, और अपनों को मारने में कोई भलाई नहीं। वे डर से भविष्य पढ़ने की कोशिश कर रहे हैं।\n\n"
        "आजमाएँ: डर शकुन गढ़ता है। जो जानते हो और आज कर सकते हो, उस पर लौटो।\n\n"
        "आज: \"यह पेपर फेल हुआ तो सब खत्म\" घबराहट का बनाया अपशकुन है। सोओ, फिर अगला अध्याय पढ़ो।"
    ),
    "1.32": (
        "पाठ: अर्जुन को न जीत चाहिए, न राज्य, न सुख, न जीवन भी। निराशा एक साथ हर अच्छी चीज़ फेंक देती है।\n\n"
        "आजमाएँ: सबसे बुरी शाम पर जीवन भर का फैसला मत करो।\n\n"
        "आज: घर के झगड़े के बाद \"मुझे किसी चीज़ की परवाह नहीं\" दर्द बोल रहा है। आराम करो, फिर कल के लिए एक छोटी देखभाल चुनो।"
    ),
    "1.33": (
        "पाठ: जिनके लिए राज्य चाहिए था, वही यहाँ मरने को खड़े हैं। इनाम और कीमत एक ही परिवार है।\n\n"
        "आजमाएँ: पूछो कि जो जीत तुम चाहते हो, उसकी कीमत कौन चुकाएगा।\n\n"
        "आज: बड़े कमरे या बड़े हिस्से के लिए लड़ना खोखला है अगर घर एक-दूसरे से बोलना बंद कर दे।"
    ),
    "1.34": (
        "पाठ: अर्जुन नाम लेते हैं: गुरु, पिता, पुत्र, दादा, मामा, ससुर। वे पद नहीं, रिश्ते गिन रहे हैं।\n\n"
        "आजमाएँ: फैसला भारी हो तो उन लोगों के नाम लिखो जिन्हें वह छुएगा।\n\n"
        "आज: गुस्से में घर छोड़ने से पहले लिखो कि आज रात कौन चिंतित होगा। वह सूची अगला वाक्य बदल सकती है।"
    ),
    "1.35": (
        "पाठ: अर्जुन कहते हैं कि वे मारे जाएँ तब भी इन्हें नहीं मारेंगे, तीनों लोकों के लिए भी नहीं। प्रेम इनकार बन गया है।\n\n"
        "आजमाएँ: प्रेम का आदर करो, और फिर भी पूछो कि भाव के बाद कौन सा कर्तव्य बचता है।\n\n"
        "आज: परिवार को चोट न पहुँचाना अच्छा है। हर कठिन बात से बचना वही बात नहीं है।"
    ),
    "1.36": (
        "पाठ: अर्जुन पूछते हैं कि इन्हें मारकर क्या खुशी मिलेगी। उन्हें बाद में चिपकने वाला दोष ही दिखता है।\n\n"
        "आजमाएँ: कठोर काम से पहले अगली सुबह की कल्पना करो।\n\n"
        "आज: क्रूर संदेश एक मिनट ताकतवर और एक हफ्ता भारी लगता है। लिखो, मिटाओ, फिर न्याय वाला रूप कहो।"
    ),
    "1.37": (
        "पाठ: अर्जुन पूछते हैं कि अपनों को मारकर वे सुखी कैसे होंगे।\n\n"
        "आजमाएँ: जिस खुशी के लिए घर में किसी को कुचलना पड़े, वह आराम नहीं है।\n\n"
        "आज: माता-पिता से बहस जीतकर घर चुप हो सकता है। वह बात चुनो जिससे सब सो सकें।"
    ),
    "1.38": (
        "पाठ: अर्जुन कहते हैं कि लोभ दूसरों को कुल के नाश से अंधा कर देता है, और वे खुद देख पा रहे हैं।\n\n"
        "आजमाएँ: जाँचो कि \"सिर्फ मैं साफ़ देख रहा हूँ\" ज्ञान है या घमंड।\n\n"
        "आज: पैसे के झगड़े में हर पक्ष दूसरों को लालची मानता है। किसी शांत बुज़ुर्ग से पूछो कि सब कौन सा नुकसान चूक रहे हैं।"
    ),
    "1.39": (
        "पाठ: अगर नुकसान दिख रहा है, तो अर्जुन पूछते हैं कि इस गलत से पीछे क्यों न हटें।\n\n"
        "आजमाएँ: गलती दिखना रुकने का समय है, बचाव का नहीं।\n\n"
        "आज: अगर पहले से पता है कि मज़ाक ने किसी को दुखाया, सफाई बंद करो और माफी कहो।"
    ),
    "1.40": (
        "पाठ: परिवार टूटे तो पुरानी रीतियाँ मरती हैं और अव्यवस्था आती है। अर्जुन को बिना साझा आदतों वाला घर डराता है।\n\n"
        "आजमाएँ: वे छोटी रीतियाँ बचाओ जो परिवार को दयालु रखती हैं: खाना, त्योहार, बुज़ुर्गों का हाल।\n\n"
        "आज: सब व्यस्त हैं कहकर हर रात का खाना छोड़ना धीरे-धीरे घर को खोल देता है। एक साझा घंटा रखो।"
    ),
    "1.41": (
        "पाठ: अर्जुन डरते हैं कि घर की अव्यवस्था परिवार और उसके कर्तव्यों को तोड़ देगी। उनकी चिंता घर का आकार खोने की है।\n\n"
        "आजमाएँ: बड़े लंबे झगड़ें तो बच्चों को सुरक्षा का भरोसा कम होता है। सिर्फ बहस नहीं, घर सुधारो।\n\n"
        "आज: ऊँचे झगड़े के बाद एक साधारण दया लौटाओ: चाय, टहलना, सामान्य सोने का समय।"
    ),
    "1.42": (
        "पाठ: अर्जुन डरते हैं कि घर टूटे तो कुल और पितर गिरेंगे। वे उन लोगों की सोच रहे हैं जो कमरे में भी नहीं हैं।\n\n"
        "आजमाएँ: याद रखो कि आज का झगड़ा कल की पारिवारिक कहानी बनता है।\n\n"
        "आज: ऐसे बोलो कि पोते-पोती सुनें तो शर्म न आए।"
    ),
    "1.43": (
        "पाठ: अर्जुन कहते हैं कि ये दोष पुरानी पारिवारिक और सामुदायिक रीतियाँ मिटा देते हैं।\n\n"
        "आजमाएँ: जो रीतियाँ लोगों की रक्षा करें उन्हें रखो, और जो सिर्फ घमंड बचाएँ उन्हें पूछो।\n\n"
        "आज: त्योहार पर मिलना दरार भर सकता है। जाओ, भले ही पिछली बात अकड़ी हो।"
    ),
    "1.44": (
        "पाठ: अर्जुन ने सुना है कि कुल-रीति खोने वाले नरक में रहते हैं। विनाश का डर उनके इनकार को चला रहा है।\n\n"
        "आजमाएँ: टूटे भविष्य का डर वर्तमान में जमा न दे।\n\n"
        "आज: \"बोला तो परिवार टूट जाएगा\" असली चोट छिपा सकता है। नरमी से बोलो, और गायब मत हो।"
    ),
    "1.45": (
        "पाठ: अर्जुन दुखी हैं कि राज्य के लोभ में वे अपनों को मारने चले हैं।\n\n"
        "आजमाएँ: लोभ दिखे तो उसका नाम लो, अपने अंदर भी।\n\n"
        "आज: आखिरी टुकड़ा, आखिरी शब्द या बेहतर कमरा छोटा लोभ है। दूसरों के लिए कुछ छोड़ो।"
    ),
    "1.46": (
        "पाठ: अर्जुन कहते हैं कि अच्छा हो वे उन्हें मार दें, जब वे बिना शस्त्र खड़े हों। निराशा कर्तव्य से ज़्यादा भागना चाहती है।\n\n"
        "आजमाएँ: गायब होने की चाह मदद माँगने का संकेत है, योजना नहीं।\n\n"
        "आज: अगर कोई युवा कहे कि काश वे न होते, उनके पास बैठो और भरोसे वाले बड़े को बुलाओ। उस वाक्य के साथ उन्हें अकेला मत छोड़ो।"
    ),
    "1.47": (
        "पाठ: अर्जुन धनुष छोड़ देते हैं और शोक में डूबकर रथ में बैठ जाते हैं। पहला अध्याय भाषण पर नहीं, टूटने पर खत्म होता है।\n\n"
        "आजमाएँ: घर में कोई ऐसे बैठ जाए तो पास रहो। सलाह रुक सकती है।\n\n"
        "आज: बुरी खबर के बाद ज़रूरत हो तो उनके साथ फर्श पर बैठ जाओ। पहले साथ, बाद में हल।"
    ),
    "2.1": (
        "पाठ: अर्जुन रो रहे हैं, और कोई उन्हें ठीक करने नहीं दौड़ता। सीख तब शुरू होती है जब उनका दुख दिख जाता है।\n\n"
        "आजमाएँ: घर में कोई रो रहा हो तो सलाह रख दो। पास बैठो। आँसू पूरे होने दो।\n\n"
        "आज: बच्चा खराब अंक और भीगी आँखें लेकर आए तो भाषण मत दो। पास बैठो, फिर पूछो सच में क्या मदद चाहिए।"
    ),
    "2.4": (
        "पाठ: अर्जुन पूछते हैं कि जिनका वे सबसे ज़्यादा आदर करते हैं, उन पर बाण कैसे चलाएँ। प्रेम और कर्तव्य दो दिशाओं में खींच रहे हैं।\n\n"
        "आजमाएँ: दोनों सच कहो। किसी का आदर कर सकते हो और फिर भी कठिन सही काम कर सकते हो।\n\n"
        "आज: माता-पिता से कठिन सच कहना धोखा लग सकता है। आदर से बोलो, और तथ्य मत छिपाओ।"
    ),
    "2.7": (
        "पाठ: अर्जुन मानते हैं कि वे उलझ गए हैं और सिखाने को कहते हैं। यह ईमानदारी सीखने की शुरुआत है।\n\n"
        "आजमाएँ: भरोसे वाले व्यक्ति से कहो \"मुझे नहीं पता,\" फिर सुनो।\n\n"
        "आज: अध्याय समझकर नाटक करना शाम बर्बाद करता है। माता-पिता, शिक्षक या भाई-बहन से पूछो, और फिर शुरू करो।"
    ),
    "2.9": (
        "पाठ: अर्जुन कहते हैं कि वे युद्ध नहीं करेंगे, और चुप हो जाते हैं। इनकार के बाद की चुप्पी असली सवाल खुला छोड़ देती है।\n\n"
        "आजमाएँ: ना कहो तो बात में इतना रुको कि अगला ईमानदार सवाल सुन सको।\n\n"
        "आज: \"मैं नहीं करूँगा\" कहकर दरवाज़ा पटकना बात खत्म करता है। फिर बैठो, भले ही अभी भी असहमत हो।"
    ),
    "2.14": (
        "पाठ: सर्दी-गर्मी, सुख-दुख आते-जाते हैं। जो घर हर मूड को संकट मान ले, वह आराम नहीं पाता।\n\n"
        "आजमाएँ: कठिन भाव आए तो उसका नाम लो, पानी पियो, और चिल्लाने या छोड़ने से पहले रुको।\n\n"
        "आज: कम अंक या खाने पर तीखी बात सच है। महसूस करो, फिर अगला छोटा कर्तव्य करो। भाव चलेगा।"
    ),
    "2.47": (
        "पाठ: यह श्लोक अधिकार काम पर रखता है, इनाम पर नहीं। काम पूरा करें, फल को शुरू करने की वजह न बनाएँ।\n\n"
        "आजमाएँ: आज का काम जितना अच्छा हो सके करें, फिर अंक, तारीफ या नतीजे को अपने समय पर आने दें।\n\n"
        "आज: अध्याय इसलिए पढ़ें कि सीखना आपका काम है, सिर्फ रैंक के लिए नहीं। फिर सोएँ। सुबह पेपर वहीं होगा।"
    ),
    "3.8": (
        "पाठ: ज़रूरी काम करना, बैठे रहने और उसे शांति कहने से बेहतर है।\n\n"
        "आजमाएँ: जो काम या अध्याय टाल रहे हो, उसे बीस ईमानदार मिनट दो।\n\n"
        "आज: एक पूरा पन्ना रात भर की चिंता से बेहतर है। सामने का काम शुरू करो।"
    ),
    "3.35": (
        "पाठ: अपना रास्ता कमियों के साथ चलना, दूसरे का रास्ता अच्छी तरह चलने से बेहतर है।\n\n"
        "आजमाएँ: अपनी ज़िंदगी को सिर्फ चचेरे भाई, सहपाठी या पड़ोसी से मत नापो।\n\n"
        "आज: बगल वाले टॉपर बनना ज़रूरी नहीं। अपना काम सावधानी से करो, और आज के लिए वही काफ़ी मानो।"
    ),
    "4.7": (
        "पाठ: जब सही कमज़ोर पड़ता है और गलत बढ़ता है, संतुलन लौटाने वाली मदद आती है। घर में वह मदद अक्सर एक ईमानदार व्यक्ति का खड़ा होना होती है।\n\n"
        "आजमाएँ: घर में मज़ाक या आदत क्रूर हो जाए तो कहो, \"यह ठीक नहीं।\"\n\n"
        "आज: खाने पर छोटे बच्चे का मज़ाक उड़े तो नरमी से रोको और बात बदलो। सुधार एक साफ़ ना से शुरू होता है।"
    ),
    "6.26": (
        "पाठ: मन जब भी भटके, उसे धीरे से वापस लाओ। वापस लाना ही अभ्यास है।\n\n"
        "आजमाएँ: ध्यान भटके तो खुद को डाँटो मत। पन्ने पर लौटो।\n\n"
        "आज: बिना सोचे फोन उठ जाएगा। फिर रख दो। वह दूसरी हरकत ही जीत है।"
    ),
    "9.26": (
        "पाठ: एक पत्ता, एक फूल, एक फल या थोड़ा जल, प्रेम से दिया जाए, तो काफ़ी है।\n\n"
        "आजमाएँ: छोटी चीज़ पूरे ध्यान से दो, बड़ा उपहार बिखरे मन से नहीं।\n\n"
        "आज: थके माता-पिता को बिना कहे एक गिलास पानी देना यही अर्पण है।"
    ),
    "11.32": (
        "पाठ: यह श्लोक काल को सेनाओं को समेटते दिखाता है। उस मैदान पर कोई बदलाव और मृत्यु से बाहर नहीं है।\n\n"
        "आजमाएँ: जब खोने का डर उठे, सामने का कर्तव्य करें, और यह न मानें कि हर अंत आपके हाथ में है।\n\n"
        "आज: नतीजे, विदाई या अस्पताल के बाद दुख सच है। परिवार के साथ बैठें, फिर अगला जरूरी काम करें।"
    ),
    "18.65": (
        "पाठ: श्लोक मन को परमात्मा में लगाने, प्रेम और आदर रखने को कहता है। घर में यह आज के मूड से बड़ी बात याद रखने जैसा हो सकता है।\n\n"
        "आजमाएँ: कठिन बात से पहले एक मिनट चुप बैठो और कोमल सच्चा वाक्य चुनो।\n\n"
        "आज: विद्यार्थी रोज़ एक छोटा स्मरण रख सकता है, फिर भी सामने का गृहकार्य कर सकता है।"
    ),
    "18.78": (
        "पाठ: जहाँ मार्गदर्शन और सीखने को तैयार व्यक्ति साथ खड़े हों, वहाँ श्री, विजय और नीति को जगह मिलती है।\n\n"
        "आजमाएँ: एक समझदार आवाज़ और एक ईमानदार कोशिश को एक ही कमरे में रखो।\n\n"
        "आज: सुनने वाले माता-पिता और कोशिश करने वाला बच्चा साधारण शाम को स्थिर घर बना सकते हैं।"
    ),
}
