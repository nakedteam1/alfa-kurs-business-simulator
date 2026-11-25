# -*- coding: utf-8 -*-
"""Regression checks for editorial UX v10; no Telegram credentials required."""
import bot
import coffee_model
import industry_model


def test_v10():
    bot.smokecheck_v8()
    bot.deepcheck_v9()
    # Re-run all eight industries with a varied choice across every stage.
    checked = 0
    for sector in bot.BUSINESSES:
        for scenario in range(12):
            g = bot.create_game(1, "new", sector)
            assert "Деньги на старте:" in bot.case_intro(g)
            assert len(bot.case_intro(g)) < 600
            for stage in range(bot.ROUNDS):
                scene = bot.scene_text(g)
                assert "Эпизод " in scene and f"{stage + 1}/6" in scene
                assert len(scene) < 600, (sector, stage, len(scene))
                # Option labels are buttons only; never repeat the full list.
                assert "<b>1.</b>" not in scene
                count = len(bot.stage_choices(g))
                bot.apply_action(g, (scenario + stage) % count)
                note = bot.concise_feedback_v10(g)
                assert 0 < len(note) < 650, (sector, stage, len(note))
                assert "/stats" in note or stage == 0
                assert (coffee_model.reconcile(g) if sector == "coffee" else industry_model.reconcile(g))
            assert g["finished"] and len(g["monthly"]) == 5
            assert len(bot.final_messages_v8(g)) == 3
            for step in ("result", "lesson", "course"):
                assert len(bot.final_page_v10(g, step)) < (4096 if step == "course" else 1300)
                assert bot.final_keyboard_v10(g, step)
            assert len(bot.suggested_course_v10(g)) == 2
            assert bot.tracked_url(bot.suggested_course_v10(g)[1], g).count("utm_campaign=") == 1
            checked += 1
    # Existing financial contract preserved.
    c = bot.create_game(1, "new", "coffee")
    bot.apply_action(c, 1)
    bot.apply_action(c, 1)
    assert c["monthly"][-1]["contribution"] == 148800
    assert c["monthly"][-1]["profit"] == 3800
    print("v10 tests passed:", checked, "complete eight-industry simulations")


if __name__ == "__main__":
    test_v10()
