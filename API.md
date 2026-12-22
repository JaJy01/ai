# NOKK API v1

L'API è disattivata per impostazione predefinita. Attivala da **Impostazioni → API** e
crea una chiave: viene mostrata una sola volta. Ogni richiesta usa
`X-API-Key: nokk_...` oppure `Authorization: Bearer nokk_...`.

Base locale: `http://127.0.0.1:8765/api/v1`. Il limite è di 60 richieste al minuto
per chiave. Gli errori sono JSON con `error`.

### Scegliere il modello

La pagina web usa `GET /api/models` per vedere il modello in uso e l'elenco dei
modelli disponibili (`current`, `models`, `source`, `suggested`, `first_start`,
`tip`). L'elenco arriva da <https://nokk.dpdns.org/api/models> (variabile
`NOKK_MODELS_URL` per cambiarlo) e, se il sito non risponde, da Ollama locale.

`POST /api/models` con `{"model": "gemma4:e2b-8k"}` salva il modello scelto
nella configurazione del server: vale subito per NOKK e per la pagina web. Se il
modello non è disponibile risponde `400` con un messaggio in italiano e il
modello precedente resta attivo.

## Lettura

| Metodo | Percorso | Risposta |
| --- | --- | --- |
| GET | `/health` | stato del servizio, senza chiave |
| GET | `/planner` | `{"events": [], "tasks": []}` |
| GET | `/workflows` | elenco delle procedure |
| GET | `/memory` | fatti personali salvati |
| GET | `/usage` | token consumati oggi e limite |
| GET | `/briefing` | testo del briefing di oggi |
| GET | `/jobs` | attività chat recenti |
| GET | `/jobs/{id}` | stato e risposta di una chat |

```bash
curl -H "X-API-Key: $NOKK_API_KEY" http://127.0.0.1:8765/api/v1/planner
curl -H "X-API-Key: $NOKK_API_KEY" http://127.0.0.1:8765/api/v1/briefing
```

## Scrittura

| Metodo | Percorso | Corpo |
| --- | --- | --- |
| POST | `/chat` | `{"messages": [{"role": "user", "content": "Ciao"}]}` |
| POST | `/reminders` | configurazione promemoria |
| POST | `/planner` | `{"events": [], "tasks": []}` (sostituisce il planner) |
| POST | `/workflows` | oggetto procedura accettato dall'editor |
| POST | `/memory` | `{"action": "add", "fact": "..."}` o `forget` |
| POST | `/attachments` | `{"name": "file.pdf", "data": "<base64>"}` |
| POST | `/jobs/{id}/approval` | approvazione di un'azione |
| POST | `/jobs/{id}/cancel` | annullamento di una chat |

```bash
curl -X POST http://127.0.0.1:8765/api/v1/chat \
  -H "X-API-Key: $NOKK_API_KEY" -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Cosa ho domani?"}]}'

curl -X POST http://127.0.0.1:8765/api/v1/memory \
  -H "X-API-Key: $NOKK_API_KEY" -H "Content-Type: application/json" \
  -d '{"action":"add","fact":"Preferisco studiare la mattina"}'
```

`/chat` risponde subito con `{"job": "...", "status": "running"}`; interroga
`/jobs/{id}` finché `status` diventa `done` o `failed`. Gli allegati PDF/DOCX
restituiscono `{"text": "..."}` e devono essere più piccoli di 4 MB.

`desktop_mode` è facoltativo e accetta `off`, `ask` o `on` (predefinito `on`
per i client che non lo inviano). Con `off` NOKK non esegue azioni sul desktop
e lo dice con calma; con `ask` il job passa in `awaiting_approval` con
`action.kind = "desktop"` e `action.summary`, e l'azione parte solo dopo
`POST /api/v1/jobs/<id>/approval` con `approved: true`.
