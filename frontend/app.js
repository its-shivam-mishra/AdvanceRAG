document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const loginOverlay = document.getElementById('login-overlay');
    const appContainer = document.getElementById('app-container');
    const loginForm = document.getElementById('login-form');
    const loginError = document.getElementById('login-error');
    const userBadge = document.getElementById('user-badge');
    const logoutBtn = document.getElementById('logout-btn');
    
    const fileInput = document.getElementById('file-input');
    const uploadArea = document.getElementById('upload-area');
    const uploadStatus = document.getElementById('upload-status');
    
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatHistory = document.getElementById('chat-history');
    const sendBtn = document.getElementById('send-btn');
    const sessionInfo = document.getElementById('session-info');

    let token = localStorage.getItem('token');
    let sessionId = null;

    // Initialize
    if (token) {
        showApp();
    }

    // --- Authentication ---
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        loginError.classList.add('hidden');
        
        try {
            const formData = new URLSearchParams();
            formData.append('username', username);
            formData.append('password', password);

            const res = await fetch('/token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: formData
            });

            if (!res.ok) throw new Error('Invalid credentials');
            
            const data = await res.json();
            token = data.access_token;
            localStorage.setItem('token', token);
            showApp();
        } catch (err) {
            loginError.textContent = err.message;
            loginError.classList.remove('hidden');
        }
    });

    logoutBtn.addEventListener('click', () => {
        localStorage.removeItem('token');
        token = null;
        sessionId = null;
        loginOverlay.classList.remove('hidden');
        appContainer.classList.add('hidden');
    });

    async function showApp() {
        loginOverlay.classList.add('hidden');
        appContainer.classList.remove('hidden');
        
        // Decode simple JWT payload to get role (hacky but works for UI display)
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            userBadge.textContent = payload.role || 'User';
        } catch(e) {
            userBadge.textContent = 'User';
        }

        if (!sessionId) {
            await createSession();
        }
    }

    // --- Chat Sessions ---
    async function createSession() {
        try {
            const res = await fetch('/api/v1/chat/sessions', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (!res.ok) {
                if(res.status === 401) logoutBtn.click();
                throw new Error('Failed to create session');
            }
            const data = await res.json();
            sessionId = data.session_id;
            sessionInfo.textContent = `Session: ${sessionId.substring(0,8)}...`;
        } catch (err) {
            console.error(err);
            sessionInfo.textContent = 'Error connecting.';
        }
    }

    // --- File Uploads ---
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            uploadFiles(e.dataTransfer.files);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFiles(e.target.files);
        }
    });

    async function uploadFiles(files) {
        uploadStatus.className = 'status-message';
        uploadStatus.textContent = `Uploading ${files.length} file(s)...`;

        const formData = new FormData();
        formData.append('file', files[0]);
        // In a real app we might prompt for these, hardcoding for demo
        // formData.append('department', 'General');
        // formData.append('tenant', 'TenantA');

        try {
            const res = await fetch('/api/v1/documents/upload', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` },
                body: formData
            });
            
            if (!res.ok) throw new Error('Upload failed');
            
            const data = await res.json();
            uploadStatus.classList.add('success');
            uploadStatus.textContent = 'Upload successful!';
        } catch (err) {
            uploadStatus.classList.add('error');
            uploadStatus.textContent = err.message;
        }
    }

    // --- Chat Interface ---
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.dispatchEvent(new Event('submit'));
        }
    });

    function appendMessage(role, content, id = null) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${role}`;
        if (id) msgDiv.id = id;
        
        const avatarDiv = document.createElement('div');
        avatarDiv.className = 'avatar';
        avatarDiv.textContent = role === 'user' ? 'U' : 'AI';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'content';
        
        // Very basic markdown formatting
        let formatted = content
            .replace(/\n/g, '<br>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/`(.*?)`/g, '<pre>$1</pre>');
            
        contentDiv.innerHTML = `<p>${formatted}</p>`;
        
        msgDiv.appendChild(avatarDiv);
        msgDiv.appendChild(contentDiv);
        chatHistory.appendChild(msgDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
        return contentDiv;
    }

    function addTypingIndicator() {
        const id = 'typing-' + Date.now();
        const msgDiv = document.createElement('div');
        msgDiv.className = `message system`;
        msgDiv.id = id;
        
        msgDiv.innerHTML = `
            <div class="avatar">AI</div>
            <div class="content typing-indicator">
                <span></span><span></span><span></span>
            </div>
        `;
        chatHistory.appendChild(msgDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
        return id;
    }

    function removeMessage(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const message = chatInput.value.trim();
        if (!message || !sessionId) return;

        // Optimistic UI update
        appendMessage('user', message);
        chatInput.value = '';
        sendBtn.disabled = true;
        
        const typingId = addTypingIndicator();

        try {
            const res = await fetch('/api/v1/chat/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    session_id: sessionId,
                    message: message
                })
            });

            if (!res.ok) throw new Error('Failed to send message');

            const reader = res.body.getReader();
            const decoder = new TextDecoder('utf-8');
            let assistantMsgId = null;
            let assistantContentDiv = null;
            let fullText = "";

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                
                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');
                
                for (const line of lines) {
                    if (line.trim().startsWith('data: ')) {
                        const dataStr = line.trim().substring(6).trim();
                        if (dataStr === '[DONE]') break;
                        
                        try {
                            const data = JSON.parse(dataStr);
                            
                            // Remove typing indicator on first valid event
                            if (typingId) {
                                removeMessage(typingId);
                            }

                            // If this is the final composition node, render it
                            if (data.node === 'compose' && data.content) {
                                const content = data.content;
                                if (!assistantMsgId) {
                                    assistantMsgId = 'msg-' + Date.now();
                                    assistantContentDiv = appendMessage('assistant', content, assistantMsgId);
                                } else {
                                    // Update existing (in case of streaming tokens, though our compose currently sends the full block)
                                    let formatted = content
                                        .replace(/\n/g, '<br>')
                                        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                                        .replace(/`(.*?)`/g, '<pre>$1</pre>');
                                    assistantContentDiv.innerHTML = `<p>${formatted}</p>`;
                                }
                            }
                            
                            // Handling gate pausing and slot filling
                            if ((data.node === 'devops_approval_gate' || data.node === 'devops_slot_filling') && data.content) {
                                if (!assistantMsgId) {
                                    appendMessage('assistant', data.content);
                                }
                            }
                            
                            // Handling direct answers
                            if (data.node === 'classifier' && data.content) {
                                if (!assistantMsgId) {
                                    appendMessage('assistant', data.content);
                                }
                            }

                        } catch (e) {
                            console.error('Error parsing SSE json', e);
                        }
                    }
                }
            }
        } catch (err) {
            removeMessage(typingId);
            appendMessage('system', 'Error: ' + err.message);
        } finally {
            sendBtn.disabled = false;
            removeMessage(typingId); // Safe fallback
        }
    });
});
