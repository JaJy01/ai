# NOKK — assistente AI locale

NOKK è un'app web Python che può usare le API di OpenAI, Anthropic, Google Gemini,
Mistral AI, Groq, DeepSeek, xAI (Grok) o OpenRouter. Con il provider **API
compatibile OpenAI** puoi collegare anche altri servizi, come Together AI,
Fireworks, OpenRouter alternativo, un server Ollama o LM Studio: basta indicare
l'indirizzo di base dell'API (per esempio `https://api.together.xyz/v1`) e il nome
del modello. Gli endpoint remoti richiedono `https://`; `http://` è accettato solo
per `localhost`, così il backend non può essere usato per raggiungere altri host
della rete.

## Linux e avvio locale

1. Installa Python 3.10 o successivo.
2. Installa i pacchetti: `python -m pip install -r requirements.txt`.
3. Avvia il server locale con `python linux_start.py`.
4. Apri <http://127.0.0.1:8000> nel browser.
5. In **Impostazioni**, scegli il provider, il modello e inserisci la chiave API.

Il launcher `linux_start.py` mantiene la compatibilità con il server locale e aggiunge
la cronologia delle chat. Su Linux le conversazioni sono salvate in `chats.json`
accanto alla configurazione dell’app; puoi crearne molte, riaprirle ed eliminarle.
Prima di ogni salvataggio la versione precedente viene copiata in `chats.json.bak`.

### Accesso da altri dispositivi e password

Per impostazione predefinita NOKK ascolta solo su `127.0.0.1`, quindi non è
raggiungibile dalla rete locale. Per proteggere l'interfaccia quando la apri da
altri dispositivi o attraverso un tunnel, vai in **Impostazioni → Sicurezza** e
imposta una password: da quel momento chat, impostazioni e API chiedono
l'accesso con nome utente (`nokk`) e password, con una sessione di sette giorni.
La password è salvata solo come hash PBKDF2 in `nokk-auth.json` (permessi 600) e
si può cambiare o rimuovere dalla stessa sezione; “Esci da questo dispositivo”
chiude la sessione. Dopo cinque tentativi errati dallo stesso indirizzo
l'accesso resta bloccato per cinque minuti.

In alternativa puoi impostare `NOKK_PASSWORD` (e `NOKK_USERNAME`) come variabili
d'ambiente: in quel caso la password arriva dall'ambiente e i campi della pagina
restano bloccati. Per ascoltare su `0.0.0.0` serve una password attiva,
altrimenti NOKK resta su `127.0.0.1`. Gli endpoint `/api/v1/` restano protetti
dalle chiavi API e `/api/health` resta pubblico per i controlli di salute.

Il contesto inviato al provider è limitato da `context_token_budget` (predefinito
16000 token): NOKK conserva la prima richiesta e i messaggi più recenti. In
**Impostazioni → Consumi** si può anche fissare un limite token giornaliero; in
**Connessione AI** si configurano un provider di riserva e la prova di connessione.

## Requisiti minimi e scelta del modello (con o senza GPU)

NOKK gira bene anche su PC modesti, senza GPU dedicata:

- Python 3.10 o successivo; per l'uso locale con Ollama serve Ollama installato
  (oppure si usa un provider cloud con la propria chiave API).
- CPU x86-64 con 4 core, almeno 8 GB di RAM (circa 4 GB liberi) e circa 3 GB
  di spazio su disco per il modello leggero.
- Nessuna scheda video dedicata necessaria.

Al primo avvio, quando non c'è ancora una configurazione, NOKK propone Ollama
locale con il modello adatto all'hardware:

| Hardware | Modello proposto |
| --- | --- |
| GPU dedicata (NVIDIA, AMD Radeon RX/Pro, Intel Arc, Apple Silicon) | `gemma4:e2b-8k` |
| Nessuna GPU dedicata (solo CPU) | `qwen3.5:2b-8k` (Q4_K_M, contesto 8192) |

La pagina web mostra un breve avviso: il modello si può cambiare quando vuoi da
**Impostazioni → Modello AI**. Lì vedi il modello in uso e l'elenco dei modelli
disponibili sul server NOKK: l'elenco arriva da
<https://nokk.dpdns.org/api/models> (si può cambiare con `NOKK_MODELS_URL`) e, se
quel sito non risponde, dalla lista dei modelli di Ollama locale. La scelta si
salva nella configurazione del server (`config.json`, campo `model`), vale
subito per NOKK e per la pagina web ed è una sola impostazione condivisa (il
dock non ha un valore separato). Se scegli un modello che il server non ha, la
pagina lo dice in italiano e il modello precedente resta attivo.

