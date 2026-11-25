# -*- coding: utf-8 -*-
"""CJM v12: no-gate final offers, 3 distinct justified courses and Kурс+."""
from urllib.parse import urlsplit, parse_qs
import bot


def check_cjm_v12():
    count = 0
    course_orders = set()
    for business in bot.BUSINESSES:
        for scenario in range(16):
            g = bot.create_game(42, "new", business)
            g["seed"] = 20112025 + scenario
            for stage in range(bot.ROUNDS):
                ix = (scenario * 2 + stage) % len(bot.stage_choices(g))
                bot.apply_action(g, ix)
                feedback = bot.concise_feedback_v10(g)
                assert len(feedback) < 650, (business, stage, len(feedback))
                if g["stage"] in (3, 5):
                    assert "По теме решения:" in feedback
                    assert '<a href="https://kurs.alfabank.ru/courses/' in feedback
                else:
                    assert "По теме решения:" not in feedback

            assert g["finished"]
            paths = bot.learning_paths_v12(g)
            assert len(paths) == 3
            keys = [item["key"] for item in paths]
            assert len(set(keys)) == 3, (business, keys)
            assert keys[0] == bot.management_diagnosis_v11(g)["course"]
            course_orders.add(tuple(keys))
            assert bot.suggested_course_v10(g) == bot.COURSE_V8[keys[0]]
            text = bot.final_page_v10(g, "offers")
            assert text == bot.final_page_v10(g, "course")
            assert "Курс+" in text and "Почему он:" in text
            assert "Чем поможет:" in text
            assert "Состав подписки" in text
            assert "<a href=" in text and len(text) < 4096
            for index, item in enumerate(paths, 1):
                assert item["why"] and item["benefit"]
                assert item["name"] == bot.COURSE_V8[item["key"]][0]
                assert item["name"] in text
                url = bot.tracked_url(item["url"], g)
                assert url.startswith("https://kurs.alfabank.ru/courses/")
                assert bot.esc(url) in text
                params = parse_qs(urlsplit(url).query)
                assert params["utm_campaign"] == ["simulator"]
                assert params["utm_content"] == [business]
                assert params["promocode"] == ["Симулятор"]
            subscription = bot.tracked_url(bot.PLUS, g)
            assert bot.esc(subscription) in text
            assert parse_qs(urlsplit(subscription).query)["utm_content"] == [business]
            kb = bot.final_keyboard_v10(g, "offers")
            assert len(kb.inline_keyboard) >= 6
            for i, item in enumerate(paths):
                assert kb.inline_keyboard[i][0].url == bot.tracked_url(item["url"], g)
            assert kb.inline_keyboard[3][0].url == subscription
            assert kb.inline_keyboard[4][0].callback_data.startswith("end2:")
            assert "решения" in kb.inline_keyboard[4][0].text.lower()
            assert "курсы" in bot.final_page_v10(g, "result").lower()
            assert bot.portable_final_v11(g, "offers")
            key, nonce, hist, page = bot.decode_final_v11(bot.portable_final_v11(g, "offers"))
            assert key == business and nonce == g["seed"] and page == "offers"
            recovered = bot.replay_finished_v11(42, key, nonce, hist)
            assert bot.final_page_v10(recovered, "offers") == text
            assert bot.learning_paths_v12(recovered) == paths
            count += 1

    assert len(course_orders) >= 3, course_orders
    print("CJM v12 checked", count, "complete games,",
          len(course_orders), "distinct personalized learning paths")


if __name__ == "__main__":
    check_cjm_v12()
