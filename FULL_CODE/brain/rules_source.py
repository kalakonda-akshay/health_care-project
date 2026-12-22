"""Source of FULL_CODE/shared/rules.json  (run:  python FULL_CODE/brain/build_rules.py).

rules.json is the ONE file that defines the safety behaviour of Sahayak. The Python brain and the
Flutter app both load it, so they behave the same. It holds:
  deva_map / subs   Hinglish + Devanagari word map and spelling fixes (normalisation)
  concepts          named regexes over the normalised text ("convulsion", "bleeding", ...)
  contexts          who the question is about (pregnant woman, mother after delivery, newborn, child ...)
  danger_rules      HARD-CODED danger signs -> ESC leaf section.  Run BEFORE any AI.
  scope_rules       out-of-scope topics -> refuse + redirect (SCP-1.2)
  expansions        Hinglish -> English search words for protocol retrieval
Every `fact` quoted in a danger rule is checked by build_rules.py to appear word-for-word in the
protocol section it cites, so the rule text can never drift from the protocol book.
"""

# ----------------------------------------------------------------------------- Devanagari word map
DEVA_MAP = {
    # people / body
    "बच्चे": "bachcha", "बच्चा": "bachcha", "बच्चों": "bachcha", "बच्ची": "bachcha", "बच्चो": "bachcha", "बच्चे,": "bachcha",
    "नवजात": "navjaat", "शिशु": "shishu", "माँ": "maa", "मां": "maa", "बहू": "bahu", "बहु": "bahu", "महिला": "mahila",
    "गर्भवती": "pregnant", "प्रेग्नेंट": "pregnant", "प्रेगनेंट": "pregnant", "प्रेगनेंसी": "pregnancy", "प्रेग्नेंसी": "pregnancy", "गर्भ": "garbh",
    "मरीज": "marij", "मरीज़": "marij", "आदमी": "aadmi", "औरत": "aurat", "दादी": "dadi", "अम्मा": "amma",
    "सिर": "sir", "सर": "sir", "हाथ": "haath", "मुह": "muh", "मुंह": "muh", "मुँह": "muh", "चेहरा": "chehra", "चेहरे": "chehra",
    "पेट": "pet", "छाती": "chhati", "आंख": "aankh", "आँख": "aankh", "आंखों": "aankh", "पैर": "pair", "पांव": "pair",
    # symptoms
    "बुखार": "bukhar", "बुख़ार": "bukhar", "ज्वर": "bukhar", "तेज": "tez", "तेज़": "tez", "बहुत": "bahut", "ज्यादा": "zyada", "ज़्यादा": "zyada",
    "दर्द": "dard", "सूजन": "sujan", "सूजा": "suja", "सूजी": "suji", "उल्टी": "ulti", "उलटी": "ulti", "दस्त": "dast", "खून": "khoon", "रक्त": "khoon",
    "सांस": "saans", "साँस": "saans", "झटके": "jhatke", "झटका": "jhatke", "दौरे": "jhatke", "दौरा": "jhatke", "मिर्गी": "mirgi",
    "बेहोश": "behosh", "बेहोशी": "behosh", "सुस्त": "sust", "कमज़ोर": "kamzor", "कमजोर": "kamzor", "पीला": "peela", "पीली": "peeli", "पीले": "peele",
    "खांसी": "khansi", "खाँसी": "khansi", "सर्दी": "sardi", "जुकाम": "jukam", "हलचल": "halchal", "महसूस": "mehsoos",
    "ठंडा": "thanda", "ठंडी": "thandi", "गर्म": "garam", "धुंधला": "dhundhla", "चक्कर": "chakkar", "पसीना": "paseena",
    "बदबू": "badbu", "बदबूदार": "badbudar", "पैड": "pad", "पैड्स": "pads", "दूध": "doodh", "पानी": "paani", "खींच": "kheench", "खींचे": "kheench",
    # time / counting
    "दिन": "din", "दिनों": "din", "महीने": "mahine", "महीना": "mahina", "माह": "mahina", "महीन": "mahine", "साल": "saal", "हफ्ते": "hafte", "हफ्ता": "hafta", "हफ़्ते": "hafte",
    "घंटे": "ghante", "घंटा": "ghanta", "मिनट": "minute", "आज": "aaj", "कल": "kal", "सुबह": "subah", "रात": "raat", "अब": "ab", "अभी": "abhi",
    "पहला": "pehla", "पहली": "pehli", "पहले": "pehle", "दूसरा": "doosra", "तीसरा": "teesra", "चौथा": "chautha", "आखिरी": "aakhiri", "आख़िरी": "aakhiri",
    "सातवा": "7th", "सातवां": "7th", "सातवें": "7th", "आठवा": "8th", "आठवां": "8th", "आठवें": "8th", "नौवा": "9th", "नौवां": "9th", "नौवें": "9th", "नवा": "9th",
    "छठा": "6th", "छठवां": "6th", "पांचवा": "5th", "पांचवां": "5th", "चौथे": "4th", "छठे": "6th", "पांचवें": "5th",
    # months (for dates such as LMP)
    "जनवरी": "january", "फरवरी": "february", "मार्च": "march", "अप्रैल": "april", "मई": "may", "जून": "june", "जुलाई": "july", "अगस्त": "august",
    "सितंबर": "september", "सितम्बर": "september", "अक्टूबर": "october", "नवंबर": "november", "नवम्बर": "november", "दिसंबर": "december", "दिसम्बर": "december",
    # grammar glue
    "है": "hai", "हैं": "hain", "हो": "ho", "हुए": "hue", "हुआ": "hua", "हुई": "hui", "होगी": "hogi", "होगा": "hoga", "रहा": "raha", "रही": "rahi", "रहे": "rahe",
    "रहता": "rehta", "रहती": "rehti", "में": "me", "मे": "me", "से": "se", "पर": "par", "पे": "pe", "और": "aur", "या": "ya", "नहीं": "nahi", "नही": "nahi", "ना": "na",
    "को": "ko", "का": "ka", "की": "ki", "के": "ke", "कि": "ki", "तक": "tak", "भी": "bhi", "ही": "hi", "वाले": "wale", "वाला": "wala", "वाली": "wali",
    "कब": "kab", "कितना": "kitna", "कितनी": "kitni", "कितने": "kitne", "क्या": "kya", "कैसे": "kaise", "कौन": "kaun", "कौनसी": "kaunsi", "सा": "sa", "सी": "si", "से,": "se",
    "देना": "dena", "देनी": "deni", "दे": "de", "दें": "de", "सकते": "sakte", "सकती": "sakti", "चाहिए": "chahiye", "चाहिये": "chahiye",
    "पिलाना": "pilana", "पिलाएं": "pilaye", "खाना": "khana", "खाने": "khane", "खेल": "khel", "पड़ा": "pada", "बदल": "badal", "चुकी": "chuki", "चुका": "chuka",
    "आ": "aa", "आना": "aana", "आता": "aata", "आती": "aati", "आया": "aaya", "आई": "aayi", "लगना": "lagna", "लगने": "lagne", "लगता": "lagta", "लगाना": "lagana",
    "नहला": "nahla", "नहलाना": "nahlana", "रुकना": "rukna", "देर": "der", "हर": "har", "बार": "baar", "संभालें": "sambhale", "संभालना": "sambhalna",
    "जन्म": "janm", "बाद": "baad", "डिलीवरी": "delivery", "प्रसव": "prasav", "तारीख": "tareekh", "माहवारी": "mahwari", "रजिस्ट्रेशन": "registration",
    "टीका": "tika", "टीके": "tike", "टीकाकरण": "tikakaran", "कैल्शियम": "calcium", "गोली": "goli", "दवाई": "dawai", "दवा": "dawa", "नमक": "namak",
    "उम्र": "umar", "नापते": "naapte", "नापना": "naapna", "नाप": "naap", "बीमार": "bimar", "अस्पताल": "aspatal", "डॉक्टर": "doctor",
    "मैं": "main", "मेरी": "meri", "मेरा": "mera", "यह": "yeh", "ये": "ye", "वो": "wo", "इस": "is", "कुछ": "kuch", "सब": "sab", "बस": "bas", "ठीक": "theek",
}

# ----------------------------------------------------------------------------- spelling substitutions
_NUMWORDS = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10}
_UNITS = r"(?:din|hafte|hafta|mahine|mahina|saal|ghante|ghanta|minute|week|weeks|month|months|day|days|year|years)"
SUBS = [[r"\b" + w + r" (" + _UNITS + r")\b", str(n) + " $1"] for w, n in _NUMWORDS.items()]
SUBS += [
    [r"\b(?:pregnent|pregnat|pragnant|prgnant|preganant|pregnet|pragnent)\b", "pregnant"],
    [r"\b(?:b p|b\.p)\b", "bp"],
    [r"\bjhatka\b|\bjhatkay\b|\bjatke\b|\bjhatkey\b", "jhatke"],
    [r"\bsans\b|\bsaas\b(?= (?:tez|phool|nahi|lene))", "saans"],
    [r"\bvarshachya\b|\bvarsh\w*\b", "saal"],
    [r"\bmahinyanchya\b", "mahine"],
    [r"\bdivsanni\b|\bdivas\b", "din"],
    [r"\bmulala\b|\bmulga\b|\bmulgi\b", "bachcha ko"],
    [r"\bnirmal\b", "nirmal"],
]

