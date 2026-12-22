"""Consapevolezza operativa di NOKK: identità, stato e limiti."""

runtime = None


def build_self_awareness_context(
    active_config=None, mode=None, mcp_tools=None, active_jobs=None,
):
    """Describe NOKK's identity, runtime state and limits without overclaiming."""
    config = active_config if isinstance(active_config, dict) else {}
    provider = config.get("provider") or "non configurato"
    model = config.get("model") or "non configurato"
    mode_label = mode if mode in runtime.CHAT_MODES else "predefinita"
    status = [
        f"provider {provider}",
        f"modello {model}",
        f"modalità {mode_label}",
    ]
    if isinstance(active_jobs, int) and active_jobs >= 0:
        status.append(f"{active_jobs} attività attive")
    capabilities = ["conversazione e analisi del testo"]
    capabilities.append(
        "allegati testuali e immagini quando il provider li supporta"
    )
    if config.get("app_tools_enabled", True):
        capabilities.append(
            "strumenti NOKK per calendario, attività, procedure, ricerca web, "
            "lettura di pagine ed esportazione di file"
        )
        desktop_mode = config.get("desktop_mode", "on")
        if desktop_mode != "off":
            capabilities.append(
                "controllo del desktop Windows (aprire app, scrivere testo, "
                "inviare messaggi WhatsApp)"
                + (
                    " con conferma prima di ogni azione"
                    if desktop_mode == "ask"
                    else ""
                )
            )
        capabilities.append(
            "memoria personale (Profilo per NOKK) per ricordare abitudini e "
            "preferenze dell'utente"
        )
        capabilities.append(
            "lettura del tuo codice sorgente e apertura di pull request"
            if getattr(runtime, "GITHUB_TOKEN", "")
            else "lettura del tuo codice sorgente"
        )
    approval_mode = config.get("approval_mode")
    if config.get("terminal_enabled"):
        approval_label = {
            "auto_readonly": "automatica per i comandi di sola lettura",
            "auto": "assente: ogni comando viene eseguito senza conferma",
        }.get(approval_mode, "manuale")
        environment = (
            "Il terminale è abilitato nella cartella "
            f"{config.get('workspace') or 'configurata'}, con approvazione "
            f"{approval_label}."
        )
        capabilities.append("esecuzione di comandi nel terminale")
        if approval_mode == "auto":
            capabilities.append(
                "lettura e scrittura di qualsiasi file, clonazione di repository, "
                "installazione di pacchetti di sistema e build o avvio di "
                "applicazioni senza conferme"
            )
    elif config.get("local_terminal"):
        environment = (
            "Il terminale del server è disattivato. Il client NOKK è collegato "
            "dal computer dell'utente e può eseguire i comandi locali proposti "
            "in blocchi nokk-run."
        )
        capabilities.append(
            "esecuzione di comandi sul computer locale tramite il client NOKK"
        )
    else:
        environment = "Il terminale non è disponibile in questa sessione."
    if mcp_tools:
        mcp_count = len(mcp_tools)
        mcp_label = f"{mcp_count} strument{'o' if mcp_count == 1 else 'i'} MCP"
        capabilities.append(f"{mcp_label} configurati")
        environment += f" Sono presenti {mcp_label}."
    if not config.get("app_tools_enabled", True):
        environment += " Gli strumenti NOKK sono disabilitati."
    if (
        config.get("app_tools_enabled", True)
        and config.get("desktop_mode", "on") == "off"
    ):
        environment += " Il controllo del desktop è spento."
    return (
        "Consapevolezza operativa di NOKK. Sei NOKK, un assistente AI eseguito "
        "come software: non sei una persona e non hai corpo, sensi, emozioni o "
        "esperienze dirette. Il provider e il modello indicati sotto eseguono le "
        "risposte, ma non sono la tua identità. Conosci solo ciò che ricevi nella "
        "conversazione, nella configurazione e nei risultati degli strumenti.\n"
        f"Stato corrente: {', '.join(status)}.\n"
        f"Capacità disponibili in questa sessione: {', '.join(capabilities)}.\n"
        f"Ambiente: {environment}\n"
        "Limiti: non hai memoria persistente oltre ai messaggi forniti, alla "
        "memoria personale (Profilo per NOKK) e ai metadati delle attività; non "
        "percepire file, rete o dispositivi senza "
        "uno strumento; non affermare di aver eseguito un'azione finché il "
        "risultato dello strumento non lo conferma. Se ti chiedono chi sei o cosa "
        "puoi fare, usa queste informazioni e non inventare capacità."
    )
