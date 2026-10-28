# Alfa-Kurs Telegram simulator

Deploy with Render Python Web Service: build `pip install -r requirements.txt`, start `python bot.py`, add `TELEGRAM_BOT_TOKEN` as a secret environment variable. The app exposes `/health` at Render's `PORT` and uses Telegram long polling.

For persistent game state, configure a persistent disk mounted at `/var/data` and set `GAME_STATE_PATH=/var/data/simulator_v7_games.json`. Without it, redeploys can erase player progress. Stop other instances using the same Telegram token.
