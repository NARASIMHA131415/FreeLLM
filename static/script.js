const messagesContainer = document.getElementById('messages-container');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat-btn');

let chatHistory = [];

userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    const welcomeScreen = document.querySelector('.welcome-screen');
    if (welcomeScreen) welcomeScreen.remove();

    appendMessage('user', text);
    userInput.value = '';
    userInput.style.height = 'auto';
    
    userInput.disabled = true;
    sendBtn.disabled = true;

    // Create AI message bubble and an empty content div for streaming
    const aiMsgDiv = appendMessage('ai', '');
    const contentDiv = aiMsgDiv.querySelector('.content');

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: text,
                history: chatHistory
            })
        });

        if (!response.ok) throw new Error('API Error');

        // Read the stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullResponse = "";

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        fullResponse += data.text;
                        // Update UI in real-time
                        contentDiv.innerHTML = marked.parse(fullResponse);
                        messagesContainer.scrollTop = messagesContainer.scrollHeight;
                    } catch (e) {
                        console.error("Error parsing stream chunk", e);
                    }
                }
            }
        }
        
        chatHistory.push({ role: 'user', content: text });
        chatHistory.push({ role: 'assistant', content: fullResponse });

    } catch (error) {
        contentDiv.innerHTML = `<span style="color: #ff4d4d;">Error: ${error.message}</span>`;
    } finally {
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();
    }
}

function appendMessage(role, text) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}`;
    msgDiv.innerHTML = `
        <div class="avatar">${role === 'user' ? 'U' : 'AI'}</div>
        <div class="content">${role === 'ai' ? marked.parse(text) : text}</div>
    `;
    messagesContainer.appendChild(msgDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    return msgDiv;
}

function useSuggestion(element) {
    userInput.value = element.innerText;
    sendMessage();
}

sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});
newChatBtn.addEventListener('click', () => {
    messagesContainer.innerHTML = `
        <div class="welcome-screen">
            <div class="welcome-icon">🚀</div>
            <h2>How can I help you today?</h2>
            <div class="suggestion-grid">
                <div class="suggestion" onclick="useSuggestion(this)">Write a professional email</div>
                <div class="suggestion" onclick="useSuggestion(this)">Explain quantum computing</div>
                <div class="suggestion" onclick="useSuggestion(this)">Debug my Python code</div>
                <div class="suggestion" onclick="useSuggestion(this)">Summarize a long article</div>
            </div>
        </div>
    `;
    chatHistory = [];
});