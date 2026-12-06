from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os, requests
from pathlib import Path

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

#================= CONFIG =================#

# ✅ Paste your key here safely
TOGETHER_API_KEY = "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1" 

TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
TOGETHER_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1"

#================ AI CALL FUNCTION =================#

def call_together_ai(prompt, system="You are a helpful assistant."):
    if not TOGETHER_API_KEY:
        return "❌ ERROR: API Key Missing"

    try:
        r = requests.post(
            TOGETHER_API_URL,
            headers={
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": TOGETHER_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 1500,
                "temperature": 0.7
            },
            timeout=30
        )

        res = r.json()
        return res["choices"][0]["message"]["content"].strip()

    except Exception as e:
        return f"⚠️ AI error: {str(e)}"

#================ TOOL HANDLERS =================#

def handle_writer(data):
    topic = data.get("topic","")
    words = data.get("words",500)
    prompt = f"Write a SEO article on: {topic}\nMinimum {words} words."
    return call_together_ai(prompt, "You are an expert SEO writer.")

def handle_code_writer(data):
    lang = data.get("language","python")
    desc = data.get("description","Write code")
    prompt = f"Write {lang} code:\n{desc}\nReturn ONLY code."
    return call_together_ai(prompt, f"You are a {lang} expert.")

def handle_chatbot(data):
    msg = data.get("message","")
    return call_together_ai(msg, "Friendly chatbot.")

def handle_summarizer(data):
    text = data.get("text","")
    prompt = f"Summarize clearly:\n{text}"
    return call_together_ai(prompt, "You summarize clearly.")

def handle_translator(data):
    text = data.get("text","")
    lang = data.get("to","Hindi")
    prompt = f"Translate to {lang}:\n{text}"
    return call_together_ai(prompt, "You translate accurately.")

def handle_yaari(data):
    msg = data.get("message","")
    prompt = f"Reply in Hinglish like an Indian friend:\n{msg}"
    return call_together_ai(prompt, "Chill Hinglish buddy tone.")

def handle_eli5(data):
    topic = data.get("topic","")
    prompt = f"Explain like I'm 5:\n{topic}"
    return call_together_ai(prompt, "Simple teacher for kids.")

def handle_homework(data):
    q = data.get("question","")
    prompt = f"Solve step-by-step:\n{q}"
    return call_together_ai(prompt, "Expert tutor.")

def handle_humanize(data):
    text = data.get("text","")
    prompt = f"Humanize this text naturally:\n{text}"
    return call_together_ai(prompt, "Human writing style.")

def handle_ai_detect(data):
    text = data.get("text","")
    prompt = f"Detect if this is AI-generated:\n{text}"
    return call_together_ai(prompt, "AI content detector.")

#================ MAIN API ENDPOINT =================#

@app.route('/api/generate', methods=['POST'])
def generate():
    try:
        req = request.get_json()
        tool = req.get("tool")
        data = req.get("payload",{})

        handlers = {
            "writer": handle_writer,
            "code-writer": handle_code_writer,
            "chatbot": handle_chatbot,
            "summarizer": handle_summarizer,
            "translator": handle_translator,
            "yaari": handle_yaari,
            "eli5": handle_eli5,
            "homework": handle_homework,
            "humanize": handle_humanize,
            "ai-detect": handle_ai_detect,
        }

        if tool not in handlers:
            return jsonify({"error":"Invalid tool"}),400

        result = handlers[tool](data)
        return jsonify({"result": result})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

#================ FRONTEND ROUTE + HEALTH =================#

@app.route('/')
def home():
    return send_from_directory('quickgen_writer','index.html')

@app.route('/health')
def health():
    return jsonify({"status":"ok"})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)
