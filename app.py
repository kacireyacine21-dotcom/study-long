#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
منصة تعلم اللغات
Language Learning Platform
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import bcrypt
import jwt
import os
import json
from datetime import datetime, timedelta
from functools import wraps

# Initialize Flask app
app = Flask(__name__, static_folder='frontend', static_url_path='')
CORS(app)

# Configuration
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production-2026'
DATABASE = 'database/languages.db'

# ===================== Database Functions =====================

def get_db():
    """Get database connection"""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    """Initialize database with tables and sample data"""
    with app.app_context():
        db = get_db()
        cursor = db.cursor()

        # Create all tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS languages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                flag TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                order_num INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (language_id) REFERENCES languages(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vocabulary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language_id INTEGER NOT NULL,
                word TEXT NOT NULL,
                translation TEXT NOT NULL,
                pronunciation TEXT,
                part_of_speech TEXT,
                example_sentence TEXT,
                category TEXT,
                difficulty TEXT DEFAULT 'beginner',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (language_id) REFERENCES languages(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS exercises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                question TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                options TEXT,
                explanation TEXT,
                difficulty TEXT DEFAULT 'beginner',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (language_id) REFERENCES languages(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                options TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (language_id) REFERENCES languages(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                lesson_id INTEGER NOT NULL,
                completed BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (lesson_id) REFERENCES lessons(id),
                UNIQUE(user_id, lesson_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS exercise_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                exercise_id INTEGER NOT NULL,
                answer TEXT NOT NULL,
                is_correct BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (exercise_id) REFERENCES exercises(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                language_id INTEGER,
                score REAL,
                correct_answers INTEGER,
                total_questions INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (language_id) REFERENCES languages(id)
            )
        ''')

        db.commit()

        # Check if data already exists
        cursor.execute('SELECT COUNT(*) FROM languages')
        if cursor.fetchone()[0] == 0:
            # Insert languages
            languages = [
                ('العربية', 'تعلم اللغة العربية الفصحى', '🇸🇦'),
                ('الإنجليزية', 'تعلم اللغة الإنجليزية', '🇺🇸'),
                ('الفرنسية', 'تعلم اللغة الفرنسية', '🇫🇷'),
                ('الألمانية', 'تعلم اللغة الألمانية', '🇩🇪'),
                ('الإسبانية', 'تعلم اللغة الإسبانية', '🇪🇸'),
                ('الإيطالية', 'تعلم اللغة الإيطالية', '🇮🇹'),
                ('الصينية', 'تعلم اللغة الصينية', '🇨🇳'),
                ('اليابانية', 'تعلم اللغة اليابانية', '🇯🇵'),
            ]

            for lang in languages:
                cursor.execute('INSERT INTO languages (name, description, flag) VALUES (?, ?, ?)', lang)

            db.commit()

            # Get language IDs
            cursor.execute('SELECT id FROM languages ORDER BY id')
            lang_ids = [row[0] for row in cursor.fetchall()]

            # Insert Lessons
            lessons_data = [
                # Arabic
                (lang_ids[0], 'التحية والسلام', 'تعلم طرق التحية الأساسية والسلام', 1),
                (lang_ids[0], 'الأرقام 1-10', 'تعلم الأرقام من واحد إلى عشرة', 2),
                (lang_ids[0], 'أفراد العائلة', 'تعريف أفراد العائلة والعلاقات', 3),
                (lang_ids[0], 'الألوان الأساسية', 'أسماء الألوان الشهيرة', 4),
                (lang_ids[0], 'الحيوانات المألوفة', 'أسماء الحيوانات الشهيرة', 5),
                # English
                (lang_ids[1], 'Greetings and Farewells', 'Learn basic English greetings', 1),
                (lang_ids[1], 'Numbers 1-10', 'Learn to count from one to ten', 2),
                (lang_ids[1], 'Family Members', 'Learn family relationships', 3),
                (lang_ids[1], 'Basic Colors', 'Learn color names', 4),
                (lang_ids[1], 'Common Animals', 'Learn animal names', 5),
                # French
                (lang_ids[2], 'Salutations', 'Les salutations françaises de base', 1),
                (lang_ids[2], 'Les Nombres', 'Compter de un à dix', 2),
                (lang_ids[2], 'La Famille', 'Les membres de la famille', 3),
                # German
                (lang_ids[3], 'Grüße', 'Deutsche Grußformeln', 1),
                (lang_ids[3], 'Zahlen', 'Zahlen von eins bis zehn', 2),
                (lang_ids[3], 'Familie', 'Familienmitglieder', 3),
                # Spanish
                (lang_ids[4], 'Saludos', 'Los saludos básicos', 1),
                (lang_ids[4], 'Números', 'Los números del uno al diez', 2),
                (lang_ids[4], 'Familia', 'Los miembros de la familia', 3),
                # Italian
                (lang_ids[5], 'Saluti', 'I saluti di base in italiano', 1),
                (lang_ids[5], 'Numeri', 'I numeri da uno a dieci', 2),
                (lang_ids[5], 'Famiglia', 'I membri della famiglia', 3),
                # Chinese
                (lang_ids[6], '问候', 'Learn Chinese greetings', 1),
                (lang_ids[6], '数字', 'Learn numbers one to ten', 2),
                # Japanese
                (lang_ids[7], 'あいさつ', 'Learn Japanese greetings', 1),
                (lang_ids[7], '数字', 'Learn numbers one to ten', 2),
            ]

            for lesson in lessons_data:
                cursor.execute('INSERT INTO lessons (language_id, title, content, order_num) VALUES (?, ?, ?, ?)', lesson)

            db.commit()

            # Insert Vocabulary
            vocab_data = [
                # Arabic vocabulary
                (lang_ids[0], 'مرحبا', 'Hello', 'marhaba', 'Greeting', 'مرحبا، كيف حالك؟', 'Greetings', 'beginner'),
                (lang_ids[0], 'صباح الخير', 'Good morning', 'sabah alkhayr', 'Phrase', 'صباح الخير يا صديقي', 'Greetings', 'beginner'),
                (lang_ids[0], 'شكرا', 'Thank you', 'shukran', 'Verb', 'شكرا لك على مساعدتك', 'Polite expressions', 'beginner'),
                (lang_ids[0], 'من فضلك', 'Please', 'min fadlak', 'Phrase', 'من فضلك ساعدني', 'Polite expressions', 'beginner'),
                (lang_ids[0], 'واحد', 'One', 'wahid', 'Number', 'عندي واحد قطة', 'Numbers', 'beginner'),
                (lang_ids[0], 'أم', 'Mother', 'um', 'Noun', 'أمي مهندسة', 'Family', 'beginner'),
                (lang_ids[0], 'أب', 'Father', 'ab', 'Noun', 'أبي طبيب', 'Family', 'beginner'),
                (lang_ids[0], 'أحمر', 'Red', 'ahmar', 'Adjective', 'السيارة حمراء', 'Colors', 'beginner'),
                (lang_ids[0], 'أزرق', 'Blue', 'azraq', 'Adjective', 'السماء زرقاء', 'Colors', 'beginner'),
                (lang_ids[0], 'قط', 'Cat', 'qit', 'Noun', 'القط أسود', 'Animals', 'beginner'),
                
                # English vocabulary
                (lang_ids[1], 'Hello', 'مرحبا', 'hə-LŌ', 'Greeting', 'Hello, how are you?', 'Greetings', 'beginner'),
                (lang_ids[1], 'Good morning', 'صباح الخير', 'good MOR-ning', 'Phrase', 'Good morning, everyone!', 'Greetings', 'beginner'),
                (lang_ids[1], 'Thank you', 'شكرا', 'THANK you', 'Verb', 'Thank you for helping me', 'Polite expressions', 'beginner'),
                (lang_ids[1], 'Please', 'من فضلك', 'plēz', 'Verb', 'Please sit down', 'Polite expressions', 'beginner'),
                (lang_ids[1], 'One', 'واحد', 'wən', 'Number', 'I have one cat', 'Numbers', 'beginner'),
                (lang_ids[1], 'Mother', 'أم', 'MŬ-thər', 'Noun', 'My mother is kind', 'Family', 'beginner'),
                (lang_ids[1], 'Father', 'أب', 'FÄ-thər', 'Noun', 'My father is a doctor', 'Family', 'beginner'),
                (lang_ids[1], 'Red', 'أحمر', 'red', 'Adjective', 'The apple is red', 'Colors', 'beginner'),
                (lang_ids[1], 'Blue', 'أزرق', 'blū', 'Adjective', 'The sky is blue', 'Colors', 'beginner'),
                (lang_ids[1], 'Cat', 'قط', 'kat', 'Noun', 'I have a cat', 'Animals', 'beginner'),
            ]

            for vocab in vocab_data:
                cursor.execute('INSERT INTO vocabulary (language_id, word, translation, pronunciation, part_of_speech, example_sentence, category, difficulty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', vocab)

            db.commit()

            # Insert Exercises
            exercises_data = [
                # Arabic exercises
                (lang_ids[0], 'تكوين جملة 1', 'رتب الكلمات لتكوين جملة صحيحة', 'رتب: أنا / أحب / التعلم', 'أنا أحب التعلم', 'أنا أحب التعلم|أنا أحب اللعب|أنا أحب الدراسة|أنا أحب الطعام', 'الجملة الصحيحة: أنا أحب التعلم', 'beginner'),
                (lang_ids[0], 'تكوين جملة 2', 'اختر الجملة الصحيحة', 'ما الجملة الصحيحة؟', 'هو قط أسود', 'هو قط أسود|قط هو أسود|أسود قط هو|قط أسود هو', 'الجملة: هو قط أسود (الفاعل ثم الخبر)', 'beginner'),
                (lang_ids[0], 'تكوين جملة 3', 'أكمل الجملة', 'أكمل: أنا ... من مصر', 'أنا من مصر', 'أنا من مصر|أنا بمصر|أنا إلى مصر|أنا في مصر', 'الجملة الصحيحة: أنا من مصر', 'beginner'),
                
                # English exercises
                (lang_ids[1], 'Simple Sentence 1', 'Arrange words to form a sentence', 'Arrange: I / love / learning', 'I love learning', 'I love learning|I love playing|I love reading|I love eating', 'Correct: I love learning (Subject + Verb + Object)', 'beginner'),
                (lang_ids[1], 'Simple Sentence 2', 'Choose the correct sentence', 'Which sentence is correct?', 'The cat is black', 'The cat is black|Cat the is black|Is cat the black|Black is the cat', 'Correct sentence: The cat is black', 'beginner'),
                (lang_ids[1], 'Simple Sentence 3', 'Complete the sentence', 'Complete: I am from ___', 'I am from Egypt', 'I am from Egypt|I am in Egypt|I am to Egypt|I am Egypt', 'Correct: I am from Egypt (use "from" for origin)', 'beginner'),
            ]

            for exercise in exercises_data:
                cursor.execute('INSERT INTO exercises (language_id, title, description, question, correct_answer, options, explanation, difficulty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', exercise)

            db.commit()

            # Insert Quiz Questions
            quiz_data = [
                (lang_ids[0], 'ما معنى كلمة "مرحبا"؟', '["مرحبا", "وداعا", "شكرا", "من فضلك"]', 'مرحبا'),
                (lang_ids[0], 'رقم 5 بالعربية هو؟', '["واحد", "ثلاثة", "خمسة", "عشرة"]', 'خمسة'),
                (lang_ids[0], 'ما هو اللون الأحمر بالإنجليزية؟', '["Red", "Blue", "Green", "Yellow"]', 'Red'),
                
                (lang_ids[1], 'What does "hello" mean?', '["مرحبا", "وداعا", "شكرا", "من فضلك"]', 'مرحبا'),
                (lang_ids[1], 'Number 5 in English is?', '["One", "Three", "Five", "Ten"]', 'Five'),
                (lang_ids[1], 'What is red in Arabic?', '["أحمر", "أزرق", "أخضر", "أصفر"]', 'أحمر'),
            ]

            for quiz in quiz_data:
                cursor.execute('INSERT INTO quiz_questions (language_id, question, options, correct_answer) VALUES (?, ?, ?, ?)', quiz)

            db.commit()
            print('✅ Database initialized successfully!')
            print('✅ 8 Languages, 26 Lessons, Vocabulary, Exercises, and Quizzes added')

# ===================== Authentication Decorator =====================

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token missing'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user_id = data['user_id']
        except:
            return jsonify({'message': 'Invalid token'}), 401
        
        return f(current_user_id, *args, **kwargs)
    return decorated

# ===================== Routes - Authentication =====================

@app.route('/')
def index():
    return send_from_directory('frontend', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('frontend', path)

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('name') or not data.get('email') or not data.get('password'):
        return jsonify({'message': 'Missing required fields'}), 400
    
    name = data['name']
    email = data['email']
    password = data['password']
    
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            return jsonify({'message': 'User already exists'}), 400
        
        cursor.execute('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
                      (name, email, hashed_password))
        db.commit()
        
        return jsonify({'message': 'User registered successfully'}), 201
    except Exception as e:
        return jsonify({'message': f'Registration failed: {str(e)}'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'message': 'Missing email or password'}), 400
    
    email = data['email']
    password = data['password']
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password_hash']):
            token = jwt.encode({
                'user_id': user['id'],
                'exp': datetime.utcnow() + timedelta(days=7)
            }, app.config['SECRET_KEY'], algorithm='HS256')
            
            return jsonify({
                'token': token,
                'user': {
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email']
                }
            }), 200
        else:
            return jsonify({'message': 'Invalid credentials'}), 401
    except Exception as e:
        return jsonify({'message': f'Login failed: {str(e)}'}), 500

# ===================== Routes - Languages =====================

@app.route('/api/languages', methods=['GET'])
def get_languages():
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('''
            SELECT l.*, 
                   COUNT(DISTINCT les.id) as lesson_count,
                   COUNT(DISTINCT v.id) as vocab_count,
                   COUNT(DISTINCT e.id) as exercise_count
            FROM languages l
            LEFT JOIN lessons les ON l.id = les.language_id
            LEFT JOIN vocabulary v ON l.id = v.language_id
            LEFT JOIN exercises e ON l.id = e.language_id
            GROUP BY l.id
        ''')
        
        languages = [dict(row) for row in cursor.fetchall()]
        return jsonify(languages), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - Lessons =====================

@app.route('/api/lessons', methods=['GET'])
def get_lessons():
    language_id = request.args.get('language_id')
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        if language_id:
            cursor.execute('SELECT * FROM lessons WHERE language_id = ? ORDER BY order_num', (language_id,))
        else:
            cursor.execute('SELECT * FROM lessons ORDER BY language_id, order_num')
        
        lessons = [dict(row) for row in cursor.fetchall()]
        return jsonify(lessons), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

@app.route('/api/lessons/<int:lesson_id>', methods=['GET'])
def get_lesson(lesson_id):
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT * FROM lessons WHERE id = ?', (lesson_id,))
        lesson = cursor.fetchone()
        
        if not lesson:
            return jsonify({'message': 'Lesson not found'}), 404
        
        return jsonify(dict(lesson)), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - Vocabulary =====================

@app.route('/api/vocabulary', methods=['GET'])
def get_vocabulary():
    language_id = request.args.get('language_id')
    category = request.args.get('category')
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        if language_id and category:
            cursor.execute('SELECT * FROM vocabulary WHERE language_id = ? AND category = ?', (language_id, category))
        elif language_id:
            cursor.execute('SELECT * FROM vocabulary WHERE language_id = ?', (language_id,))
        else:
            cursor.execute('SELECT * FROM vocabulary')
        
        vocab = [dict(row) for row in cursor.fetchall()]
        return jsonify(vocab), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - Exercises =====================

@app.route('/api/exercises', methods=['GET'])
def get_exercises():
    language_id = request.args.get('language_id')
    difficulty = request.args.get('difficulty')
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        if language_id and difficulty:
            cursor.execute('SELECT * FROM exercises WHERE language_id = ? AND difficulty = ?', (language_id, difficulty))
        elif language_id:
            cursor.execute('SELECT * FROM exercises WHERE language_id = ?', (language_id,))
        else:
            cursor.execute('SELECT * FROM exercises')
        
        exercises = []
        for row in cursor.fetchall():
            ex = dict(row)
            if ex['options']:
                ex['options'] = ex['options'].split('|')
            exercises.append(ex)
        
        return jsonify(exercises), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

@app.route('/api/exercises/submit', methods=['POST'])
@token_required
def submit_exercise(current_user_id):
    data = request.get_json()
    
    if not data or 'exercise_id' not in data or 'answer' not in data:
        return jsonify({'message': 'Missing fields'}), 400
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT * FROM exercises WHERE id = ?', (data['exercise_id'],))
        exercise = cursor.fetchone()
        
        if not exercise:
            return jsonify({'message': 'Exercise not found'}), 404
        
        is_correct = data['answer'].strip().lower() == exercise['correct_answer'].strip().lower()
        
        cursor.execute('INSERT INTO exercise_results (user_id, exercise_id, answer, is_correct) VALUES (?, ?, ?, ?)',
                      (current_user_id, data['exercise_id'], data['answer'], is_correct))
        db.commit()
        
        return jsonify({
            'correct': is_correct,
            'correct_answer': exercise['correct_answer'],
            'explanation': exercise['explanation']
        }), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - Quiz =====================

@app.route('/api/quiz', methods=['GET'])
def get_quiz():
    language_id = request.args.get('language_id')
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        if language_id:
            cursor.execute('SELECT * FROM quiz_questions WHERE language_id = ?', (language_id,))
        else:
            cursor.execute('SELECT * FROM quiz_questions')
        
        questions = []
        for row in cursor.fetchall():
            q = dict(row)
            q['options'] = json.loads(q['options'])
            questions.append(q)
        
        return jsonify(questions), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

@app.route('/api/quiz/submit', methods=['POST'])
@token_required
def submit_quiz(current_user_id):
    data = request.get_json()
    
    if not data or 'answers' not in data:
        return jsonify({'message': 'Missing answers'}), 400
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        answers = data['answers']
        language_id = data.get('language_id')
        
        cursor.execute('SELECT * FROM quiz_questions WHERE language_id = ?', (language_id,))
        questions = cursor.fetchall()
        
        correct = 0
        for i, question in enumerate(questions):
            if str(i) in answers and answers[str(i)] == question['correct_answer']:
                correct += 1
        
        score = (correct / len(questions) * 100) if questions else 0
        
        cursor.execute('INSERT INTO quiz_results (user_id, language_id, score, correct_answers, total_questions) VALUES (?, ?, ?, ?, ?)',
                      (current_user_id, language_id, score, correct, len(questions)))
        db.commit()
        
        return jsonify({
            'score': score,
            'correct': correct,
            'total': len(questions)
        }), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - User Profile =====================

@app.route('/api/user/profile', methods=['GET'])
@token_required
def get_profile(current_user_id):
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('SELECT * FROM users WHERE id = ?', (current_user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        cursor.execute('SELECT COUNT(*) as count FROM user_progress WHERE user_id = ? AND completed = 1', (current_user_id,))
        completed_lessons = cursor.fetchone()['count']
        
        cursor.execute('SELECT AVG(score) as avg FROM quiz_results WHERE user_id = ?', (current_user_id,))
        avg_score = cursor.fetchone()['avg'] or 0
        
        return jsonify({
            'user': {
                'id': user['id'],
                'name': user['name'],
                'email': user['email']
            },
            'stats': {
                'completed_lessons': completed_lessons,
                'average_score': round(avg_score, 2)
            }
        }), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Routes - Progress =====================

@app.route('/api/progress', methods=['POST'])
@token_required
def update_progress(current_user_id):
    data = request.get_json()
    
    if not data or 'lesson_id' not in data:
        return jsonify({'message': 'Missing lesson_id'}), 400
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        lesson_id = data['lesson_id']
        completed = data.get('completed', True)
        
        cursor.execute('SELECT id FROM user_progress WHERE user_id = ? AND lesson_id = ?', (current_user_id, lesson_id))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute('UPDATE user_progress SET completed = ? WHERE user_id = ? AND lesson_id = ?',
                          (completed, current_user_id, lesson_id))
        else:
            cursor.execute('INSERT INTO user_progress (user_id, lesson_id, completed) VALUES (?, ?, ?)',
                          (current_user_id, lesson_id, completed))
        
        db.commit()
        return jsonify({'message': 'Progress updated'}), 200
    except Exception as e:
        return jsonify({'message': f'Failed: {str(e)}'}), 500

# ===================== Error Handlers =====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'message': 'Not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'message': 'Server error'}), 500

# ===================== Main =====================

if __name__ == '__main__':
    os.makedirs('database', exist_ok=True)
    init_db()
    print('\n' + '='*50)
    print('🌍 منصة تعلم اللغات - Language Learning Platform')
    print('='*50)
    print('🚀 Server is running on http://localhost:5000')
    print('='*50 + '\n')
    app.run(debug=True, host='0.0.0.0', port=5000)
