"""Name converter: English letters <-> Hindi (Devanagari).

Hindi -> English reuses cards.devanagari_to_latin. English -> Hindi is
phonetic: a small dictionary of very common names gives exact spellings and
a rule-based pass handles everything else (approximate, and we say so).
"""

import re

from cards import devanagari_to_latin

_COMMON = {
    "aarav": "आरव", "aarohi": "आरोही", "aditya": "आदित्य", "aditi": "अदिति",
    "akash": "आकाश", "amit": "अमित", "ananya": "अनन्या", "anjali": "अंजलि",
    "ankit": "अंकित", "ansh": "अंश", "arjun": "अर्जुन", "arnav": "अर्नव",
    "aryan": "आर्यन", "ayush": "आयुष", "deepak": "दीपक", "dev": "देव",
    "devansh": "देवांश", "divya": "दिव्या", "ishaan": "ईशान", "ishita": "इशिता",
    "jaya": "जया", "kabir": "कबीर", "kajal": "काजल", "kamal": "कमल",
    "karan": "करण", "kavya": "काव्या", "krishna": "कृष्णा", "kunal": "कुणाल",
    "kumar": "कुमार", "lakshmi": "लक्ष्मी", "mahi": "माही", "manish": "मनीष",
    "meera": "मीरा", "mohit": "मोहित", "muskan": "मुस्कान", "naina": "नैना",
    "neha": "नेहा", "nikhil": "निखिल", "nisha": "निशा", "nitin": "नितिन",
    "pooja": "पूजा", "prachi": "प्राची", "pranav": "प्रणव", "priya": "प्रिया",
    "rahul": "राहुल", "raj": "राज", "rajesh": "राजेश", "rani": "रानी",
    "ravi": "रवि", "riya": "रिया", "rohan": "रोहन", "rohit": "रोहित",
    "sakshi": "साक्षी", "sanjay": "संजय", "sara": "सारा", "saurabh": "सौरभ",
    "shivam": "शिवम", "shreya": "श्रेया", "simran": "सिमरन", "singh": "सिंह",
    "sharma": "शर्मा", "verma": "वर्मा", "gupta": "गुप्ता", "yadav": "यादव",
    "sonam": "सोनम", "sonia": "सोनिया", "suman": "सुमन", "tanvi": "तन्वी",
    "tanya": "तान्या", "usha": "उषा", "vijay": "विजय", "vikas": "विकास",
    "vikram": "विक्रम", "vishal": "विशाल", "yash": "यश", "zoya": "ज़ोया",
    "aria": "आरिया", "luna": "लूना", "maya": "माया", "isha": "ईशा",
    "anaya": "अनाया", "diya": "दिया", "dhruv": "ध्रुव", "harsh": "हर्ष",
    "mayank": "मयंक", "payal": "पायल", "ritu": "रितु", "sneha": "स्नेहा",
}

_CONS = [
    ("ksh", "क्ष"), ("chh", "छ"), ("shh", "श"), ("gy", "ज्ञ"), ("kh", "ख"), ("gh", "घ"),
    ("ch", "च"), ("jh", "झ"), ("th", "थ"), ("dh", "ध"), ("ph", "फ"), ("bh", "भ"),
    ("sh", "श"), ("ng", "ंग"), ("k", "क"), ("g", "ग"), ("c", "क"), ("j", "ज"),
    ("t", "त"), ("d", "द"), ("n", "न"), ("p", "प"), ("f", "फ"), ("b", "ब"),
    ("m", "म"), ("y", "य"), ("r", "र"), ("l", "ल"), ("v", "व"), ("w", "व"),
    ("s", "स"), ("h", "ह"), ("z", "ज़"), ("q", "क"), ("x", "क्स"),
]
_VOWELS = [  # (roman, independent, matra)
    ("aa", "आ", "ा"), ("ai", "ऐ", "ै"), ("au", "औ", "ौ"), ("ee", "ई", "ी"),
    ("oo", "ऊ", "ू"), ("ou", "औ", "ौ"), ("ei", "ए", "े"), ("ea", "ी", "ी"),
    ("a", "अ", ""), ("i", "इ", "ि"), ("u", "उ", "ु"), ("e", "ए", "े"), ("o", "ओ", "ो"),
]


def _word_to_devanagari(word: str) -> str:
    word = word.lower()
    if word in _COMMON:
        return _COMMON[word]
    out = []
    i = 0
    pending_consonant = False  # last thing written was a bare consonant
    while i < len(word):
        rest = word[i:]
        vowel = next((v for v in _VOWELS if rest.startswith(v[0])), None)
        cons = next((c for c in _CONS if rest.startswith(c[0])), None)
        if cons and not (vowel and not pending_consonant and False):
            if pending_consonant:
                out.append("्")  # join two consonants: shr, pr, st...
            out.append(cons[1])
            pending_consonant = True
            i += len(cons[0])
        elif vowel:
            roman, independent, matra = vowel
            at_end = i + len(roman) == len(word)
            if pending_consonant:
                if roman == "a":
                    # a lone "a" after a consonant is a long aa unless it is just the schwa
                    out.append("ा" if (at_end or len(word) > 3) else "")
                else:
                    out.append(matra)
            else:
                out.append(independent if roman != "a" else "अ")
            pending_consonant = False
            i += len(roman)
        else:
            out.append(rest[0])
            pending_consonant = False
            i += 1
    return "".join(out)


def latin_to_devanagari(text: str) -> str:
    parts = re.split(r"(\s+)", text.strip())
    return "".join(
        part if not part.strip() else _word_to_devanagari(part) for part in parts
    )


def has_devanagari(text: str) -> bool:
    return any("ऀ" <= ch <= "ॿ" for ch in text)


def convert(text: str) -> tuple[str, str]:
    """Return (converted text, direction) where direction is 'hi->en' or 'en->hi'."""
    if has_devanagari(text):
        return devanagari_to_latin(text).title(), "hi->en"
    return latin_to_devanagari(text), "en->hi"
