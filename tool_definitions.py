"""Definizioni degli strumenti esposti all'assistente (terminale, app e auto-modifica)."""

FETCH_URL_TOOL = {
    "name": "fetch_url",
    "description": (
        "Legge una pagina web pubblica e restituisce titolo e testo, così puoi "
        "verificare i risultati di web_search e citare la fonte. Non usare "
        "per URL privati, locali o che richiedono login."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "url": {"type": "string"},
            "max_chars": {"type": "integer"},
        },
        "required": ["url"],
        "additionalProperties": False,
    },
}
TERMINAL_TOOL = {
    "name": "run_terminal_command",
    "description": (
        "Esegue un comando nel terminale nella cartella di lavoro configurata. "
        "Serve per ispezionare e modificare file, clonare repository (git clone), "
        "installare pacchetti (apt, pip, npm, cargo e simili), compilare progetti "
        "e avviare applicazioni. Usalo quando il compito lo richiede."
    ),
    "parameters": {
        "type": "object",
        "properties": {"command": {"type": "string"}},
        "required": ["command"],
        "additionalProperties": False,
    },
}
APP_TOOLS = [
    {
        "name": "get_app_data",
        "description": (
            "Legge i dati NOKK dell'area richiesta: calendario, attività, "
            "procedure, stato macchina o impostazioni non sensibili. Le chiavi "
            "API e i token Telegram non sono mai disponibili."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "description": (
                        "Area esatta, una tra: calendar, tasks, workflows, "
                        "system, settings, datetime."
                    ),
                },
            },
            "required": ["section"],
            "additionalProperties": False,
        },
    },
    {
        "name": "control_machine",
        "description": (
            "Legge o controlla la macchina su cui gira NOKK: stato, processi, "
            "rete, volume, silenziamento, lettore musicale, blocco schermo, "
            "notifica o apertura di un URL. Usalo solo quando l'utente chiede "
            "esplicitamente un'azione sulla macchina. Non usarlo per compiti "
            "generici, codice o file: per quelli c'è il terminale. Non inventare "
            "il risultato: riporta l'esito o l'errore restituito."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: status, processes, network, "
                        "volume, volume_up, volume_down, mute, media, lock, "
                        "notify, open_url."
                    ),
                },
                "value": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Volume desiderato, da 0 a 100.",
                },
                "muted": {
                    "type": "boolean",
                    "description": "True silenzia, False riattiva; se manca alterna.",
                },
                "operation": {
                    "type": "string",
                    "description": (
                        "Operazione esatta, una tra: play-pause, next, "
                        "previous, stop, play, pause."
                    ),
                },
                "text": {
                    "type": "string",
                    "description": "Testo della notifica, massimo 300 caratteri.",
                },
                "url": {
                    "type": "string",
                    "description": "Indirizzo http:// o https:// da aprire.",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "manage_planner_item",
        "description": (
            "Crea, aggiorna o elimina un elemento di calendario o un'attività "
            "solo quando l'utente lo chiede esplicitamente. Non usarlo per "
            "comandi, file, codice o altri compiti: non creare eventi come "
            "effetto collaterale. Compiti, verifiche e interrogazioni "
            "scolastiche sono attività: creale in section=tasks con due_date, "
            "ricavando il giorno dalla data corrente. Per l'aggiornamento "
            "includi id e i campi da mantenere."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "description": "Sezione esatta: calendar o tasks.",
                },
                "action": {
                    "type": "string",
                    "description": "Azione esatta: create, update o delete.",
                },
                "id": {"type": "string"},
                "title": {"type": "string"},
                "starts_at": {
                    "type": "string",
                    "description": (
                        "Data e ora dell'evento nel formato YYYY-MM-DDTHH:MM, "
                        "con ore 00-23 e minuti 00-59. Non usare formati locali."
                    ),
                },
                "description": {"type": "string"},
                "due_date": {
                    "type": ["string", "null"],
                    "description": (
                        "Scadenza nel formato YYYY-MM-DD, oppure null se non "
                        "esiste una scadenza."
                    ),
                },
                "remind_days_before": {
                    "type": ["integer", "null"],
                    "description": (
                        "Quanti giorni prima della scadenza inviare il "
                        "promemoria su Telegram, da 0 a 30. Usa 0 per il giorno "
                        "stesso, null se non serve un promemoria."
                    ),
                },
                "completed": {"type": "boolean"},
                "recurrence": {
                    "type": ["object", "null"],
                    "description": (
                        "Ricorrenza facoltativa. frequency: daily, weekly, "
                        "monthly o yearly; interval da 1 a 12; weekdays con "
                        "0=lunedì e 6=domenica; until e exceptions in "
                        "YYYY-MM-DD."
                    ),
                    "properties": {
                        "frequency": {
                            "type": "string",
                            "description": (
                                "Frequenza esatta: daily, weekly, monthly o "
                                "yearly."
                            ),
                        },
                        "interval": {"type": "integer"},
                        "weekdays": {
                            "type": "array",
                            "items": {"type": "integer"},
                        },
                        "until": {"type": ["string", "null"]},
                        "exceptions": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "required": ["frequency"],
                    "additionalProperties": False,
                },
            },
            "required": ["section", "action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "manage_workflow",
        "description": (
            "Crea, aggiorna o elimina una procedura NOKK. Le procedure sono "
            "istruzioni riutilizzabili, non codice eseguibile."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "Azione esatta: create, update o delete.",
                },
                "id": {"type": "string"},
                "name": {"type": "string"},
                "prompt": {"type": "string"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "save_timetable",
        "description": (
            "Salva o sostituisce l'orario settimanale nella memoria personale. "
            "Passa le materie di ogni giorno da lunedì a sabato, nell'ordine "
            "delle ore. Usalo quando l'utente chiede di ricordare il suo orario."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "lunedi": {"type": "array", "items": {"type": "string"}},
                "martedi": {"type": "array", "items": {"type": "string"}},
                "mercoledi": {"type": "array", "items": {"type": "string"}},
                "giovedi": {"type": "array", "items": {"type": "string"}},
                "venerdi": {"type": "array", "items": {"type": "string"}},
                "sabato": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "lunedi", "martedi", "mercoledi", "giovedi", "venerdi",
                "sabato",
            ],
            "additionalProperties": False,
        },
    },
    {
        "name": "save_memory",
        "description": (
            "Salva un ricordo a lungo termine condiviso fra tutte le chat e i "
            "client (web, mobile, terminale, dock). Usalo quando l'utente dice "
            "esplicitamente di ricordare qualcosa o esprime una preferenza "
            "stabile (chi è, i suoi progetti, come vuole lavorare). Non salvare "
            "password, chiavi API, token o altri segreti. Se esiste già, non lo "
            "duplicare."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Ricordo breve, massimo 1000 caratteri.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "update_memory",
        "description": (
            "Corregge il testo di un ricordo a lungo termine esistente, "
            "mantenendo il suo identificativo. Usalo quando l'utente chiede di "
            "aggiornare o correggere un ricordo. Usa list_memories per trovare "
            "l'id."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "text": {"type": "string", "description": "Nuovo testo del ricordo."},
            },
            "required": ["id", "text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "forget_memory",
        "description": (
            "Elimina un ricordo a lungo termine. Usalo solo quando l'utente "
            "chiede di dimenticare qualcosa. Passa id oppure il testo esatto; "
            "usa list_memories per trovare l'id."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_memories",
        "description": (
            "Elenca i ricordi a lungo termine condivisi, con id e data. Usalo "
            "per controllare cosa è in memoria o per trovare l'id di un ricordo "
            "da aggiornare o dimenticare."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "remember_fact",
        "description": (
            "Salva un fatto personale che l'utente chiede esplicitamente di "
            "ricordare. Usalo solo per preferenze, abitudini o dati utili e "
            "non inventare nulla. Se il fatto esiste già, non duplicarlo."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "fact": {
                    "type": "string",
                    "description": "Fatto breve, massimo 500 caratteri.",
                },
            },
            "required": ["fact"],
            "additionalProperties": False,
        },
    },
    {
        "name": "forget_fact",
        "description": (
            "Rimuove dalla memoria personale un fatto che l'utente chiede di "
            "dimenticare. Usa il testo esatto del fatto salvato."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "fact": {"type": "string"},
            },
            "required": ["fact"],
            "additionalProperties": False,
        },
    },
    {
        "name": "claude_plugin",
        "description": (
            "Elenca o legge le skill, i comandi e gli agenti dei plugin di "
            "Claude Code configurati dall'utente. Usalo con action=list per "
            "vedere cosa è disponibile e con action=read quando una skill è "
            "pertinente alla richiesta: il contenuto va seguito, senza "
            "inventare risultati."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "Azione esatta: list o read.",
                },
                "name": {
                    "type": "string",
                    "description": (
                        "Identificativo dell'elemento da leggere, per esempio "
                        "skill:pdf oppure command:review."
                    ),
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "godseye",
        "description": (
            "Usa il globo God's Eye View installato in locale (aerei, navi, "
            "satelliti, telecamere pubbliche, incendi, terremoti) e restituisce "
            "il link che apre la vista esatta nel hub. Usalo quando l'utente "
            "chiede il god's eye, il globo o di vedere una zona dall'alto."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: planes, cameras, satellites, "
                        "globe, situation, military, earthquakes."
                    ),
                },
                "city": {
                    "type": "string",
                    "description": "Città da guardare; se manca vale quella del meteo.",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "world_view",
        "description": (
            "Mostra nel hub una vista da 'occhio di dio': immagini da Wikimedia "
            "Commons per una ricerca, gli aerei in volo sopra una città, o le "
            "webcam e la mappa live di una zona. Usalo quando l'utente chiede "
            "di vedere qualcosa; non inventare immagini, voli o città."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: images, planes, webcams."
                    ),
                },
                "query": {
                    "type": "string",
                    "description": "Cosa cercare nelle immagini.",
                },
                "city": {
                    "type": "string",
                    "description": "Città per gli aerei o le webcam.",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "web_search",
        "description": (
            "Cerca sul web e restituisce i risultati principali con titolo, URL "
            "ed estratto. Usa DuckDuckGo, Bing o Yahoo senza chiave oppure "
            "se configurati. Usalo per informazioni aggiornate o verificabili e "
            "cita gli URL restituiti. Non ripetere la stessa query: i risultati "
            "restano validi per qualche minuto."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "num_results": {"type": "integer"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    FETCH_URL_TOOL,
    {
        "name": "google_calendar",
        "description": (
            "Legge, crea o elimina eventi nel Google Calendar collegato. "
            "Modifica il calendario solo quando l'utente lo chiede "
            "esplicitamente; non creare eventi come effetto collaterale di "
            "comandi o altri compiti. Se il calendario non è collegato, chiedi "
            "di collegarlo dalle impostazioni."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: list, create, delete."
                    ),
                },
                "time_min": {
                    "type": "string",
                    "description": (
                        "Inizio intervallo in formato YYYY-MM-DDTHH:MM "
                        "oppure ISO 8601."
                    ),
                },
                "time_max": {"type": "string"},
                "query": {"type": "string"},
                "max_results": {"type": "integer"},
                "event_id": {"type": "string"},
                "title": {"type": "string"},
                "start": {
                    "type": "string",
                    "description": (
                        "Inizio evento in formato YYYY-MM-DDTHH:MM."
                    ),
                },
                "end": {"type": "string"},
                "description": {"type": "string"},
                "location": {"type": "string"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "home_assistant",
        "description": (
            "Legge, crea o elimina entità e chiama servizi in Home Assistant collegato. "
            "Usalo per gestire luci, interruttori, termostati e altri dispositivi."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: list_entities, call_service."
                    )
                },
                "entity_id": {
                    "type": "string",
                    "description": "ID entità Home Assistant (es. light.living_room)"
                },
                "domain": {
                    "type": "string",
                    "description": "Dominio del servizio (es. homeassistant, light, climate)"
                },
                "service": {
                    "type": "string",
                    "description": "Nome del servizio da chiamare (es. turn_on, turn_off, set_temperature)"
                },
                "service_data": {
                    "type": "object",
                    "description": "Dati aggiuntivi per il servizio (es. brightness, temperature)"
                }
            },
            "required": ["action"],
            "additionalProperties": False
        }
    },
    {
        "name": "cicada",
        "description": (
            "Controlla l'app musicale Cicada sul telefono dell'utente: cerca "
            "brani, elenca e apre le sue playlist, riproduce una playlist o un "
            "brano e comanda la riproduzione (pausa, riprendi, avanti, indietro). "
            "Usalo quando l'utente chiede di mettere musica, cercare una canzone "
            "o riprodurre una playlist in Cicada. Se l'utente dice 'riproduci "
            "<brano>', chiama subito action=play con query=<brano>. Se "
            "query corrisponde a una playlist salvata dall'utente, Cicada "
            "riproduce la playlist. Le playlist salvate sono in get_app_data "
            "sezione settings, campo cicada_playlists. Per scegliere tra più "
            "risultati usa action=search e poi action=play con uri. Per una "
            "playlist usa action=playlists e action=play con playlist. "
            "action è un solo valore esatto, senza spazi o righe vuote. Se "
            "Cicada non è collegato, di' di inserire indirizzo e token nelle "
            "impostazioni. Per lo shuffle usa action=shuffle con shuffle true o "
            "false; per la ripetizione usa action=repeat con repeat off, all "
            "(tutta la playlist) o one (solo il brano). In action=play puoi "
            "passare shuffle e repeat per quella riproduzione: se mancano e "
            "la playlist è salvata, NOKK usa le sue impostazioni. "
            "Per mettere mi piace al brano che suona usa action=like (on true o "
            "false, oppure niente per invertire); per aggiungere un brano a una "
            "playlist usa action=add con playlist e uri o query (senza query "
            "aggiunge il brano in riproduzione). Per la cronologia usa "
            "action=history; per le statistiche action=stats con days. Per il "
            "timer sonno usa action=sleep con minutes o tracks (oppure off true "
            "per spegnerlo)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: status, search, play, "
                        "playlists, playlist, pause, resume, next, previous, "
                        "shuffle, repeat, like, add, history, stats, sleep. "
                        "Scrivi solo la parola, senza tag o virgolette."
                    ),
                },
                "query": {
                    "type": "string",
                    "description": (
                        "Brano, artista o testo da cercare; in play con playlist "
                        "è il brano da cui partire."
                    ),
                },
                "playlist": {
                    "type": "string",
                    "description": (
                        "Nome o id della playlist (per playlist e play); "
                        "'liked' per i brani che piacciono."
                    ),
                },
                "uri": {
                    "type": "string",
                    "description": "Uri spotify:track:… oppure episode:… da riprodurre.",
                },
                "index": {
                    "type": "integer",
                    "description": "Posizione del brano nella playlist (da 0).",
                },
                "limit": {
                    "type": "integer",
                    "description": "Quanti risultati restituire nella ricerca (1-30).",
                },
                "shuffle": {
                    "type": "boolean",
                    "description": (
                        "In play o shuffle: true attiva lo shuffle, false "
                        "lo spegne."
                    ),
                },
                "repeat": {
                    "type": "string",
                    "description": (
                        "In play o repeat: off, all (tutta la playlist) o "
                        "one (solo il brano)."
                    ),
                },
                "on": {
                    "type": "boolean",
                    "description": "In like: true mette mi piace, false lo toglie.",
                },
                "minutes": {
                    "type": "integer",
                    "description": "In sleep: minuti dopo cui spegnere (0 = fine brano).",
                },
                "tracks": {
                    "type": "integer",
                    "description": "In sleep: brani dopo cui spegnere.",
                },
                "off": {
                    "type": "boolean",
                    "description": "In sleep: true spegne il timer sonno.",
                },
                "days": {
                    "type": "integer",
                    "description": "In stats: quanti giorni considerare (default 30).",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_image",
        "description": (
            "Genera un'immagine dal testo con il modello immagini configurato "
            "e la allega alla chat. Usalo quando l'utente chiede di disegnare, "
            "creare o generare un'immagine."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Descrizione dettagliata dell'immagine.",
                },
                "size": {
                    "type": "string",
                    "description": (
                        "Dimensione esatta, una tra: 1024x1024, 1024x1536, "
                        "1536x1024, auto."
                    ),
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
    {
        "name": "export_file",
        "description": (
            "Crea un file di testo con il contenuto indicato, lo allega alla "
            "chat web e, se Telegram è collegato, lo invia anche lì come "
            "documento. Usalo quando l'utente "
            "chiede di esportare, scaricare o ricevere un file: un elenco, un "
            "riassunto, una tabella, un piano, un itinerario. Scrivi nel "
            "parametro content il contenuto completo del file, non un "
            "riassunto. Se Telegram non è collegato, spiega che va collegato "
            "dalle impostazioni di NOKK."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": (
                        "Nome del file con estensione .md, .txt, .csv, "
                        ".json o .html, per esempio riassunto.md."
                    ),
                },
                "content": {
                    "type": "string",
                    "description": "Contenuto completo del file, in testo.",
                },
                "caption": {
                    "type": "string",
                    "description": "Didascalia breve e facoltativa.",
                },
            },
            "required": ["filename", "content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ask_bot",
        "description": (
            "Affida un compito a un altro bot NOKK e restituisce la sua "
            "risposta. Usalo quando un bot specializzato serve per una parte "
            "del lavoro; non chiamarlo da dentro l'esecuzione di un bot."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "bot": {
                    "type": "string",
                    "description": "Nome del bot a cui delegare il compito.",
                },
                "task": {
                    "type": "string",
                    "description": (
                        "Compito completo e autosufficiente per il bot, con il "
                        "contesto che gli serve."
                    ),
                },
            },
            "required": ["bot", "task"],
            "additionalProperties": False,
        },
    },
    {
        "name": "local_apps",
        "description": (
            "Installa e gestisce app in esecuzione su localhost e i loro "
            "indirizzi pubblici attraverso il tunnel di NOKK. Usalo SOLO "
            "quando l'utente chiede esplicitamente di installare, avviare, "
            "fermare, rimuovere o testare un'app locale, di conoscere o "
            "registrare l'indirizzo di un'app locale già attiva, di leggere "
            "il README di un'app installata o di integrare un server MCP. "
            "Non usarlo per domande generiche e non inventare risultati: "
            "riporta URL, stato, output e errori restituiti dallo strumento. "
            "action=install accetta source (owner/repo GitHub, URL git o "
            "cartella locale), name, port, start_command e wait; scarica "
            "l'app in local_apps/, legge il README, rileva come avviarla, "
            "installa le dipendenze, la avvia su 127.0.0.1 e verifica che "
            "risponda. Il risultato contiene local_url, path_url "
            "(<indirizzo pubblico>/proxy/<porta>/, funziona subito), "
            "host_url (<nome>.<dominio>/?nokk_token=..., richiede la regola "
            "wildcard nel tunnel), test, readme_summary e mcp_candidates. "
            "Se l'installazione automatica non riesce, leggi l'errore: puoi "
            "riprovare con start_command esplicito o usare il terminale. "
            "action=list mostra le app; start, stop, restart, remove, logs, "
            "test, readme e mcp_discover accettano name. action=register "
            "registra un'app già in ascolto su una porta (port, name) e "
            "restituisce gli indirizzi. action=mcp_add aggiunge un server "
            "MCP a NOKK e lo prova: usa name (app) e server_name per "
            "prendere un candidato dal README, oppure command, args, env e "
            "server_name per uno esplicito. Dopo install, di' sempre "
            "all'utente l'indirizzo da aprire e se il test è riuscito. "
            "install, remove, stop e mcp_add richiedono un amministratore "
            "o il permesso Strumenti. action è una sola parola esatta, "
            "senza tag, spazi o righe vuote."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": (
                        "Azione esatta, una tra: list, install, register, start, "
                        "stop, restart, remove, logs, test, readme, mcp_discover, "
                        "mcp_add. Scrivi solo la parola, senza tag o virgolette."
                    ),
                },
                "source": {
                    "type": "string",
                    "description": (
                        "Per install: owner/repo GitHub, URL git https:// o "
                        "percorso assoluto di una cartella locale."
                    ),
                },
                "name": {
                    "type": "string",
                    "description": "Nome dell'app (o dell'app da gestire).",
                },
                "port": {
                    "type": ["integer", "string"],
                    "description": (
                        "Porta locale per install o register, numero tra 1024 "
                        "e 65535 (anche come testo, senza tag)."
                    ),
                },
                "start_command": {
                    "type": "string",
                    "description": (
                        "Per install: comando esplicito per avviare l'app, "
                        "se il rilevamento automatico non basta. La porta "
                        "scelta è nella variabile d'ambiente PORT."
                    ),
                },
                "wait": {
                    "type": ["integer", "string"],
                    "description": (
                        "Secondi di attesa perché l'app risponda, numero tra "
                        "3 e 180 (anche come testo)."
                    ),
                },
                "server_name": {
                    "type": "string",
                    "description": "Per mcp_add: nome del server MCP.",
                },
                "command": {
                    "type": "string",
                    "description": "Per mcp_add esplicito: comando del server MCP.",
                },
                "args": {
                    "type": ["array", "string"],
                    "items": {"type": "string"},
                    "description": "Per mcp_add: argomenti del server MCP.",
                },
                "env": {
                    "type": "object",
                    "description": "Per mcp_add: variabili d'ambiente del server MCP.",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "manage_user_memory",
        "description": (
            "Legge, salva, aggiorna o elimina informazioni nella memoria "
            "personale dell'utente (le stesse visibili in «Profilo per NOKK»): "
            "abitudini, preferenze, routine, persone e app usate spesso. Usalo "
            "quando l'utente chiede di ricordare o dimenticare qualcosa, quando "
            "ti dice un'abitudine o preferenza stabile, o quando vuoi controllare "
            "cosa ricordi già. Salva fatti brevi e utili, senza dati sensibili; "
            "non creare doppioni e aggiorna un fatto esistente solo quando "
            "l'utente lo chiede o lo corregge esplicitamente."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "list, add, replace o remove.",
                },
                "fact": {
                    "type": "string",
                    "description": (
                        "Per add: il fatto da salvare. Per replace: il fatto "
                        "nuovo. Per remove: il testo del fatto da eliminare."
                    ),
                },
                "old_fact": {
                    "type": "string",
                    "description": "Solo per replace: il fatto esistente da sostituire.",
                },
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
]
SELF_UPDATE_TOOLS = [
    {
        "name": "list_repository_files",
        "description": (
            "Elenca file e cartelle del repository sorgente di NOKK. Usalo per "
            "capire dove si trova il codice prima di modificarlo."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": (
                        "Cartella relativa alla radice del repository; "
                        "vuoto per la radice."
                    ),
                },
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_repository_file",
        "description": (
            "Legge un file di testo del repository sorgente di NOKK, anche "
            "molto grande: restituisce un blocco di righe e, se il file "
            "continua, il valore next_start_line da usare nella chiamata "
            "successiva. Non può accedere a chiavi, token o file di stato "
            "privati."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "start_line": {
                    "type": "integer",
                    "description": (
                        "Riga da cui iniziare; la prima riga è 1. Usa "
                        "next_start_line della risposta precedente."
                    ),
                },
                "max_lines": {
                    "type": "integer",
                    "description": (
                        "Numero massimo di righe in questo blocco; "
                        "omesso significa fino al limite di dimensione."
                    ),
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_pull_request",
        "description": (
            "Crea un branch e una pull request su GitHub con le modifiche al "
            "codice di NOKK. Non pubblica direttamente sul branch base: le "
            "modifiche diventano attive solo dopo revisione, merge e redeploy."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "body": {"type": "string"},
                "changes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["path", "content"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["title", "changes"],
            "additionalProperties": False,
        },
    },
]
DESKTOP_TOOL = {
    "name": "desktop_control",
    "description": (
        "Controlla il desktop Windows dell'utente, che è lo stesso computer del "
        "server NOKK. Azioni: open_app (apre un'app: whatsapp, telegram, chrome, "
        "edge, spotify, discord, blocco note, calcolatrice, esplora file...), "
        "open_url, focus_window, list_windows, type_text (scrive nella finestra "
        "attiva; submit=true preme anche Invio), press_key (es. enter, tab, esc, "
        "ctrl+alt+n, alt+k), click (x, y), wait (secondi), whatsapp_send "
        "(contact, message: apre WhatsApp Desktop, cerca il contatto, legge i "
        "risultati e apre quello col nome più compatibile con contact, poi "
        "scrive il messaggio e lo invia; se nessun nome è abbastanza simile si "
        "ferma senza inviare). Usalo quando l'utente chiede di fare qualcosa "
        "sul computer, per esempio «apri WhatsApp e scrivi a Marco che arrivo "
        "tardi»."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": (
                    "open_app, open_url, focus_window, list_windows, "
                    "type_text, press_key, click, wait o whatsapp_send."
                ),
            },
            "app": {"type": "string"},
            "url": {"type": "string"},
            "title": {"type": "string"},
            "text": {"type": "string"},
            "submit": {"type": "boolean"},
            "key": {"type": "string"},
            "x": {"type": "integer"},
            "y": {"type": "integer"},
            "seconds": {"type": "number"},
            "contact": {"type": "string"},
            "message": {"type": "string"},
        },
        "required": ["action"],
        "additionalProperties": False,
    },
}
ALL_APP_TOOLS = APP_TOOLS + [DESKTOP_TOOL] + SELF_UPDATE_TOOLS
