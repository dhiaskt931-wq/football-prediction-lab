"""One name per team: the project uses football-data.co.uk's names."""

# Understat name -> our name (only where they differ)
UNDERSTAT = {
    "Arminia Bielefeld": "Bielefeld",
    "Bayer Leverkusen": "Leverkusen",
    "Borussia Dortmund": "Dortmund",
    "Borussia M.Gladbach": "M'gladbach",
    "Eintracht Frankfurt": "Ein Frankfurt",
    "FC Cologne": "FC Koln",
    "FC Heidenheim": "Heidenheim",
    "Fortuna Duesseldorf": "Fortuna Dusseldorf",
    "Greuther Fuerth": "Greuther Furth",
    "Hamburger SV": "Hamburg",
    "Hannover 96": "Hannover",
    "Hertha Berlin": "Hertha",
    "Mainz 05": "Mainz",
    "Nuernberg": "Nurnberg",
    "RasenBallsport Leipzig": "RB Leipzig",
    "St. Pauli": "St Pauli",
    "VfB Stuttgart": "Stuttgart",
}


# openfootball name -> our name (search longest names first, so that
# "1. FC Union Berlin" is found before "Union Berlin")
OPENFOOTBALL = {
    "FC Bayern München": "Bayern Munich", "Bayern München": "Bayern Munich",
    "Borussia Dortmund": "Dortmund", "RB Leipzig": "RB Leipzig",
    "Bayer 04 Leverkusen": "Leverkusen", "Bayer Leverkusen": "Leverkusen",
    "Eintracht Frankfurt": "Ein Frankfurt", "TSG 1899 Hoffenheim": "Hoffenheim",
    "1899 Hoffenheim": "Hoffenheim", "SC Freiburg": "Freiburg",
    "1. FC Union Berlin": "Union Berlin", "Union Berlin": "Union Berlin",
    "VfL Wolfsburg": "Wolfsburg", "VfB Stuttgart": "Stuttgart", "1. FC Köln": "FC Koln",
    "Borussia Mönchengladbach": "M'gladbach", "Bor. Mönchengladbach": "M'gladbach",
    "FC Schalke 04": "Schalke 04", "1. FC Heidenheim 1846": "Heidenheim",
    "1. FSV Mainz 05": "Mainz", "SV Werder Bremen": "Werder Bremen",
    "Werder Bremen": "Werder Bremen", "FC Augsburg": "Augsburg", "Hertha BSC": "Hertha",
    "Hamburger SV": "Hamburg", "Hannover 96": "Hannover", "VfL Bochum": "Bochum",
    "SV Darmstadt 98": "Darmstadt", "Arminia Bielefeld": "Bielefeld",
    "DSC Arminia Bielefeld": "Bielefeld", "Fortuna Düsseldorf": "Fortuna Dusseldorf",
    "SpVgg Greuther Fürth": "Greuther Furth", "1. FC Nürnberg": "Nurnberg",
    "SC Paderborn 07": "Paderborn", "Holstein Kiel": "Holstein Kiel",
    "FC St. Pauli": "St Pauli", "SV 07 Elversberg": "Elversberg",
    "SC Paderborn": "Paderborn", "TSG Hoffenheim": "Hoffenheim",
}  # fmt: skip


def our_name(name: str, source: dict[str, str]) -> str:
    return source.get(name, name)

# Wikipedia name -> our name ("Managerial changes" tables)
WIKIPEDIA = OPENFOOTBALL | {"Mainz 05": "Mainz", "Bayern Munich": "Bayern Munich",
                            "Schalke 04": "Schalke 04"}  # fmt: skip
