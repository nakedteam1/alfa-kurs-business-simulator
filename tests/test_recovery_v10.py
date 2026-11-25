# -*- coding: utf-8 -*-
"""Callback-state recovery tests, including after simulated Render restarts."""
import bot
import coffee_model
import industry_model


def check_recovery():
    runs = 0
    recoveries = 0
    for sector in bot.BUSINESSES:
        for scenario in range(12):
            live = bot.create_game(42, "new", sector)
            live["seed"] = 123456789 + scenario
            for stage in range(bot.ROUNDS):
                options = bot.stage_choices(live)
                choice = (scenario + stage) % len(options)
                token = bot.portable_action_v10(live, choice)
                assert len(token.encode("utf-8")) <= 64
                recovered_sector, nonce, previous, action = bot.decode_action_v10(token)
                assert recovered_sector == sector and nonce == live["seed"]
                assert len(previous) == stage and action == choice

                # A deploy deletes the local JSON. Build the state from a button
                # that remains visible in Telegram.
                restored = bot.replay_action_v10(42, recovered_sector, nonce, previous)
                for field in (
                    "business", "seed", "stage", "history", "monthly", "cash",
                    "trust", "fixed", "capacity", "product", "price", "cogs",
                    "investments", "crisis_expense", "finished",
                ):
                    assert restored[field] == live[field], (sector, stage, field)
                bot.apply_action(restored, action)
                bot.apply_action(live, choice)
                assert restored["history"] == live["history"]
                assert restored["monthly"] == live["monthly"]
                assert restored["cash"] == live["cash"]
                assert restored["trust"] == live["trust"]
                assert (coffee_model.reconcile(restored) if sector == "coffee"
                        else industry_model.reconcile(restored))
                recoveries += 1
            assert live["finished"] and live["stage"] == bot.ROUNDS
            runs += 1
    for invalid in ("v10:unknown:123:-:0", "v10:coffee:0:-:0",
                    "v10:coffee:123:abc:0", "v10:coffee:123:123456:0",
                    "v10:coffee:123:-:9", "v10:coffee:123:-:0:extra"):
        try:
            bot.decode_action_v10(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Accepted invalid token: {invalid}")
    print(f"Recovery checks passed: {recoveries} reloads, {runs} full games")


if __name__ == "__main__":
    check_recovery()
