const chatBox = document.getElementById('chat-box');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const chatButton = document.getElementById('chat-submit');
let thinkingBool = false;

function addMessage(text, sender) {
    const message = document.createElement('div');
    message.classList.add('chat-message', sender);
    message.style.whiteSpace = "pre-wrap"
    message.textContent = text;
    chatBox.appendChild(message);
    chatBox.scrollTop = chatBox.scrollHeight; // Auto-scroll
}

// Example: bot welcome message
addMessage("Hello! I'm your assistant.", "bot");

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    if (thinkingBool) return;
    thinkingBool = true;
    chatButton.toggleAttribute("disabled");
    chatButton.textContent = "Thinking...";
    const userMessage = chatInput.value.trim();
    if(userMessage === "") return;
    addMessage(userMessage, "user");
    chatInput.value = "";

    // Simulate bot reply
    fetch("/api/call", {
        method: "POST",
        headers: { "Content-Type": "text/plain" },
        body: userMessage //as String, not enconded into JSON
    })
        .then(response => response.text())
        .then(data => {
            console.log(`Server response:, ${data}`);
            addMessage(`Server response:, ${data}`, "bot");
        })
        .finally(() => {
            thinkingBool = false;
            chatButton.toggleAttribute("disabled");
            chatButton.textContent = "Send";
        });
});