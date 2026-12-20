"""Translation of the generic titles (“Symphonie n° 3”, “Concerto pour violon en ré mineur”, “… « Nickname »”) without writing them one by one.
A title that does not follow these forms gives None: it needs a line in data/classical/i18n/<language>.json (or same-titles.json)."""
import json
import re

from common import ROOT

# French form -> (English, Spanish); in English, “in C minor” and the number follow
FORMS = {
    "Symphonie": ("Symphony", "Sinfonía"),
    "Quatuor à cordes": ("String Quartet", "Cuarteto de cuerda"),
    "Trio avec piano": ("Piano Trio", "Trío con piano"),
    "Sonate pour piano": ("Piano Sonata", "Sonata para piano"),
    "Sonate pour clavier": ("Keyboard Sonata", "Sonata para teclado"),
    "Concerto pour piano": ("Piano Concerto", "Concierto para piano"),
    "Concerto pour clavier": ("Keyboard Concerto", "Concierto para teclado"),
    "Concerto pour violon": ("Violin Concerto", "Concierto para violín"),
    "Concerto pour deux violons": ("Concerto for Two Violins", "Concierto para dos violines"),
    "Concerto pour alto": ("Viola Concerto", "Concierto para viola"),
    "Concerto pour violoncelle": ("Cello Concerto", "Concierto para violonchelo"),
    "Concerto pour hautbois": ("Oboe Concerto", "Concierto para oboe"),
    "Fantaisie": ("Fantasy", "Fantasía"),
    "Prélude": ("Prelude", "Preludio"),
    "Toccata et fugue": ("Toccata and Fugue", "Tocata y fuga"),
    "Passacaille et fugue": ("Passacaglia and Fugue", "Pasacalle y fuga"),
    "Messe": ("Mass", "Misa"),
    "Requiem": ("Requiem", "Réquiem"),
}
NOTES = {"ut": ("C", "do"), "ré": ("D", "re"), "mi": ("E", "mi"), "fa": ("F", "fa"), "sol": ("G", "sol"), "la": ("A", "la"), "si": ("B", "si")}
SHARPS = {"": ("", ""), " dièse": ("-sharp", " sostenido"), " bémol": ("-flat", " bemol")}
MODES = {"majeur": ("major", "mayor"), "mineur": ("minor", "menor")}
TITLE = re.compile(r"(?P<form>.+?)(?: n° (?P<n>\d+))?(?: en (?P<note>ut|ré|mi|fa|sol|la|si)(?P<alt> dièse| bémol)? (?P<mode>majeur|mineur))?(?: « (?P<nick>.+) »)?")
NICKNAMES = json.loads((ROOT / "data/classical/i18n/nicknames.json").read_text("utf-8"))  # French nickname -> [English, Spanish]


def translate(title, lang):
    """French title -> title in the language, or None if the form or the nickname is unknown."""
    m, i = TITLE.fullmatch(title), {"en": 0, "es": 1}.get(lang)
    if i is None or not m or m["form"] not in FORMS or (m["nick"] and m["nick"] not in NICKNAMES):
        return None
    out = FORMS[m["form"]][i]
    if m["n"]:
        out += (" No. ", " n.º ")[i] + m["n"]
    if m["note"]:
        out += (" in ", " en ")[i] + NOTES[m["note"]][i] + SHARPS[m["alt"] or ""][i] + " " + MODES[m["mode"]][i]
    if m["nick"]:
        out += " " + ("“%s”", "«%s»")[i] % NICKNAMES[m["nick"]][i]
    return out