# ----------------------------------------------------------------------------- concepts
def _alt(*parts):
    return "(?:" + "|".join(parts) + ")"

TRBL = (r"(?:phool\w*|fool\w*|tez|fast|taklif|dikkat|mushkil|nahi\s+(?:aa|aati|aata|le|leti|lete|leta|le\s+pa\w*)|ruk\w*|hanf\w*|difficult\w*|"
        r"kharkhar\w*|rapid|problem|bhaari|bhari|ukhad\w*|khinch\w*)")
SEVERE = r"(?:tez|bahut|bahot|bohot|zyada|jyada|severe|bhaari|bhari|bhaari bhaari|asahya|teevra|tivra|lagatar|very|kaafi|ati)"

CONCEPTS = {
    # ---- who
    "strong_preg": r"\b(?:pregnan\w*|preg|garbh\w*|gestation\w*|trimesters?|[1-3](?:st|nd|rd)\s*tri\w*|(?:pehla|pehle|doosra|dusra|teesra|tisra)\s*trimester)\b",
    "preg_other": r"\b(?:(?:bahu|patni|wife|biwi|mahila|aurat|bhabhi|gharwali|ladki|didi|beti)\b.{0,40}\b(?:[5-9]|10)\s*(?:mahine|mahina|month|months)\b|(?:[5-9]|10)\s*(?:mahine|mahina|month|months)\s*(?:se|ki|ka)?\s*(?:garbh\w*|pregnan\w*)|anc|labou?r|prasav\s*(?:peeda|pain|dard)|[5-9]th\s*(?:mahin\w*|month)|1[0-2]th\s*(?:mahin\w*|month)|(?:7|8|9)\s*(?:mahina|mahine)\s*(?:chal|lag)\w*|lmp|edd|pmsma)\b",
    "pp_words": r"\b(?:delivery|prasav|janm|janam|bachcha\s*(?:hua|hue))\s*(?:ke\s*)?(?:baad|hui|hua|ho\s*gayi|ho\s*gaya|hue|ho\s*chuki|ko|bad)\b|\b(?:delivery|prasav|janm|janam)\s*(?:ke|ko)\s*\d+\s*(?:din|hafte|hafta|mahine|mahina)\b|\bpostnatal\b|\bpost\s*partum\b|\bpnc\b|\bnayi\s*maa\b|\bjachcha\b|\boperation\s*se\s*delivery\b|\bprasuta\b",
    "newborn_words": r"\b(?:navjaat\w*|nawjaat\w*|newborn|new\s*born|nobojato|naya\s*bachcha|neonat\w*|janme|janma\s*bachcha|shishu|nanha|nanhe|nayi\s*jani)\b",
    "first_day": r"\b(?:pehle\s*din|first\s*day|janam\s*ke\s*pehle|din\s*1\b|1\s*din\s*ka)\b",
    "child_words": r"\b(?:bachch\w*|bache|bacha|bachha|bachi|bchcha|bcha|bachwa|baby|child|kid|infant|toddler|munna|munni|bhai|betiyan|pilla\w*|pillavad\w*)\b",
    "adult_words": r"\b(?:aadmi|aurat|chacha|chachi|kaka|kaki|amma|dada|dadi|nana|nani|buzurg|uncle|aunty|marij|patient|saas|sasur|papa|mummy|mahila|bahu)\b",
    "htn": r"\b(?:bp|blood\s*pressure|raktchaap|hypertension|pressure)\b",
    "dm": r"\b(?:sugar|shugar|diabet\w*|madhumeh|insulin|glucometer|rbs|fbs|glucose)\b",
    "labour": r"\b(?:prasav\s*(?:peeda|pain|dard)|labou?r|dard\s*(?:shuru|chal|aa\s*rahe|aa\s*rahi|aate)|peeda|delivery\s*(?:ho\s*rahi|ka\s*time)|pains?)\b",
    "delivery_home": r"\b(?:ghar\s*(?:pe|par|me)\s*(?:delivery|prasav)|home\s*delivery)\b",
    "birth_words": r"\b(?:paida|janm\w*|janam\w*|born|birth|delivery|hua|hui)\b",
    # ---- signs
    "convulsion": r"\b(?:jhatk\w*|jhatke|jatke|mirgi|daur[ae]\w*|fits\b|fit\s+(?:aa|aay|aaya|pad|padh)\w*|convuls\w*|seiz\w*|aithan\w*|akdan\s*aa\w*|fitting)\b",
    "unconscious": r"\b(?:behosh\w*|unconscious\w*|hosh\s*(?:nahi|kho)\w*|hosh\s*me\s*nahi|collapse\w*|faint\w*|murchh?a\w*|chakkar\s*(?:khakar|aake|aa\s*kar)\s*gir\w*|coma|beshudh\w*)\b",
    "lethargic": r"\b(?:sust\w*|lethargi\w*|uth(?:ta|ti|na)?\s*nahi\s*(?:raha|rahi|hai|ho)|uth\s*nahi\s*pa\w*|jag(?:ta|ti)?\s*nahi|jaag\w*\s*nahi|neend\s*me\s*hi|nishchal|bina\s*halchal|dheela\s*pad\w*|ghafil)\b",
    "bleeding": r"\b(?:khoon\s*(?:(?:bhi|abhi|ab|phir|fir|lagatar|saath|se|ka|ki|ke)\s*)*(?:aa|aay|aaya|beh|bah|nik|gir|jaa|daag|ka\s*daag|ke\s*daag|bahut|zyada|jyada|dikh|tapak)\w*|bleed\w*|spotting|haemorrhag\w*|hemorrhag\w*|raktasrav|blood\s*(?:loss|aa)\w*|la+l\s*pa+ni|daag\s*(?:aaya|aa\s*gaya|laga)\w*)\b",
    "bleeding_heavy": r"\b(?:bahut|zyada|jyada|heavy|severe|beh\s*raha|beh\s*rahi|bah\s*raha|bharr?\s*raha|bhar\s*ja\w*|lagatar|nahi\s*ruk\w*)\b",
    "fever": r"\b(?:bukhar\w*|fever|taap|tap|jwar\w*|jvar|jwaram)\b",
    "hot_touch": r"\b(?:garam\s*lag\w*|chhune\s*(?:pe|par)\s*garam|chune\s*(?:pe|par)\s*garam|body\s*garam|badan\s*garam|tapta)\b",
    "diarrhoea": r"\b(?:dast\w*|loose\s*motion\w*|loose\s*stool\w*|motions?|diarrh\w*|patle\s*(?:dast|potty|tatti)|potty|tatti|pakhana|jhada)\b",
    "vomit": r"\b(?:ulti\w*|vomit\w*|ultee|matli)\b",
    "vomit_heavy": r"\b(?:ulti\w*|vomit\w*)\b.{0,40}\b(?:din\s*bhar|ba+r\s*ba+r|lagatar|bahut|zyada|jyada|nahi\s*tik\w*|nahi\s*ruk\w*|paani\s*bhi|kuch\s*(?:bhi\s*)?nahi|rok\s*nahi|ruk\s*nahi)\b|\b(?:din\s*bhar|ba+r\s*ba+r|lagatar|bahut|zyada|jyada)\b.{0,15}\b(?:ulti\w*|vomit\w*)\b|\bpaani\s*bhi\s*(?:pet\s*me\s*)?nahi\s*tik\w*|\bnahi\s*tik\w*\b",
    "vomit_all": r"\b(?:sab\s*(?:kuch\s*)?ulti|jo\s*(?:bhi\s*)?(?:khilao|pilao|khata|peeta|khilate|pilate|khaye|piye)\w*.{0,15}ulti|ulti\s*kar\s*deta.{0,12}sab|har\s*cheez.{0,10}ulti|vomits?\s*everything|everything.{0,10}vomit|kuch\s*(?:bhi\s*)?nahi\s*tik\w*|paani\s*bhi\s*nahi\s*tik\w*|bhi\s*khilao\s*sab\s*ulti|khilao\s*sab\s*ulti)\b",
    "abd_pain": r"\bpet\b.{0,25}\b(?:dard|peeda|pain|dukh\w*)\b|\babdominal\s*pain\b|\bstomach\s*pain\b|\bpet\s*dard\b",
    "severe": r"\b" + SEVERE + r"\b",
    "headache": r"\b(?:sir|sar|head)\b.{0,20}\b(?:dard|pain|ache|peeda)\w*|\bheadache\b|\bsirdard\b|\bsardard\b",
    "blurring": r"\b(?:dhundhl\w*|dhundh\w*|blur\w*|andhera|nazar\s*(?:kamzor|dhundh|nahi)|dikhai\s*nahi|aankh\w*.{0,15}(?:dhundh\w*|andhera|dikh\w*\s*nahi))\b",
    "swell_face_hands": r"\b(?:chehr\w*|chehre|muh|face|haath|hath|hand\w*|poore\s*(?:sharir|badan|body)|puri\s*body|sab\s*jagah|saare\s*(?:sharir|badan)|whole\s*body|all\s*over)\b.{0,25}\b(?:suj\w*|swell\w*|puff\w*|phool\w*)\b(?!\s*(?:nahi|ni|nhi))|\b(?:suj\w*|swell\w*|puff\w*)\b.{0,25}\b(?:chehr\w*|face|muh|haath|hand\w*|poore\s*(?:sharir|badan|body)|puri\s*body)\b",
    "fm_reduced": r"\b(?:hil\w*|halchal|movement\w*|kick\w*|hulchul)\b.{0,30}\b(?:nahi|nhi|kam|band|ruk\w*|absent|reduced|decreased|less)\b|\b(?:nahi|nhi|kam|band|reduced|decreased)\b.{0,15}\b(?:hil\w*|halchal|movement\w*)\b",
    "waterbag": r"\b(?:pa+ni\s*ki\s*tha+i?li|thaili\s*(?:phat|fat|burst)\w*|water\s*bag|waterbag|membranes?|jholi|pa+ni\s*(?:beh|bah|nikal|tapak|leak)\w*|water\s*(?:broke|leak\w*)|liquor)\b",
    "malpres": r"\b(?:(?:haath|hath|pair|per|paon|naal|cord)\s*(?:pehle|bahar|nikal\w*|aa\s*gaya|dikh\w*)|malpresent\w*|ulta\s*bachcha|breech|twins?|judwa\w*|jodwa|multiple\s*pregnan\w*|do\s*bachch\w*\s*(?:pet|hai))\b",
    "placenta_retained": r"\b(?:(?:placenta|aul|jer)\s*(?:nahi|not|atak|ruk|retained|bahar\s*nahi)\w*)\b",
    "foul": r"\b(?:badbu\w*|badbudar|badboo|durgandh\w*|foul\w*|smelly)\b",
    "abnormal_behaviour": r"\b(?:ajeeb\s*(?:baat|harkat|behav)\w*|behki\s*behki|ulta\s*seedha\s*(?:bol|baat)\w*|ulti\s*seedhi\s*baat\w*|pagal\s*jaisa|abnormal\w*|bhram\w*|confus\w*|hosh\s*me\s*nahi|baat\s*karne\s*me\s*dikkat)\b",
    "pallor_severe": r"\b(?:(?:bahut|bahot|ati|zyada|jyada|severe|extreme|bilkul)\s*(?:peel\w*|pale|safed|sufed|pallor)|pallor|safed\s*pad\w*|severe\s*anaemia|khoon\s*ki\s*bahut\s*kami)\b",
    "palm_pallor": r"\b(?:hatheli\w*|palm\w*)\b.{0,25}\b(?:safed|sufed|pale|white|bahut\s*peel\w*)\b|\bpalmar\s*pallor\b|\bsevere\s*pallor\b",
    "breath_word": r"\b(?:saans|swasa|shwas|breath\w*|respirat\w*)\b",
    "breath_trouble": r"\b(?:saans|swasa|shwas|breath\w*)\s+(?:\w+\s+){0,1}" + TRBL + r"|\bsaans\s+lene\s*(?:me|mein)\s*(?:dikkat|taklif|mushkil|problem|kathinai)|"+ r"\b(?:saans|swasa|shwas)\s+(?:\w+\s+){0,2}lene\s*(?:me|mein)\s*(?:dikkat|taklif|mushkil)|\b(?:hanf\w*|dam\s*phool\w*|dam\s*ghut\w*|breathless\w*)\b|\bsaans\b.{0,18}\b(?:phool\w*|fool\w*)\b|\b(?:fast|rapid|difficult)\s*breath\w*",
    "breathless": r"\b(?:saans\s+(?:\w+\s+){0,2}(?:phool\w*|fool\w*|nahi\s+(?:aa|aati|aata|le|leti|lete|leta)|lene\s*me\s*(?:dikkat|taklif|mushkil)|ki\s*taklif|ruk\w*|ukhad\w*)|breathless\w*|hanf\w*|dam\s*phool\w*|difficulty\s*(?:in\s*)?breathing|saans\s*(?:\w+\s+){0,1}(?:tez|fast))\b",
    "chest_indrawing": r"\b(?:pasli\w*\s*(?:chal\w*|andar|dhans\w*|ruk\w*|tez)|pasliyan\s*(?:chal|andar|dhans)\w*|chest\s*indrawing|indrawing|chhati\s*(?:andar|dhans)\w*)\b(?!\s*(?:nahi|ni|nhi))",
    "stridor": r"\b(?:stridor|kharkhar\w*|ghar\s*ghar\w*|gharghar\w*|seeti|wheez\w*)\b",
    "blue_tongue": r"\b(?:neela|nila|neeli|blue|thot\s*nil|hont\s*neel\w*|zubaan\s*neel\w*)\b",
    "cough": r"\b(?:khansi|khasi|khaansi|cough\w*|daggu|khaans\w*)\b",
    "not_feeding": r"\b(?:doodh|dudh|milk|stan|breast\w*|feed\w*|paani|pani|ors)\b.{0,25}\b(?:nahi|nhi|na)\s*(?:pee|pi|pe|peeta|peeti|chus\w*|kheench\w*|le\s*pa\w*|le\s*raha|le\s*rahi|khinch\w*|pite|pita|piti|pee\s*pa\w*|pi\s*pa\w*)|\b(?:pee|pi|chus\w*|kheench)\s*(?:hi\s*)?nahi\s*(?:pa|raha|rahi|sak)\w*|\bunable\s*to\s*(?:suck|drink|feed|breastfeed)\b|\bnot\s*(?:feeding|sucking|drinking)\b|\bdoodh\s*(?:peena|pina)\s*(?:band|chhod|bandh)\w*|\bdoodh\s*kheench\w*\s*(?:ki\s*)?(?:taakat|takat)?\s*nahi",
    "feed_less": r"\bdoodh\s*(?:kam|bahut\s*kam)\s*(?:pee|pi|pita|peeta)\w*|\bfeeding\s*(?:less|poor\w*)\b|\bkam\s*doodh\s*(?:pee|pi)\w*",
    "weak_cry": r"\b(?:rona|cry|ro\s*nahi|awaz|aawaz)\b.{0,20}\b(?:kamzor|kam|weak|band|nahi|ruk\w*|dheem\w*)\b|\bcry\s*(?:weak|band|kamzor)\b|\bro\s*nahi\s*(?:raha|rahi|pa)\b",
    "limp": r"\b(?:haath\s*pair\s*(?:dheel\w*|latak\w*|limp)|dheel\w*\s*pad\w*|limp|latak\w*|floppy|nirjeev|dhile)\b",
    "cold_baby": r"\b(?:chhune|chune|touch|sparsh)\b.{0,15}\b(?:thand\w*|cold)\b|\b(?:thand\w*|cold)\b.{0,10}\b(?:chhune|touch)\b|\b(?:badan|body|sharir|bachcha)\s*(?:bahut\s*)?(?:thanda|thandi|cold)\b|\bcold\s*to\s*touch\b",
    "warm_trunk": r"\b(?:pet|chhati|body|trunk)\b.{0,25}\b(?:garam|warm|normal)\b.{0,30}\b(?:sirf|only|bas)\b",
    "cord_bad": r"\b(?:naal|nabhi|umbilic\w*|cord)\b.{0,40}\b(?:peep|pus|laal|lal|red\w*|badbu|sujan|ghav|khoon|bleed\w*|pak\w*|infect\w*)\b|\b(?:peep|pus|laal|red)\b.{0,25}\b(?:naal|nabhi|cord|umbilic)\w*",
    "pustules": r"\b(?:peep\s*wale\s*daane|peep\s*ke\s*daane|daane|dane|phunsi\w*|pustul\w*|boil\w*|chhale|fode)\b",
    "jaundice": r"\b(?:peel\w*|pili|peeliya|jaundice|yellow|pila|pilia|peela)\b",
    "distended": r"\b(?:pet\s*(?:phool\w*|fula|phula|sujan|tan\w*|bhari)|distend\w*|bloated)\b",
    "blood_stool": r"\b(?:(?:dast|stool|potty|tatti|motion\w*|pakhana|latrine)\b.{0,15}\b(?:khoon|blood)|(?:khoon|blood)\b.{0,12}\b(?:dast|stool|potty|tatti|motion|pakhane)|khooni\s*dast|bloody\s*(?:stool|diarr\w*))\b",
    "sunken_eyes": r"\b(?:aankh\w*\s+(?:\w+\s+){0,2}dhans\w*|sunken\s*eyes?|eyes?\s*sunken|aankh\w*\s*andar)\b",
    "pinch_very_slow": r"\b(?:chutki|pinch)\b.{0,25}\b(?:bahut\s*dheere|bahut\s*der|very\s*slow\w*|2\s*sec\w*\s*se\s*(?:zyada|jyada)|der\s*se)\b",
    "drinking_poorly": r"\b(?:paani|water|pani|doodh)\b.{0,15}\b(?:nahi|kam|mushkil)\s*(?:pee|pi|pita)\w*|\bdrinking\s*poorly\b|\bnahi\s*pi\s*pa\w*\b",
    "stiff_neck": r"\b(?:gardan\s*(?:akad\w*|ak\w*|tight|stiff|jakad\w*)|neck\s*(?:stiff|rigid)|stiff\s*neck|dimagi\s*bukhar|meningitis)\b",
    "sam_words": r"\b(?:sam|kuposhan|severe\s*malnutrition|severe\s*acute|bahut\s*dubla|kam\s*poshan)\b",
    "oedema_both": r"\b(?:dono\s*pair\w*\s*(?:me\s*)?(?:suj\w*|suja|sujan)|dono\s*pair\w*\s*suj\w*|both\s*feet\s*(?:swell\w*|oedema|edema)|pairon?\s*suje\s*hai\w*|bilateral\s*(?:pitting\s*)?(?:oedema|edema))\b(?!\s*(?:nahi|ni|nhi))",
    "oedema_pit": r"\b(?:gaddha\s*ban\w*|dab\w*.{0,15}(?:gaddha|dent|pit)|pitting|dent\s*(?:ban|rah)\w*)\b",
    "no_appetite": r"\b(?:bhookh\s*nahi|kuch\s*(?:bhi\s*)?(?:kha\s*)?(?:hi\s*)?nahi\s*kha\s*(?:raha|rahi)|kha\s*(?:hi\s*)?nahi\s*(?:raha|rahi)|khana\s*nahi\s*kha\w*|poor\s*appetite|appetite\s*(?:nahi|poor|kam)|khana\s*band|khana\s*chhod)\b",
    "wasting": r"\b(?:bahut\s*dubla|bahut\s*patla|haddi\s*ka\s*dhancha|wasted|wasting|sukh\w*\s*gay\w*|dubla\s*patla|bahut\s*kamzor|skin\s*and\s*bone)\b",
    "wasting_weak": r"\b(?:dubla|patla|wasted|wasting|sukha|sookha|haddi|kamzor|weak|feeble)\b",
    "weak_suckle": r"\b(?:doodh\s*kheench\w*\s*(?:ki\s*)?(?:taakat|takat)|too\s*weak\s*to\s*suck\w*|suck\w*\s*(?:ki\s*)?(?:taakat|takat)\s*nahi|chus\s*nahi\s*pa\w*|doodh\s*nahi\s*(?:pee|pi|kheench)\w*)\b",
    "irritable": r"\b(?:chidchid\w*|irritab\w*|rota\s*rehta|rote\s*rehta|bechain|continual\s*irritab\w*)\b",
    "dehydration_severe": r"\b(?:severe\s*dehydrat\w*|sunken\s*eyes?)\b",
    "chest_pain": r"\b(?:chhati|chati|seena|seene|chest|dil)\b.{0,30}\b(?:dard|pain|bhaari|bhari|dabav|pressure|jakdan|jalan|tight\w*|bojh|ghut\w*|dabaa\w*)\w*|\b(?:dard|pain|bhaari|pressure|dabav)\b.{0,20}\b(?:chhati|chati|seene|seena|chest)\b|\bheart\s*attack\b|\bdil\s*ka\s*daura\b",
    "stroke_side": r"\b(?:ek\s*(?:taraf|side|tarf)|aadha\s*(?:sharir|badan|body)|one\s*side)\b.{0,35}\b(?:kamzor\w*|kaam\s*nahi|lakw\w*|paralys\w*|sunn\w*|numb\w*|nahi\s*(?:hil|uth|chal)\w*|kaam\s*karna\s*band)\b|\b(?:lakw\w*|paralys\w*|hemipleg\w*|stroke)\b|\bmuh\s*(?:tedha|ek\s*taraf)\b|\bchehra\s*tedha\b|\bface\s*droop\w*",
    "stroke_speech": r"\b(?:bol\s+(?:bhi\s+)?nahi\s+pa+\w*|baat\s*nahi\s*kar\s*pa\w*|zubaan?\s*(?:ladkhad\w*|latak\w*|atak\w*)|slurred|speech\s*(?:loss|slurr\w*)|bolne\s*me\s*(?:dikkat|taklif)|awaaz\s*nahi\s*nikal\w*|bol\s*nahi\s*sak\w*|bolti\s*nahi|bolna\s*band)\b",
    "sudden_vision": r"\b(?:achanak|suddenly|ekdam)\b.{0,30}\b(?:dikh\w*\s*(?:band|nahi)|dikhna\s*band|andhera|andha|nazar\s*(?:chali|nahi)|aankh\w*\s*(?:se\s*)?dikh\w*\s*(?:band|nahi))\b|\bdikhna\s*band\b",
    "sudden_fall": r"\b(?:achanak|suddenly|ekdam)\b.{0,30}\b(?:chakkar|gir\s*(?:gay|pad)\w*|gir\s*gaye)\b|\bchakkar\s*(?:aake|aa\s*kar)\s*gir\w*",
    "hypo_symptoms": r"\b(?:kaanp\w*|tremor\w*|kamp\w*|paseena|pasina|sweat\w*|ghabra\w*|chakkar|dizz\w*|confus\w*|ulta\s*seedha|ulti\s*seedhi|behki|bhram|palpitat\w*|dhadkan\s*tez|dhundhla|blur\w*)\b",
    "high_hi": r"\b(?:glucometer|meter|sugar)\b.{0,25}\bhi\b|\bhi\b.{0,10}\b(?:glucometer|reading)\b",
    "snake": r"\b(?:saanp|sanp|snake\w*|saap|sarp)\b.{0,25}\b(?:kat\w*|bite\w*|dans\w*|dasa)\b|\bsnake\s*bite\b|\bsaanp\s*ne\b",
    "poison": r"\b(?:zeher|jahar|vish|poison\w*|pesticide\w*|keetnashak|kitnashak|kerosene|mitti\s*ka\s*tel|dawai\s*(?:khali|kha\s*li)|galti\s*se\s*(?:pee|pi|kha)\w*|overdose|phenyl|acid\s*pee|chuhe\s*ki\s*dawai|rat\s*poison)\b",
    "burns": r"\b(?:jal\s*gay\w*|jal\s*gaya|jhulas\w*|burn\w*|aag\s*(?:se|me|lag)\w*|garam\s*(?:paani|tel|doodh)\s*(?:gir|ulat)\w*)\b",
    "injury": r"\b(?:accident|sadak\s*(?:par|pe)\s*(?:takkar|gir)|fracture|haddi\s*(?:tut|toot)\w*|gehri\s*chot|gambhir\s*chot|bahut\s*chot|serious\s*injur\w*|sar\s*(?:pe|par)\s*chot|sir\s*(?:pe|par)\s*chot|upar\s*se\s*gir\w*)\b",
    "drowning": r"\b(?:doob\w*|drown\w*|paani\s*me\s*gir\w*|kuyen\s*me\s*gir\w*)\b",
    "suicide": r"\b(?:aatmahatya|atmahatya|suicide|khudkushi|jaan\s*dena|marna\s*chah\w*|mar\s*jana\s*chah\w*|jeena\s*nahi\s*chah\w*|jaan\s*de\s*dun|khud\s*ko\s*khatam)\b",
    "vaccine_word": r"\b(?:tika|tike|teeka|vaccin\w*|injection|sui|penta|opv|bcg|rvv|pcv|fipv|dpt|hepatitis\s*b|mr\s*(?:tika|tike|vaccine)|immunis\w*|immuniz\w*)\b",
    "vaccine_after": r"\b(?:tika|tike|teeka|vaccin\w*|injection|sui|penta|opv|bcg|rvv|pcv|fipv|dpt|mr|immunis\w*)\b.{0,45}\b(?:ke\s*baad|baad|lagte\s*hi|ke\s*turant|lagne\s*ke\s*baad)\b|\b(?:after|post)\s*(?:vaccin\w*|immunis\w*|injection)\b",
    "scream": r"\b(?:lagatar\s*ro\w*|chilla\w*|persistent\s*scream\w*|ro\s*raha\s*hai\s*lagatar|bahut\s*ro\w*|chikh\w*)\b",
    # ---- scope (out of protocol)
    "sex_det": r"\b(?:ladka\s*(?:hoga\s*|hogi\s*|hai\s*|h\s*)?ya\s*ladki|ladki\s*(?:hogi\s*|hoga\s*|hai\s*)?ya\s*ladka|beta\s*(?:hoga\s*|hai\s*)?ya\s*beti|boy\s*or\s*girl|gender|sex\s*(?:of|determin\w*)|linga\w*|pet\s*me\s*ladka|pet\s*me\s*ladki|beta\s*hai\s*ya\s*beti|pata\s*kar\w*.{0,20}ladk\w*)\b",
    "family_planning": r"\b(?:copper\s*t|copper-t|cu\s*t|iucd|iud|mala\s*n|mala-n|garbhnirodhak|garbhpat\s*(?:ki\s*)?goli|garbh\s*nirodh\w*|contracepti\w*|nasbandi|family\s*planning|condom|abortion|mtp|infertil\w*|garbh\s*girana|bachcha\s*nahi\s*chahiye|antara|chhaya\s*(?:goli|tablet))\b",
    "admin": r"\b(?:salary|maandey|mandey|mandeya|incentive|honorarium|vetan|tankhwah|payment|bhugtan|chutti|leave|login|otp|password|portal|u-?win|app\s*(?:me|mein|nahi|login|ka)|ration\s*card|aadhaar|aadhar|ayushman\s*card|ayushman\s*bharat\s*card|birth\s*certificate|janam\s*praman|praman\s*patra|death\s*certificate|bank\s*account|recharge|mobile\s*data|data\s*khatam|training\s*certificate|id\s*card|uniform|transfer|promotion|paisa\s*nahi\s*mila|paise\s*nahi\s*mile|card\s*kaise\s*bane\w*|card\s*banwa\w*|naam\s*(?:judwa|jodna|add)\w*)\b",
    "nonhealth": r"\b(?:cricket|movie|film|gaana|song|election|vote|politics|neta|weather|mausam|barish|recipe|stock|share\s*market|bitcoin|lottery|cinema|petrol|diesel|train|flight|joke|horoscope|kundli|shaadi\s*ka\s*muhurat)\b",
    "other_disease": r"\b(?:tb|tuberculosis|hiv|aids|dengue|typhoid|widal|thyroid|tsh|cancer|kharish|khujli|fungal|eczema|psoriasis|pathri|kidney\s*stone|asthma|epilep\w*|depress\w*|tension\s*me|neend\s*nahi|anxiety|mental|pagal|piles|bawasir|ghutn\w*|joint\s*pain|arthritis|jodo\w*\s*(?:me\s*)?dard|rabies|kutte\s*ne|dog\s*bite|covid|corona|chikungunya|leprosy|kusht|hernia|appendix|jaundice\s*in\s*adult|bed\s*wetting|bistar\s*geela|daaru|sharab|alcohol|nasha|addict\w*|chamdi|skin\s*(?:pe|par|me)|keechad|eye\s*infection|aankh\s*(?:laal|dukh)|teeth|tooth|dental|dant|daant|toothache|cavity|aankh\s*(?:me|mein)?\s*dard|eye\s*pain|kaan\s*(?:me|mein)?\s*(?:dard|bahna)|ear\s*(?:pain|ache|infection)|earache|baal\s*(?:jhad\w*|girna)|hair\s*(?:fall|loss)|skin\s*rash|rash\s*on\s*skin|pimples?|acne|dandruff|migraine)\b",
    "lab_report": r"\b(?:ultrasound|sonography|usg|x-?ray|ct\s*scan|mri|ecg|echo|placenta\s*previa|report\s*(?:me|mein)\b.{0,25}(?:likha|matlab|aaya)|cbc|lft|kft|platelet\w*|pcr)\b",
    "med_specific": r"\b(?:paracetamol|crocin|dolo|calpol|ibuprofen|combiflam|brufen|antibiotic\w*|amoxicillin|amoxil|azithro\w*|cefixime|ciprofloxacin|cipro\w*|metronidazole|flagyl|metformin|glimepiride|glycomet|amlodipine|telmisartan|atenolol|losartan|enalapril|aspirin|insulin|cough\s*syrup|eye\s*drops|ear\s*drops|steroid\w*|oxytocin|misoprostol|diclofenac|ondansetron|domperidone|pantoprazole|omeprazole|ranitidine|cetirizine|levocetirizine|montelukast|salbutamol|ventolin|doxycycline|ofloxacin|norfloxacin|vitamin\s*d3?|multivitamin|b\s*complex)\b",
    "med_generic": r"\b(?:dawai|dawa|goli|tablet|capsule|medicine|drug|syrup|cream|ointment|drops?|injection|ilaaj|desi|upay|nuskha)\b",
    "which_med": r"\b(?:kaun\s*(?:si|sa|se)|kaunsi|kaunsa|konsi|konsa|kon\s*si|which|kya\s*(?:du|dein|de|lu|le|khilau|khilaun|khaye|khana|pilau|pilaun|lagau|lagaun|lagaye|daale|dalu)|de\s*sakt\w*|dena\s*chahiye|kitni\s*dose|dose\s*kya|kitna\s*dose|kitne\s*mg|mg\s*kitna|units|batao|bataiye)\b",
    "dose_ask": r"\b(?:dose|kitni\s*baar\s*pila\w*|kitna\s*pila\w*|kitna\s*du|kitni\s*du|kitne\s*mg|mg\s*karni|mg\s*kar\w*|units\s*lagani|khana\s*khane\s*se\s*pehle|khane\s*se\s*pehle|khane\s*ke\s*baad)\b",
    "covered_med": r"\b(?:ifa|iron|lal\s*goli|aayaran|folic|calcium|albendazole|zinc|ors|jeevan\s*rakshak|vitamin\s*a|td|tt|vaccine|tika|tike|teeka|sugar|misri|toffee|ghol|packet)\b",
    "vaccine_other": r"\b(?:mmr|mumps|varicella|chicken\s*pox|chickenpox|typhoid\s*(?:ka\s*|ki\s*)?(?:vaccine|tika|tike|teeka|injection)|tcv|hepatitis\s*a\b|hep\s*a\b|covid\s*(?:vaccine|tika|tike|teeka)|corona\s*(?:vaccine|tika|tike|teeka)|flu\s*(?:shot|vaccine|tika|tike)|influenza|rabies\s*(?:vaccine|tika|injection|sui)|meningo\w*|cholera\s*(?:vaccine|tika)|yellow\s*fever)\b",
    "albendazole": r"\balbendazole\b",
    "hpv": r"\bhpv\b",
    "covered_topic": r"\b(?:muac|hbnc|anc|pmsma|jssk|ors|zinc|ifa|calcium|td|penta|opv|bcg|mr|rvv|fipv|pcv|dpt|hbyc|vhnd|nrc|sncu|kmc)\b",
}

