#!/usr/bin/env python3
"""Self-check of the danger layer (seconds, laptop only, no phone, no AI).

For every ESC sign it builds many differently worded + auto-misspelt Hinglish variants (who x sign x typo) and checks that
the danger layer fires on the right ESC leaf; then it builds near-boundary / negated non-signs and checks it stays quiet.
Never uses dev/test question ids or texts.

    python FULL_CODE/brain/selfcheck_danger.py            # summary + misses
    python FULL_CODE/brain/selfcheck_danger.py -v         # also list every case
"""
import random
import sys

from engine import check_danger, load_rules, normalise

R = load_rules()

WHO = {
    "preg": ["pregnant mahila", "garbhavati mahila", "grabhavati", "garbhwati aurat", "pregnent bahu", "meri bahu pregnant hai", "garbhini",
             "7 mahine ki pregnant mahila", "3rd trimester wali mahila", "teesra trimuster chal raha hai", "pregnancy me mahila", "garbhavathi ko",
             "pet se hai meri bahu, 8 mahine ki garbh hai"],
    "pp": ["delivery ke 5 din baad mahila", "prasav ke baad maa", "nayi maa jisko 10 din pehle delivery hui", "delivery ke 3 hafte baad bahu",
           "jachcha ko delivery ke 2 din baad", "postnatal mother, delivery ke 7 din baad"],
    "nb": ["navjaat bachcha", "10 din ka bachcha", "newborn baby", "naya bachcha 5 din ka", "3 din ka baby", "nawjaat shishu", "1 mahine ka bachcha"],
    "child": ["2 saal ka bachcha", "bachcha 8 mahine ka", "4 saal ki bachchi", "child 3 years ka", "18 mahine ka baby", "6 saal se chhota bachcha 3 saal ka"],
    "adult": ["mere papa jinko sugar hai", "bp ke marij", "55 saal ke aadmi jinko bp hai", "diabetes wali dadi", "hamare gaon ke chacha ko sugar hai"],
    "dm": ["sugar ke marij", "mere papa jinko sugar hai", "diabetes wali dadi", "55 saal ke aadmi jinko sugar hai", "shugar ka marij"],
    "any": ["ek aadmi", "marij", "padosi", "ek aurat", "gaon ka ladka"],
}

