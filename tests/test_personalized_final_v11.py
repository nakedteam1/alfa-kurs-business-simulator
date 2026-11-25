# -*- coding: utf-8 -*-
"""Personal course attribution, clickable URLs and persistent finale regression."""
from urllib.parse import urlsplit, parse_qs
import bot

LINKED = {"growth", "plan", "negotiation", "aifund"}


def assert_final(g):
    assert g["finished"] and len(g["history"]) == bot.ROUNDS
    diag = bot.management_diagnosis_v11(g)
    key = diag["course"]
    assert key in LINKED
    name, url = bot.suggested_course_v10(g)
    assert (name, url) == bot.COURSE_V8[key]
    assert diag["evidence"] and diag["next_step"] and diag["strength"]
    assert diag["category"] and diag["evidence"] in bot.final_page_v10(g, "lesson")
    course = bot.final_page_v10(g, "course")
    assert f">{bot.esc(name)}</a>" in course
    assert '<a href="https://kurs.alfabank.ru/courses/' in course
    assert "Почему он:" in course and "Чем поможет:" in course
    assert "Симулятор" in course
    expected = bot.tracked_url(url, g)
    assert bot.esc(expected) in course
    params = parse_qs(urlsplit(expected).query)
    assert params["utm_source"] == ["tg"]
    assert params["utm_campaign"] == ["simulator"]
    assert params["utm_content"] == [g["business"]]
    assert params["promocode"] == ["Симулятор"]
    k = bot.final_keyboard_v10(g, "course")
    assert k.inline_keyboard[0][0].url == expected
    assert len(bot.full_decision_review_v11(g)) < 4096
    for page in ("result", "lesson", "details", "course"):
        text = bot.final_page_v10(g, page)
        keyboard = bot.final_keyboard_v10(g, page)
        assert text and len(text) < 4096
        assert keyboard
        token = bot.portable_final_v11(g, page)
        assert len(token.encode("utf-8")) <= 64
        sector, nonce, path, decoded_page = bot.decode_final_v11(token)
        assert decoded_page == page and sector == g["business"]
        assert nonce == g["seed"]
        restored = bot.replay_finished_v11(g["uid"], sector, nonce, path)
        assert restored["finished"]
        assert bot.management_diagnosis_v11(restored) == diag
        assert bot.final_page_v10(restored, page) == text
        assert bot.suggested_course_v10(restored) == (name, url)
    return key


def run():
    # Test eight sectors and alternative story paths, including after deleted JSON.
    outcomes = {}
    checked = 0
    for sector in bot.BUSINESSES:
        for seed in range(15):
            g = bot.create_game(42, "new", sector)
            g["seed"] = 999102 + seed
            for stage in range(bot.ROUNDS):
                bot.apply_action(g, (seed + stage * 2) % len(bot.stage_choices(g)))
            outcomes.setdefault(sector, set()).add(assert_final(g))
            checked += 1

    # A poorly handled client case must lead to negotiation training, not
    # a recommendation based on irrelevant industry or random seed.
    for sector in bot.BUSINESSES:
        for seed in (1, 2, 3):
            g = bot.create_game(42, "new", sector)
            g["seed"] = seed
            for ix in (1, 1, 1, 0, 3, 3):
                bot.apply_action(g, ix)
            assert g["history"][4]["trust_delta"] < 0
            assert bot.management_diagnosis_v11(g)["course"] == "negotiation", sector
            assert_final(g)
    # Same choices (same industry), different random seed = same course.
    a = bot.create_game(42, "new", "coffee")
    b = bot.create_game(42, "new", "coffee")
    a["seed"] = 1
    b["seed"] = 872
    for ix in (1, 1, 1, 0, 3, 3):
        bot.apply_action(a, ix)
        bot.apply_action(b, ix)
    assert bot.suggested_course_v10(a) == bot.suggested_course_v10(b)
    assert_final(a)
    assert_final(b)

    # A digital team that kept manual processes should get an actionable
    # automation recommendation if no more serious issue dominates.
    digital = []
    for sector in ("app", "school", "agency"):
        g = bot.create_game(42, "new", sector)
        for ix in (1, 1, 3, 0, 0, 3):
            bot.apply_action(g, ix)
        digital.append(bot.management_diagnosis_v11(g)["course"])
        assert_final(g)
    assert "aifund" in digital, digital

    for bad in ("end2:coffee:0:123456:c",
                "end2:coffee:12345:012:d",
                "end2:coffee:12345:xxxxxx:c",
                "end2:coffee:12345:012345:x",
                "end2:wrong:12345:012345:r"):
        try:
            bot.decode_final_v11(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid final callback accepted")
    print("Personalized final checks passed:", checked,
          "complete games; sectors:", {k: sorted(v) for k,v in outcomes.items()})


if __name__ == "__main__":
    run()