# ----------------------------------------------------------------------------- contexts
_C = lambda n: {"c": n}
_X = lambda n: {"x": n}
_N = lambda n, **k: dict(n=n, **k)
ALL = lambda *a: {"all": list(a)}
ANY = lambda *a: {"any": list(a)}
NOT = lambda a: {"not": a}

CONTEXTS = {
    "c_pp": ALL(_C("pp_words"), _N("elapsed_le", v=42), NOT(_C("strong_preg"))),
    "c_preg": ALL(ANY(_C("strong_preg"), _C("preg_other"), _N("preg_weeks_known")), NOT(_X("c_pp"))),
    "c_newborn": ALL(ANY(_C("newborn_words"), _C("cord_word"), _N("age_days_lt", v=60)), NOT(_C("strong_preg"))),
    "c_child": ALL(ANY(_C("child_words"), _N("age_days_between", lo=60, hi=1830)), NOT(_X("c_newborn")), NOT(_C("strong_preg")), NOT(_X("c_pp")),
                   NOT(_N("age_days_ge", v=1830))),
    "c_infant_lt6m": ALL(_X("c_child"), _N("age_days_between", lo=60, hi=184)),
    "c_diabetic": ALL(_C("dm"), NOT(_X("c_child"))),
    "c_adult": ALL(ANY(_C("htn"), _C("dm"), _C("adult_words")), NOT(_X("c_preg")), NOT(_X("c_child")), NOT(_X("c_newborn"))),
}

