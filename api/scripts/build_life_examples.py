"""Build verse-specific real-life examples for every Gita verse.

These are everyday readings for families. They do not rewrite the verse
and they do not speak as Krishna.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from life_example_copy import EXTRA_HAND_EN, EXTRA_HAND_HI, generated_en, generated_hi

VERSES_PATH = ROOT / "data" / "verses" / "verses.json"
OUT_PATH = ROOT / "data" / "verses" / "life_examples.json"

HAND_EN = {
    "1.1": (
        "Lesson: Dhritarashtra says \"my sons\" and \"Pandu's sons\" before he even asks what happened. "
        "Love that picks a side can split one family into two camps.\n\n"
        "Try this: when a fight starts at home, ask what actually happened before you gather \"my people.\"\n\n"
        "Today: a parent who only hears their own child's side will miss the hurt on the other side. Sit everyone down. Listen first."
    ),
    "1.2": (
        "Lesson: Duryodhana sees the other army standing ready and runs to his teacher. Fear wants someone else to carry it.\n\n"
        "Try this: when you feel unready, tell one person you trust, then do the next small duty with them nearby.\n\n"
        "Today: before an exam or a hard talk at home, even a prepared person can feel empty. Breathe. Then start the work in front of you."
    ),
    "1.3": (
        "Lesson: Duryodhana tells Drona that Drona's own clever student is leading the other army. "
        "He is trying to shake his teacher with a personal sting.\n\n"
        "Try this: do not use someone's relationships to make them anxious. Speak the fact without the jab.\n\n"
        "Today: \"Your favourite cousin is on their side\" is how family fights get uglier. Stay with the real issue."
    ),
    "1.4": (
        "Lesson: Duryodhana starts listing the great fighters on the other side. Fear counts the opponent's strength and forgets its own duty.\n\n"
        "Try this: notice when your mind is only listing what others have. Come back to the one task you can do.\n\n"
        "Today: scrolling a classmate's marks the night before a test is this same counting. Close the list and open your own notes."
    ),
    "1.5": (
        "Lesson: The list grows: more kings and princes, all known for courage. A worried mind keeps adding names so it does not have to act.\n\n"
        "Try this: if you catch yourself collecting reasons to panic, stop at one fact and take one step.\n\n"
        "Today: \"Everyone else is more ready than me\" is a feeling, not a plan. Pack the bag, sit down, begin."
    ),
    "1.6": (
        "Lesson: Even the young princes are called great chariot-warriors. Duryodhana is impressed and unsettled by the other family's next generation.\n\n"
        "Try this: do not shrink because someone younger is doing well. Let their effort raise yours.\n\n"
        "Today: a younger sibling topping a class can sting. Congratulate them, then do your own hour of work."
    ),
    "1.7": (
        "Lesson: After measuring the other side, Duryodhana turns to his own commanders. He wants his teacher to feel the weight of both armies.\n\n"
        "Try this: when you report a problem, tell the whole picture, not only the part that helps you.\n\n"
        "Today: telling a parent only what the other sibling did is half a story. Say what you did too."
    ),
    "1.8": (
        "Lesson: Duryodhana names his champions, starting with Drona himself. He is reminding the teacher whose side he is supposed to be on.\n\n"
        "Try this: loyalty is not a cage. A teacher or parent can care for you and still tell you the truth.\n\n"
        "Today: asking a coach to favour you because you trained with them is this pressure. Ask for fair help, not a tilted field."
    ),
    "1.9": (
        "Lesson: Many heroes stand ready to die for Duryodhana. Numbers and loyalty still do not quiet his fear.\n\n"
        "Try this: support from family is a gift. It is not proof that you are right.\n\n"
        "Today: a group chat cheering you on can hide a wrong choice. Ask one honest person what they actually see."
    ),
    "1.10": (
        "Lesson: Duryodhana compares his huge army under Bhishma with the smaller Pandava army under Bhima, and still feels unsafe.\n\n"
        "Try this: more resources do not calm a mind that knows it is on shaky ground.\n\n"
        "Today: a student with notes, tuition, and time can still panic if they skipped the real practice. Do the work, then rest."
    ),
    "1.11": (
        "Lesson: Duryodhana tells every commander to stand firm and guard Bhishma. He is trying to organise other people because he cannot organise his own fear.\n\n"
        "Try this: give clear help where it is needed, and also steady yourself.\n\n"
        "Today: before a family function, shouting orders at everyone often means you are nervous. Do your own job first."
    ),
    "1.12": (
        "Lesson: Bhishma roars like a lion and blows his conch. An elder's courage can lift a whole side, even when the cause is mixed.\n\n"
        "Try this: let an elder's steadiness calm you, and still ask whether the fight is right.\n\n"
        "Today: when a grandparent says \"we will manage,\" take the courage, and still tell the truth about the problem."
    ),
    "1.13": (
        "Lesson: The Kaurava side bursts into conches, drums, and horns. Noise can look like confidence.\n\n"
        "Try this: do not mistake volume for strength. A quiet person doing the work is often steadier.\n\n"
        "Today: a loud argument in the house is not the same as a decision. Lower the voice and say the real need."
    ),
    "1.14": (
        "Lesson: Krishna and Arjuna answer from their chariot with their own conches. The other side does not stay silent.\n\n"
        "Try this: you can answer firmly without copying someone else's anger.\n\n"
        "Today: if a sibling shouts, you can speak clearly back. Matching the shout only grows the fight."
    ),
    "1.15": (
        "Lesson: The conches have names. Each person's call is distinct, even in a crowd.\n\n"
        "Try this: in a family, let each person have their own voice. Do not speak over the quiet one.\n\n"
        "Today: at dinner, ask the child who has not spoken what they think. Their answer may be the useful one."
    ),
    "1.16": (
        "Lesson: Yudhishthira and the twins blow their conches. Even the gentler brothers take their place when the moment asks.\n\n"
        "Try this: kindness is not the same as disappearing. Show up when your people need you.\n\n"
        "Today: a quiet sibling can still stand beside someone being teased. Presence is a kind of courage."
    ),
    "1.17": (
        "Lesson: Allies join the sound: Shikhandi, Dhrishtadyumna, Satyaki and others. A hard day is rarely carried by one person.\n\n"
        "Try this: name the people who stand with you, and thank them.\n\n"
        "Today: the friend who revises with you, or the aunt who calls after a bad day, is part of your strength."
    ),
    "1.18": (
        "Lesson: Drupada, Draupadi's sons, and Abhimanyu blow their conches. The next generation is already in the middle of the family's trouble.\n\n"
        "Try this: children hear more than adults think. Do not make them carry a fight that is not theirs.\n\n"
        "Today: if relatives argue, take the children out of the room. Their job is not to pick a side."
    ),
    "1.19": (
        "Lesson: The Pandava roar shakes heaven and earth and tears at the Kaurava hearts. Fear hears the other side louder than it is.\n\n"
        "Try this: when the other side sounds huge, check the facts before you collapse.\n\n"
        "Today: one harsh message can feel like the whole world is against you. Put the phone down and talk to one safe person."
    ),
    "1.20": (
        "Lesson: As weapons are about to fly, Arjuna lifts his bow. The talking is over; the next act is his.\n\n"
        "Try this: after you have listened and prepared, begin. Waiting forever is also a choice.\n\n"
        "Today: the form is filled, the bag is packed, the apology is ready. Now send it, sit the paper, say the words."
    ),
    "1.21": (
        "Lesson: Arjuna asks Krishna to drive the chariot between the two armies. He wants to see the field clearly before he acts.\n\n"
        "Try this: before a hard choice, look at who will be affected, not only at who will win.\n\n"
        "Today: before you send a sharp reply in the family group, pause and picture each person who will read it."
    ),
    "1.22": (
        "Lesson: Arjuna wants to see the people he will have to fight. He is not treating them as a blur.\n\n"
        "Try this: look at the actual person in front of you, not the role you gave them.\n\n"
        "Today: \"my strict father\" or \"my lazy brother\" can hide a tired human. Look again before you judge."
    ),
    "1.23": (
        "Lesson: Arjuna wants to see who came to fight for Duryodhana. He is asking who chose this side, and why.\n\n"
        "Try this: when someone stands against you, ask what they are protecting, not only how to defeat them.\n\n"
        "Today: a friend who went quiet may be scared of the group, not suddenly against you. Ask before you write them off."
    ),
    "1.24": (
        "Lesson: Krishna drives the chariot into the space between the armies. The pause in the middle is where seeing begins.\n\n"
        "Try this: make a small gap between impulse and action.\n\n"
        "Today: after a hurtful comment at home, wait one breath before you answer. That gap can save the evening."
    ),
    "1.25": (
        "Lesson: The chariot stops facing Bhishma and Drona, and Arjuna is told to look. The people in front of him are his elders and teachers.\n\n"
        "Try this: when you are angry, look at the person fully, including what you owe them and what they owe you.\n\n"
        "Today: before you cut off a parent after a fight, remember the years they fed you, and still say what hurt."
    ),
    "1.26": (
        "Lesson: Arjuna looks across the field and sees uncles, teachers, cousins, and friends. The hardest duty is standing in front of people he loves.\n\n"
        "Try this: most of our hardest talks are with family, not with strangers.\n\n"
        "Today: the person you need to speak honestly to may already be at your table. Do not wait for a safer room."
    ),
    "1.27": (
        "Lesson: In both armies Arjuna sees only family: in-laws, friends, kinsmen. There is no clean \"them\" left.\n\n"
        "Try this: drop the habit of turning relatives into enemies in your head.\n\n"
        "Today: a property talk or a wedding seating fight can make cousins feel like opponents. Keep the person larger than the issue."
    ),
    "1.28": (
        "Lesson: Pity floods Arjuna before he can argue. He is looking at his own people, and the feeling comes first.\n\n"
        "Try this: let the feeling be named. Hiding it does not make you stronger.\n\n"
        "Today: if your throat tightens before a family talk, say \"this is hard for me,\" then say the true thing."
    ),
    "1.29": (
        "Lesson: Arjuna's body gives way: weak limbs, dry mouth, shaking. Grief and fear show up in the body first.\n\n"
        "Try this: when your body shakes, sit, drink water, and do not force a speech yet.\n\n"
        "Today: before results or a hospital visit, a dry mouth is normal. Steady the body, then take the next step."
    ),
    "1.30": (
        "Lesson: The bow slips from Arjuna's hand. He cannot stand, and his mind spins. He is not ready to pretend he is fine.\n\n"
        "Try this: if you cannot hold the task, put it down safely and ask for a minute.\n\n"
        "Today: a student who blanks in the exam hall can ask to sip water and restart. Collapse is a signal, not a verdict."
    ),
    "1.31": (
        "Lesson: Arjuna sees bad signs and no good in killing his own people. He is trying to read the future from fear.\n\n"
        "Try this: fear invents omens. Come back to what you know and what you can do today.\n\n"
        "Today: \"If I fail this paper, everything is over\" is a bad sign made by panic. Sleep, then study the next chapter."
    ),
    "1.32": (
        "Lesson: Arjuna wants neither victory, nor kingdom, nor pleasure, nor even life. Despair throws away every good thing at once.\n\n"
        "Try this: do not make a lifelong decision on the worst evening.\n\n"
        "Today: after a fight at home, \"I don't care about anything\" is pain talking. Rest, then choose one small care for tomorrow."
    ),
    "1.33": (
        "Lesson: The people they wanted the kingdom for are standing ready to die. The prize and the cost are the same family.\n\n"
        "Try this: ask who pays for the win you want.\n\n"
        "Today: fighting for a bigger room or a bigger share is empty if the house stops speaking to each other."
    ),
    "1.34": (
        "Lesson: Arjuna names teachers, fathers, sons, grandfathers, uncles, in-laws. He is counting relationships, not ranks.\n\n"
        "Try this: when a decision is heavy, write the names of the people it will touch.\n\n"
        "Today: before you leave home in anger, write who will worry tonight. That list can change the next sentence."
    ),
    "1.35": (
        "Lesson: Arjuna will not kill them even if they kill him, even for three worlds. His love has turned into refusal.\n\n"
        "Try this: honour the love, and still ask what duty remains after the feeling.\n\n"
        "Today: refusing to hurt family is good. Refusing every hard conversation is not the same thing."
    ),
    "1.36": (
        "Lesson: Arjuna asks what joy could come from killing them. He sees only wrongdoing clinging afterwards.\n\n"
        "Try this: before a harsh act, picture the morning after.\n\n"
        "Today: a cruel message feels powerful for a minute and heavy for a week. Write it, then delete it, then say the fair version."
    ),
    "1.37": (
        "Lesson: Arjuna asks how they could ever be happy after killing their own relatives.\n\n"
        "Try this: happiness that needs someone in the family to be crushed is not rest.\n\n"
        "Today: winning a shouting match with a parent can leave the house silent. Choose the talk that lets everyone sleep."
    ),
    "1.38": (
        "Lesson: Arjuna says greed blinds the others to the harm of destroying a family, and claims that he can see.\n\n"
        "Try this: check whether \"I am the only one who sees clearly\" is wisdom or pride.\n\n"
        "Today: in a money fight, every side thinks the others are greedy. Ask a calm elder what harm everyone is missing."
    ),
    "1.39": (
        "Lesson: If they can see the harm, Arjuna asks, why not turn back from the wrong?\n\n"
        "Try this: seeing a mistake is the moment to stop, not the moment to defend it.\n\n"
        "Today: if you already know a joke hurt someone, stop explaining and say sorry."
    ),
    "1.40": (
        "Lesson: When a family is destroyed, its old ways die and disorder takes over. Arjuna is afraid of a house with no shared habits.\n\n"
        "Try this: protect the small customs that keep a family kind: meals, festivals, checking on elders.\n\n"
        "Today: skipping every dinner because everyone is busy slowly unmakes a home. Keep one shared hour."
    ),
    "1.41": (
        "Lesson: Arjuna fears that family disorder will break the household and its duties. His worry is about a home losing its shape.\n\n"
        "Try this: when adults fight for long, children lose the sense of what is safe. Repair the house, not only the argument.\n\n"
        "Today: after a loud quarrel, restore one ordinary kindness: tea, a walk, a normal bedtime."
    ),
    "1.42": (
        "Lesson: Arjuna fears the family line and the ancestors will fall if the house breaks. He is thinking of people not even in the room.\n\n"
        "Try this: remember that today's fight becomes tomorrow's family story.\n\n"
        "Today: speak in a way you would not be ashamed for a grandchild to hear."
    ),
    "1.43": (
        "Lesson: Arjuna says these wrongs wipe out age-old family and community customs.\n\n"
        "Try this: keep the customs that protect people, and question the ones that only protect pride.\n\n"
        "Today: a festival visit can heal a rift. Go, even if the last conversation was stiff."
    ),
    "1.44": (
        "Lesson: Arjuna has heard that people who lose their family customs dwell in hell. Fear of ruin is driving his refusal.\n\n"
        "Try this: do not let fear of a ruined future freeze you in the present.\n\n"
        "Today: \"If I speak up, the family will break\" can keep a real hurt hidden. Speak gently, and do not disappear."
    ),
    "1.45": (
        "Lesson: Arjuna grieves that greed for a kingdom has made them ready to kill their own.\n\n"
        "Try this: name greed when you see it, including in yourself.\n\n"
        "Today: wanting the last piece, the last word, or the better room is small greed. Leave some for the others."
    ),
    "1.46": (
        "Lesson: Arjuna says it would be better if they killed him unarmed and not fighting back. Despair wants escape more than duty.\n\n"
        "Try this: wanting to vanish is a sign to ask for help, not a plan.\n\n"
        "Today: if a young person says they wish they were not here, sit with them and get a trusted adult. Do not leave them alone with that sentence."
    ),
    "1.47": (
        "Lesson: Arjuna drops his bow and sinks down in the chariot, overcome by grief. The first chapter ends in collapse, not in a speech.\n\n"
        "Try this: when someone in the family sinks like this, stay nearby. Advice can wait.\n\n"
        "Today: after bad news, sit on the floor with them if you must. Presence first, solutions later."
    ),
    "2.47": (
        "Lesson: The verse puts the claim on the work, not on the prize. You act fully, and you do not make the reward the reason to begin.\n\n"
        "Try this: do today's duty as well as you can, then let the mark, the praise, or the result arrive in its own time.\n\n"
        "Today: revise the chapter because it is yours to learn, not only because a rank is waiting. Then sleep. The paper will still be there in the morning."
    ),
    "6.5": (
        "Lesson: You are asked to lift yourself, not to drag yourself down. Your own mind can stand beside you or against you.\n\n"
        "Try this: speak to yourself the way a good friend would, then take one useful action.\n\n"
        "Today: \"I always mess this up\" is the mind acting as an enemy. Change the sentence to \"I can do the next ten minutes,\" and start."
    ),
    "12.13": (
        "Lesson: The person described here hates no one, stays friendly and kind, drops \"mine\" and \"I\", and forgives.\n\n"
        "Try this: pick one person you have been cold to and offer a simple kindness today.\n\n"
        "Today: in a family, \"that is mine\" and \"I was right\" keep a small fight alive. Share the thing, or let the last word go."
    ),
    "11.32": (
        "Lesson: The verse shows Time gathering the armies. No one on that field stands outside change and death.\n\n"
        "Try this: when fear of loss rises, do the duty in front of you without pretending you control every ending.\n\n"
        "Today: after a result, a goodbye, or a hospital visit, grief is real. Sit with the family, then do the next needed act."
    ),
    "18.66": (
        "Lesson: After a long teaching, a grieving person is asked to set down the pile of duties and take refuge, and not to despair.\n\n"
        "Try this: when you have tried every fix and still feel heavy, stop adding more rules and ask for help.\n\n"
        "Today: a student who revised all night can still freeze. Putting the pen down, drinking water, and asking a parent or teacher for steadiness is not laziness."
    ),
}

HAND_HI = {
    "1.1": (
        "पाठ: धृतराष्ट्र पहले ही \"मेरे पुत्र\" और \"पांडु के पुत्र\" कह देते हैं। अंधा मोह एक परिवार को दो पक्षों में बाँट देता है।\n\n"
        "आजमाएँ: घर में झगड़ा शुरू हो तो पक्ष लेने से पहले पूछें कि सच में क्या हुआ।\n\n"
        "आज: जो माता-पिता सिर्फ अपने बच्चे की बात सुनते हैं, वे सच चूक जाते हैं। सबको बिठाकर पहले सुनें।"
    ),
    "1.2": (
        "पाठ: दुर्योधन पांडव सेना को व्यवस्थित देखकर सीधे गुरु के पास जाता है। घबराहट डर किसी और के कंधे पर रखना चाहती है।\n\n"
        "आजमाएँ: जब तैयार न लगें, भरोसे वाले व्यक्ति से डर कहें, फिर अगला छोटा काम करें।\n\n"
        "आज: परीक्षा या घर की कठिन बात से पहले चिंता तैयार व्यक्ति को भी खाली कर देती है। साँस लें, फिर सामने का काम शुरू करें।"
    ),
    "1.3": (
        "पाठ: दुर्योधन द्रोण से कहता है कि उन्हीं का चतुर शिष्य दूसरी सेना चला रहा है। वह गुरु को निजी चोट से हिलाना चाहता है।\n\n"
        "आजमाएँ: किसी के रिश्तों का इस्तेमाल करके उन्हें बेचैन न करें। बात कहें, ताना न मारें।\n\n"
        "आज: \"तुम्हारा पसंदीदा चचेरा भाई उनके साथ है\" परिवार के झगड़े को और कड़वा करता है। असली मुद्दे पर रहें।"
    ),
    "2.47": (
        "पाठ: यह श्लोक अधिकार काम पर रखता है, इनाम पर नहीं। काम पूरा करें, फल को शुरू करने की वजह न बनाएँ।\n\n"
        "आजमाएँ: आज का काम जितना अच्छा हो सके करें, फिर अंक, तारीफ या नतीजे को अपने समय पर आने दें।\n\n"
        "आज: अध्याय इसलिए पढ़ें कि सीखना आपका काम है, सिर्फ रैंक के लिए नहीं। फिर सोएँ। सुबह पेपर वहीं होगा।"
    ),
    "6.5": (
        "पाठ: खुद को ऊपर उठाने को कहा गया है, नीचे गिराने को नहीं। आपका मन ही मित्र बन सकता है और वही शत्रु।\n\n"
        "आजमाएँ: अपने आप से वैसे बात करें जैसे एक अच्छा दोस्त करता, फिर एक काम का कदम उठाएँ।\n\n"
        "आज: \"मैं हमेशा बिगाड़ देता हूँ\" मन का शत्रु बनना है। वाक्य बदलें: \"मैं अगले दस मिनट कर सकता हूँ,\" और शुरू करें।"
    ),
    "12.13": (
        "पाठ: यहाँ उस व्यक्ति की बात है जो किसी से द्वेष नहीं रखता, मित्र और दयालु रहता है, \"मेरा\" और \"मैं\" छोड़ता है, और क्षमा करता है।\n\n"
        "आजमाएँ: जिससे आप रूखे हो गए हैं, आज उसके साथ एक छोटी दया करें।\n\n"
        "आज: परिवार में \"यह मेरा है\" और \"मैं सही था\" छोटी लड़ाई को जिंदा रखते हैं। चीज़ बाँटें, या आखिरी शब्द छोड़ दें।"
    ),
    "11.32": (
        "पाठ: यह श्लोक काल को सेनाओं को समेटते दिखाता है। उस मैदान पर कोई बदलाव और मृत्यु से बाहर नहीं है।\n\n"
        "आजमाएँ: जब खोने का डर उठे, सामने का कर्तव्य करें, और यह न मानें कि हर अंत आपके हाथ में है।\n\n"
        "आज: नतीजे, विदाई या अस्पताल के बाद दुख सच है। परिवार के साथ बैठें, फिर अगला जरूरी काम करें।"
    ),
    "18.66": (
        "पाठ: लंबे उपदेश के बाद शोक में डूबे व्यक्ति से कहा गया है कि कर्तव्यों का बोझ रख दे, शरण ले, और निराश न हो।\n\n"
        "आजमाएँ: जब हर उपाय आजमा लिया और मन फिर भी भारी हो, नए नियम जोड़ना बंद करें और मदद माँगें।\n\n"
        "आज: रात भर पढ़ने वाला विद्यार्थी भी अटक सकता है। कलम रखना, पानी पीना, और माता-पिता या शिक्षक से सहारा माँगना आलस नहीं है।"
    ),
}

def build() -> dict:
    verses = json.loads(VERSES_PATH.read_text(encoding="utf-8"))
    out = {}
    for item in verses:
        key = f"{item['chapter']}.{item['verse']}"
        out[key] = {
            "en": HAND_EN.get(key) or EXTRA_HAND_EN.get(key) or generated_en(item),
            "hi": HAND_HI.get(key) or EXTRA_HAND_HI.get(key) or generated_hi(item),
        }
    if len(out) != 700:
        raise SystemExit(f"Expected 700 examples, got {len(out)}")
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    examples = build()
    print(f"Wrote {len(examples)} life examples to {OUT_PATH}")