NOKK non cambia più il modello da solo: resta quello scelto finché non lo
cambi tu. Solo `NOKK_LIGHT_MODE` può forzarlo:

- `NOKK_LIGHT_MODE=1`: usa il modello leggero (utile anche per provarlo);
- `NOKK_LIGHT_MODE=0`: usa il modello completo;
- non impostata: nessuna forzatura, vale il modello scelto dall'utente.

Senza GPU il modello leggero usa circa 2,3 GB di RAM invece dei circa 4,8 GB del
modello completo su CPU, e spegne il ragionamento interno del modello (che
allungherebbe molto le risposte). Wake word, slang, WhatsApp indiretti,
abitudini, correzione «non è vero che…» e conversazione continua funzionano
allo stesso modo; su CPU le risposte arrivano in qualche secondo in più.

La prima volta NOKK prepara in sottofondo il modello proposto (circa 2 GB senza
GPU, circa 4,6 GB con GPU; l'avanzamento compare nella console). Il modello non
resta caricato a riposo: resta in memoria solo durante un uso diretto lungo
(conversazione aperta o pannello impostazioni del dock aperto) e viene scaricato
appena l'uso finisce o si chiude il gioco (vedi
[Risparmio di CPU e RAM](#risparmio-di-cpu-e-ram)).
### Memoria a lungo termine condivisa

Oltre alla memoria personale (`memories.json`), NOKK ha una memoria a lungo
termine condivisa fra tutte le chat e tutti i client (web, NOKK Mobile, NOKK
CLI, dock). Ogni ricordo ha un identificativo, un testo e la data di creazione;
la data di modifica cambia quando il ricordo viene aggiornato. L'archivio è
`shared_memory.json` accanto a `config.json` (per ogni utente, nella sua cartella
`users/<nome>`); prima di ogni salvataggio la versione precedente va in
`shared_memory.json.bak`. Sull'hosting lo stesso file passa dallo storage
persistente già usato per gli altri dati (Supabase), senza cambiare rotte o
campi.

I ricordi vengono aggiunti al prompt di sistema di ogni chat entro una quota del
budget esistente `context_token_budget` (al massimo 800 token, con i ricordi più
recenti per primi). L'assistente li gestisce con gli strumenti `save_memory`,
`update_memory`, `forget_memory` e `list_memories`, per esempio quando l'utente
dice «ricorda che...» o esprime una preferenza stabile. I duplicati vengono
ignorati e i segreti (password, chiavi API, token) vengono rifiutati.

API, con le stesse regole di accesso delle altre rotte `/api` (permesso
`memory`):

- `GET /api/memories` elenca i ricordi.
- `POST /api/memories` con `{"action": "save", "text": "..."}` aggiunge un
  ricordo.
- `POST /api/memories` con `{"action": "update", "id": "...", "text": "..."}`
  oppure `PUT /api/memories` con `id` e `text` modificano un ricordo.
- `DELETE /api/memories?id=...` (o `POST` con `{"action": "delete", "id": "..."}`)
  elimina un ricordo.

In **Impostazioni → Memoria** puoi vedere, aggiungere, modificare ed eliminare i
ricordi.

## Ricerca web gratuita

L'assistente usa lo strumento `web_search`, che restituisce titolo, URL ed
estratto dei risultati. **Non serve alcuna chiave a pagamento**: senza
configurazione usa DuckDuckGo tramite la sua pagina HTML pubblica e, se
DuckDuckGo non risponde o chiede una verifica anti-bot, ripiega su Yahoo e
poi su Bing, così la ricerca continua a funzionare anche quando un motore
blocca le richieste automatiche.

Sono supportati anche provider opzionali con piano gratuito senza carta:

- **Exa**: imposta `EXA_API_KEY` (crediti gratuiti iniziali e mensili).
- **Tavily**: imposta `TAVILY_API_KEY` (circa 1.000 ricerche al mese).

L'ordine è Exa, Tavily, DuckDuckGo, Yahoo, Bing e infine Serper se la vecchia
`SERPER_API_KEY` è ancora presente. Serper non è più obbligatorio e non viene
usato se non configurato. Se nessun motore risponde, NOKK ripiega sulle voci di
Wikipedia, segnalando che non si tratta di notizie aggiornate.

Prima di restituire i risultati, NOKK controlla che contengano almeno un
termine significativo della query: Bing a volte risponde a una ricerca senza
risultati con pagine di altre ricerche, e quei risultati vengono scartati
invece di essere presentati come attendibili.

Le chiavi restano solo lato server e non vengono salvate nel repository, nella
configurazione dell'app o nella cronologia chat. Le query vengono inviate al
provider scelto: non inserire dati riservati. DuckDuckGo può temporaneamente
bloccare le richieste automatizzate: in quel caso NOKK prova automaticamente
con Yahoo e poi con Bing, mentre Exa o Tavily restano i provider più
affidabili.

## Google Calendar

Puoi collegare il tuo Google Calendar e lasciare che l'assistente legga,
crei o elimini eventi con lo strumento `google_calendar`.

1. In Google Cloud Console crea un progetto e abilita la **Google Calendar API**.
2. Crea un client OAuth di tipo **Applicazione web**.
3. Apri **Impostazioni → Google Calendar** in NOKK, copia l'URI di
   reindirizzamento mostrato (in locale è
   `http://127.0.0.1:8000/oauth/google/callback`) e incollalo tra gli URI
   autorizzati del client.
4. Salva client ID, client secret e ID del calendario, premi **Collega Google
   Calendar** e autorizza l'accesso: NOKK chiede solo `calendar.events`.

Client ID, client secret e token di aggiornamento restano lato server: il
secret non viene mai restituito all'interfaccia, il token è salvato in
`google_calendar.json` con accesso limitato al tuo utente e non finisce nella
cronologia chat né nel repository. Se preferisci, fornisci le credenziali con
`GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` e imposta l'URI con
`GOOGLE_OAUTH_REDIRECT_URI`. Per un calendario diverso da quello principale
indica il suo ID nelle impostazioni; **Disconnetti** rimuove il token salvato.

## Auto-modifica del codice (branch `main`)

Nel branch `main` l'assistente può leggere i file del proprio repository e proporre
modifiche tramite pull request con gli strumenti `list_repository_files`,
`read_repository_file` e `create_pull_request`. Non può leggere chiavi, token o
file di stato privati e non pubblica direttamente sul branch base: le modifiche
diventano attive solo dopo revisione, merge e redeploy.

Per abilitare le pull request configura sul server, senza scriverlo nel repository
né nella chat:

- `GITHUB_TOKEN`: token GitHub con permesso di scrittura su contenuto e pull
  request del repository.
- `GITHUB_REPOSITORY`: repository nel formato `owner/repository` (predefinito
  `MrFranz2010/ai`).
- `GITHUB_BASE_BRANCH`: branch di destinazione delle pull request (predefinito
  `main`).

In locale esporta le variabili prima di avviare `python linux_start.py`. Senza
`GITHUB_TOKEN` restano disponibili solo la lettura del codice e l'elenco dei file.

## Hub

La pagina <http://127.0.0.1:8000/hub> è la modalità chiosco: push-to-talk,
widget (orologio, meteo, promemoria, attività, in riproduzione), rotazione dello
schermo e flusso audio condiviso. Si apre a schermo intero dal pulsante in alto
a destra; le impostazioni restano sul dispositivo, il flusso audio anche in
`hub.json` per condividerlo tra dispositivi.

### Occhio di dio: immagini, aerei, webcam

Il pulsante col globo apre il pannello «Occhio di dio», che sa mostrare:

- **Immagini** da Wikimedia Commons (nessuna chiave).
- **Aerei in volo** entro 60 km da una città, dal feed pubblico adsb.fi con
  riserva adsb.lol e poi OpenSky (nessuna chiave).
- **Webcam**: mappa live Windy incorporata e link alle webcam. Per l'elenco
  delle singole cam imposta `WINDY_WEBCAMS_KEY` (chiave gratuita Windy) sul
  server.

Le stesse viste sono disponibili all'assistente con lo strumento `world_view`
(`action`: `images`, `planes`, `webcams`) e alla rotta `POST /api/world` con il
corpo `{"action": "planes", "city": "Milano"}`. Gli aerei arrivano con
nominativo, quota in piedi, velocità e distanza; le immagini con miniatura e
collegamento alla pagina del file.

### God's Eye View

[God's Eye View](https://github.com/bilawalsidhu/gods-eye-view) è il globo 3D
open source con aerei, navi, satelliti e telecamere pubbliche. NOKK non lo
reimplementa: se lo trova in esecuzione gli passa le richieste via MCP e mostra
il globo dentro il hub.

1. Avvia il globo sulla stessa macchina di NOKK (serve Node 24.14 o 26):

   ```bash
   git clone https://github.com/bilawalsidhu/gods-eye-view
   cd gods-eye-view
   npm ci
   npm run build:panel
   npm run dev
   ```

   Resta in ascolto su `http://localhost:4173`.
2. Avvia NOKK. Se il globo gira su un altro indirizzo o una porta diversa,
   esporta `GODS_EYE_URL` (predefinito `http://localhost:4173`) prima di
   avviare il server.
3. Per vedere il globo **incorporato** nel pannello serve il consenso dell'app:
   imposta nel suo `.env` l'origine da cui apri il hub, per esempio
   `GEV_EMBED_FRAME_ANCESTORS=http://127.0.0.1:8000`, e riavvia `npm run dev`.
   Senza questa variabile God's Eye View rifiuta di essere incorniciato e resta
   il solo link «Apri in God's Eye View».

Nel pannello, le voci con «(God's Eye View)» chiedono al globo aerei, telecamere
pubbliche, satelliti, situazione, traffico militare o terremoti; la scheda
mostra il riepilogo, il globo sulla vista esatta e il link che la riapre
nell'app completa. L'assistente usa lo stesso ponte con lo strumento `godseye`
(`action`: `planes`, `cameras`, `satellites`, `globe`, `situation`, `military`,
`earthquakes`) e la rotta `POST /api/godseye` con
`{"action": "cameras", "city": "Roma"}`. `GET /api/godseye` dice se il globo
risponde, a quale indirizzo e quanti strumenti espone.

Limiti da conoscere: la rotta MCP di God's Eye View accetta solo richieste
locali e rifiuta quelle passate da un proxy, quindi il ponte e il globo
incorporato funzionano quando NOKK gira sulla stessa macchina del globo; su
un'istanza hosted il globo non è raggiungibile e restano le viste senza chiave
(immagini, aerei ADS-B, mappa webcam). Se il globo non è avviato, le voci
«God's Eye View» rispondono con l'istruzione per avviarlo invece di fallire in
silenzio.

## Server MCP esterni

NOKK può avviare server MCP locali via stdio e usarne i tool durante una chat.
I server si configurano nel file di configurazione, nella chiave `mcp_servers`:

```json
{
  "mcp_servers": [
    {
      "name": "filesystem",
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "/home/tuo-utente/progetti"
      ],
      "enabled": true
    }
  ]
}
```

I tool vengono esposti al modello come `mcp_<server>_<tool>`; NOKK scopre la
lista all'avvio di ogni richiesta e inoltra le chiamate allo stesso processo.
`env` può aggiungere variabili d'ambiente, mentre quelle del server non
necessarie non vengono ereditate. Un server che non parte viene saltato senza
bloccare la chat.

In **Impostazioni → Strumenti → Server MCP** puoi fare la stessa cosa senza
modificare il file: aggiungi nome, comando, argomenti (con le virgolette per i
percorsi che contengono spazi) e variabili d'ambiente una per riga
(`CHIAVE=valore`). Ogni server ha **Prova**, che lo avvia una volta e mostra i
tool trovati, e **Rimuovi**. I valori delle variabili d'ambiente non tornano
mai al browser: la pagina vede solo i loro nomi.

Il comando del server esegue codice sulla macchina di NOKK: configura solo
server fidati e limita gli argomenti alla cartella che vuoi rendere accessibile.
Le chiamate MCP non passano dalla conferma dei comandi del terminale, quindi il
contenuto a cui il server può accedere dipende dai suoi permessi.

## Plugin di Claude Code

NOKK può leggere i plugin di Claude Code e usarne skill, comandi e agenti
durante una chat. I plugin si indicano nel file di configurazione, nella
chiave `claude_plugins`, con i percorsi assoluti delle cartelle:

```json
{
  "claude_plugins": [
    "/home/tuo-utente/.claude/plugins/miei-plugin"
  ]
}
```

Ogni cartella è un plugin se contiene `.claude-plugin/plugin.json`; se invece
è la cartella che raccoglie più plugin, NOKK legge quelli al suo interno.
Vengono usati:

- `skills/<nome>/SKILL.md`, con `name` e `description` nel frontmatter;
- `commands/**/*.md`, con il nome ricavato dal percorso;
- `agents/*.md`;
- i server MCP dichiarati in `.mcp.json`, avviati come quelli di
  `mcp_servers` (i nomi già configurati hanno la precedenza).

L'assistente vede l'elenco di skill, comandi e agenti nella sua istruzione di
sistema e ne legge il contenuto con lo strumento `claude_plugin` quando è
pertinente. Hook e marketplace dei plugin non vengono eseguiti e i plugin non
aggiungono permessi: restano validi i limiti del terminale e delle conferme.
Un plugin invalido viene saltato senza bloccare la chat.

I comandi dei plugin compaiono anche nella chat come `/nome`, con la descrizione
nel menu che si apre digitando la barra. Se il nome è già usato da un comando
integrato vince quello integrato; per evitare ambiguità puoi scrivere
`/plugin:nome`. L'invio espande le istruzioni del comando nel messaggio e la
risposta arriva come normale turno di chat, con gli argomenti indicati dopo il
comando.

## Comandi con `/` nella chat

Digitando `/` compare l'elenco dei comandi, filtrabile man mano che scrivi;
Tab o Invio completano il nome, le frecce scorrono, Esc chiude. Quelli
integrati sono:

- `/promemoria <testo>`, `/compiti`, `/meteo`;
- `/codice`, `/studio`, `/analista`, che impostano la modalità della chat;
- `/riassumi`, `/azioni`, `/copia`, `/esporta`, che lavorano sulla conversazione;
- `/nuova`, che apre una conversazione vuota, e `/aiuto`, che elenca i comandi
  disponibili, compresi quelli dei plugin.

Il testo dopo il comando è l'argomento: per esempio `/codice sistemami il test`
attiva la modalità e invia subito la richiesta. Un comando sconosciuto viene
inviato come messaggio normale.

### Come integrare un plugin

1. **Procura la cartella del plugin.** Va bene un plugin scaricato da un
   marketplace o da un repository, oppure una cartella di plugin già usata da
   Claude Code (per esempio sotto `~/.claude/plugins/`). Con git:

   ```bash
   mkdir -p ~/plugins
   git clone https://github.com/esempio/mio-plugin.git ~/plugins/mio-plugin
   ```

   Se il repository contiene più plugin, puoi indicare la cartella che li
   racchiude: NOKK legge quelli che hanno il manifest.

2. **Controlla la struttura.** Un plugin valido ha il manifest e almeno uno
   tra skill, comandi, agenti o server MCP:

   ```text
   mio-plugin/
   ├── .claude-plugin/plugin.json
   ├── skills/riassumi/SKILL.md
   ├── commands/review/pr.md
   ├── agents/helper.md
   └── .mcp.json
   ```

   In `plugin.json` servono almeno `name` e `description`; in ogni `SKILL.md`
   servono `name` e `description` nel frontmatter, perché è la descrizione che
   l'assistente usa per capire quando leggere la skill:

   ```markdown
   ---
   name: riassumi
   description: Riassume un documento lungo in punti chiave.
   ---

   Leggi il documento indicato e restituisci al massimo dieci punti.
   ```

3. **Aggiungi il percorso alla configurazione.** In `config.json` (accanto a
   NOKK) inserisci il percorso **assoluto** in `claude_plugins`:

   ```json
   {
     "claude_plugins": ["/home/tuo-utente/plugins/mio-plugin"]
   }
   ```

   I percorsi relativi vengono rifiutati e le cartelle devono esistere. Se
   modifichi il file a mano, riavvia NOKK: la configurazione viene letta
   all'avvio, e le altre impostazioni salvate dalla pagina Impostazioni non
   cancellano `claude_plugins`.

4. **Verifica che NOKK lo legga.** Da terminale, nella cartella di NOKK:

   ```bash
   python - <<'EOF'
   from claude_plugins import load_claude_plugins
   catalogo = load_claude_plugins(["/home/tuo-utente/plugins/mio-plugin"])
   print(catalogo.list())
   print(catalogo.warnings)
   EOF
   ```

   L'elenco deve contenere le voci `skill:`, `command:` e `agent:`. Poi chiedi
   in chat per esempio «elenca i plugin configurati» oppure «usa la skill
   riassumi su questo testo»: l'assistente chiama `claude_plugin` e segue il
   contenuto.

Se qualcosa non compare: un percorso relativo o inesistente blocca solo quella
voce con un avviso, un manifest mancante o illeggibile fa saltare il plugin
(il motivo appare nei log come `Plugin Claude Code: ...`), un server MCP con lo
stesso nome di uno in `mcp_servers` viene ignorato, e oltre 200 elementi tra
skill, comandi e agenti i successivi non vengono letti.

### Store integrato

In **Impostazioni → Plugin** c'è uno store che installa i plugin dai
marketplace di Claude Code. Si aggiunge una sorgente (l'indirizzo di un
repository con `.claude-plugin/marketplace.json`, per esempio
`https://github.com/anthropics/claude-plugins-official`, oppure il percorso di
una cartella locale), si preme **Aggiorna elenco** e accanto a ogni plugin
compare **Installa**.

L'installazione scarica il marketplace con git nella cache `plugins/.marketplaces`
e copia la cartella del plugin in `plugins/<nome>`, aggiungendola a
`claude_plugins`: skill, comandi e agenti sono disponibili dalla chat successiva.
**Rimuovi** cancella la cartella e toglie il plugin dalla configurazione.
I percorsi delle sorgenti restano nella chiave `plugin_sources` della
configurazione:

```json
{
  "plugin_sources": ["https://github.com/anthropics/claude-plugins-official"]
}
```

Sono supportate le sorgenti dei plugin che indicano una cartella relativa al
marketplace (`./plugins/nome`), un repository GitHub, un URL git o un
`git-subdir`. Le sorgenti `npm` e i comandi non vengono eseguiti: in quel caso
lo store risponde che il tipo non è supportato. L'indirizzo del marketplace
deve essere `https://` (o `http://`) senza credenziali, oppure una cartella
assoluta; `plugins/` è ignorato da git e non finisce negli aggiornamenti.

Installare un plugin significa eseguire codice: i suoi server MCP partono con
i permessi di NOKK e le sue istruzioni entrano nel prompt dell'assistente.
Aggiungi solo marketplace fidati. Un plugin installato a mano resta valido
anche senza lo store; lo store mostra solo quelli che ha installato lui.

Lo store ricorda da quale marketplace ha preso ogni plugin in
`plugins/.installed.json`. Quando il marketplace dichiara una versione diversa
da quella installata, accanto al plugin compare **Aggiorna** (e in alto
**Aggiorna N plugin**): la cartella viene sostituita con la nuova versione e,
se il nuovo manifest non è valido, resta quella precedente. I plugin
installati a mano non hanno un marketplace di origine, quindi vanno aggiornati
sostituendo la cartella.

Il terminale della pagina web agisce sulla macchina che ospita NOKK. Un client
che esegue i comandi sul proprio computer può inviare `terminal_enabled: false`
e `local_terminal: true` nella richiesta di chat: il server toglie il tool
terminale e lascia che sia il client a proporre ed eseguire i comandi locali.
La configurazione salvata del server non viene modificata.

## Terminale, file e approvazione

Il terminale dell'assistente lavora con la cartella di lavoro configurata come
punto di partenza, non come prigione: i comandi girano con i permessi dell'utente
che avvia NOKK e possono leggere e scrivere qualsiasi percorso a cui quell'utente
ha accesso. L'impostazione **Approvazione dei comandi** ha tre modalità:

- **Chiedi conferma per ogni comando** (predefinita): il comando resta in attesa
  finché non lo approvi dalla chat.
- **Automatico solo per letture consentite**: `pwd`, `ls` e la lettura dei file
  passano da soli, tutto il resto aspetta la conferma.
- **Nessun limite**: ogni comando parte subito, senza conferme, e vale per la
  lettura e la scrittura dei file. È la modalità per sviluppare davvero: clonare
  repository, installare pacchetti, compilare e avviare applicazioni.

Le tre modalità hanno gli stessi tempi: un comando può restare attivo fino a
cinque minuti e restituisce fino a 60.000 caratteri di output. Per server e build
più lunghi conviene avviarli in background con l'output su un file
(`nohup ./avvia.sh > app.log 2>&1 &`) e leggere il log: la chat non aspetta un
processo che resta aperto. Con “Nessun limite” l'assistente può usare `git clone`,
`pip install`, `npm install`, `apt-get install -y` quando l'utente ha i permessi,
creare progetti, compilare e avviare server. Le installazioni di sistema possono
richiedere `sudo`, che in una sessione non interattiva fallisce se chiede la
password: in quel caso installa i pacchetti necessari all'utente o chiedi di
farlo a mano.

“Nessun limite” toglie la rete di sicurezza: qualsiasi istruzione, anche quella
contenuta in un file o in una pagina letta dall'assistente, può diventare un
comando eseguito. Attivala solo su una macchina tua e con contenuti di cui ti
fidi; la diagnostica la segnala come avviso.

## Diagnostica

In **Impostazioni → Aggiornamenti → Diagnostica** c'è un controllo rapido che
non fa chiamate di rete e non avvia server. Riassume, con stato ok / avviso /
errore:

- commit e branch installati, o l'assenza del repository git;
- presenza e permessi di `config.json`;
- provider e modello configurati, con la chiave API presente;
- password di accesso attiva o no;
- cartella di lavoro esistente e scrivibile;
- server MCP configurati e stato del terminale;
- plugin configurati, con gli avvisi dei manifest rotti, e plugin dello store;
- spazio libero su disco.

Lo stesso risultato è disponibile da `GET /api/doctor`, protetto dalla sessione
come le altre API. Non controlla la raggiungibilità del provider né gli
aggiornamenti: per quelli ci sono il pulsante “Controlla” e la prova di
connessione.

## Consapevolezza operativa

NOKK riceve nel system prompt una descrizione del proprio stato: identità di
assistente software, provider e modello in uso, modalità, numero di attività
attive, terminale e strumenti disponibili. La descrizione include anche i limiti:
NOKK non ha sensi, non percepisce file o rete senza uno strumento e non deve
dichiarare azioni non confermate. Non vengono esposte chiavi API o altri segreti.

NOKK non modifica calendario o attività come effetto collaterale: i comandi da
terminale, le operazioni sui file e le richieste di codice non possono creare
eventi. La modifica richiede una richiesta esplicita dell'utente nell'ultimo
messaggio; in caso contrario il tool viene rifiutato senza salvare nulla. NOKK
non riprova lo stesso tool: chiede cosa intende oppure passa agli strumenti del
codice. Le richieste sul software NOKK, sul codice o sul repository non
espongono al modello calendario, attività o planner, anche dopo un semplice
“continua”.

## Aggiornamenti automatici

`linux_start.py` controlla all'avvio il branch Git corrente e confronta `HEAD`
con `origin`. Se ci sono nuovi commit applica solo un **fast-forward**, senza
merge e senza perdere lavoro locale.

L'aggiornamento viene saltato quando ci sono modifiche non committate, commit
locali non pubblicati, un branch senza remote, Git o rete non disponibili, o
quando cambiano `requirements.txt`/`requirements-tui.txt`. In quel caso reinstalla
le dipendenze e riavvia. Si disattiva con `NOKK_AUTO_UPDATE=0`. L'hosting non si
aggiorna da solo: usa il deploy del repository.

## Risparmio di CPU e RAM

Di base NOKK non tiene caricato il modello Ollama e non consuma CPU per
attività in sottofondo. I modelli restano in memoria solo durante un uso
diretto lungo: la finestra «Chiedi a NOKK» aperta (compresi i 10 secondi di
conversazione continuata), il pannello impostazioni del dock aperto o la pagina
web di NOKK in primo piano. Una chiamata breve con la wake word non basta:
finita la risposta e l'attesa, il modello viene scaricato.

Il dock, il servizio voce e la pagina web segnalano lo stato con
`POST /api/power` (`{"source": "...", "warm": true|false, "game": true|false,
"seconds": 45}`). I permessi hanno una scadenza automatica (45 s `warm`, 15 s
`game`): se chi li ha chiesti si chiude, i modelli si liberano da soli.
`GET /api/power` mostra lo stato (`warm`, `game`, `sources`).

- **Uso lungo**: il modello Ollama resta caricato e la sua scadenza viene
  rinnovata ogni 120 s; alla fine dell'uso viene scaricato entro circa 2 s.
- **Gioco a schermo intero**: il dock manda `game: true`; il modello Ollama
  viene scaricato subito, la priorità del processo NOKK scende sotto la norma,
  i thread dello scheduler workflow e di Telegram restano in pausa. Alla
  chiusura del gioco la priorità torna normale e gli scheduler riprendono.
- Funziona con qualsiasi modello di Ollama locale scelto (provider «API
  compatibile OpenAI» con indirizzo `localhost`), non solo con quelli proposti
  da NOKK; con provider cloud non c'è nulla da scaricare.

## Attività persistenti

I metadati delle richieste vengono salvati in `jobs.json` accanto alla
configurazione, così lo stato resta disponibile dopo un riavvio. Al riavvio le
attività rimaste in corso vengono chiuse come fallite, perché il processo che
le eseguiva non esiste più.

Gli errori transitori del provider (`408`, `425`, `429`, `5xx`, timeout e
connessione interrotta) vengono ritentati fino a tre volte con attesa crescente.
Gli errori di autenticazione, modello o richiesta non vengono ritentati.

`GET /api/jobs` e `GET /api/v1/jobs` restituiscono attività recenti, provider,
modello, durata, tentativi, ultimo errore, il `chat_id` del job e, quando c'è
un comando in attesa, `action` con `id`, `command` e `workspace`. Così il
telefono non deve chiedere un job alla volta. `GET /api/jobs/{id}` include anche
`decided_by`: chi ha dato il via libera (`phone`, `web`, `cli` o `unknown`).

## Approvazione dal telefono (Firebase Cloud Messaging)

NOKK Mobile registra il token push del telefono e riceve l'avviso anche con
l'app chiusa. Il server usa Firebase Cloud Messaging HTTP v1.

- `POST /api/push/devices` con `{"token": "...", "platform": "android"}`
  salva il telefono dell'utente; `DELETE /api/push/devices?token=...` lo toglie.
  Servono la stessa sessione delle altre rotte `/api` e i dati sono per utente.
- I token stanno in `push.json`, accanto agli altri dati, quindi restano validi
  dopo un riavvio e anche sull'hosting con Supabase.
- Quando un job va in attesa di approvazione, `_wait_for_approval` invia una push
  dati con `title`, `command`, `workspace`, `job_id` e `chat_id`, così l'app apre
  la chat giusta. I token che Firebase rifiuta con 404 o 410 vengono rimossi.
- Se Firebase non è configurato non si blocca niente: il server scrive solo una
  riga nel log e l'approvazione funziona come prima.
- `POST /api/jobs/{id}/approval` accetta `source` (`phone`, `web`, `cli`); se
  manca vale `unknown`.
- **Impostazioni → Strumenti → Attesa massima per l'approvazione** imposta i
  secondi di attesa (30–3600). Il valore predefinito è 600 secondi (10 minuti),
  così un telefono in tasca non fa scadere la richiesta.

Configurazione Firebase sul server:

1. In Firebase Console apri il progetto dell'app, attiva **Cloud Messaging API
   (V1)** e crea un service account con il ruolo **Firebase Cloud Messaging API
   Admin**.
2. Scarica la chiave JSON del service account.
3. Metti il contenuto in `FCM_SERVICE_ACCOUNT_JSON` (ambiente o `env.json`) oppure
   in `fcm_service_account_json` nella configurazione. Non va mai nel repository
   né nel browser.

Il service account deve avere `client_email`, `private_key` e `project_id`. Il
server firma da solo il token OAuth e non richiede altre dipendenze.

## Note sulla cronologia chat

Sono supportate fino a 100 chat, con fino a 500 messaggi testuali per chat. Gli
allegati non vengono conservati nella cronologia. Quando invia una nuova richiesta
al provider, l'app limita il contesto trasmesso agli ultimi 40 messaggi. Le chat
sono persistenti sul dispositivo locale (file JSON).

## Privacy dell'audio

L'audio resta sul PC. Nessun audio viene salvato. Prima di «hey nokk» non
viene registrato nulla: il microfono ascolta solo in memoria per riconoscere
la frase di attivazione. Anche la domanda successiva viene trascritta in
memoria e arriva a NOKK solo come testo.

## Altri programmi NOKK

NOKK ha anche tre programmi separati, ognuno con il proprio repository:

- **NOKK Terminal** (`nokk_cli.py`, `nokk_tui.py`): client da terminale per il
  server NOKK locale o hosting — <https://github.com/MrFranz2010/nokk-cli>.
- **NOKK Mobile** (Android): app per il telefono, con chat, bot, pipeline, piano
  e widget — <https://github.com/MrFranz2010/nokk-mobile>. Le APK sono nella
  sezione Releases di quel repository.
- **NOKK Dock**: dock da scrivania per il computer —
  <https://github.com/MrFranz2010/nokk-dock>.

Questi programmi non stanno in questo repository: si installano e si aggiornano
dal loro repository. Parlano con lo stesso server NOKK, quindi basta indicare
l'indirizzo del server e la password, se è attiva.

## Test

Esegui `python -m unittest discover -s tests`.