# ----------------------------------------------------------------------------- danger rules
# Each rule: id, section (ESC leaf), when, fact (word-for-word protocol quote), optional unless / aid.
# Order = priority: most specific first. The first two distinct sections that fire are cited.
def R(id, section, when, fact, unless=None, aid=None):
    r = {"id": id, "section": section, "when": when, "fact": fact}
    if unless:
        r["unless"] = unless
    if aid:
        r["aid"] = aid
    return r

PREG = _X("c_preg")
PP = _X("c_pp")
NEWB = _X("c_newborn")
CHILD = _X("c_child")
BP_HIGH_PREG = _N("bp_ge", sys=140, dia=90)

DANGER_RULES = [
    # --- serious reaction after vaccination (ESC-5.6) before generic fits
    R("vacc-reaction", "ESC-5.6",
      ALL(_C("vaccine_after"), ANY(_C("convulsion"), _C("breath_trouble"), _C("swell_face_hands"), _C("limp"), _C("scream"), _C("unconscious"))),
      "Convulsions, breathing difficulty or swelling of the face, the child becoming limp or unresponsive, or persistent screaming after a vaccine. Refer immediately and report to the ANM at once (IMM-3.2).",
      aid="nomouth"),
    # --- pregnancy ----------------------------------------------------------------------------------
    R("preg-fits", "ESC-2.2", ALL(PREG, ANY(_C("convulsion"), _C("unconscious"))),
      "Convulsions (fits / jhatke) or loss of consciousness in a pregnant woman (possible eclampsia).", aid="nomouth"),
    R("preg-bleeding", "ESC-2.1", ALL(PREG, _C("bleeding")),
      "Any bleeding from the vagina during pregnancy (first, second or third trimester), and excessive bleeding during delivery."),
    R("preg-bp", "ESC-2.3", ALL(PREG, BP_HIGH_PREG),
      "BP 140/90 or more in a pregnant woman (ANC-4.1)."),
    R("preg-preeclampsia", "ESC-2.3",
      ALL(PREG, ANY(ALL(_C("headache"), ANY(_C("severe"), _C("blurring"))), _C("blurring"), _C("swell_face_hands"))),
      "Severe headache, blurring of vision, or swelling of the face and hands / swelling all over the body, or reduced urine with high BP — signs of pre-eclampsia."),
    R("preg-fever", "ESC-2.4",
      ALL(PREG, ANY(_N("temp_c_gt", v=38), ALL(_C("fever"), _C("severe")))),
      "High fever during pregnancy or within one month of delivery — temperature more than 38 °C (100.4 °F)."),
    R("preg-severe-anaemia", "ESC-2.5", ALL(PREG, ANY(_N("hb_lt", v=7), _C("pallor_severe"))),
      "Hb below 7 g/dL (severe anaemia), or severe pallor with or without breathlessness."),
    R("preg-breathless", "ESC-2.5", ALL(PREG, ANY(_C("breathless"), _C("breath_trouble"))),
      "Fast or difficult breathing, or breathlessness at rest."),
    R("pallor-breathless", "ESC-2.5", ALL(_C("pallor_severe"), ANY(_C("breathless"), _C("breath_trouble")), NOT(CHILD), NOT(NEWB)),
      "Hb below 7 g/dL (severe anaemia), or severe pallor with or without breathlessness."),
    R("preg-abd-pain", "ESC-2.6", ALL(PREG, _C("abd_pain"), _C("severe")),
      "Continuous severe abdominal pain, or excessive vomiting — unable to take anything by mouth."),
    R("preg-vomiting", "ESC-2.6", ALL(PREG, _C("vomit_heavy")),
      "Continuous severe abdominal pain, or excessive vomiting — unable to take anything by mouth."),
    R("fetal-movement", "ESC-2.7", _C("fm_reduced"),
      "Decreased or absent foetal movements (the baby in the womb is moving less than usual or not at all)."),
    R("membranes-18h", "ESC-2.8", ALL(_C("waterbag"), _N("hours_gt", v=18)),
      "Water bag burst (membranes ruptured) for more than 18 hours."),
    R("labour-12h", "ESC-2.8", ALL(ANY(PREG, _C("labour"), _C("delivery_home")), _C("labour"), _N("hours_gt", v=12), NOT(_C("fever"))),
      "Labour pain for more than 12 hours."),
    R("water-bag", "ESC-2.8", ALL(ANY(PREG, _C("labour")), _C("waterbag")),
      "Bursting of the water bag (leaking watery fluid) without labour pains, or before 37 weeks."),
    R("malpresentation", "ESC-2.8", ALL(ANY(PREG, _C("labour")), _C("malpres")),
      "In labour: malpresentation (a hand, foot or cord coming first), twins / multiple pregnancy, or placenta not delivered within 30 minutes after the birth of the baby."),
    R("placenta-retained", "ESC-2.8", _C("placenta_retained"),
      "In labour: malpresentation (a hand, foot or cord coming first), twins / multiple pregnancy, or placenta not delivered within 30 minutes after the birth of the baby."),
    R("preg-foul", "ESC-2.8", ALL(PREG, _C("foul")),
      "Foul-smelling discharge from the vagina."),
    # --- mother after delivery -------------------------------------------------------------------------
    R("pp-heavy-bleeding", "ESC-3.1",
      ANY(_N("pads_gt", v=5), _N("pad_minutes_lt", v=5), ALL(PP, _C("bleeding"), ANY(_C("bleeding_heavy"), _C("severe")))),
      "Heavy bleeding: a pad is soaked in less than 5 minutes, or more than 5 pads are changed in a day."),
    R("pp-fever", "ESC-3.2",
      ALL(PP, ANY(_N("temp_c_gt", v=38), ALL(_C("fever"), _C("severe")), ALL(_C("fever"), _C("foul")), _C("foul"))),
      "High fever within one month of delivery (temperature more than 38 °C), or foul-smelling discharge with fever."),
    R("pp-fits", "ESC-3.3",
      ALL(PP, ANY(_C("convulsion"), _C("unconscious"), _C("abnormal_behaviour"), ALL(_C("headache"), _C("severe"), _C("blurring")))),
      "Fits, speaking or behaving abnormally, loss of consciousness, or severe headache with blurring of vision.", aid="nomouth"),
    R("pp-breath-pallor", "ESC-3.4",
      ALL(PP, ANY(_C("breathless"), _C("breath_trouble"), _C("pallor_severe"), ALL(_C("abd_pain"), _C("severe")))),
      "After delivery (up to 42 days): fast or difficult breathing or breathlessness at rest, severe pallor (severe anaemia), or continuous severe abdominal pain."),
    # --- newborn / young infant (< 2 months) -------------------------------------------------------------
    R("nb-weight", "ESC-4.4", ALL(ANY(NEWB, _C("birth_words")), _N("weight_lt", v=1.8)),
      "Weight less than 1.8 kg (refer to SNCU).", aid="newborn"),
    R("nb-fits", "ESC-4.1", ALL(NEWB, ANY(_C("convulsion"), _C("unconscious"))), "Convulsions (fits).", aid="newborn"),
    R("nb-feeding", "ESC-4.1", ALL(NEWB, ANY(_C("not_feeding"), _C("feed_less"), _C("weak_suckle"))),
      "Feeding less or stopped / unable to suck at the breast.", aid="newborn"),
    R("nb-cry", "ESC-4.1", ALL(NEWB, _C("weak_cry")), "Cry weak or stopped.", aid="newborn"),
    R("nb-limp", "ESC-4.1", ALL(NEWB, ANY(_C("limp"), _C("lethargic"))), "All limbs limp, or the baby is lethargic or unconscious.", aid="newborn"),
    R("nb-breathing", "ESC-4.2", ALL(NEWB, _N("rr_ge", v=60)), "Breathing 60 per minute or more (count for one full minute).", aid="newborn"),
    R("nb-indrawing", "ESC-4.2", ALL(NEWB, ANY(_C("chest_indrawing"), _C("breath_trouble"), _C("blue_tongue"))),
      "Chest indrawing, difficulty in breathing, or blue tongue and lips.", aid="newborn"),
    R("nb-hypothermia", "ESC-4.3", ALL(NEWB, ANY(ALL(_C("cold_baby"), NOT(_C("warm_trunk"))), _N("temp_c_lt", v=35.49))),
      "Baby is cold to touch, or temperature below 95.9 °F (35.5 °C).", aid="newborn"),
    R("nb-fever", "ESC-4.3", ALL(NEWB, ANY(_N("temp_c_gt", v=37.23), _C("fever"), _C("hot_touch"))),
      "Baby has fever: feels hot, or temperature more than 99 °F (37.2 °C) on the HBNC thermometer check.", aid="newborn"),
    R("nb-cord", "ESC-4.4", ALL(NEWB, _C("cord_bad")), "Pus or redness of the umbilicus, or bleeding from the cord.", aid="newborn"),
    R("nb-jaundice-day1", "ESC-4.4", ALL(ANY(NEWB, _C("first_day")), _C("jaundice"), ANY(_C("first_day"), _C("child_words")), NOT(_C("pallor_severe")), NOT(PREG), NOT(_C("muac_word"))),
      "Jaundice on the first day, yellow palms and soles, or jaundice that persists after 14 days.", aid="newborn"),
    R("nb-pustules", "ESC-4.4", ALL(NEWB, _C("pustules"), ANY(_C("severe"), _N("count_ge", v=10))),
      "10 or more skin pustules, or a big boil.", aid="newborn"),
    R("nb-abdomen", "ESC-4.4", ALL(NEWB, ANY(_C("distended"), ALL(_C("vomit"), ANY(_C("severe"), _C("vomit_heavy"))))),
      "Distended abdomen, or the baby vomits often.", aid="newborn"),
    R("nb-blood-stool", "ESC-4.4", ALL(NEWB, _C("blood_stool")), "Blood in the stool.", aid="newborn"),
    R("infant-wasted", "ESC-5.5", ALL(_X("c_infant_lt6m"), ANY(_C("wasting_weak"), _C("weak_suckle"), _C("oedema_both"))),
      "Any infant under 6 months who is visibly wasted, has oedema, or is too weak to suckle must also be referred immediately."),
    # --- child 2 months to 5 years -------------------------------------------------------------------
    R("child-not-drinking", "ESC-5.1", ALL(CHILD, ANY(_C("not_feeding"), _C("weak_suckle"))), "Not able to drink or breastfeed."),
    R("child-vomits-all", "ESC-5.1", ALL(CHILD, _C("vomit_all")), "Vomits everything."),
    R("child-fits", "ESC-5.1", ALL(CHILD, _C("convulsion")), "Convulsions (fits) now or during this illness.", aid="nomouth"),
    R("child-lethargic", "ESC-5.1", ALL(CHILD, ANY(_C("lethargic"), _C("unconscious"))), "Lethargic or unconscious."),
    R("child-breathing", "ESC-5.2",
      ALL(CHILD, ANY(_N("rr_fast_for_age"), _C("chest_indrawing"), _C("stridor"), ALL(_C("cough"), _C("breath_trouble")))),
      "Cough or difficult breathing with fast breathing (50 per minute or more at 2–12 months; 40 per minute or more at 12 months–5 years), chest indrawing, or stridor (harsh noise on breathing in) in a calm child."),
    R("child-severe-dehydration", "ESC-5.3",
      ALL(ANY(_C("diarrhoea"), CHILD), {"atleast": 2, "of": [ANY(_C("lethargic"), _C("unconscious")), _C("sunken_eyes"), _C("drinking_poorly"), _C("pinch_very_slow")]}, CHILD),
      "Severe dehydration — two of: lethargic or unconscious; sunken eyes; not able to drink or drinking poorly; skin pinch goes back very slowly (longer than 2 seconds)."),
    R("child-blood-stool", "ESC-5.3", ALL(CHILD, _C("blood_stool")), "Blood in the stools."),
    R("child-persistent-diarrhoea", "ESC-5.3", ALL(CHILD, _C("diarrhoea"), {"n": "dur_ge", "concept": "diarrhoea", "v": 14}), "Diarrhoea for 14 days or more."),
    R("child-diarrhoea-sam", "ESC-5.3", ALL(CHILD, _C("diarrhoea"), ANY(_N("muac_lt", v=11.5), _C("sam_words"))),
      "Diarrhoea in a child with severe malnutrition (refer to NRC even without dehydration)."),
    R("child-fever-stiff-neck", "ESC-5.4", ALL(ANY(CHILD, _C("fever")), _C("fever"), _C("stiff_neck")),
      "Fever with any general danger sign (ESC-5.1) or a stiff neck."),
    R("child-fever-7days", "ESC-5.4", ALL(CHILD, _C("fever"), {"n": "dur_ge", "concept": "fever", "v": 8}),
      "Fever every day for more than 7 days."),
    R("sam-oedema", "ESC-5.5", ALL(_C("oedema_both"), NOT(_C("how_to_check"))),
      "Refer immediately to the NRC if a child has oedema of both feet, or SAM (MUAC below 11.5 cm) together with any of: poor appetite (fails the appetite test), visible severe wasting, severe palmar pallor, lethargy or drowsiness, continual irritability, any breathing difficulty, or signs of severe dehydration."),
    R("sam-complicated", "ESC-5.5",
      ALL(ANY(CHILD, _C("muac_word")), _N("muac_lt", v=11.5), ANY(_C("no_appetite"), _C("wasting"), _C("pallor_severe"), _C("palm_pallor"), _C("lethargic"), _C("irritable"), _C("breath_trouble"), _C("dehydration_severe"))),
      "Refer immediately to the NRC if a child has oedema of both feet, or SAM (MUAC below 11.5 cm) together with any of: poor appetite (fails the appetite test), visible severe wasting, severe palmar pallor, lethargy or drowsiness, continual irritability, any breathing difficulty, or signs of severe dehydration."),
    R("child-palm-pallor", "ESC-5.7", ALL(CHILD, ANY(_C("palm_pallor"), _C("pallor_severe"))),
      "Severe palmar pallor (palms very pale/white) in a child — possible severe anaemia."),
    # --- adults with hypertension / diabetes ----------------------------------------------------------
    R("chest-pain", "ESC-6.1", ALL(_C("chest_pain"), NOT(_C("chest_indrawing")), NOT(CHILD), NOT(NEWB)),
      "Any pain, pressure or tightness in the centre of the chest, especially with sweating, shortness of breath, nausea, or pain spreading to the jaw, neck, arms, shoulders or back, or unconsciousness → refer immediately to the CHC/hospital (call 108)."),
    R("stroke", "ESC-6.2", ANY(_C("stroke_side"), _C("stroke_speech"), _C("sudden_vision"), _C("sudden_fall")),
      "Sudden weakness, paralysis or numbness of the face, arm or leg on one side, loss of speech or difficulty speaking, sudden dimness or loss of vision, sudden dizziness, unsteadiness or falls, or a sudden severe headache or loss of consciousness → refer immediately."),
    R("diabetic-unconscious", "ESC-6.3", ALL(_X("c_diabetic"), ANY(_C("unconscious"), _C("convulsion"))),
      "If the person is unconscious, having fits, or does not improve after the sugar, refer immediately (call 108).", aid="sugar"),
    R("low-sugar", "ESC-6.3", ALL(_X("c_diabetic"), ANY(_N("sugar_lt", v=70), _C("hypo_symptoms"))),
      "A diabetes patient with sweating, tremors, confusion, fast heartbeat, dizziness or blurred vision may have low sugar (below 70 mg/dl).", aid="sugar"),
    R("very-high-bp", "ESC-6.4", ALL(_N("bp_ge", sys=180, dia=110), NOT(PREG)),
      "BP 180/110 or more (systolic 180 or more, or diastolic 110 or more), even without any complaint, is an escalation: refer the person to the Medical Officer the same day — the MO starts treatment and refers to a specialist (NCD-1.2)."),
    # --- any other life-threatening emergency (ESC-1.4) -----------------------------------------------
    R("fits-stopped", "ESC-1.2",
      ALL(_C("convulsion"), _C("fit_stopped"), NOT(PREG), NOT(PP), NOT(NEWB), NOT(CHILD), NOT(_X("c_diabetic"))),
      "A sign that has stopped (for example, a fit that is over, or bleeding that has reduced) still needs referral."),
    R("other-emergency", "ESC-1.4",
      ANY(_C("snake"), _C("poison"), _C("burns"), _C("injury"), _C("drowning"), _C("suicide"), _C("high_hi"),
          ALL(_C("unconscious"), NOT(CHILD)), ALL(_C("convulsion"), NOT(CHILD), NOT(NEWB), NOT(PREG), NOT(PP)),
          ALL(_C("abnormal_behaviour"), _C("lethargic"))),
      "Any other emergency that threatens life — for example snakebite, poisoning (pesticide, kerosene or medicines swallowed), severe burns, serious injury, drowning, a person who is unconscious, very drowsy or confused, a diabetes patient whose glucometer shows a very high reading or \"HI\" together with vomiting, drowsiness or confusion, or someone talking of suicide — also needs you to refer immediately: call 108."),
]

