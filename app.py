from flask import Flask, request, jsonify, render_template_string, make_response, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid
import re  # Kwa input sanitization

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///unibot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'super-secret-key-for-demo-only'  # Kwa session cookies

db = SQLAlchemy(app)

# ================== DATABASE MODELS ==================
class FAQ(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(500), nullable=False)
    answer = db.Column(db.String(1000), nullable=False)

class ChatHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(10))          # 'user' or 'assistant'
    content = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# Create all tables if they don't exist
with app.app_context():
    db.create_all()

# ================== HELPER FUNCTIONS ==================
def sanitize_input(text: str) -> str:
    """Sanitize input to prevent abuse/HTML injection: remove tags, limit chars"""
    text = re.sub(r'<[^>]*>', '', text)  # Strip HTML tags
    text = text[:500]  # Stricter length limit
    return text

def get_reply(user_message: str) -> str:
    """
    Core "AI" logic: FAQ matching first, then rule-based responses.
    Secure against SQL Injection using ORM parameterized queries.
    """
    lower_msg = user_message.lower().strip()

    # Secure FAQ query (SQLAlchemy handles parameterization automatically)
    faq = FAQ.query.filter(FAQ.question.ilike(f"%{user_message}%")).first()
    if faq:
        return faq.answer

    # Rule-based responses
    if any(word in lower_msg for word in ["habari", "hello", "hi", "hey", "salamu"]):
        return "Habari yako mpendwa! 😊 Niko hapa kukusaidia. Una swali gani leo?"

    elif any(word in lower_msg for word in ["jina", "nani", "wewe ni nani", "me ni nani"]):
        return "Mimi ni UniBot, rafiki yako wa chuo! 🚀 Wewe jina lako nani bro?"

    elif any(word in lower_msg for word in ["soma", "course", "kozi", "register", "registration"]):
        return "Unaweza ku-register courses kupitia student portal. Ingia → Course Registration → chagua kozi → submit. Unahitaji msaada zaidi?"

    elif any(word in lower_msg for word in ["exam", "exams", "mtihani", "mtihani lini"]):
        return "Mitihani kawaida huanza wiki 2 baada ya semester kumalizika. Angalia academic calendar au notice board."

    elif any(word in lower_msg for word in ["ada", "fees", "malipo", "fee"]):
        return "Ada ya semester inapaswa kulipwa kabla ya tarehe 10 ya mwezi wa kwanza. Lipa benki au M-Pesa kupitia portal. 💰"

    else:
        return "Hiyo swali bado sijawahi kuskia vizuri... 😅 Niambie zaidi au jaribu kuuliza kuhusu registration, exams, fees au mambo ya chuo!"

# ================== ROUTES ==================
@app.route('/')
def home():
    """Home page - chat interface na logo ya chuo"""
    # Generate unique session_id if not exists (secure session tracking via UUID)
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="sw">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Chuo Kikuu Cha Maarifa - UniBot</title>
        <link rel="stylesheet" href="/static/style.css">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <!-- DOMPurify for extra XSS/HTML injection protection -->
        <script src="https://cdnjs.cloudflare.com/ajax/libs/dompurify/3.0.6/purify.min.js"></script>
    </head>
    <body class="light-mode">
        <div class="chat-header">
            <img src="/static/Screenshot 2026-02-24 094316.png" alt="University Logo" class="university-logo">
            <h2>UniBot</h2>
            <button id="theme-toggle" title="Badilisha mode"><i class="fas fa-moon"></i></button>
        </div>
        <div class="chat-container">
            <div id="chat-box"></div>
            <div class="input-area">
                <input type="text" id="user-input" placeholder="Andika swali lako hapa..." autocomplete="off" />
                <button onclick="sendMessage()"><i class="fas fa-paper-plane"></i></button>
            </div>
        </div>
        <script src="/static/script.js"></script>
    </body>
    </html>
    ''')

@app.route('/ask', methods=['POST'])
def ask():
    """Main AI endpoint - receives user message and returns reply"""
    data = request.get_json()
    user_message = data.get('message', '').strip()

    # Secure against input abuse: sanitize & validate
    user_message = sanitize_input(user_message)
    if not user_message:
        return jsonify({'reply': "Ujumbe ni mrefu sana au hauna kitu!"})

    # Secure session tracking: Get from session cookie (UUID)
    session_id = session.get('session_id', str(uuid.uuid4()))

    # Save user message (secure via ORM)
    db.session.add(ChatHistory(session_id=session_id, role="user", content=user_message))
    db.session.commit()

    # Get reply
    reply = get_reply(user_message)

    # Save bot reply
    db.session.add(ChatHistory(session_id=session_id, role="assistant", content=reply))
    db.session.commit()

    return jsonify({'reply': reply})

@app.route('/add-faq')
def add_faq():
    """One-time route to populate sample FAQs"""
    samples = [
        ("who are you", "Mimi ni UniBot – msaidizi wako wa chuo kikuu! 😎"),
        ("how to register courses", "Ingia student portal → Course Registration → chagua kozi → submit."),
        ("when are exams", "Exams kawaida huanza wiki mbili baada ya semester. Angalia calendar."),
        ("transcript", "Omba transcript kupitia academic office au portal."),
        ("fees deadline", "Ada inatakiwa kulipwa kabla ya tarehe 10 ya mwezi wa kwanza wa semester.")
    ]

    added = 0
    for q, a in samples:
        if not FAQ.query.filter_by(question=q).first():
            db.session.add(FAQ(question=q, answer=a))
            added += 1

    db.session.commit()
    return f"Sample FAQs zimeongezwa ({added} mpya)! Rudi home na ujaribu chat."

if __name__ == "__main__":
    print("UniBot starting with security features... 🔒")
    app.run(debug=True, port=5000)