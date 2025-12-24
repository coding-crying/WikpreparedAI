import webview
import threading
import json
import os
import sys
from backend import WikiBackend

# Initialize Backend
backend = WikiBackend.get_instance()

class Api:
    def __init__(self):
        self.is_thinking = False

    def init_app(self):
        """Called by JS when loaded."""
        zim, model = backend.initialize_paths()
        status = backend.load_resources()
        return {
            "zim_path": zim if zim else "Not Found",
            "model_path": model if model else "Not Found", 
            "status": status
        }

    def send_message(self, text, mode="wiki"):
        """Main interaction entry point."""
        threading.Thread(target=self._process_message, args=(text, mode)).start()
        return "Processing..."

    def _process_message(self, text, mode):
        # Notify UI: User message accepted
        # window.evaluate_js(f"addStats('Processing: {text[:20]}...')")

        history = [{"role": "user", "content": text}]
        
        if mode == "chat":
            self._stream_response(history)
            return

        # Wiki Mode Logic
        self._update_log("Brainstorming search terms...")
        
        prompt = f"Generate 3 simple search keywords for: {text}\nOutput only the keywords."
        keywords_raw = backend.run_llm([{"role": "user", "content": prompt}], max_tokens=50)
        
        keywords = [k.strip() for k in keywords_raw.split('\n') if k.strip()]
        keywords = keywords[:3]
        if not keywords: keywords = [text]
        
        self._update_log(f"Searching: {keywords}...")
        
        candidates = []
        for k in keywords:
            candidates.extend(backend.search_exact(k, limit=2))
        
        # Deduplicate
        candidates = list(set(candidates))
        
        context = ""
        if candidates:
            self._update_log(f"Reading {len(candidates)} articles...")
            for c in candidates:
                content = backend.get_article_content(c, max_length=2000)
                context += f"\nArticle: {c}\n{content}\n"
        else:
            self._update_log("No articles found. Using memory.")

        system_msg = "You are a helpful assistant."
        if context:
            system_msg += f"\nContext from local Wiki:\n{context}"
        
        messages = [{"role": "system", "content": system_msg}] + history
        self._stream_response(messages)

    def _stream_response(self, messages):
        self._update_log("Generating answer...")
        
        def callback(token):
            # Escape for JS
            safe_token = json.dumps(token)
            window.evaluate_js(f"appendToken({safe_token})")

        backend.run_llm(messages, stream=True, callback=callback)
        self._update_log("Done.")

    def _update_log(self, text):
        safe_text = json.dumps(text)
        window.evaluate_js(f"setStatus({safe_text})")

# --- HTML/CSS Frontend ---
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        :root {
            --bg: #121212;
            --surface: #1E1E1E;
            --primary: #BB86FC;
            --text: #E0E0E0;
        }
        body {
            background-color: var(--bg);
            color: var(--text);
            font-family: 'Segoe UI', system-ui, sans-serif;
            margin: 0;
            display: flex;
            flex-direction: column;
            height: 100vh;
        }
        #chat-container {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            scroll-behavior: smooth;
        }
        .message {
            margin-bottom: 15px;
            padding: 10px 15px;
            border-radius: 10px;
            max-width: 80%;
            line-height: 1.5;
            animation: fadeIn 0.3s ease;
        }
        .user-msg {
            background-color: #2b2b2b;
            margin-left: auto;
            border-bottom-right-radius: 2px;
        }
        .ai-msg {
            background-color: var(--surface);
            margin-right: auto;
            border-bottom-left-radius: 2px;
        }
        #input-area {
            background-color: var(--surface);
            padding: 20px;
            display: flex;
            gap: 10px;
        }
        input {
            flex: 1;
            padding: 12px;
            border-radius: 25px;
            border: 1px solid #333;
            background: #2b2b2b;
            color: white;
            outline: none;
        }
        input:focus { border-color: var(--primary); }
        button {
            padding: 0 20px;
            border-radius: 25px;
            border: none;
            background: var(--primary);
            color: black;
            font-weight: bold;
            cursor: pointer;
        }
        #status-bar {
            font-size: 0.8em;
            color: #888;
            padding: 0 20px 5px 20px;
            background-color: var(--surface);
        }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; } }
    </style>
</head>
<body>
    <div id="chat-container">
        <div class="message ai-msg">Hello! I am ready to search your offline ZIM archive.</div>
    </div>
    <div id="status-bar">Ready</div>
    <div id="input-area">
        <input type="text" id="prompt" placeholder="Ask a question..." onkeypress="handleEnter(event)">
        <button onclick="sendMsg()">Send</button>
    </div>

    <script>
        let currentAiMsg = null;

        window.addEventListener('pywebviewready', function() {
            pywebview.api.init_app().then(response => {
                setStatus(`Wiki: ${response.zim_path} | Model: ${response.status.model || 'Waiting'}`);
            });
        });

        function handleEnter(e) {
            if (e.key === 'Enter') sendMsg();
        }

        function sendMsg() {
            const input = document.getElementById('prompt');
            const text = input.value.trim();
            if (!text) return;

            addMessage(text, 'user-msg');
            input.value = '';
            
            // Create placeholder for AI
            currentAiMsg = addMessage('', 'ai-msg');
            
            pywebview.api.send_message(text);
        }

        function addMessage(text, className) {
            const div = document.createElement('div');
            div.className = `message ${className}`;
            div.innerText = text;
            document.getElementById('chat-container').appendChild(div);
            scrollToBottom();
            return div;
        }

        function appendToken(token) {
            if (currentAiMsg) {
                currentAiMsg.innerText += token;
                scrollToBottom();
            }
        }

        function setStatus(text) {
            document.getElementById('status-bar').innerText = text;
        }

        function scrollToBottom() {
            const container = document.getElementById('chat-container');
            container.scrollTop = container.scrollHeight;
        }
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    api = Api()
    window = webview.create_window(
        'WikiPreparedAI (Portable)', 
        html=HTML,
        js_api=api,
        width=1000,
        height=700,
        resizable=True
    )
    webview.start(debug=True)