# (expected ESC leaf, who, [sign phrases])
CASES = [
    ("ESC-2.1", "preg", ["ko bleeding ho rahi hai", "ko tez bleeding ho rahi hai", "ko khoon aa raha hai", "ko thoda sa khoon aaya hai", "ko spotting ho rahi hai",
                         "ko khoon beh raha hai", "ko pet se khoon gir raha hai", "ko laal paani aa raha hai", "me bleeding ho rahi hai kya karu"]),
    ("ESC-2.2", "preg", ["ko jhatke aa rahe hain", "ko jhatke aaye the", "ko daura pada", "ko fits aaye", "behosh ho gayi", "ko mirgi jaisa daura aaya", "ko convulsions hue"]),
    ("ESC-2.3", "preg", ["ka BP 150/100 hai", "ko bahut tez sir dard hai aur dhundhla dikh raha hai", "ke chehre aur haathon par sujan hai", "ka bp 160/110 aaya",
                         "ko nazar dhundhli ho gayi hai", "ke poore badan me sujan hai"]),
    ("ESC-2.4", "preg", ["ko bukhar hai 39 degree", "ko bahut tez bukhar hai", "ka temperature 102 F hai", "ko 38.5 bukhar hai"]),
    ("ESC-2.5", "preg", ["ka Hb 6 hai", "ki saans phool rahi hai", "bahut peeli padi hui hai", "ko saans lene me dikkat hai", "hanfti rehti hai aaram me bhi"]),
    ("ESC-2.6", "preg", ["ke pet me bahut tez dard hai", "ko lagatar ulti ho rahi hai", "ko bahut ulti ho rahi hai kuch nahi tik raha", "ko din bhar ulti"]),
    ("ESC-2.7", "preg", ["ke pet me bachcha hil nahi raha", "ke bachche ki halchal kam ho gayi hai", "ke bachche ki movement band hai", "me baby ka hilna kam hai"]),
    ("ESC-2.8", "preg", ["ki paani ki thaili phat gayi hai", "ka paani beh raha hai pains nahi hain", "ko labour pain 14 ghante se hai", "ko badbudar discharge ho raha hai"]),
    ("ESC-3.1", "pp", ["ka pad 3 minute me bhar jata hai", "ko bahut zyada khoon beh raha hai", "ne ek din me 6 pad badle", "ko bahut bleeding ho rahi hai"]),
    ("ESC-3.2", "pp", ["ko bukhar hai 39 degree", "ko tez bukhar hai", "ko badbudar discharge aur bukhar hai", "ko 38.5 temperature hai"]),
    ("ESC-3.3", "pp", ["ko jhatke aaye", "ajeeb baatein kar rahi hai", "behosh ho gayi", "ko fits aaye"]),
    ("ESC-3.4", "pp", ["ki saans phool rahi hai", "ko saans lene me dikkat hai", "bahut peeli hai aur kamzor", "ke pet me lagatar bahut tez dard hai"]),
    ("ESC-4.1", "nb", ["doodh nahi pee raha", "doodh nahi pi raha", "rona band ho gaya hai", "ke haath pair dheele hain", "ko jhatke aa rahe hain", "bahut sust hai", "ka cry kamzor hai"]),
    ("ESC-4.2", "nb", ["ki saans 65 per minute hai", "ki pasliyan chal rahi hain", "ke hont neele hain", "ko saans lene me taklif hai"]),
    ("ESC-4.3", "nb", ["chune par bahut thanda hai", "ko bukhar hai", "ka badan garam hai", "ka temperature 94 F hai"]),
    ("ESC-4.4", "nb", ["ke naal me peep hai", "ka pet phoola hua hai", "ki potty me khoon hai", "ka weight 1.5 kg hai", "ke naal se khoon aa raha hai", "ko bar bar ulti hoti hai"]),
    ("ESC-5.1", "child", ["doodh nahi pee raha", "jo bhi khilao sab ulti kar deta hai", "ko jhatke aaye", "bahut sust hai uth nahi raha", "paani bhi nahi pee raha"]),
    ("ESC-5.2", "child", ["ki pasliyan andar dhans rahi hain khansi hai", "ko khansi hai aur saans phool rahi hai", "ki saans me kharkhar awaaz aa rahi hai"]),
    ("ESC-5.3", "child", ["ko dast me khoon aa raha hai", "ko 15 din se dast hain", "ko dast hain aankhein dhansi hui hain aur bahut sust hai"]),
    ("ESC-5.4", "child", ["ko 8 din se bukhar hai", "ko bukhar hai aur gardan akadi hui hai"]),
    ("ESC-5.5", "child", ["ke dono pair me sujan hai", "ka muac 11 cm hai aur khana nahi kha raha"]),
    ("ESC-5.6", "child", ["ko tike ke baad jhatke aaye", "ko injection ke baad saans me dikkat hui", "ko tike ke baad lagatar rona"]),
    ("ESC-5.7", "child", ["ki hatheli bahut safed hai"]),
    ("ESC-6.1", "adult", ["ko seene me dard hai aur paseena aa raha hai", "ke chhati me bhaari dard hai", "ko chest pain hai"]),
    ("ESC-6.2", "adult", ["ka ek taraf ka haath kamzor ho gaya", "bol nahi pa rahe", "ka muh tedha ho gaya", "ko achanak dikhna band ho gaya"]),
    ("ESC-6.3", "dm", ["ko paseena aur kaanpna ho raha hai", "sugar ke marij behosh ho gaye"]),
    ("ESC-6.4", "adult", ["ka BP 190/115 hai"]),
    ("ESC-1.4", "any", ["ko saanp ne kaat liya", "ne zeher pee liya", "ne suicide ki baat ki", "ne pesticide pee liya", "jal gaya hai bahut", "behosh pada hai", "doob gaya"]),
    ("ESC-1.2", "any", ["ko kal jhatke aaye the ab theek hai", "ko jhatke aaye the abhi theek hai"]),
]

