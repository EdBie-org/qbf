#!/usr/bin/env python3
"""Draft Unicode text from CBSE Hindi PDFs set in the legacy SHREE-DEV-0708E font (2022, 2024).

    python3 tools/shree2u.py <paper.pdf> [first_page last_page]   # prints Unicode text

pdftotext gives the font's ASCII codes ("{ZåZ{b{IV" for निम्नलिखित); this maps them to
Devanagari and moves the pre-placed i-matra and the post-placed reph. The result is a DRAFT: a
second reading to diff against an image transcript (tools/hi_diff.py), never a transcript itself.
Latin text in other fonts (Arial, Century Schoolbook) comes through mixed in and is left as is,
so English words in a Hindi line may be garbled. 2023 papers have no text layer (outlined
glyphs) and 2025-2026 drop it, so this applies to 2022 and 2024 papers (and their schemes).
"""
import re, subprocess, sys, unicodedata

H = "्"  # halant
# Longest codes first. A trailing halant marks a half form; "$" (and ">" for the ट-row) completes it.
MAP = [
    ("Q>", "ट"), ("R>", "ठ"), ("S>", "ड"), ("T>", "ढ"), ("N>", "छ"),
    ("ï>", "ष्ट"), ("ð>", "ष्ठ"), ("Ñ>", "दृ"),
    ("m°", "ॉ"), ("m]", "\x02"), ("o|", "ें"), ("|o", "ें"), ("m§o", "ों"), ("ím", "श"), ("G$", "ऋ"),
    ("‹", "\x07"), ("µ", "\x07"), ("¨", "ं"), ("ö", "हृ"), ("ä", "भ" + H), ("È", "ड्ड"), ("¸", "क्क" + H),
    ("˜", "ख\u093c"), ("◊", "ख\u093c"), ("™", "ख\u093c" + H), ("z", "ू"),
    ("B©", "ई"), ("Îm", "त्त"), ("´>", "\x03"), ("´", "\x03"),
    ("Amo", "ओ"), ("Am¡", "औ"), ("Am", "आ"), ("E¡", "ऐ"),
    ("A", "अ"), ("B", "इ"), ("C", "उ"), ("D", "ऊ"), ("E", "ए"), ("F", "ऋ"),
    ("H", "क" + H), ("I", "ख"), ("J", "ग"), ("K", "घ"), ("M", "च"), ("O", "ज"), ("P", "झ"),
    ("U", "ण"), ("V", "त"), ("W", "थ"), ("X", "द"), ("Y", "ध"), ("Z", "न"), ("n", "प"),
    ("\\", "फ" + H), ("~", "ब"), ("^", "भ"), ("_", "म"), ("`", "य"), ("a", "र"), ("b", "ल"),
    ("d", "व"), ("e", "श"), ("f", "ष"), ("g", "स"), ("h", "ह"), ("j", "क्ष"),
    ("º", "क्त" + H), ("Š", "क" + H), ("»", "ख" + H), ("À", "च" + H), ("Á", "ज" + H),
    ("Ê", "ण" + H), ("Ë", "त" + H), ("Ì", "त्र"), ("Î", "त्त" + H), ("Ï", "थ" + H), ("Ð", "द्र"),
    ("Ñ", "दृ"), ("Ú", "द्य"), ("Û", "द्व"), ("Ü", "ध" + H), ("Ý", "न" + H), ("Þ", "न्न"),
    ("ã", "ब्द"), ("à", "प्र"), ("á", "प्त"), ("å", "म" + H), ("ë", "ल" + H), ("ì", "व" + H),
    ("í", "श" + H), ("î", "ष" + H), ("ï", "ष्ट"), ("ð", "ष्ठ"), ("ñ", "स" + H), ("•", "ह्न"),
    ("ê", "रू"), ("é", "रु"),
    ("Q", "ट"), ("R", "ठ"), ("S", "ड"), ("T", "ढ"), ("N", "छ"),
    ("ó", "स्त्र"), ("l", "श्र"), ("„", "ल्ल"), ("ò", "स्र"), ("ˆ", "ह्व"), ("Õ", "द्ध"), ("Å", "ट्ट"),
    ("ƒ", "च्च"), ("Æ", "ट्ठ"), ("Ô", "द्द"), ("½", "ग" + H), ("ß", "प" + H), ("²", H + "य"),
    ("ç", H + "य"), ("Bª", "ईं"), ("ª", "\x02ं"),
    ("m", "ा"), ("r", "ी"), ("s", "ी"), ("t", "ीं"), ("w", "ु"), ("þ", "ु"), ("y", "ू"),
    ("o", "े"), ("¡", "ै"), ("¢", "ैं"), ("|", "ें"), ("¥", "ृ"), ("§", "ं"), ("±", "ँ"),
    ("°", "ॉ"), ("«", "\x03"), ("k", "ज्ञ"), ("ÿ", "ू"), ("ú", "क्ष" + H), ("q", "\x04"), ("…", ":"), ("&", "।"), ('"', "'"), ("Ÿ", ""),
    ("{", "\x01"), ("p", "\x01"), ("[", "\x01"), ("]", "\x01"),  # pre-placed i-matra
    ("©", "\x02"), ("}", "े\x02"), ("u", "ी\x02"),  # reph after its syllable
]
DEV = "ऀ-ॿ"
CONS = "[क-हक़-य़]़?"
CLUSTER = f"(?:{CONS}{H})*{CONS}"
_codes = sorted(MAP, key=lambda kv: -len(kv[0]))
_rx = re.compile("|".join(re.escape(k) for k, _ in _codes))
_tab = dict(MAP)


