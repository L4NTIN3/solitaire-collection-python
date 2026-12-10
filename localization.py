import json
import os
import sys

DEFAULT_LANG = "en"


def _find_translations_file():
  """Etsii translations.json-tiedoston sekä lähdekoodi- että PyInstaller-ajossa."""
  candidates = [
      os.path.join(os.path.dirname(os.path.abspath(__file__)), "translations.json"),
  ]
  if getattr(sys, "frozen", False):
    exe_dir = os.path.dirname(sys.executable)
    candidates.insert(0, os.path.join(exe_dir, "translations.json"))
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
      candidates.insert(0, os.path.join(meipass, "translations.json"))

  for path in candidates:
    if os.path.exists(path):
      return path
  return candidates[0]


def load_translations():
  path = _find_translations_file()
  try:
    with open(path, "r", encoding="utf-8") as f:
      data = json.load(f)
    if isinstance(data, dict) and data:
      return data
  except Exception as e:
    print(f"Warning: Could not load translations.json ({e})")

  # Hätävaratekstit, jos JSON-tiedosto puuttuu
  return {
      "en": {
          "_name": "English",
          "app_title": "Solitaire Collection",
          "settings": "Settings",
          "language": "Language",
          "save": "Save & Close",
      }
  }


TRANSLATIONS = load_translations()
LANGUAGES = [
    (code, info.get("_name", code)) for code, info in TRANSLATIONS.items()
]

# Persian (Farsi) -kirjainmuotojen taulukko (Isolated, Initial, Medial, Final)
_FARSI_FORMS = {
    "آ": ("\uFE81", "\uFE81", "\uFE82", "\uFE82"),
    "ا": ("\uFE8D", "\uFE8D", "\uFE8E", "\uFE8E"),
    "أ": ("\uFE83", "\uFE83", "\uFE84", "\uFE84"),
    "إ": ("\uFE87", "\uFE87", "\uFE88", "\uFE88"),
    "ئ": ("\uFE89", "\uFE8B", "\uFE8C", "\uFE8A"),
    "ب": ("\uFE8F", "\uFE91", "\uFE92", "\uFE90"),
    "پ": ("\uFB56", "\uFB58", "\uFB59", "\uFB57"),
    "ت": ("\uFE95", "\uFE97", "\uFE98", "\uFE96"),
    "ث": ("\uFE99", "\uFE9B", "\uFE9C", "\uFE9A"),
    "ج": ("\uFE9D", "\uFE9F", "\uFEA0", "\uFE9E"),
    "چ": ("\uFB7A", "\uFB7C", "\uFB7D", "\uFB7B"),
    "ح": ("\uFEA1", "\uFEA3", "\uFEA4", "\uFEA2"),
    "خ": ("\uFEA5", "\uFEA7", "\uFEA8", "\uFEA6"),
    "د": ("\uFEA9", "\uFEA9", "\uFEAA", "\uFEAA"),
    "ذ": ("\uFEAB", "\uFEAB", "\uFEAC", "\uFEAC"),
    "ر": ("\uFEAD", "\uFEAD", "\uFEAE", "\uFEAE"),
    "ز": ("\uFEAF", "\uFEAF", "\uFEB0", "\uFEB0"),
    "ژ": ("\uFB8A", "\uFB8A", "\uFB8B", "\uFB8B"),
    "س": ("\uFEB1", "\uFEB3", "\uFEB4", "\uFEB2"),
    "ش": ("\uFEB5", "\uFEB7", "\uFEB8", "\uFEB6"),
    "ص": ("\uFEB9", "\uFEBB", "\uFEBC", "\uFEBA"),
    "ض": ("\uFEBD", "\uFEBF", "\uFEC0", "\uFEBE"),
    "ط": ("\uFEC1", "\uFEC3", "\uFEC4", "\uFEC2"),
    "ظ": ("\uFEC5", "\uFEC7", "\uFEC8", "\uFEC6"),
    "ع": ("\uFEC9", "\uFECB", "\uFECC", "\uFECA"),
    "غ": ("\uFECD", "\uFECF", "\uFED0", "\uFECE"),
    "ف": ("\uFED1", "\uFED3", "\uFED4", "\uFED2"),
    "ق": ("\uFED5", "\uFED7", "\uFED8", "\uFED6"),
    "ک": ("\uFB8E", "\uFB90", "\uFB91", "\uFB8F"),
    "ك": ("\uFED9", "\uFEDB", "\uFEDC", "\uFEDA"),
    "گ": ("\uFB92", "\uFB94", "\uFB95", "\uFB93"),
    "ل": ("\uFEDD", "\uFEDF", "\uFEE0", "\uFEDE"),
    "م": ("\uFEE1", "\uFEE3", "\uFEE4", "\uFEE2"),
    "ن": ("\uFEE5", "\uFEE7", "\uFEE8", "\uFEE6"),
    "و": ("\uFEED", "\uFEED", "\uFEEE", "\uFEEE"),
    "ؤ": ("\uFE85", "\uFE85", "\uFE86", "\uFE86"),
    "ه": ("\uFEE9", "\uFEEB", "\uFEEC", "\uFEEA"),
    "ی": ("\uFBFC", "\uFBFE", "\uFBFF", "\uFBFD"),
    "ي": ("\uFEF1", "\uFEF3", "\uFEF4", "\uFEF2"),
    "ة": ("\uFE93", "\uFE93", "\uFE94", "\uFE94"),
}

