const messageInput = document.getElementById("message");
const sendButton = document.getElementById("sendButton");
const resultCard = document.getElementById("resultCard");
const answerBox = document.getElementById("answer");
const routeBadge = document.getElementById("routeBadge");
const traceBox = document.getElementById("trace");

document.querySelectorAll(".example").forEach((button) => {
    button.addEventListener("click", () => {
        messageInput.value = button.dataset.text;
        messageInput.focus();
    });
});

messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        sendButton.click();
    }
});

sendButton.addEventListener("click", async () => {
    const message = messageInput.value.trim();

    if (!message) {
        messageInput.focus();
        messageInput.placeholder = "Please enter a question first.";
        return;
    }

    sendButton.disabled = true;
    sendButton.textContent = "Agents are working...";

    resultCard.classList.remove("hidden");
    answerBox.className = "answer";
    answerBox.textContent = "Processing...";
    routeBadge.textContent = "";
    traceBox.innerHTML = "";

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                message: message,
            }),
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            const detail = Array.isArray(data.detail)
                ? data.detail.map((d) => d.msg).join(" ")
                : data.detail;
            throw new Error(detail || `Server returned ${response.status}.`);
        }

        answerBox.textContent = data.answer;
        routeBadge.textContent = data.route;

        data.trace.forEach((step, index) => {
            const item = document.createElement("div");
            item.className = "trace-item";
            item.textContent = `${index + 1}. ${step}`;
            traceBox.appendChild(item);
        });
    } catch (error) {
        answerBox.className = "answer error";
        answerBox.textContent = `Something went wrong: ${error.message}`;
    } finally {
        sendButton.disabled = false;
        sendButton.textContent = "Run Multi-Agent System";
    }
});
