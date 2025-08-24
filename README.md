Voice-activated assistant with wake word ("computer"), notes, web browsing, Wikipedia summaries, Wolfram|Alpha queries, real-time weather (OpenWeather), and mood-aware replies (spaCy + scikit-learn).

1) python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
2) pip install -r requirements.txt
3) cp .env.example .env  # add your keys
4) python -m spacy download en_core_web_sm
5) python main.py

- `computer say <text>`
- `computer go to <site>`
- `computer wikipedia <topic>`
- `computer compute <expression>`
- `computer weather <city> <state> <country>`
- `computer log`
- `computer day` / `computer mood`
- `computer exit`