_NON_CONNECTING_NEXT = {
    "آ", "ا", "أ", "إ", "د", "ذ", "ر", "ز", "ژ", "و", "ؤ", "ة"
}


def shape_farsi_rtl(text):
  """Yhdistää arabialaisen/persialaisen kirjaimiston kirjaimet ja kääntää RTL-suunnan."""
  if not any("\u0600" <= ch <= "\u06FF" for ch in text):
    return text

  result = []
  n = len(text)
  for i, ch in enumerate(text):
    if ch not in _FARSI_FORMS:
      result.append(ch)
      continue

    prev_ch = text[i - 1] if i > 0 else ""
    next_ch = text[i + 1] if i < n - 1 else ""

    connect_prev = (
        prev_ch in _FARSI_FORMS and prev_ch not in _NON_CONNECTING_NEXT
    )
    connect_next = next_ch in _FARSI_FORMS

    forms = _FARSI_FORMS[ch]
    if connect_prev and connect_next:
      result.append(forms[2])
    elif connect_prev and not connect_next:
      result.append(forms[3])
    elif not connect_prev and connect_next:
      result.append(forms[1])
    else:
      result.append(forms[0])

  shaped = "".join(result)
  tokens = shaped.split(" ")
  reversed_tokens = []
  for tok in reversed(tokens):
    if any("\u0600" <= c <= "\u06FF" or "\uFB50" <= c <= "\uFEFF" for c in tok):
      reversed_tokens.append(tok[::-1])
    else:
      reversed_tokens.append(tok)
  return " ".join(reversed_tokens)


class Translator:

  def __init__(self, lang=DEFAULT_LANG):
    self.lang = lang if lang in TRANSLATIONS else DEFAULT_LANG

  def set_language(self, lang):
    if lang in TRANSLATIONS:
      self.lang = lang

  def get(self, key, **kwargs):
    fallback_dict = next(iter(TRANSLATIONS.values()))
    lang_dict = TRANSLATIONS.get(self.lang, fallback_dict)
    text = lang_dict.get(key, fallback_dict.get(key, key))
    if kwargs:
      text = text.format(**kwargs)
    return shape_farsi_rtl(text)

  def language_name(self, code=None):
    target = code or self.lang
    for c, name in LANGUAGES:
      if c == target:
        return shape_farsi_rtl(name)
    return target