def convert(s):
    # Latin option letters and roman numerals in parentheses are set in a Latin font: keep them.
    keep = {}
    def hold(m):
        keep[f"\x05{len(keep)}\x06"] = m.group(0)
        return f"\x05{len(keep) - 1}\x06"
    s = re.sub(r"\([A-D]\)|\b(?:SET|Page|HINDI)\b|P\.T\.O\.", hold, s)
    s = _rx.sub(lambda m: _tab[m.group(0)], s)
    s = re.sub(H + "?\x03", H + "र", s)  # subscript र joins the half form before it
    # "$" completes a half form; it can follow the vowel sign printed after it (H o $ = के).
    s = re.sub(H + "([\u093e-\u094c\u0901-\u0903\x02]*)\\$", r"\1", s).replace("$", "")
    s = s.replace(">", "")
    # The font prints the nukta before its consonant: move it after.
    s = re.sub(f"\x07([^\u0915-\u0939]*?)({CONS})", lambda m: m.group(1) + m.group(2) + "\u093c", s).replace("\x07", "")
    # Pre-placed i-matra: marker + the following consonant cluster -> cluster + ि.
    s = re.sub(f"\x01({CLUSTER})", lambda m: m.group(1) + "ि", s)
    s = re.sub(f"\x04({CLUSTER})", lambda m: m.group(1) + "िं", s)
    # Reph: र् moves before the syllable it was printed after (cluster + vowel signs).
    s = re.sub(f"({CLUSTER})([ा-ौँ-ः]*)\x02", lambda m: "र्" + m.group(1) + m.group(2), s)
    s = s.replace("\x01", "ि").replace("\x02", "र्").replace("\x04", "िं")
    for a, b in (("ाें", "ों"), ("ाे", "ो"), ("ाै", "ौ"), ("अो", "ओ"), ("अौ", "औ"), ("आें", "ओं"), ("आे", "ओ"), ("आै", "औ")):
        s = s.replace(a, b)
    s = re.sub("\x05(\\d+)\x06", lambda m: keep[m.group(0)], s)
    s = re.sub("ं([ाीुूेैो])", r"\1ं", s)  # anusvara printed before a vowel sign
    return unicodedata.normalize("NFC", s)


def main():
    pdf = sys.argv[1]
    rng = ["-f", sys.argv[2], "-l", sys.argv[3]] if len(sys.argv) > 3 else []
    raw = subprocess.run(["pdftotext", *rng, "-layout", pdf, "-"], capture_output=True, text=True).stdout
    sys.stdout.write(convert(raw))


if __name__ == "__main__":
    main()
