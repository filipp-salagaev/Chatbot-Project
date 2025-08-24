import os
import random
import webbrowser
from datetime import datetime
from collections import deque
import speech_recognition as sr
import pyttsx3
import wikipedia
import wolframalpha
from dotenv import load_dotenv
import spacy
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
import weather2

load_dotenv()

engine = pyttsx3.init()
recognizer = sr.Recognizer()
mic = sr.Microphone()
wikipedia.set_lang("en")
wolfram_app_id = os.getenv("WOLFRAM_APP_ID", "")
wolfram_client = wolframalpha.Client(wolfram_app_id) if wolfram_app_id else None
list_of_likes = []
mood_history = deque(maxlen=5)

def speak(text):
    if not isinstance(text, str):
        text = str(text)
    engine.say(text)
    engine.runAndWait()

def parse_command():
    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.4)
        audio = recognizer.listen(source, phrase_time_limit=6)
    try:
        return recognizer.recognize_google(audio)
    except Exception:
        return ""

def build_nlp():
    try:
        return spacy.load("en_core_web_sm")
    except Exception:
        return spacy.blank("en")

_nlp = build_nlp()

def spacy_tokenizer(text):
    doc = _nlp(text)
    return [t.lemma_.lower() for t in doc if not (t.is_space or t.is_punct)]

def build_sentiment_model():
    X = [
        "i feel amazing", "i'm happy", "today was great", "i'm excited", "life is good",
        "feeling fantastic", "i'm doing well", "pretty good", "can't complain", "all good",
        "it's okay", "i'm fine", "so-so", "meh", "nothing special",
        "i'm sad", "feeling down", "today was terrible", "i'm stressed", "this sucks",
        "i'm anxious", "not good", "awful day", "i'm upset", "i feel bad"
    ]
    y = [
        "positive","positive","positive","positive","positive",
        "positive","positive","neutral","neutral","neutral",
       "neutral","neutral","neutral","neutral","neutral",
        "negative","negative","negative","negative","negative",
        "negative","negative","negative","negative","negative"
    ]
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(tokenizer=spacy_tokenizer, ngram_range=(1,2), min_df=1)),
        ("clf", LinearSVC())
    ])
    pipe.fit(X, y)
    return pipe

sentiment_clf = build_sentiment_model()

def update_mood(text):
    if not text:
        return "neutral"
    label = sentiment_clf.predict([text])[0]
    mood_history.append(label)
    return label

def current_mood():
    if not mood_history:
        return "neutral"
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for m in mood_history:
        counts[m] += 1
    return max(counts, key=counts.get)

def mood_prefix():
    m = current_mood()
    if m == "negative":
        return random.choice(["I'm here if you need me.", "I hope things get better soon."])
    if m == "positive":
        return random.choice(["Love the energy.", "Awesome."])
    return random.choice(["Okay.", "Got it."])

def handle_wikipedia(topic):
    try:
        return wikipedia.summary(topic, sentences=2)
    except Exception:
        return f"Sorry, I couldn't get Wikipedia for {topic}."

def handle_compute(query):
    if not wolfram_client:
        return "Compute is unavailable. Add your Wolfram Alpha App ID."
    try:
        res = wolfram_client.query(query)
        if getattr(res, "results", None):
            ans = next(res.results).text
            return ans
        return "No results."
    except Exception:
        return "There was an error computing that."

def handle_weather(args):
    if len(args) < 3:
        return "Please say weather, then city, state, and country."
    city, state = args[0], args[1]
    country = " ".join(args[2:])
    data = weather2.main(city, state, country)
    return f"{data.main}: {data.description}. {data.temperature} degrees Fahrenheit, humidity {data.humidity} percent."

def handle_log():
    speak("What should I write down?")
    note = parse_command().lower()
    if not note:
        return "I didn't catch that."
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("notes.txt", "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {note}\n")
    return "Saved."

def handle_day():
    speak("How was your day, operator?")
    phrase = parse_command().lower()
    label = update_mood(phrase)
    if label == "negative":
        speak("I'm so sorry to hear that.")
        if list_of_likes and random.random() < 0.5:
            speak("Why don't you think about " + random.choice(list_of_likes))
        else:
            speak("Would you like to save something that might cheer you up?")
            resp = parse_command().lower()
            if resp:
                list_of_likes.append(resp)
                speak("Saved.")
        return ""
    if label == "positive":
        speak("What made today special?")
        good_thing = parse_command().lower()
        if good_thing:
            list_of_likes.append(good_thing)
            speak("I'll remember that.")
        return ""
    speak("Thanks for sharing.")
    return ""

def handle_mood():
    speak("Tell me how you're feeling.")
    phrase = parse_command().lower()
    label = update_mood(phrase)
    if label == "negative":
        speak("I'm sorry you're feeling that way.")
    elif label == "positive":
        speak("That's great to hear.")
    else:
        speak("Thanks for telling me.")
    return ""

def main():
    speak("Online.")
    while True:
        heard = parse_command().lower()
        if not heard:
            continue
        update_mood(heard)
        if "computer" not in heard:
            continue
        parts = heard.split()
        try:
            idx = parts.index("computer")
        except ValueError:
            continue
        query = parts[idx + 1:]
        if not query:
            speak("Yes?")
            continue
        cmd = query[0]
        if cmd == "say":
            phrase = " ".join(query[1:]) if len(query) > 1 else ""
            if phrase:
                speak(mood_prefix() + " " + phrase)
            else:
                speak("What should I say?")
        elif cmd == "go" and len(query) > 1 and query[1] == "to":
            url = " ".join(query[2:]).strip()
            if url and not url.startswith(("http://", "https://")):
                url = "https://" + url
            if url:
                webbrowser.open_new_tab(url)
                speak(mood_prefix() + " Opening.")
            else:
                speak("Which site?")
        elif cmd == "wikipedia":
            topic = " ".join(query[1:]).strip()
            if not topic:
                speak("What topic?")
            else:
                speak("Searching Wikipedia.")
                summary = handle_wikipedia(topic)
                speak(mood_prefix() + " " + summary)
        elif cmd in ("compute", "calculate", "answer"):
            expression = " ".join(query[1:]).strip()
            if not expression:
                speak("What should I compute?")
            else:
                speak("Computing.")
                result = handle_compute(expression)
                speak(mood_prefix() + " " + result)
        elif cmd == "weather":
            result = handle_weather(query[1:])
            speak(mood_prefix() + " " + result)
        elif cmd == "log":
            result = handle_log()
            speak(mood_prefix() + " " + result)
        elif cmd == "day":
            handle_day()
        elif cmd == "mood":
            handle_mood()
        elif cmd in ("exit", "quit", "shutdown"):
            speak("Goodbye.")
            break
        else:
            speak("I didn't understand that.")

if __name__ == "__main__":
    main()
