// Chat history: [{role: "user"|"model", text: "..."}]
let chatHistory = [];
let currentMode = "default";
let isProcessing = false;
let currentTheme = "ocean"; // Default theme

// DOM Elements
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const modeSelect = document.getElementById("mode-select");
const statusText = document.getElementById("status-text");
const clearButton = document.getElementById("clear-button");
const dropdownButton = document.getElementById("dropdown-button");
const dropdownMenu = document.getElementById("dropdown-menu");
const dropdownItems = dropdownMenu ? dropdownMenu.querySelectorAll(".dropdown-item") : [];
const dropdownText = dropdownButton ? dropdownButton.querySelector(".dropdown-text") : null;

// Auto-resize textarea
messageInput.addEventListener("input", function () {
    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 150) + "px";
});

// Custom Dropdown Functionality - Only if elements exist
if (dropdownButton && dropdownMenu && dropdownText) {
    dropdownButton.addEventListener("click", function (e) {
        e.stopPropagation();
        e.preventDefault();
        dropdownMenu.classList.toggle("show");
        dropdownButton.classList.toggle("active");
    });

    // Close dropdown when clicking outside
    document.addEventListener("click", function (e) {
        if (dropdownButton && dropdownMenu && !e.target.closest(".custom-dropdown")) {
            dropdownMenu.classList.remove("show");
            dropdownButton.classList.remove("active");
        }
    });

    // Handle dropdown item selection
    dropdownItems.forEach(item => {
        item.addEventListener("click", function (e) {
            e.stopPropagation();
            const value = this.getAttribute("data-value");

            // Update select element
            if (modeSelect) {
                modeSelect.value = value;
            }

            // Update dropdown button text
            if (dropdownText) {
                dropdownText.textContent = this.textContent.trim();
            }

            // Update selected item
            dropdownItems.forEach(i => i.classList.remove("selected"));
            this.classList.add("selected");

            // Close dropdown
            if (dropdownMenu && dropdownButton) {
                dropdownMenu.classList.remove("show");
                dropdownButton.classList.remove("active");
            }

            // Trigger mode change
            handleModeChange(value);
        });
    });
}

// Handle mode change with animation
function handleModeChange(value) {
    const previousMode = currentMode;
    currentMode = value;

    // Add switching animation class
    dropdownButton.classList.add("switching");

    // Update status with mode name formatting
    const modeName = value.charAt(0).toUpperCase() + value.slice(1).replace(/_/g, ' ');
    updateStatus(`✨ Mode switched to: ${modeName}`);

    // Remove animation class after animation completes
    setTimeout(() => {
        dropdownButton.classList.remove("switching");
    }, 700);

    // Add visual feedback with a brief glow effect
    const header = document.querySelector('.header');
    if (header) {
        header.style.boxShadow =
            '0 8px 32px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(255, 255, 255, 0.1) inset, inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 0 60px rgba(35, 181, 211, 0.4)';

        setTimeout(() => {
            header.style.boxShadow = '';
        }, 800);
    }
}

// Sync dropdown with select changes (for compatibility)
if (modeSelect && dropdownText) {
    modeSelect.addEventListener("change", function () {
        handleModeChange(this.value);
        if (dropdownText) {
            dropdownText.textContent = this.options[this.selectedIndex].text;
        }
        if (dropdownItems.length > 0) {
            dropdownItems.forEach(item => {
                item.classList.remove("selected");
                if (item.getAttribute("data-value") === this.value) {
                    item.classList.add("selected");
                }
            });
        }
    });
}

// Handle form submission
chatForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    const message = messageInput.value.trim();
    if (!message || isProcessing) return;

    await sendMessage(message);
});

// Send message to backend
async function sendMessage(message) {
    isProcessing = true;
    updateUIForSending(message);

    try {
        // Add user message to history
        chatHistory.push({ role: "user", text: message });

        // Show user message in UI
        addMessageToChat("user", message);

        // Clear input
        messageInput.value = "";
        messageInput.style.height = "auto";

        updateStatus("Thinking...");
        sendButton.disabled = true;

        // Call API
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                message: message,
                history: chatHistory,
                mode: currentMode,
            }),
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || "Failed to get response");
        }

        const data = await response.json();

        // Add assistant response to history
        chatHistory.push({ role: "model", text: data.reply });

        // Show assistant response in UI
        addMessageToChat("model", data.reply);

        updateStatus("Ready");
    } catch (error) {
        console.error("Error:", error);
        addMessageToChat("error", `Error: ${error.message}`);
        updateStatus("Error occurred");
    } finally {
        isProcessing = false;
        sendButton.disabled = false;
        messageInput.focus();
    }
}

