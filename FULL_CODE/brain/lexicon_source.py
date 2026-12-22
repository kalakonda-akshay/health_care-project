"""Spelling-variant lexicon + fuzzy targets + negation config for the danger layer.

Goes into rules.json (see build_rules.py).  Used by engine.normalise() on BOTH the laptop and the phone,
BEFORE any rule runs, so a misspelling can never hide a danger sign.

  LEX      exact variant  -> canonical word        (short words, where a phonetic key would be too short)
  TARGETS  canonical words that are matched PHONETICALLY / by edit distance (typos never seen before)
  KNOWN_EXTRA  ordinary words that must never be "corrected"
  NEG      negation: "X nahi" removes sign X only when X itself is negated (not "tez X nahi")
"""

# ----------------------------------------------------------------------------- exact variants
_V = {
    "khoon": "khon khoan khion khoonn khhoon khuoon khun khuun khoon khoun khuon khoona khone khuna khoo khooon rakt raktsrav raktasrav raktsraav",
    "bukhar": "bukar bukhaar bukhr bukaar buqar bukharr bokhar bukkar",
    "jhatke": "jhakte jhaktey jhkate jatke jatka jhatka jhatkay jhtke jhatkey jhatkaa jhatkon jhatkeee jhtka jhaatke jhatkhe jhaatka jhatkaay",
    "saans": "sans saans saanss shwas swas svaas sanse saansh shvas",
    "ulti": "ulty ultee ultti olti ulti ultiyan ulthi ultii vomt vomitt",
    "dast": "dast dasth dasat daast dastt",
    "tez": "tezz tezzz teez tej tejj tez tezs",
    "bahut": "bauht bhaut bahtu bahot bohot bhut bahuth bohut bahoot bahutt bohat bahat bhout bhot bhaut",
    "zyada": "zyadaa jyada ziyada jyadaa zyadha zada",
    "nahi": "nhi nahin nahee nahii nehi nhin naahi nahim nhee nahiin nai nahi nhn",
    "rahi": "rhi rahii rahee raahi rahy",
    "raha": "rha rahaa raaha",
    "rahe": "rhe rahey raahe",
    "ko": "koo kooo",
    "hai": "hae haii hay",
    "ho": "hoo",
    "behosh": "behohs behsoh bhehosh behos behoosh bayhosh bhosh bihosh behush behoshi bahosh behoush beho",
    "chakkar": "chakar chakkr chkkar chakker chakkarr chaker",
    "kamzor": "kamjor kamzore kamzoor kamjore kamjoor kamzzor kamzorr",
    "sujan": "sujhan soojan soojhan sujaan sujann sujn sujjan sujhn",
    "suja": "sooja sujha soojha",
    "mahine": "mahne mahnie maihne mhaine mahune mahien mahinay mhine mahinay maheena maheene mahinaa mahiney mahinee mahinaa mahena mahene",
    "mahina": "mahinaa mhina maheena",
    "hafte": "hfte hafthe haphte hapte haftey haftay hafthe",
    "hafta": "hfta haphta hapta haftaa",
    "din": "dinn deen",
    "pet": "pett pate",
    "dard": "dardd drd darad",
    "sir": "ser sirr",
    "pati": "patii patti pathi",
    "patni": "patnee patani",
    "bahu": "bahoo bahuu",
    "beti": "betii bati",
    "phool": "phol pholo pheol phaol phuul phul phoool fool foool poohl",
    "zinc": "zink zinck jinc zinke",
    "calcium": "kalshiyam kalsium calcim kailshiyam calcuim calsium kalcium",
    "doodh": "doohd daodh dodh dudh duudh dooodh dhoodh doodhh duth dood",
    "bachcha": "bachcah bahccha bachhca baachcha bacha bachha bachchha bachhaa bachaa bchcha bchha bacchaa bachchaa bachhe bacche",
    "bachchi": "bachhi bachi bacchi bachhii",
    "navjaat": "navjat nawjat nawjaat newjat newjaat navzaat navjaath navjaaat navjatak",
    "garbh": "garbhh garabh garv garbha",
    "pregnant": "pregnent pregnat pragnant prgnant preganant pregnet pragnent pregnent pegnant pregant pregnnt pregenant pregnentt "
                "prignant preganent pregnint pregnnat",
    "pregnancy": "pregnency pregnanci pregnansy pregancy pragnancy pregnanc pregnancyy",
    "trimester": "trimster trimestar trimeter trimestre trimuster trimestor trimister trimaster trimestr trimestar tremister "
                 "trimaestar trimstr tirmester",
    "bleeding": "bleding bleeeding bleedin bleedng bliding bleading bleeeding blleding bleedinng bleedig bleeding blding blooding "
                "bledding bleedingg bleedeng",
    "blood": "blud bluud bloood",
    "seizure": "seizer seisure seigure sezure",
    "convulsion": "convulsan convulsin convultion convuision convulsions",
    "unconscious": "unconsious unconcious unconscius uncouncious unconsciuos",
    "breathless": "breathles breathlis brethless breathlessness",
    "headache": "hedache headake headech headach hedeche",
    "fever": "fevar feaver fiver fevr",
    "vomiting": "vomitting vomitin vomting vomeeting vomitng vomiting",
    "vomit": "vomitt vomet vomat",
    "swelling": "sweling swellin sweeling swelng swelling",
    "diarrhoea": "diarrhea diarhea diarrhoea diarreah diarhoea diaria dysentery",
    "jaundice": "jaundis jondice jaundies jaundic",
    "delivery": "delivary delivri delevery delivry deleviry",
    "hospital": "hospitel hospitl hospatal hosptal",
    "ambulance": "ambulence ambulanse ambulanz ambulans",
    "dizzy": "dizy dizzi",
    "pasli": "pasliyan pasliya paslee",
    "garam": "garamm garram",
    "thanda": "thandaa thanda thandha",
    "peela": "peelaa pila peeela peelaa pilaa",
    "aankh": "ankh aankhe aankhen aankhein ankhein",
    "khansi": "khaansi khasi khanasi khaasi",
    "dhundhla": "dhundla dundhla dhundhala dhundhli dhundhle dhundhlaa dhundlaa dhundhlapan dhunda",
    "paida": "pida paidaa",
    "sunn": "sun sunn",
    "kuch": "kuchh kuchch",
    "bilkul": "bilkull bilkl",
    "achanak": "acanak achank achaanak achaank achanack",
    "kal": "kall kaal",
    "ab": "abb",
    "abhi": "abhii abhhi",
    "theek": "thik thikk theeek theak",
    "aayaran": "ayaran ayran ayron ayaron aayran aayron ayeran",
}
LEX = {}
for canon, variants in _V.items():
    for v in variants.split():
        if v != canon:
            LEX[v] = canon

