"""Traduction des titres génériques (« Symphonie n° 3 », « Concerto pour violon en ré mineur », « … « Surnom » ») sans les écrire un à un.
Un titre qui ne suit pas ces formes rend None : il lui faut une ligne dans data/i18n/<langue>.json (ou same-titles.json)."""
import json
import re
from pathlib import Path

# forme française -> (anglais, espagnol) ; en anglais, « en ut mineur » et le numéro suivent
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
NICKNAMES = json.loads((Path(__file__).resolve().parent.parent / "data/i18n/nicknames.json").read_text("utf-8"))  # surnom français -> [anglais, espagnol]


def translate(title, lang):
    """Titre français -> titre dans la langue, ou None si la forme ou le surnom est inconnu."""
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
