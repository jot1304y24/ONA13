const chatBox = document.getElementById('chat-box');
const input = document.getElementById('user-input');
const themeToggle = document.getElementById('theme-toggle');
let typingIndicator = null;

// Dark/Light mode toggle
themeToggle.addEventListener('click', () => {
    document.body.classList.toggle('dark-mode');
    themeToggle.innerHTML = document.body.classList.contains('dark-mode') ?
        '<i class="fas fa-sun"></i>' :
        '<i class="fas fa-moon"></i>';
});

function appendMessage(sender, text, isTyping = false) {
    const div = document.createElement('div');
    div.className = `message ${sender}`;

    if (isTyping) {
        div.classList.add('typing');
        const typingText = document.createTextNode('UniBot anaandika ');
        div.appendChild(typingText);
        const dots = document.createElement('span');
        dots.className = 'typing-dots';
        div.appendChild(dots);
    } else {
        // Secure against XSS/HTML injection: Use textContent + DOMPurify
        const purifiedText = DOMPurify.sanitize(text, { ALLOWED_TAGS: [] }); // No HTML allowed
        div.textContent = purifiedText.replace(/\n/g, ' '); // Use textContent instead of innerHTML

        // Add emoji replacement if needed (safe)
        // ... (keep your emoji code if any, but use textContent)

        // Add timestamp
        const timeDiv = document.createElement('div');
        timeDiv.className = 'timestamp';
        timeDiv.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        div.appendChild(timeDiv);
    }

    chatBox.appendChild(div);
    chatBox.scrollTo({ top: chatBox.scrollHeight, behavior: 'smooth' });
    return div;
}

function showTyping() {
    if (typingIndicator) return;
    typingIndicator = appendMessage('bot', '', true);
}

function hideTyping() {
    if (typingIndicator) {
        typingIndicator.remove();
        typingIndicator = null;
    }
}

async function sendMessage() {
    let message = input.value.trim();
    if (!message) return;

    // Frontend input validation (against abuse)
    if (message.length > 500) {
        alert("Ujumbe ni mrefu sana!");
        return;
    }

    appendMessage('user', message);
    input.value = '';
    showTyping();

    try {
        const res = await fetch('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });

        const data = await res.json();
        hideTyping();
        appendMessage('bot', data.reply || "Kuna shida kidogo... jaribu tena.");
    } catch (err) {
        hideTyping();
        appendMessage('bot', "Mtandao umekwama. Jaribu tena baadaye.");
    }
}

input.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

input.focus();