# ----------------------------------------------------------------------------- fuzzy targets
# canonical words matched by phonetic skeleton (consonants only, aspirates folded) and edit distance 1.
# Only words whose skeleton is >= 4 letters can be targets (shorter ones go in LEX above).
TARGETS = [
    # who
    "pregnant", "pregnancy", "trimester", "delivery", "prasav", "halchal", "newborn", "navjaat", "garbhavati", "garbhini",
    # signs
    "bleeding", "spotting", "convulsion", "convulsions", "unconscious", "breathless", "breathing",
    "swelling", "temperature", "jaundice", "vomiting", "dizziness", "blurring", "weakness",
    "paralysis", "pressure", "movement", "movements", "abdominal", "stomach", "discharge", "infection",
    "dhundhla", "kamzori", "pasliyan",
    # places / help
    "hospital", "ambulance",
]
# canonical rewrites of those targets (so that downstream regexes see the form they were written for)
# exact phonetic match for short words (skeleton of exactly 3 letters): too short for edit distance, but safe as exact keys
SHORT_TARGETS = {"ajeeb": "ajeeb", "jhatke": "jhatke", "bukhar": "bukhar", "sujan": "sujan", "garbh": "garbh", "sugar": "sugar"}
TARGET_CANON = {"garbhavati": "pregnant", "garbhini": "pregnant", "kamzori": "kamzor", "pasliyan": "pasli"}
TARGETS = [t for t in TARGETS if TARGET_CANON.get(t, t) is not None]

