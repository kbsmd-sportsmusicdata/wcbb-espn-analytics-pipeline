"""Identity rule: same ESPN player ID (the join) + same team, and either the same surname or a fingerprint
name cut off at 24 characters that starts the team-data name, counts as agreement."""
import pandas as pd

from wcbb_espn.features import identity_match, surname


def frame(rows):
    return pd.DataFrame(rows, columns=["DISPLAY_NAME", "fingerprint_player_name", "team_id", "fingerprint_team_id"])


def test_surname_drops_suffixes_and_accents():
    assert surname("Theresa Hagans Jr.") == "hagans"
    assert surname("Sarah Strong") == "strong"
    assert surname("Mahogany Chandler-Roberts") == "chandlerroberts"
    assert surname("José Núñez III") == "nunez"
    assert surname(None) == "" and surname("   ") == ""


def test_identity_match_methods():
    p = frame([
        ["Sarah Strong", "Sarah Strong", 41, 41],            # exact
        ["Savvy Swords", "Savannah Swords", 96, 96],         # nickname, same surname
        ["Theresa Hagans Jr.", "Theresa Hagans", 2567, 2567],  # suffix
        ["Zamyra Wallace", "Zamyra Goode", 2453, 2453],      # different surname: still review
        ["Savvy Swords", "Savannah Swords", 96, 97],         # team mismatch: still review
        ["", "", 96, 96],                                    # blank: still review
    ])
    identity, method = identity_match(p)
    assert identity.tolist() == [True, True, True, False, False, False]
    assert method.tolist() == ["Exact name", "Player ID + team + surname", "Player ID + team + surname",
                               "Unresolved", "Unresolved", "Unresolved"]


def test_cut_off_fingerprint_names():
    p = frame([
        ["Mahogany Chandler-Roberts", "Mahogany Chandler-Robert", 2116, 2116],      # cut at 24: accepted
        ["Cristina Sanchez Cerqueira", "Cristina S\u00e1nchez Cerquei", 23, 23],     # cut at 24 with an accent
        ["Doyinsola Lijirin", "Doyinsola Modesayor Liji", 305, 305],               # 24 chars, but not a prefix
        ["Mahogany Chandler-Roberts", "Mahogany Chandler-Robert", 2116, 2117],      # team mismatch
        ["Mahogany Chandler-Roberts", "Mahogany Chandler", 2116, 2116],             # short prefix, not cut off
    ])
    identity, method = identity_match(p)
    assert identity.tolist() == [True, True, False, False, False]
    assert method.tolist()[:2] == ["Player ID + team + cut-off name"] * 2


def test_missing_names_or_team_ids_stay_unresolved_and_preserve_index():
    p = frame([
        [None, "Sarah Strong", 41, 41],
        ["Sarah Strong", pd.NA, 41, 41],
        ["Savvy Swords", "Savannah Swords", None, None],
        ["Sarah Strong", "Sarah Strong", float("inf"), float("inf")],
    ])
    p.index = [12, 44, 99, 105]
    identity, method = identity_match(p)
    assert identity.tolist() == [False, False, False, False]
    assert method.tolist() == ["Unresolved"] * 4
    assert identity.index.equals(p.index) and method.index.equals(p.index)


def test_missing_identity_columns_require_review():
    p = pd.DataFrame(index=[3, 9])
    identity, method = identity_match(p)
    assert identity.tolist() == [False, False]
    assert method.tolist() == ["Unresolved", "Unresolved"]
