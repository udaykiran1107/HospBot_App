function appendMessage(sender, message, isUser = false) {
  const chatBox = document.getElementById("chat-box");
  const msg = document.createElement("div");
  msg.className = `message ${isUser ? "user" : "bot"}`;

  const avatar = document.createElement("div");
  avatar.className = `avatar ${isUser ? "user" : "bot"}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (!isUser) {
    // Parse bot message with Markdown
    let html = marked.parse(message);
    // Strip <pre><code> tags to avoid monospaced font
    html = html.replace(/<pre><code[^>]*>/g, '').replace(/<\/code><\/pre>/g, '');
    bubble.innerHTML = html;
  } else {
    bubble.textContent = message;
  }

  msg.appendChild(avatar);
  msg.appendChild(bubble);
  chatBox.appendChild(msg);
  chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
  const input = document.getElementById("user-input");
  const message = input.value.trim();
  if (!message) return;

  appendMessage("You", message, true);
  input.value = "";

  showTyping();

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });

    const data = await response.json();
    hideTyping();
    appendMessage("Bot", data.response, false);
  } catch (error) {
    hideTyping();
    appendMessage("Bot", "❌ Error contacting the bot.", false);
  }
}

function showTyping() {
  const chatBox = document.getElementById("chat-box");
  const typingMsg = document.createElement("div");
  typingMsg.className = "message bot typing-indicator";
  typingMsg.innerHTML = `
    <div class="avatar bot"></div>
    <div class="bubble">
      <span></span><span></span><span></span>
    </div>
  `;
  chatBox.appendChild(typingMsg);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function hideTyping() {
  const typingIndicator = document.querySelector(".typing-indicator");
  if (typingIndicator) typingIndicator.remove();
}

function updateClock() {
  const clockEl = document.getElementById("clock");
  const now = new Date();
  const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  clockEl.textContent = timeString;
}
setInterval(updateClock, 1000);
updateClock();

// Toggle Chatbox
document.getElementById("chat-button").addEventListener("click", () => {
  const chatWindow = document.getElementById("chat-window");
  chatWindow.classList.toggle("hidden");
});