# ----------------------------------------------------------------------------- never "correct" these
KNOWN_EXTRA = """
a about after again all also am an and any are as at baby bad be been before below between big blue body both boy
but by call can cant child come could day did do does doing done down each early ear else end even every eye face
fine first for from get girl give go going good got had has have having he help her here high him his home how i if in
into is it its just keep kid know last late left less let like little long look low made make many may me mean more most
much must my need new next no not now of off ok okay old on once one only or other our out over own please put right
said same say see she should show side since small so some soon still such take tell than that the their them then there
these they thing think this those three through time to too two under until up upon us use very want was way we well were
what when where which while who why will with without would yes yet you your
building breeding bleach blending feeding reading leading heading
aap abhi acha accha agar aisa aise bacha bachcha baat bahut bas bhi bol bolna chahiye dekh dekhna diya do dono ghar
haan hai hain hamare hum humne isko isme isse jab jaise jana jao jaldi jyada ka kab kaise kaisi kaisa kal kar karna
karo karte kare kehte kiya kisi ko kuch kya lag lagta lagti le lena liye main mein mera meri mere mujhe nahi naya
par patient pehle phir raha rahi rahe sab sath saath se shuru sirf suna tab tak thi tha the toh tum tumhare umar unka
unki uska uski usko wahi wala wali wale ye yeh zyada
""".split()

# ----------------------------------------------------------------------------- negation
# "<sign> nahi" removes that sign; "<heavy-word> <sign> nahi" only negates the intensity, so the sign stays.
NEG = {
    "signs": r"(?:khoon|bleeding|spotting|jhatke|convulsions?|fits?|seizures?|bukhar|fever|ulti|vomit\w*|dast|sujan|suja|suji|suje|"
             r"headache|dhundhla|behosh|unconscious|chakkar|dard|pain|infection|peep|pus|badbu|discharge|kamzori)",
    "mods": r"(?:tez|bahut|zyada|jyada|heavy|severe|bhaari|bhari|kaafi|lagatar|very|jyaada)",
    "fill": r"(?:hai|hain|ho|raha|rahi|rahe|aa|aaya|aaye|aayi|hua|hui|hue|dikh|diya|tha|thi|ka|ki|ke|bhi|koi|bilkul|abhi|ab|se|me|mein|pe|par|is|abhi|tak)",
    "neg": r"(?:nahi|na|no|not|nahin)",
    "keep_after": r"(?:ruk|thum|band|kam|ho\s+pa|aa\s+pa|ruka|ruki)",
    "pre": r"(?:no|bina|without)",
    # she has ALREADY delivered: the pregnancy words are history, she is postnatal now (ESC-3 rules, not ESC-2)
    "delivered": r"\b(?:janam\s*diya|janm\s*diya|bachcha\s*(?:hua|hue|paida)|bachche\s*ko\s*janam|delivery\s*(?:ho\s*(?:gayi|gaya|chuki)|hui|hue)|delivered|gave\s*birth|given\s*birth|baby\s*(?:is\s*)?born|prasav\s*(?:hua|hui|ho\s*gaya)|abhi\s*delivery\s*hui)\b",
    "preg_drop": r"\b(?:pregnan\w*|preg|garbh\w*|gestation\w*|trimesters?|[1-3](?:st|nd|rd)\s*tri\w*|labou?r)\b",
    "marker": "delivery hui",
}
