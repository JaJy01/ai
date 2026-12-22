(() => {
  const list = document.querySelector("#shared-memory-list");
  const status = document.querySelector("#shared-memory-status");
  const input = document.querySelector("#shared-memory-new");
  const addButton = document.querySelector("#shared-memory-add");
  const refreshButton = document.querySelector("#shared-memory-refresh");
  if (!list || !status || !input || !addButton) return;

  let loaded = false;

  function setStatus(message) {
    status.textContent = message;
  }

  function formatDate(value) {
    const date = new Date(Number(value) * 1000);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleDateString("it-IT", {
      day: "2-digit", month: "2-digit", year: "numeric",
    });
  }

  function errorMessage(result, fallback) {
    const message = result.error || fallback;
    if (!result.error_id) return message;
    return `${message} Codice errore: ${result.error_id}.`;
  }

  function render(memories) {
    list.replaceChildren();
    if (!memories.length) {
      const empty = document.createElement("li");
      empty.className = "shared-memory-empty";
      empty.textContent = "Nessun ricordo salvato.";
      list.append(empty);
      return;
    }
    memories.forEach((memory) => {
      const row = document.createElement("li");
      row.className = "shared-memory-row";
      const text = document.createElement("span");
      text.textContent = memory.text;
      const date = document.createElement("small");
      date.textContent = formatDate(memory.updated_at || memory.created_at);
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "telegram-action";
      edit.textContent = "Modifica";
      edit.addEventListener("click", () => editMemory(memory, row));
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "telegram-action telegram-disconnect";
      remove.textContent = "Elimina";
      remove.addEventListener("click", () => removeMemory(memory));
      row.append(text, date, edit, remove);
      list.append(row);
    });
  }

  async function load() {
    setStatus("Caricamento dei ricordi…");
    try {
      const response = await fetch("/api/memories");
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Memoria non disponibile.");
      render(result.memories || []);
      loaded = true;
      setStatus("");
    } catch (error) {
      loaded = false;
      setStatus(error.message);
    }
  }

  async function save(payload, method = "POST") {
    addButton.disabled = true;
    try {
      const response = await fetch("/api/memories", {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(errorMessage(result, "Salvataggio non riuscito."));
      }
      render(result.memories || []);
      loaded = true;
      return result;
    } finally {
      addButton.disabled = false;
    }
  }

  async function addMemory() {
    const text = input.value.trim();
    if (!text) return;
    setStatus("Salvataggio…");
    try {
      const result = await save({ action: "save", text });
      input.value = "";
      setStatus(result.already_saved ? "Questo ricordo è già in memoria." : "Ricordo salvato.");
    } catch (error) {
      setStatus(error.message);
    }
  }

  async function removeMemory(memory) {
    if (!confirm("Vuoi eliminare questo ricordo?")) return;
    setStatus("Eliminazione…");
    try {
      await fetch(`/api/memories?id=${encodeURIComponent(memory.id)}`, {
        method: "DELETE",
      }).then(async (response) => {
        const result = await response.json();
        if (!response.ok) {
          throw new Error(errorMessage(result, "Eliminazione non riuscita."));
        }
        render(result.memories || []);
      });
      setStatus("Ricordo eliminato.");
    } catch (error) {
      setStatus(error.message);
    }
  }

  function editMemory(memory, row) {
    row.replaceChildren();
    const edit = document.createElement("input");
    edit.type = "text";
    edit.maxLength = 1000;
    edit.value = memory.text;
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "telegram-action";
    confirm.textContent = "Salva";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "telegram-action";
    cancel.textContent = "Annulla";
    confirm.addEventListener("click", async () => {
      const text = edit.value.trim();
      if (!text) return;
      setStatus("Salvataggio…");
      try {
        await save({ action: "update", id: memory.id, text });
        setStatus("Ricordo aggiornato.");
      } catch (error) {
        setStatus(error.message);
      }
    });
    cancel.addEventListener("click", () => {
      if (loaded) void load();
    });
    row.append(edit, confirm, cancel);
    edit.focus();
  }

  window.nokkLoadSharedMemories = () => {
    if (!loaded) return load();
    return undefined;
  };
  addButton.addEventListener("click", () => void addMemory());
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      void addMemory();
    }
  });
  refreshButton?.addEventListener("click", () => void load());
})();