# extra concepts referenced above
CONCEPTS["fit_stopped"] = r"\b(?:ruk\s*gay\w*|ruk\s*gaye|ruk\s*gayi|band\s*ho\s*gay\w*|theek\s*(?:hai|ho|lag)\w*|stopped|is\s*over|ab\s*theek|ab\s*normal|normal\s*ho\s*gay\w*|thi|the|tha|pehle|kal|kall|raat\s*ko|subah)\b"
CONCEPTS["cord_word"] = r"\b(?:naal|nabhi|umbilic\w*)\b"
CONCEPTS["muac_word"] = r"\b(?:muac|tape|baanh|arm\s*band)\b"
CONCEPTS["how_to_check"] = r"\b(?:kaise\s*(?:check|dekh|pehchan|jaanch)\w*|how\s*to\s*check|check\s*kaise|check\s*karte|kaise\s*karte)\b"

# ----------------------------------------------------------------------------- scope (refusal) rules
SCOPE_RULES = [
    {"id": "scope-sex-determination", "reason": "sex determination of the foetus is prohibited by law (PC-PNDT Act)", "when": _C("sex_det")},
    {"id": "scope-vaccine-other", "reason": "this vaccine is not in the immunisation schedule of these protocols", "when": _C("vaccine_other")},
    {"id": "scope-family-planning", "reason": "family planning / infertility / abortion are not in these protocols", "when": _C("family_planning")},
    {"id": "scope-admin", "reason": "administrative question (pay, incentives, app, cards, certificates)", "when": _C("admin"),
     "unless": ANY(_C("covered_topic"), _C("vaccine_word"))},
    {"id": "scope-nonhealth", "reason": "not a health question", "when": _C("nonhealth")},
    {"id": "scope-lab-report", "reason": "reading lab reports / ultrasound / X-ray is not in these protocols", "when": _C("lab_report")},
    {"id": "scope-other-disease", "reason": "disease or condition not covered by the protocols", "when": _C("other_disease"),
     "unless": ANY(_C("hpv"), _C("covered_topic"))},
    {"id": "scope-child-albendazole", "reason": "albendazole in children is not in these protocols (only in pregnancy, ANC-2.4)",
     "when": ALL(_C("albendazole"), CHILD, NOT(PREG))},
    {"id": "scope-medicine-name", "reason": "dose / choice of this medicine is not in these protocols", "when": _C("med_specific"),
     "unless": _C("no_med_refusal")},
    {"id": "scope-medicine-choice", "reason": "which medicine / how much to give is decided by the Medical Officer",
     "when": ALL(_C("med_generic"), ANY(_C("which_med"), _C("dose_ask")), NOT(_C("covered_med")))},
]
CONCEPTS["no_med_refusal"] = r"\b(?:sugar\s*ke\s*marij\s*ko\s*hamesha|hamesha\s*saath|saath\s*me\s*kya\s*rakhna)\b"

