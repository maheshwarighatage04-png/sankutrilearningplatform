import os
import requests
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from functools import wraps

app = Flask(__name__)
app.secret_key = "bhasha_setu_secret_2024"

# Hardcoded demo users (replace with DB in production)
USERS = {
    "test@example.com": "password123",
    "demo@bhasha.com":  "demo1234",
}

LANG_CODES = {
    "marathi":  "mr",
    "english":  "en",
    "sanskrit": "sa",
}

LANG_NAMES = {
    "marathi":  "Marathi (मराठी)",
    "english":  "English",
    "sanskrit": "Sanskrit (संस्कृत)",
}


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def mymemory_translate(text, from_lang, to_lang):
    from_code = LANG_CODES.get(from_lang, "en")
    to_code   = LANG_CODES.get(to_lang,   "en")
    url = "https://api.mymemory.translated.net/get"
    params = {"q": text, "langpair": f"{from_code}|{to_code}"}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if data.get("responseStatus") == 200:
        return data["responseData"]["translatedText"]
    raise Exception(data.get("responseDetails", "Translation failed"))


def word_breakdown(text, from_lang, to_lang):
    words = text.strip().split()
    lines = ["── WORD-BY-WORD BREAKDOWN ──\n"]
    for word in words:
        try:
            meaning = mymemory_translate(word, from_lang, to_lang)
            lines.append(f"  {word}  →  {meaning}")
        except:
            lines.append(f"  {word}  →  (not found)")
    lines.append(f"\n── FULL TRANSLATION ──")
    full = mymemory_translate(text, from_lang, to_lang)
    lines.append(full)
    return "\n".join(lines)


def grammar_notes(text, from_lang, to_lang):
    full = mymemory_translate(text, from_lang, to_lang)
    notes = ["── TRANSLATION ──", full, "\n── GRAMMAR NOTES ──"]
    if from_lang == "sanskrit":
        notes += ["• Sanskrit uses Devanagari script (देवनागरी)",
                  "• Sanskrit has 8 cases (vibhakti)",
                  "• Verbs agree with subject in person and number",
                  "• Sandhi rules apply at word boundaries"]
    elif from_lang == "marathi":
        notes += ["• Marathi uses Devanagari script (देवनागरी)",
                  "• Marathi has 3 genders: masculine, feminine, neuter",
                  "• Vibhakti (case markers): ने, ला, चा, त, हून, साठी...",
                  "• Verb comes at end of sentence (SOV order)"]
    elif from_lang == "english":
        notes += ["• English follows SVO word order",
                  "• No grammatical gender in English nouns",
                  "• Tense shown by verb form: is/was, go/went"]
    notes += [f"\n• Translated: {LANG_NAMES[from_lang]} → {LANG_NAMES[to_lang]}",
              f"• Word count: {len(text.split())} words"]
    return "\n".join(notes)


# ── AUTH ROUTES ──
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    msg = request.args.get("msg")
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if USERS.get(email) == password:
            session["user"] = email
            return redirect(url_for("index"))
        else:
            error = "Invalid email or password."
    return render_template("login.html", error=error, msg=msg)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    msg = None
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if email in USERS:
            msg = ("error", "This email is already registered.")
        elif len(password) < 6:
            msg = ("error", "Password must be at least 6 characters.")
        else:
            USERS[email] = password
            return redirect(url_for("login", msg="Registration successful! Please sign in."))
    return render_template("register.html", msg=msg)


# ── MAIN APP ──
@app.route("/")
@login_required
def index():
    return render_template("index.html", user=session.get("user"))


@app.route("/translate", methods=["POST"])
@login_required
def translate():
    data      = request.get_json()
    text      = (data.get("text") or "").strip()
    from_lang = data.get("from_lang", "english")
    to_lang   = data.get("to_lang",   "marathi")
    mode      = data.get("mode",      "translate")

    if not text:
        return jsonify({"error": "No text provided"}), 400
    if from_lang == to_lang:
        return jsonify({"error": "Source and target language must be different"}), 400

    try:
        if mode == "translate":
            result = mymemory_translate(text, from_lang, to_lang)
            return jsonify({"translation": result, "extra": None})
        elif mode == "breakdown":
            result = mymemory_translate(text, from_lang, to_lang)
            extra  = word_breakdown(text, from_lang, to_lang)
            return jsonify({"translation": result, "extra": extra})
        elif mode == "grammar":
            result = mymemory_translate(text, from_lang, to_lang)
            extra  = grammar_notes(text, from_lang, to_lang)
            return jsonify({"translation": result, "extra": extra})
        else:
            return jsonify({"error": "Unknown mode"}), 400
    except requests.Timeout:
        return jsonify({"error": "Request timed out. Please try again."}), 504
    except requests.ConnectionError:
        return jsonify({"error": "No internet connection."}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n🕉️  भाषा सेतू — Bhasha Setu")
    print(f"✅  No API key needed!")
    print(f"🔐  Login: test@example.com / password123")
    print(f"🌐  Running at http://127.0.0.1:{port}\n")
    app.run(debug=True, port=port)
