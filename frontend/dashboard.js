let selectedLanguageId = null;
let allLessons = [];
let allVocab = [];

document.addEventListener('DOMContentLoaded', async () => {
    const urlParams = new URLSearchParams(window.location.search);
    selectedLanguageId = urlParams.get('lang');
    
    await loadProfile();
    await loadLanguages();
    
    if(selectedLanguageId) {
        await loadLessons(selectedLanguageId);
        await loadVocab(selectedLanguageId);
        await loadExercises(selectedLanguageId);
    }
});

async function loadProfile() {
    const res = await fetch('/api/user/profile', { headers: getHeaders() });
    if(res.ok) {
        const data = await res.json();
        document.getElementById('lessonCount').textContent = data.stats.completed_lessons;
        document.getElementById('scoreAvg').textContent = data.stats.average_score.toFixed(1) + '%';
    }
}

async function loadLanguages() {
    const res = await fetch('/api/languages');
    const languages = await res.json();
    const grid = document.getElementById('languagesGrid');
    grid.innerHTML = '';
    
    languages.forEach(lang => {
        const card = document.createElement('div');
        card.className = 'language-card';
        card.style.cursor = 'pointer';
        card.innerHTML = `
            <div class="flag">${lang.flag}</div>
            <h3>${lang.name}</h3>
            <p style="font-size:0.85rem;color:#999;">📚 ${lang.lesson_count} دروس | 📖 ${lang.vocab_count} كلمة</p>
        `;
        card.onclick = () => selectLanguage(lang.id);
        grid.appendChild(card);
    });
}

async function selectLanguage(langId) {
    selectedLanguageId = langId;
    window.history.replaceState(null, '', 'dashboard.html?lang=' + langId);
    
    await loadLessons(langId);
    await loadVocab(langId);
    await loadExercises(langId);
    
    document.getElementById('lessonsTitle').style.display = 'block';
    document.getElementById('vocabTitle').style.display = 'block';
    document.getElementById('vocabControls').style.display = 'flex';
    document.getElementById('exTitle').style.display = 'block';
}

async function loadLessons(langId) {
    const res = await fetch('/api/lessons?language_id=' + langId);
    allLessons = await res.json();
    
    const grid = document.getElementById('lessonsGrid');
    grid.innerHTML = '';
    grid.style.display = 'grid';
    
    allLessons.forEach(lesson => {
        const card = document.createElement('div');
        card.className = 'card';
        card.innerHTML = `
            <h3>${lesson.title}</h3>
            <p>${lesson.content ? lesson.content.substring(0, 100) : 'درس جديد'}</p>
            <a href="lesson.html?id=${lesson.id}" class="btn btn-primary">ابدأ الدرس</a>
        `;
        grid.appendChild(card);
    });
}

async function loadVocab(langId) {
    const res = await fetch('/api/vocabulary?language_id=' + langId);
    allVocab = await res.json();
    
    const grid = document.getElementById('vocabGrid');
    grid.innerHTML = '';
    grid.style.display = 'grid';
    displayVocab(allVocab);
}

function displayVocab(items) {
    const grid = document.getElementById('vocabGrid');
    grid.innerHTML = '';
    
    items.forEach(item => {
        const card = document.createElement('div');
        card.className = 'vocab-card';
        card.innerHTML = `
            <div class="vocab-word">${item.word}</div>
            <div class="vocab-translation">🔤 ${item.translation}</div>
            <div style="font-size:0.8rem;opacity:0.9;">📢 ${item.pronunciation}</div>
            <div class="vocab-example">"${item.example_sentence}"</div>
            <div style="font-size:0.75rem;margin-top:0.5rem;opacity:0.8;">${item.category} • ${item.difficulty}</div>
        `;
        grid.appendChild(card);
    });
}

function filterVocab() {
    const category = document.getElementById('categoryFilter').value;
    const filtered = category ? allVocab.filter(v => v.category === category) : allVocab;
    displayVocab(filtered);
}

async function loadExercises(langId) {
    const res = await fetch('/api/exercises?language_id=' + langId);
    const exercises = await res.json();
    
    const grid = document.getElementById('exGrid');
    grid.innerHTML = '';
    grid.style.display = 'grid';
    
    exercises.forEach((ex, idx) => {
        const card = document.createElement('div');
        card.className = 'exercise-card';
        card.innerHTML = `
            <div class="exercise-question">❓ ${ex.question}</div>
            <input type="text" class="exercise-input" id="answer${idx}" placeholder="اكتب الإجابة">
            <button onclick="submitExercise(${ex.id}, ${idx})" class="btn btn-primary" style="width:100%;">تحقق من الإجابة</button>
            <div id="result${idx}"></div>
        `;
        grid.appendChild(card);
    });
}

async function submitExercise(exId, idx) {
    const answer = document.getElementById('answer' + idx).value;
    const res = await fetch('/api/exercises/submit', {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify({ exercise_id: exId, answer })
    });
    
    if(res.ok) {
        const data = await res.json();
        const resultDiv = document.getElementById('result' + idx);
        resultDiv.className = data.correct ? 'result correct' : 'result incorrect';
        resultDiv.innerHTML = `
            <strong>${data.correct ? '✅ صحيح!' : '❌ خاطئ'}</strong><br>
            الإجابة الصحيحة: <strong>${data.correct_answer}</strong><br>
            ${data.explanation}
        `;
    }
}