// Update UI when sending
function updateUIForSending(message) {
    // Remove welcome message if present
    const welcomeMsg = chatMessages.querySelector(".welcome-message");
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
}

// Add message to chat UI
function addMessageToChat(role, text) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${role}-message`;

    if (role === "user") {
        messageDiv.innerHTML = `
            <div class="message-content">
                <div class="message-text">${escapeHtml(text)}</div>
            </div>
        `;
    } else if (role === "error") {
        messageDiv.innerHTML = `
            <div class="message-content error-content">
                <div class="message-text">${escapeHtml(text)}</div>
            </div>
        `;
    } else {
        // Model response - format code blocks
        const formattedText = formatCodeBlocks(escapeHtml(text));
        messageDiv.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-text">${formattedText}</div>
            </div>
        `;
    }

    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Format code blocks with syntax highlighting
function formatCodeBlocks(text) {
    // Convert markdown code blocks to HTML
    text = text.replace(/```(\w+)?\n([\s\S]*?)```/g, function (match, lang, code) {
        const language = lang || "text";
        return `<pre class="code-block"><code class="language-${language}">${code.trim()}</code></pre>`;
    });

    // Convert inline code
    text = text.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>');

    // Convert newlines to <br>
    text = text.replace(/\n/g, "<br>");

    return text;
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// Update status text
function updateStatus(text) {
    statusText.textContent = text;
}

// Clear chat
clearButton.addEventListener("click", function () {
    chatHistory = [];
    chatMessages.innerHTML = `
        <div class="welcome-message">
            <div class="welcome-icon">💻</div>
            <h2>Welcome to Developer Assistant</h2>
            <p>Chat cleared. Ask me anything!</p>
        </div>
    `;
    updateStatus("Ready");
});

// Handle Enter key (submit) vs Shift+Enter (new line)
messageInput.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        chatForm.dispatchEvent(new Event("submit"));
    }
});

// Focus input on load
window.addEventListener("load", function () {
    messageInput.focus();
    initializeTheme();
});

// Theme Switcher Functionality
function initializeTheme() {
    // Load saved theme from localStorage
    const savedTheme = localStorage.getItem("theme") || "ocean";
    applyTheme(savedTheme);
    
    // Theme button and menu elements
    const themeButton = document.getElementById("theme-button");
    const themeMenu = document.getElementById("theme-menu");
    const themeItems = themeMenu ? themeMenu.querySelectorAll(".theme-item") : [];

    if (!themeButton || !themeMenu) return;

    // Toggle theme menu
    themeButton.addEventListener("click", function (e) {
        e.stopPropagation();
        e.preventDefault();
        themeMenu.classList.toggle("show");
        themeButton.classList.toggle("active");
    });

    // Close theme menu when clicking outside
    document.addEventListener("click", function (e) {
        if (themeButton && themeMenu && !e.target.closest(".theme-selector")) {
            themeMenu.classList.remove("show");
            themeButton.classList.remove("active");
        }
    });

    // Handle theme item selection
    themeItems.forEach(item => {
        item.addEventListener("click", function (e) {
            e.stopPropagation();
            const themeValue = this.getAttribute("data-theme");
            applyTheme(themeValue);
            
            // Update active state
            themeItems.forEach(i => i.classList.remove("active"));
            this.classList.add("active");
            
            // Close menu
            themeMenu.classList.remove("show");
            themeButton.classList.remove("active");
            
            // Show visual feedback
            showThemeChangeAnimation();
        });
    });
}

// Apply theme to the document
function applyTheme(theme) {
    currentTheme = theme;
    
    // Set data-theme attribute on html element
    document.documentElement.setAttribute("data-theme", theme);
    document.body.setAttribute("data-theme", theme);
    
    // Save to localStorage
    localStorage.setItem("theme", theme);
    
    // Update active theme item
    const themeItems = document.querySelectorAll(".theme-item");
    themeItems.forEach(item => {
        if (item.getAttribute("data-theme") === theme) {
            item.classList.add("active");
        } else {
            item.classList.remove("active");
        }
    });
    
    // Smooth transition effect
    document.body.style.transition = "background 0.5s cubic-bezier(0.4, 0, 0.2, 1)";
}

// Show animation when theme changes
function showThemeChangeAnimation() {
    const header = document.querySelector('.header');
    if (header) {
        // Add a brief pulse effect
        header.style.transition = "box-shadow 0.5s ease-out";
        header.style.boxShadow = 
            '0 8px 32px rgba(0, 0, 0, 0.4), ' +
            '0 0 0 1px rgba(255, 255, 255, 0.1) inset, ' +
            'inset 0 1px 0 rgba(255, 255, 255, 0.2), ' +
            '0 0 60px var(--primary-color)';
        
        setTimeout(() => {
            header.style.boxShadow = '';
        }, 800);
    }
}

