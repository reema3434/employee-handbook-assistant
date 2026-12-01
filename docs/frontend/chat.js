const form = document.querySelector("form");
const input = document.querySelector("#question");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const buttons = Array.from(document.querySelectorAll("button"));
let history = [];
let pending = false;

function addMessage(role, text, sources = []) {
  const message = document.createElement("article");
  message.className = `message ${role}`;
  message.setAttribute("aria-label", role === "user" ? "سؤالك" : "رد المساعد");
  const body = document.createElement("p");
  body.dir = "auto";
  body.textContent = text;
  message.append(body);

  for (const source of sources) {
    const details = document.createElement("details");
    const title = document.createElement("summary");
    title.dir = "auto";
    title.textContent = source.id;
    const passage = document.createElement("p");
    passage.dir = "auto";
    passage.textContent = source.text;
    details.append(title, passage);
    message.append(details);
  }
  messages.append(message);
  messages.scrollTop = messages.scrollHeight;
}

async function ask(question) {
  if (!question || pending) return;
  pending = true;
  input.value = "";
  buttons.forEach(button => { button.disabled = true; });
  status.hidden = false;
  status.className = "";
  status.textContent = "جاري تجهيز الرد…";
  addMessage("user", question);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, history }),
    });
    if (!response.ok) throw new Error("Chat request failed");
    const data = await response.json();
    addMessage("assistant", data.answer, data.sources);
    history = data.history;
    status.hidden = true;
  } catch {
    status.className = "error";
    status.textContent = "تعذّر الحصول على رد. تأكدي أن الخادم يعمل ثم حاولي مرة ثانية.";
    input.value = question;
  } finally {
    pending = false;
    buttons.forEach(button => { button.disabled = false; });
    input.focus();
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  ask(input.value.trim());
});
document.querySelectorAll("[data-question]").forEach(button => {
  button.addEventListener("click", () => ask(button.dataset.question));
});
