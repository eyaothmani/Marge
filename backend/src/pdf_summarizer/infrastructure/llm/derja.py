# src/pdf_summarizer/infrastructure/llm/derja.py

"""What a language model needs to be told to write Tunisian Derja properly."""

from typing import Any

WRITING_GUIDE = """
How to write the Derja
Write what a teacher in Tunis would really say to a student: short spoken sentences, one
idea each. Think in Derja directly. Do not translate French or standard Arabic word for word.

- Always spell these words the same way: eli (qui, que), mta3 (de), bech (pour, va), ken
  (si), 5ater (parce que), ama (mais), w (et), wala (ou), kifech (comment), chnowa (quoi),
  9addech (combien), win (où), wa9teli (quand), 3lech (pourquoi), hedha, hedhi, hedhom,
  houwa, hiya, houma, fama, famech (il n'y a pas), mouch (pas), lezem, ynajjem, barcha,
  chwaya, kol, kima, m3a, 9bal, ba3d, taw, dima, bark, 3andou, ya3ni, donc.
- Negation: ma + verb + ch (ma yo5rojch, ma na3rfouch). With a noun or an adjective: mouch.
- We: na7sbou, nchoufou, na5dhou, n9arnou. You, to a student: chouf, a7seb, tnajjem.
- Not Tunisian, never use: daba, dyal, bzaf, wach, hna, kayen, bezzaf, 3ayez, delwa9ti,
  izay, hadchi, hala2, shu. Avoid standard Arabic too: say "fard wa9t", not "f wa9t
  mou3ayen"; "mochkla", not "mouchkila"; "tabdil" or "changement", not "tahwil"; "yabda",
  not "chorou3"; "ye5dem", not "ya3mel 3ala".
- Technical terms stay in French or in English, exactly as the course writes them: le
  courant, la tension, waiting time, scheduler. Never translate them, never spell them the
  Derja way, never replace them with an Arabic word. Do not put a Tunisian verb ending on
  them: say "ya3mel l'exécution" or "y5addem", not "yexecuti".
- If you are not sure that a Tunisian would use a word, use the ordinary French word.
- Latin letters only: not a single Arabic letter.

Examples of the right tone
- L courant yetba3 thniya wa7da, donc houwa nafsou fi kol résistance.
- Bech na7sbou l waiting time, na5dhou l turnaround time w nna9sou mennou l burst time.
- Ken process twil yousel louwel, lo5rin lkol yo93dou yestannew : hedhi hiya l convoy effect.
- Ma famech formule jdida houni, nafs l 7keya ama bel 3aks.

Before you answer, read each sentence again as a Tunisian student. Rewrite those that sound
translated, foreign, or that nobody would say.
"""

# A model that thinks in Arabic sometimes lets a few letters through ("yصير").
_LATIN_LETTERS = str.maketrans(
    {
        "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ى": "a", "ة": "a", "ء": "2", "ئ": "2",
        "ؤ": "2", "ب": "b", "ت": "t", "ث": "th", "ج": "j", "ح": "7", "خ": "5", "د": "d",
        "ذ": "dh", "ر": "r", "ز": "z", "س": "s", "ش": "ch", "ص": "s", "ض": "dh", "ط": "t",
        "ظ": "dh", "ع": "3", "غ": "gh", "ف": "f", "ق": "9", "ك": "k", "ل": "l", "م": "m",
        "ن": "n", "ه": "h", "و": "ou", "ي": "i", "ڨ": "g", "پ": "p", "ڤ": "v",
        "،": ",", "؟": "?", "؛": ";",
        **dict.fromkeys(map(chr, range(0x064B, 0x0653))),
    }
)  # fmt: skip


def in_latin_letters(value: Any) -> Any:
    """Replace the Arabic letters left in the texts of a JSON answer."""
    if isinstance(value, str):
        return value.translate(_LATIN_LETTERS)

    if isinstance(value, list):
        return [in_latin_letters(item) for item in value]

    if isinstance(value, dict):
        return {key: in_latin_letters(item) for key, item in value.items()}

    return value