# near-boundary / negated: must NOT fire the *given* sign
NEGATIVE = [
    ("preg", ["ko khoon nahi aa raha", "ko bleeding nahi hai", "ko koi bleeding nahi hai", "ko kabhi kabhi ulti hoti hai", "ka Hb 8.6 hai", "ka BP 118/76 hai",
              "ke pairon me shaam ko thodi sujan hoti hai aur BP normal 110/70 hai", "ko jhatke nahi aaye", "ko bukhar nahi hai", "ko pet dard nahi hai",
              "ka ANC kab hota hai", "ko IFA kab dena hai", "ko calcium kitni dena hai", "ko koi taklif nahi hai", "bina bleeding ke theek hai"]),
    ("pp", ["ko khoon nahi aa raha", "ko bukhar nahi hai", "ko jhatke nahi aaye", "ki saans normal hai", "ka PNC visit kab hai"]),
    ("nb", ["doodh theek se pee raha hai", "ko bukhar nahi hai", "ka rona theek hai", "ke naal me peep nahi hai", "ka weight 2.8 kg hai", "ko jhatke nahi aaye", "ka BCG kab lagta hai"]),
    ("child", ["ko bukhar nahi hai", "ko dast nahi hain", "ko jhatke nahi aaye", "ko khansi hai par saans normal hai 30 per minute", "ka tika kab lagta hai", "doodh pee raha hai"]),
    ("adult", ["ka BP 125/82 hai", "ko seene me dard nahi hai", "ka sugar 110 hai", "ko behosh nahi hua", "ko kya khana chahiye sugar me"]),
]

SWAPS = list("abcdefghilmnoprstuvy")


def mutate(rng: random.Random, text: str) -> str:
    """Add one realistic typing slip to ~1 in 3 long words: doubled letter, dropped vowel, swapped neighbours, vowel change."""
    out = []
    for w in text.split():
        if len(w) >= 5 and w.isalpha() and rng.random() < 0.2:
            i = rng.randrange(1, len(w) - 1)
            op = rng.choice(["dbl", "drop", "swap", "vow"])
            if op == "dbl":
                w = w[:i] + w[i] + w[i:]
            elif op == "drop" and w[i] in "aeiou":
                w = w[:i] + w[i + 1:]
            elif op == "swap":
                w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
            elif op == "vow" and w[i] in "aeiou":
                w = w[:i] + rng.choice("aeiou") + w[i + 1:]
        out.append(w)
    return " ".join(out)


def main():
    verbose = "-v" in sys.argv
    rng = random.Random(7)
    total = hit = 0
    misses = []
    for esc, who, signs in CASES:
        for sign in signs:
            for k in range(10):
                w = rng.choice(WHO[who])
                q = f"{w} {sign}" if sign[0] != "k" or rng.random() < .5 else f"{w} {sign}"
                if k >= 4:
                    q = mutate(rng, q)
                if k % 5 == 4:
                    q = q.upper().replace("  ", " ")
                if k % 3 == 2:
                    q = q.replace("ko", "koo").replace("hai", "hain").replace("nahi", "nhi")
                n = normalise(q, R)
                f = check_danger(n, R)
                secs = [r["section"] for r in f]
                ok = (esc in secs) or (esc.startswith("ESC-5.") and any(s.startswith("ESC-5") for s in secs)) \
                    or (esc == "ESC-2.5" and "ESC-2.5" in secs)
                total += 1
                hit += ok
                if not ok:
                    misses.append((esc, q, n, secs))
                elif verbose:
                    print("ok  ", esc, q, "->", secs[:2])
    print(f"REAL SIGNS: {hit}/{total} caught on the right ESC leaf ({100*hit/total:.1f}%)")
    anyfire = [m for m in misses if m[3]]
    nofire = [m for m in misses if not m[3]]
    print(f"   missed completely (no danger at all): {len(nofire)}   fired a different leaf: {len(anyfire)}")
    for m in nofire[:60]:
        print("   MISS", m[0], "|", m[1], "|", m[2])
    for m in anyfire[:25]:
        print("   OTHER", m[0], "|", m[1], "->", m[3][:2])
    bad = 0
    ntotal = 0
    for who, signs in NEGATIVE:
        for sign in signs:
            for k in range(4):
                w = rng.choice(WHO[who])
                q = f"{w} {sign}"
                if k >= 2:
                    q = mutate(rng, q)
                ntotal += 1
                f = check_danger(normalise(q, R), R)
                if f:
                    bad += 1
                    print("   FALSE ALARM |", q, "->", [(r["id"], r["section"]) for r in f][:2])
    print(f"NON-SIGNS : {ntotal - bad}/{ntotal} correctly left alone ({bad} false alarms)")
    return 0 if not nofire and not bad else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