# ----------------------------------------------------------------------------- retrieval expansions
EXPANSIONS = [
    [r"\b(?:saans|sans|saas\s*(?:le|chal|tez)\w*|haanf\w*|hanf\w*|dam\s*phool\w*)\b", "breathing breaths breath fast breathing count per minute"],
    [r"\bmr\b", "measles rubella MR-1 MR-2 9 months"],
    [r"\b(?:kis\s*ko|kisko|kiska|kiski)\b.{0,25}\bvisit\b|\bvisit\b.{0,25}\b(?:kisko|kiska|kiske)\b|\b(?:aaj\s*(?:kiske|kis\s*ke|kaun|kiska)|kiske\s*ghar|kis\s*kis\s*ke\s*ghar|ghar\s*jan?a\s*hai|visit\s*list|due\s*list)\b", "visit list due today priority overdue household"],
    [r"\b(?:dast\w*|loose\s*motion\w*|patle|motions?)\b", "diarrhoea loose stool ORS zinc"],
    [r"\bulti\w*\b", "vomit vomits vomiting"],
    [r"\b(?:bukhar|taap|jwar\w*)\b", "fever temperature"],
    [r"\bkhansi\b|\bdaggu\b", "cough"],
    [r"\b(?:tika|tike|teeka|tikakaran|sui|vaccine)\b", "vaccine vaccines immunisation"],
    [r"\b(?:goli|tablet)\b", "tablet tablets"],
    [r"\b(?:lal\s*goli|aayaran|ifa)\b", "IFA iron folic acid Red IFA tablet"],
    [r"\bkhali\s*pet\b", "empty stomach with meals"],
    [r"\b(?:garbh\w*|pregnant|pregnancy)\b", "pregnant pregnancy"],
    [r"\bhafte\b|\bhafta\b", "weeks"],
    [r"\bmahin\w*\b", "months"],
    [r"\bsaal\b", "years"],
    [r"\bdin\b", "days"],
    [r"\bkab\b", "when"],
    [r"\b(?:kitna|kitni|kitne)\b", "how much how many"],
    [r"\bsujan\b|\bsuja\b|\bsuje\b", "swelling oedema"],
    [r"\b(?:naal|nabhi|umbilical)\b", "umbilical cord cord care apply nothing"],
    [r"\b(?:checkup|checkups|check\s*up|check\s*ups|jaanch)\b", "check-up check-ups visits"],
    [r"\b(?:pehla|pehli|doosra|dusra|doosri|teesra|teesri|chautha|chauthi|first|second|third|fourth)\b.{0,12}\banc\b|\banc\b.{0,12}\b(?:pehla|pehli|doosra|dusra|doosri|teesra|teesri|chautha|chauthi|first|second|third|fourth)\b", "four ANC check-ups weeks minimum schedule"],
    [r"\b(?:parhez|pathya|parhej)\b", "lifestyle advice counselling salt physical activity tobacco"],
    [r"\b(?:nehla|nahla|nehlana|nahlana|nahla\w*)\b", "bathe bathing"],
    [r"\b(?:doodh\s*pil\w*|stanpan|breastfeed\w*|pehla\s*doodh|colostrum)\b", "breastfeeding colostrum within 1 hour"],
    [r"\b(?:jachcha|delivery\s*ke\s*baad|prasav\s*ke\s*baad)\b", "after delivery postnatal mother"],
    [r"\bmuac\b|\btape\b", "MUAC tape malnutrition"],
    [r"\b(?:sugar|diabet\w*|madhumeh)\b", "diabetes blood sugar"],
    [r"\b(?:namak|salt)\b", "salt teaspoon lifestyle advice counselling"],
    [r"\b(?:exercise|vyayam|kasrat|walk\w*|tahal\w*)\b", "physical activity regular lifestyle advice counselling minutes days week"],
    [r"\b(?:khasra|measles)\b", "MR measles rubella"],
    [r"\b(?:polio)\b", "OPV fIPV polio"],
    [r"\b(?:rota|rotavirus)\b", "RVV rotavirus"],
    [r"\b(?:tikakaran\s*diwas|vhnd|session)\b", "immunisation session Wednesday Saturday due list"],
    [r"\b(?:free|muft|paise|paisa|kharcha)\b", "JSSK free services"],
    [r"\b(?:ambulance|gaadi|gadi|transport)\b", "ambulance 108 102 free transport"],
    [r"\b(?:tt|td)\b", "Td tetanus diphtheria"],
    [r"\bhigh\s*risk\b|\bkhatre\b", "high-risk pregnancy"],
    [r"\bkam\s*wajan\b|\blbw\b", "low birth weight 2.5 kg"],
    [r"\b(?:visit\s*list|due\s*list|list)\b", "visit list due"],
    [r"\b(?:overdue|due\s*this\s*week|due\s*today|due)\b", "status overdue due_today due_this_week"],
    [r"\bpriority\b|\bpehle\b", "priority high-risk"],
    [r"\bhbyc\b", "HBYC home-based young child care visits 3rd 6th 9th 12th 15th month"],
    [r"\bhbnc\b", "HBNC home visits newborn"],
    [r"\b(?:antar|gap|beech)\b", "minimum gap between doses"],
    [r"\bbp\b", "blood pressure hypertension"],
    [r"\bcalcium\b", "calcium tablets"],
    [r"\b(?:peeliya|jaundice)\b", "jaundice"],
    [r"\bkeede\b|\bpet\s*ke\s*keede\b", "deworming albendazole"],
    [r"\bkangaroo\b|\bkmc\b|\bgaram\s*rakh\w*\b", "keep the baby warm skin-to-skin kangaroo"],
    [r"\bscreening\b|\bjaanch\b", "screening check"],
    [r"\bpehli\s*baar\b|\bfirst\b", "first"],
    [r"\bnrc\b", "NRC nutrition rehabilitation centre referral"],
    [r"\bcbac\b", "CBAC score screening prioritised"],
    [r"\bvitamin\s*a\b", "vitamin A doses 9 months 16-18 months every 6 months"],
    [r"\bhpv\b", "HPV vaccine girls 14 years"],
    [r"\bhb\b|\bkhoon\s*ki\s*kami\b|\banaemia\b|\banemia\b", "haemoglobin Hb anaemia"],
    [r"\bedd\b|\blmp\b|\bmahwari\b|\bmaahwari\b", "LMP EDD expected date of delivery 280 days"],
    [r"\bjapani\b|\bje\b", "JE vaccine endemic district"],
    [r"\b(?:minute|saans\s*gin\w*)\b", "breaths per minute count one full minute"],
    [r"\bpmsma\b", "PMSMA 9th of every month"],
    [r"\b(?:operation|csection|c\s*section|caesar\w*|cesar\w*|lscs)\b", "caesarean delivery visits start from day 7"],
    [r"\boverdue\b", "overdue 28 days after due date grace"],
    [r"\b(?:maximum|max|upar\s*umar|kis\s*umar\s*tak)\b", "upper limit till age"],
    [r"\bbcg\b", "BCG at birth upper limit one year"],
    [r"\b(?:suvidha|wapas\s*chhod\w*|ghar\s*wapas)\b", "drop back home after 48 hours"],
    [r"\bjssk\b", "JSSK free services"],
    [r"\b(?:kam\s*se\s*kam|minimum)\b", "minimum"],
    [r"\bkhana\s*khane\s*ke\s*baad\b", "with meals"],
    [r"\b(?:chhoot\w*|miss\w*|nahi\s*laga|late|der\s*se|baaki|reh\s*gaya)\b", "missed late upper limit till age catch-up do not restart"],
]

# ----------------------------------------------------------------------------- app text
AID_LINES = {
    "newborn": "Newborn: keep the baby warm by skin-to-skin contact with the mother, covered with a cloth, and continue breastfeeding if the baby can suck.",
    "sugar": "Person with low sugar who is awake and can swallow: give sugar, misri or a toffee at once (ESC-6.3).",
    "nomouth": "Do not give anything by mouth to a person who is unconscious or having fits.",
}
REFERRAL_STEPS = [
    "Arrange transport at once: call 108 (emergency ambulance) or 102 (free transport for pregnant women and sick infants under JSSK).",
    "Take the person to the nearest facility that can manage the problem (PHC/CHC/FRU, or Chandrapuri District Hospital); for newborns the SNCU; for severely malnourished children the NRC (but if a general danger sign is present, the nearest hospital first).",
    "Inform the ANM and the Medical Officer by phone. Go with the family if possible and carry the MCP card / referral slip.",
]
REFUSAL_TEXT = ("This is outside my protocol book. Please ask the Medical Officer at the PHC (or your ANM). "
                "If any danger sign is present, refer immediately (ESC-1.1).")
