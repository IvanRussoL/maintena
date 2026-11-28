# Piano di test — Maintena

Piano di test dell'API del gestionale (fase 1). I casi descrivono il comportamento **attuale** del codice, compresi i limiti noti elencati nella sezione 4: dove un caso documenta un limite, l'atteso è il comportamento di oggi, non quello desiderato.

## 1. Introduzione e ambiente di test

- **Indirizzo dell'applicazione**: `http://127.0.0.1:8000`. Nei casi di test i percorsi sono relativi a questo indirizzo.
- **Avvio**: dalla cartella del repository, con l'ambiente virtuale attivo, `uvicorn app.main:app --reload`.
- **Strumenti**: la documentazione interattiva di FastAPI (`/docs`, Swagger UI), oppure curl o un client HTTP equivalente. `/openapi.json` elenca le quindici rotte e i cinque tag (`reparti`, `macchinari`, `guasti`, `tecnici`, `ordini-lavoro`).
- **Database**: PostgreSQL locale. Per una sessione di test usare un database separato da quello di sviluppo, con le tabelle create da `crea_tabelle.py` e la variabile `DATABASE_URL` del file `.env` (escluso da Git) puntata a quel database.
- **Utenti di test**: nessuno. L'autenticazione non è ancora implementata (prevista in fase 2): tutte le rotte sono aperte e i casi non richiedono credenziali. Quando l'autenticazione sarà introdotta, questa sezione elencherà i ruoli necessari, senza password.
- **Servizi esterni**: nessuno. L'LLM e gli embeddings non sono ancora usati dall'applicazione.
- **Dati di test**: solo dati inventati.

## 2. Casi di test manuali

I casi sono raggruppati per area:

| Prefisso | Area | Rotte |
|---|---|---|
| TC-A | Applicazione | `GET /` |
| TC-R | Reparti | `GET /reparti`, `POST /reparti`, `GET /reparti/{reparto_id}` |
| TC-M | Macchinari | `GET /macchinari`, `POST /macchinari`, `GET /macchinari/{macchinario_id}` |
| TC-T | Tecnici | `GET /tecnici`, `POST /tecnici` |
| TC-G | Guasti | `GET /guasti`, `POST /guasti`, `PATCH /guasti/{guasto_id}` |
| TC-O | Ordini di lavoro | `GET /ordini-lavoro`, `POST /ordini-lavoro`, `PATCH /ordini-lavoro/{ordine_id}` |

Convenzioni: `{id}` indica l'identificativo restituito dalla creazione del record, da riusare nei passi successivi. Gli identificativi non sono consecutivi (vedi sezione 4): non vanno dati per scontati. Nei casi 4xx il corpo contiene `{"detail": ...}`; nei 422 generati dalla validazione dei dati in ingresso `detail` è un elenco di errori, negli altri è una stringa.

### TC-A — Applicazione

**TC-A01 — Controllo dello stato dell'applicazione**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Applicazione avviata. |
| **Passi** | 1. `GET /` |
| **Atteso** | 1. Codice 200 e corpo `{"applicazione": "Maintena", "stato": "attiva"}`. |

### TC-R — Reparti

**TC-R01 — Elenco dei reparti con tabella vuota**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessun reparto presente. |
| **Passi** | 1. `GET /reparti` |
| **Atteso** | 1. Codice 200 e corpo `[]`. |

**TC-R02 — Creazione di un reparto**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un reparto con nome "Pressatura". |
| **Passi** | 1. `POST /reparti` con `{"nome": "Pressatura"}`. 2. `GET /reparti`. |
| **Atteso** | 1. Codice 201 e corpo con `id`, `nome` "Pressatura" e `descrizione` `null`. 2. Il reparto compare nell'elenco. |

**TC-R03 — Creazione di un reparto con descrizione**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un reparto con nome "Montaggio". |
| **Passi** | 1. `POST /reparti` con `{"nome": "Montaggio", "descrizione": "Linea 2"}`. |
| **Atteso** | 1. Codice 201 e corpo con la descrizione "Linea 2". |

**TC-R04 — Nome di reparto già usato**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste il reparto "Pressatura" (TC-R02). |
| **Passi** | 1. `POST /reparti` con `{"nome": "Pressatura"}`. 2. `GET /reparti`. |
| **Atteso** | 1. Codice 409 e `detail` "Esiste già un reparto con questo nome". 2. Esiste ancora un solo reparto "Pressatura". |

**TC-R05 — Creazione di un reparto senza nome**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `POST /reparti` con `{}`. |
| **Atteso** | 1. Codice 422; l'errore indica il campo `nome` mancante. Nessun reparto creato. |

**TC-R06 — Lettura di un reparto per id**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste il reparto creato in TC-R02. |
| **Passi** | 1. `GET /reparti/{id}` con l'id del reparto. |
| **Atteso** | 1. Codice 200 e corpo con `id`, `nome` e `descrizione` del reparto. |

**TC-R07 — Lettura di un reparto inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un reparto con id 999999. |
| **Passi** | 1. `GET /reparti/999999`. |
| **Atteso** | 1. Codice 404 e `detail` "Reparto non trovato". |

**TC-R08 — Id del reparto non numerico**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `GET /reparti/abc`. |
| **Atteso** | 1. Codice 422; l'errore riguarda il parametro di percorso `reparto_id`. |

### TC-M — Macchinari

**TC-M01 — Creazione di un macchinario con i soli campi obbligatori**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un reparto (id `{reparto}`). Non esiste un macchinario con matricola "M-1". |
| **Passi** | 1. `POST /macchinari` con `{"matricola": "M-1", "nome": "Pressa", "reparto_id": {reparto}}`. |
| **Atteso** | 1. Codice 201; `stato` "attivo" (valore predefinito), `modello` e `descrizione` `null`. |

**TC-M02 — Creazione di un macchinario con stato indicato**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un reparto. Non esiste la matricola "M-2". |
| **Passi** | 1. `POST /macchinari` con `{"matricola": "M-2", "nome": "Tornio", "reparto_id": {reparto}, "stato": "fermo"}`. |
| **Atteso** | 1. Codice 201 e `stato` "fermo". |

**TC-M03 — Matricola già usata**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste il macchinario con matricola "M-1" (TC-M01). |
| **Passi** | 1. `POST /macchinari` con la stessa matricola "M-1" (altri campi validi). |
| **Atteso** | 1. Codice 409 e `detail` "Esiste già un macchinario con questa matricola". Nessun macchinario aggiunto. |

**TC-M04 — Reparto inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un reparto con id 999999. |
| **Passi** | 1. `POST /macchinari` con `{"matricola": "M-3", "nome": "X", "reparto_id": 999999}`. |
| **Atteso** | 1. Codice 404 e `detail` "Reparto non trovato". |

**TC-M05 — Stato non valido**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un reparto. |
| **Passi** | 1. `POST /macchinari` con `"stato": "rotto"` (altri campi validi). |
| **Atteso** | 1. Codice 422; l'errore indica che i valori ammessi sono "attivo", "fermo" e "dismesso". |

**TC-M06 — Campi obbligatori mancanti**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `POST /macchinari` con `{"matricola": "M-9"}`. |
| **Atteso** | 1. Codice 422; gli errori indicano `nome` e `reparto_id` mancanti. |

**TC-M07 — Elenco dei macchinari**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono i macchinari di TC-M01 e TC-M02. |
| **Passi** | 1. `GET /macchinari`. |
| **Atteso** | 1. Codice 200 e un elenco che contiene tutti i macchinari creati. |

**TC-M08 — Filtro per reparto**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono due reparti (A e B). Il reparto A ha almeno un macchinario, il reparto B ne ha almeno uno diverso. |
| **Passi** | 1. `GET /macchinari?reparto_id={A}`. |
| **Atteso** | 1. Codice 200; l'elenco contiene solo i macchinari del reparto A e nessuno del reparto B. |

**TC-M09 — Filtro per reparto senza macchinari o inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un reparto senza macchinari. Non esiste un reparto con id 999999. |
| **Passi** | 1. `GET /macchinari?reparto_id={reparto senza macchinari}`. 2. `GET /macchinari?reparto_id=999999`. |
| **Atteso** | 1. e 2. Codice 200 e corpo `[]` (non 404). |

**TC-M10 — Filtro per reparto non numerico**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `GET /macchinari?reparto_id=abc`. |
| **Atteso** | 1. Codice 422. |

**TC-M11 — Lettura di un macchinario per id**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste il macchinario di TC-M01. |
| **Passi** | 1. `GET /macchinari/{id}`. |
| **Atteso** | 1. Codice 200 e corpo con tutti i campi del macchinario. |

**TC-M12 — Lettura di un macchinario inesistente o con id non numerico**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un macchinario con id 999999. |
| **Passi** | 1. `GET /macchinari/999999`. 2. `GET /macchinari/abc`. |
| **Atteso** | 1. Codice 404 e `detail` "Macchinario non trovato". 2. Codice 422. |

### TC-T — Tecnici

**TC-T01 — Creazione di un tecnico con specializzazione**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un tecnico con codice "T1". |
| **Passi** | 1. `POST /tecnici` con `{"codice_dipendente": "T1", "nome": "Luca", "cognome": "Rossi", "specializzazione": "meccanica"}`. |
| **Atteso** | 1. Codice 201; `attivo` `true`; `specializzazione` "meccanica". |

**TC-T02 — Creazione di un tecnico senza specializzazione**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un tecnico con codice "T2". |
| **Passi** | 1. `POST /tecnici` con `{"codice_dipendente": "T2", "nome": "Anna", "cognome": "Verdi"}`. |
| **Atteso** | 1. Codice 201; `specializzazione` `null`; `attivo` `true`. |

**TC-T03 — Codice dipendente già usato**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste il tecnico "T1" (TC-T01). |
| **Passi** | 1. `POST /tecnici` con `codice_dipendente` "T1" (altri campi validi). |
| **Atteso** | 1. Codice 409 e `detail` "Esiste già un tecnico con questo codice". |

**TC-T04 — Campi obbligatori mancanti**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `POST /tecnici` con `{"codice_dipendente": "T5"}`. |
| **Atteso** | 1. Codice 422; gli errori indicano `nome` e `cognome` mancanti. |

**TC-T05 — Specializzazione non valida (limite noto)**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un tecnico con codice "T3". |
| **Passi** | 1. `POST /tecnici` con `"specializzazione": "magia"` (altri campi validi). 2. Ripetere con `"specializzazione": ""` e codice "T4". |
| **Atteso** | 1. e 2. Codice 500: il vincolo CHECK del database rifiuta il valore e l'errore non è tradotto. Nessun tecnico creato. Comportamento da correggere in fase 2 (vedi sezione 4). |

**TC-T06 — Elenco dei tecnici**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono i tecnici di TC-T01 e TC-T02. |
| **Passi** | 1. `GET /tecnici`. |
| **Atteso** | 1. Codice 200; l'elenco contiene tutti i tecnici, senza filtro su `attivo`. |

**TC-T07 — Filtro per tecnici attivi e non attivi**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono tecnici con `attivo` `true`. Nessuna rotta consente di disattivare un tecnico: per avere un tecnico non attivo occorre modificare il campo direttamente nel database di test. |
| **Passi** | 1. `GET /tecnici?attivo=true`. 2. `GET /tecnici?attivo=false`. |
| **Atteso** | 1. Codice 200; solo tecnici con `attivo` `true`. 2. Codice 200; solo tecnici con `attivo` `false`, oppure `[]` se non ne esistono. |

**TC-T08 — Filtro `attivo` non booleano**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `GET /tecnici?attivo=boh`. |
| **Atteso** | 1. Codice 422; l'errore riguarda il parametro `attivo`. |

### TC-G — Guasti

**TC-G01 — Segnalazione di un guasto**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario (id `{macchinario}`). |
| **Passi** | 1. `POST /guasti` con `{"macchinario_id": {macchinario}, "descrizione": "Perdita olio", "priorita": "alta", "segnalato_da": "Mario"}`. |
| **Atteso** | 1. Codice 201; `stato` "aperto"; `data_segnalazione` valorizzata dal database; `data_chiusura` `null`. |

**TC-G02 — Guasto su macchinario inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un macchinario con id 999999. |
| **Passi** | 1. `POST /guasti` con `macchinario_id` 999999 e gli altri campi validi. |
| **Atteso** | 1. Codice 404 e `detail` "Macchinario non trovato". |

**TC-G03 — Campi obbligatori mancanti**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario. |
| **Passi** | 1. `POST /guasti` senza il campo `priorita`. |
| **Atteso** | 1. Codice 422; l'errore indica `priorita` mancante. |

**TC-G04 — Priorità non valida (limite noto)**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario. |
| **Passi** | 1. `POST /guasti` con `"priorita": "urgentissima"` (altri campi validi). |
| **Atteso** | 1. Codice 500: il vincolo CHECK del database rifiuta il valore e l'errore viene rilanciato. Nessun guasto creato. Comportamento da correggere in fase 2 (vedi sezione 4). |

**TC-G05 — Elenco dei guasti**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste almeno un guasto (TC-G01). |
| **Passi** | 1. `GET /guasti`. |
| **Atteso** | 1. Codice 200 e un elenco che contiene i guasti creati. |

**TC-G06 — Filtro per macchinario**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono due macchinari (A e B), ciascuno con almeno un guasto. |
| **Passi** | 1. `GET /guasti?macchinario_id={A}`. |
| **Atteso** | 1. Codice 200; l'elenco contiene solo i guasti del macchinario A. |

**TC-G07 — Filtro per macchinario senza guasti o inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario senza guasti. Non esiste un macchinario con id 999999. |
| **Passi** | 1. `GET /guasti?macchinario_id={macchinario senza guasti}`. 2. `GET /guasti?macchinario_id=999999`. 3. `GET /guasti?macchinario_id=abc`. |
| **Atteso** | 1. e 2. Codice 200 e `[]` (non 404). 3. Codice 422. |

**TC-G08 — Passaggio del guasto in lavorazione**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto con stato "aperto" (TC-G01). |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "in_lavorazione"}`. |
| **Atteso** | 1. Codice 200; `stato` "in_lavorazione"; `data_chiusura` `null`. |

**TC-G09 — Chiusura di un guasto senza ordini di lavoro**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto senza ordini di lavoro collegati. |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "risolto"}`. |
| **Atteso** | 1. Codice 200; `stato` "risolto"; `data_chiusura` valorizzata. |

**TC-G10 — Chiusura bloccata da un ordine di lavoro aperto**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto con un ordine di lavoro collegato in stato diverso da "completato" e "annullato" (creato come in TC-O03). |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "risolto"}`. 2. `PATCH /guasti/{id}` con `{"stato": "annullato"}`. 3. Leggere il guasto con `GET /guasti?macchinario_id={macchinario}`. |
| **Atteso** | 1. e 2. Codice 409 e `detail` "Il guasto ha ordini di lavoro aperti". 3. Lo stato del guasto è invariato e `data_chiusura` è `null`. |

**TC-G11 — Chiusura consentita quando gli ordini sono completati o annullati**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto i cui ordini collegati sono tutti in stato "completato" o "annullato" (si può partire dal guasto di TC-G10 portando a "completato" l'ordine collegato con `PATCH /ordini-lavoro/{id}`, come in TC-O13). |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "risolto"}`. |
| **Atteso** | 1. Codice 200; `stato` "risolto"; `data_chiusura` valorizzata. |

**TC-G12 — Stato non valido**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto. |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "boh"}`. 2. `PATCH /guasti/{id}` con `{}`. |
| **Atteso** | 1. Codice 422 e `detail` "Stato non valido"; lo stato del guasto è invariato. 2. Codice 422; l'errore indica `stato` mancante. |

**TC-G13 — Aggiornamento di un guasto inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un guasto con id 999999. |
| **Passi** | 1. `PATCH /guasti/999999` con `{"stato": "risolto"}`. |
| **Atteso** | 1. Codice 404 e `detail` "Guasto non trovato". |

**TC-G14 — Riapertura di un guasto chiuso (limite noto)**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto in stato "risolto" con `data_chiusura` valorizzata (TC-G09). |
| **Passi** | 1. `PATCH /guasti/{id}` con `{"stato": "in_lavorazione"}`. |
| **Atteso** | 1. Codice 200; `stato` "in_lavorazione"; `data_chiusura` **resta valorizzata**. Nessun controllo sulle transizioni di stato (vedi sezione 4). |

### TC-O — Ordini di lavoro

**TC-O01 — Creazione di un ordine senza tecnico**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario (id `{macchinario}`). |
| **Passi** | 1. `POST /ordini-lavoro` con `{"macchinario_id": {macchinario}, "descrizione": "Sostituire guarnizione"}`. |
| **Atteso** | 1. Codice 201; `stato` "da_assegnare"; `guasto_id`, `tecnico_id`, `data_pianificata`, `data_completamento` ed `esito` `null`; `data_creazione` valorizzata. |

**TC-O02 — Creazione di un ordine con tecnico**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono un macchinario e un tecnico (id `{tecnico}`). |
| **Passi** | 1. `POST /ordini-lavoro` con `{"macchinario_id": {macchinario}, "tecnico_id": {tecnico}, "descrizione": "Riparare"}`. |
| **Atteso** | 1. Codice 201; `stato` "assegnato"; `tecnico_id` uguale a `{tecnico}`. |

**TC-O03 — Creazione di un ordine collegato a un guasto**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un guasto (id `{guasto}`) sul macchinario `{macchinario}`. |
| **Passi** | 1. `POST /ordini-lavoro` con `{"macchinario_id": {macchinario}, "guasto_id": {guasto}, "descrizione": "Riparare", "data_pianificata": "2026-12-01T09:00:00Z"}`. |
| **Atteso** | 1. Codice 201; `guasto_id` uguale a `{guasto}`; `data_pianificata` valorizzata; `stato` "da_assegnare". |

**TC-O04 — Macchinario inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un macchinario con id 999999. |
| **Passi** | 1. `POST /ordini-lavoro` con `macchinario_id` 999999 e `descrizione` valida. |
| **Atteso** | 1. Codice 404 e `detail` "Macchinario non trovato". |

**TC-O05 — Guasto inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario. Non esiste un guasto con id 999999. |
| **Passi** | 1. `POST /ordini-lavoro` con `guasto_id` 999999. |
| **Atteso** | 1. Codice 404 e `detail` "Guasto non trovato". |

**TC-O06 — Tecnico inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario. Non esiste un tecnico con id 999999. |
| **Passi** | 1. `POST /ordini-lavoro` con `tecnico_id` 999999. |
| **Atteso** | 1. Codice 404 e `detail` "Tecnico non trovato". |

**TC-O07 — Guasto di un altro macchinario**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono due macchinari (A e B) e un guasto sul macchinario A. |
| **Passi** | 1. `POST /ordini-lavoro` con `macchinario_id` B e `guasto_id` del guasto di A. |
| **Atteso** | 1. Codice 409 e `detail` "Il guasto non corrisponde al macchinario". Nessun ordine creato. |

**TC-O08 — Campi non validi o mancanti**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un macchinario. |
| **Passi** | 1. `POST /ordini-lavoro` con `{"macchinario_id": {macchinario}}` (senza `descrizione`). 2. `POST /ordini-lavoro` con `data_pianificata` "non-una-data". |
| **Atteso** | 1. Codice 422; l'errore indica `descrizione` mancante. 2. Codice 422; l'errore riguarda `data_pianificata`. |

**TC-O09 — Elenco degli ordini di lavoro**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esistono gli ordini di TC-O01 e TC-O02. |
| **Passi** | 1. `GET /ordini-lavoro`. |
| **Atteso** | 1. Codice 200 e un elenco che contiene tutti gli ordini creati. |

**TC-O10 — Filtro per stato**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste almeno un ordine "da_assegnare" e almeno uno "assegnato". |
| **Passi** | 1. `GET /ordini-lavoro?stato=assegnato`. |
| **Atteso** | 1. Codice 200; l'elenco contiene solo ordini "assegnato" e nessuno "da_assegnare". |

**TC-O11 — Filtro con stato non valido (limite noto)**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Nessuna. |
| **Passi** | 1. `GET /ordini-lavoro?stato=boh`. |
| **Atteso** | 1. Codice 200 e `[]`: il valore non viene validato (vedi sezione 4). |

**TC-O12 — Passaggio dell'ordine in corso**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un ordine "assegnato" (TC-O02). |
| **Passi** | 1. `PATCH /ordini-lavoro/{id}` con `{"stato": "in_corso"}`. |
| **Atteso** | 1. Codice 200; `stato` "in_corso"; `data_completamento` `null`. |

**TC-O13 — Completamento dell'ordine**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un ordine "in_corso" (TC-O12). |
| **Passi** | 1. `PATCH /ordini-lavoro/{id}` con `{"stato": "completato"}`. |
| **Atteso** | 1. Codice 200; `stato` "completato"; `data_completamento` valorizzata. |

**TC-O14 — Annullamento dell'ordine**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un ordine "da_assegnare" (TC-O01). |
| **Passi** | 1. `PATCH /ordini-lavoro/{id}` con `{"stato": "annullato"}`. |
| **Atteso** | 1. Codice 200; `stato` "annullato"; `data_completamento` `null`. |

**TC-O15 — Stato non valido**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un ordine. |
| **Passi** | 1. `PATCH /ordini-lavoro/{id}` con `{"stato": "volando"}`. 2. `PATCH /ordini-lavoro/{id}` con `{}`. |
| **Atteso** | 1. Codice 422 e `detail` "Stato non valido"; lo stato dell'ordine è invariato. 2. Codice 422; l'errore indica `stato` mancante. |

**TC-O16 — Aggiornamento di un ordine inesistente**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Non esiste un ordine con id 999999. |
| **Passi** | 1. `PATCH /ordini-lavoro/999999` con `{"stato": "in_corso"}`. |
| **Atteso** | 1. Codice 404 e `detail` "L'ordine non esiste". |

**TC-O17 — Transizioni di stato senza controllo (limite noto)**

| Campo | Contenuto |
|---|---|
| **Precondizione** | Esiste un ordine "completato" con `data_completamento` valorizzata (TC-O13). |
| **Passi** | 1. `PATCH /ordini-lavoro/{id}` con `{"stato": "da_assegnare"}`. 2. Riportare l'ordine a "completato" con `PATCH` e confrontare `data_completamento` con il valore del passo precedente. |
| **Atteso** | 1. Codice 200; `stato` "da_assegnare"; `data_completamento` **resta valorizzata**. 2. Codice 200; `data_completamento` viene **sovrascritta** con la data del nuovo completamento. Nessun controllo sulle transizioni (vedi sezione 4). |

## 3. Test automatici

I test automatici usano pytest e si trovano nella cartella `tests/`. Ogni test ha nel nome il codice del caso manuale della sezione 2 che verifica (per esempio `test_TC_R04_nome_doppio` per `TC-R04`). Non sostituiscono i casi manuali: li ripetono in modo veloce e ripetibile; quelli non ancora automatizzati restano solo manuali.

**Come si lanciano.** Dalla cartella del repository, con l'ambiente virtuale attivo e le dipendenze di sviluppo installate (`pip install -r requirements-dev.txt`):

```
python -m pytest -v                      # tutti i test
python -m pytest tests/test_reparti.py -v   # un solo file
```

Si usa `python -m pytest` e non `pytest` da solo, così la cartella corrente entra nel percorso di import e `from app...` funziona.

**Ambiente.** I test non usano il database di sviluppo: hanno un database PostgreSQL separato, `maintena_test`, indicato dalla variabile `TEST_DATABASE_URL` del file `.env` (esempio in `.env.example`). Il database di test deve esistere ed essere vuoto; le tabelle le crea il test. Servono solo dati inventati.

### `tests/conftest.py`

Configurazione condivisa, letta da pytest prima dei test. Contiene:

| Elemento | Scopo |
|---|---|
| `engine_test`, `SessionTest` | Connessione e sessioni verso `maintena_test`, separate da quelle dell'applicazione |
| fixture `db` | Prima di ogni test crea le tabelle; dopo (anche se il test fallisce) le elimina: ogni test parte da un database vuoto |
| fixture `client` | `TestClient` di FastAPI che chiama le rotte senza avviare il server; sostituisce la dipendenza `get_db` con la sessione di test (`dependency_overrides`) e a fine test ripristina l'applicazione |

### `tests/test_reparti.py`

Funzione di appoggio `crea_reparto(client, nome, descrizione=None)`: crea un reparto con `POST /reparti`.

| Test | Scenario |
|---|---|
| `test_TC_R01_elenco_vuoto` | Database vuoto → `GET /reparti` risponde 200 con `[]` |
| `test_TC_R02_crea_reparto` | `POST /reparti` con solo il nome → 201, `id` presente, `descrizione` assente (`None`), il reparto compare in `GET /reparti` |
| `test_TC_R03_crea_reparto_con_descrizione` | `POST /reparti` con nome e descrizione "Linea 2" → 201 e descrizione restituita |
| `test_TC_R04_nome_doppio` | Secondo `POST /reparti` con lo stesso nome → 409 con `detail`; in elenco resta un solo reparto |
| `test_TC_R05_reparto_senza_nome` | `POST /reparti` con corpo `{}` → 422; nessun reparto creato |
| `test_TC_R06_leggi_reparto_per_id` | `GET /reparti/{id}` con l'id restituito dalla creazione → 200 e nome corretto |
| `test_TC_R07_reparto_inesistente` | `GET /reparti/999999` su database vuoto → 404 |
| `test_TC_R08_id_non_numerico` | `GET /reparti/abc` → 422 |

### `tests/test_macchinari.py`

Due funzioni di appoggio: `crea_reparto(client, nome="Stampaggio")` e `crea_macchinario(client, matricola, reparto_id, nome="Pressa")`; entrambe creano la risorsa con la rotta `POST` e restituiscono l'`id`.

| Test | Scenario |
|---|---|
| `test_TC_M01_crea_macchinario_campi_obbligatori` | `POST /macchinari` con matricola, nome e reparto → 201, `stato` "attivo", `modello` e `descrizione` `None` |
| `test_TC_M02_crea_macchinario_con_stato` | `POST /macchinari` con `stato` "fermo" → 201 e stato "fermo" |
| `test_TC_M03_matricola_duplicata` | Secondo `POST` con la stessa matricola → 409 con `detail` "Esiste già un macchinario con questa matricola"; in elenco ne resta uno |
| `test_TC_M04_reparto_inesistente` | `POST` con `reparto_id` 999999 → 404 "Reparto non trovato" |
| `test_TC_M05_stato_non_valido` | `POST` con `stato` "rotto" → 422; `stato` tra i campi in errore |
| `test_TC_M06_campi_obbligatori_mancanti` | `POST` con la sola matricola → 422; `nome` e `reparto_id` tra i campi in errore |
| `test_TC_M07_elenco_macchinari` | Due macchinari creati → `GET /macchinari` 200; le matricole, ordinate, sono "M-1" e "M-2" |
| `test_TC_M08_filtro_per_reparto` | Due reparti con un macchinario ciascuno → `GET /macchinari?reparto_id={A}` 200 con la sola matricola del reparto A |
| `test_TC_M09_filtro_reparto_vuoto_o_inesistente` | Filtro su un reparto senza macchinari e su 999999 → 200 e `[]` in entrambi i casi |
| `test_TC_M10_filtro_reparto_non_numerico` | `GET /macchinari?reparto_id=abc` → 422 |
| `test_TC_M11_lettura_macchinario_tramite_id` | `GET /macchinari/{id}` → 200 con `id`, `matricola` e `reparto_id` corretti |
| `test_TC_M12_lettura_macchinario_inesistente_o_id_non_numerico` | `GET /macchinari/999999` → 404 "Macchinario non trovato"; `GET /macchinari/abc` → 422 |

### `tests/test_tecnici.py`

Una funzione di appoggio: `crea_tecnico(client, codice, nome="Luca", cognome="Rossi", specializzazione=None)` crea un tecnico con `POST /tecnici` (la chiave `specializzazione` è nel corpo solo se indicata) e restituisce il corpo della risposta.

| Test | Scenario |
|---|---|
| `test_TC_T01_crea_tecnico_con_specializzazione` | `POST /tecnici` con codice "T1" e specializzazione "meccanica" → 201, `attivo` `True`, specializzazione "meccanica" |
| `test_TC_T02_crea_tecnico_senza_specializzazione` | `POST` senza `specializzazione` → 201, `specializzazione` `None`, `attivo` `True` |
| `test_TC_T03_codice_dipendente_duplicato` | Secondo `POST` con lo stesso codice → 409 con `detail` "Esiste già un tecnico con questo codice"; in elenco ne resta uno |
| `test_TC_T04_campi_obbligatori_mancanti` | `POST` con il solo `codice_dipendente` → 422; i campi in errore sono `cognome` e `nome` |
| `test_TC_T05_specializzazione_non_valida_limite_noto` | `POST` con specializzazione "magia" e poi `""` → il test verifica l'**eccezione** `IntegrityError` (il `TestClient` rilancia l'errore del `CHECK` invece di restituire il 500 del caso manuale); l'elenco resta vuoto |
| `test_TC_T06_elenco_tecnici` | Due tecnici creati → `GET /tecnici` 200; i codici, ordinati, sono "T-1" e "T-2" |
| `test_TC_T07_filtro_attivi_e_non_attivi` | Due tecnici, uno disattivato direttamente nel database di test con la fixture `db` → `?attivo=true` 200 con `["T1"]`, `?attivo=false` 200 con `["T2"]` |
| `test_TC_T08_filtro_attivo_non_booleano` | `GET /tecnici?attivo=boh` → 422; il campo in errore è `attivo` |

Note: T05 fotografa un limite noto e andrà riscritto quando la specializzazione sarà validata nello schema (422, fase 2c). T07 usa la fixture `db` perché nessuna rotta consente di disattivare un tecnico (limite noto: manca una rotta per farlo).

### `tests/test_guasti.py`

Tre funzioni di appoggio, tutte basate sulle rotte vere: `crea_reparto(client, nome="Stampaggio")` e `crea_macchinario(client, matricola, reparto_id, nome="Pressa")` restituiscono l'`id`; `crea_guasto(client, macchinario_id, priorita="alta")` crea un guasto con `POST /guasti` e restituisce il corpo della risposta (il dizionario intero).

| Test | Scenario |
|---|---|
| `test_TC_G01_segnalazione_guasto` | `POST /guasti` con macchinario, descrizione, priorità e `segnalato_da` → 201, `stato` "aperto", `data_segnalazione` valorizzata, `data_chiusura` `None` |
| `test_TC_G02_macchinario_inesistente` | `POST` con `macchinario_id` 999999 → 404 "Macchinario non trovato" |
| `test_TC_G03_campi_obbligatori_mancanti` | `POST` senza `priorita` → 422; `loc` è `["body", "priorita"]` |
| `test_TC_G04_priorita_non_valida` | `POST` con priorità "urgentissima" → il test verifica l'**eccezione** `IntegrityError` (il `TestClient` rilancia l'errore del `CHECK` invece di restituire il 500 del caso manuale); `GET /guasti?macchinario_id=...` resta `[]` |
| `test_TC_G05_elenco_guasti` | Un guasto creato → `GET /guasti` 200 e l'`id` è nell'elenco |
| `test_TC_G06_filtro_per_macchinario` | Due macchinari con un guasto ciascuno → `GET /guasti?macchinario_id={A}` 200 con il guasto di A e senza quello di B |
| `test_TC_G07_filtro_senza_guasti_o_inesistente` | Filtro su un macchinario senza guasti e su 999999 → 200 e `[]` in entrambi i casi; `macchinario_id=abc` → 422 |
| `test_TC_G08_in_lavorazione` | `PATCH /guasti/{id}` con "in_lavorazione" → 200, `data_chiusura` `None` |
| `test_TC_G09_risolto_senza_ordini` | `PATCH` con "risolto" su un guasto senza ordini → 200, `data_chiusura` valorizzata |
| `test_TC_G12_stato_non_valido` | `PATCH` con "boh" → 422 "Stato non valido" e lo stato in elenco resta "aperto"; `PATCH` con `{}` → 422 con `loc` `["body", "stato"]` |
| `test_TC_G13_guasto_inesistente` | `PATCH /guasti/999999` → 404 "Guasto non trovato" |
| `test_TC_G14_riapertura_guasto_chiuso` | Guasto portato a "risolto" e poi a "in_lavorazione" → 200 e `data_chiusura` **resta valorizzata** (limite noto) |

Note: **TC-G10 e TC-G11 sono automatici dal 28/11/2026**, in `tests/test_ordini_lavoro.py` (servono un ordine collegato al guasto e l'helper che lo crea; vedi sotto). G04 e G14 fotografano limiti noti e andranno riscritti in fase 2c (priorità con `Literal`, quindi 422) e 2d (transizioni di stato).

### `tests/test_ordini_lavoro.py`

Cinque funzioni di appoggio, tutte basate sulle rotte vere: `crea_reparto(client, nome="Pressatura")`, `crea_macchinario(client, matricola, reparto_id, nome="Pressa")` e `crea_tecnico(client, codice, nome="Luca", cognome="Rossi", specializzazione=None)` restituiscono l'`id`; `crea_guasto(client, macchinario_id, priorita="alta")` restituisce l'`id` del guasto; `crea_ordine_lavoro(client, macchinario_id, **altri)` crea un ordine con `POST /ordini-lavoro` e restituisce il corpo della risposta (il dizionario intero); con `**altri` si aggiungono campi facoltativi come `tecnico_id` o `guasto_id`.

| Test | Scenario |
|---|---|
| `test_TC_O01_creazione_ordine_senza_tecnico` | `POST /ordini-lavoro` con macchinario e descrizione → 201, `stato` "da_assegnare", `guasto_id`, `tecnico_id`, `data_pianificata`, `data_completamento` ed `esito` `None`, `data_creazione` valorizzata |
| `test_TC_O02_creazione_ordine_con_tecnico` | `POST` con `tecnico_id` → 201, `stato` "assegnato" |
| `test_TC_O03_creazione_ordine_con_guasto` | `POST` con `guasto_id` e `data_pianificata` → 201, guasto e macchinario collegati, data valorizzata, `stato` "da_assegnare" |
| `test_TC_O04_ordine_con_macchinario_inesistente` | `macchinario_id` 999999 → 404 "Macchinario non trovato" |
| `test_TC_O05_ordine_con_guasto_inesistente` | `guasto_id` 999999 → 404 "Guasto non trovato" |
| `test_TC_O06_ordine_con_tecnico_inesistente` | `tecnico_id` 999999 → 404 "Tecnico non trovato" |
| `test_TC_O07_guasto_di_altro_macchinario` | Guasto del macchinario A, ordine sul macchinario B → 409 "Il guasto non corrisponde al macchinario"; `GET /ordini-lavoro` resta `[]` |
| `test_TC_O08_campi_non_validi_o_mancanti` | Senza `descrizione` → 422 con `loc` `["body", "descrizione"]`; `data_pianificata` "ciao" → 422 con `loc` `["body", "data_pianificata"]` |
| `test_TC_O09_elenco_ordini_di_lavoro` | Due ordini creati → `GET /ordini-lavoro` 200 con i due `id` nell'elenco |
| `test_TC_O10_filtro_per_stato` | Un ordine "da_assegnare" e uno "assegnato" → `?stato=assegnato` 200 con un solo ordine, "assegnato" |
| `test_TC_O11_filtro_per_stato_non_valido` | `?stato=boh` → 200 e `[]` (limite noto) |
| `test_TC_O12_passaggio_ordine_in_corso` | `PATCH /ordini-lavoro/{id}` con "in_corso" → 200, `data_completamento` `None` |
| `test_TC_O13_completamento` | "in_corso" e poi "completato" → 200, `data_completamento` valorizzata |
| `test_TC_O14_annullamento` | "annullato" → 200, `data_completamento` `None` |
| `test_TC_O15_stato_non_valido` | "volando" → 422 "Stato non valido" (dal `CHECK` del database) |
| `test_TC_O16_aggiornamento_stato_ordine_inesistente` | `PATCH /ordini-lavoro/999999` → 404 "L'ordine non esiste" |
| `test_TC_O17_transazione_stato_senza_controllo` | Ordine portato a "completato" e poi a "in_corso" → 200 e stato "in_corso" (limite noto: nessun controllo sulle transizioni) |
| `test_TC_G10_chiusura_bloccata_da_ordine_aperto` | Guasto con un ordine aperto: `PATCH /guasti/{id}` con "risolto" e con "annullato" (ciclo `for`) → 409 "Il guasto ha ordini di lavoro aperti" in entrambi i casi; il guasto resta "aperto", `data_chiusura` `None` |
| `test_TC_G11_chiusura_consentita_con_ordini_chiusi` | Ordine portato a "completato", poi `PATCH /guasti/{id}` con "risolto" → 200, `data_chiusura` valorizzata |

Note: O11 e O15 fotografano limiti noti e andranno riscritti in fase 2c (con `Literal` gli stati non validi daranno 422 dalla validazione). O17 fotografa l'assenza di controlli sulle transizioni e andrà riscritto in 2d; in quel passo va affrontato anche il fatto che un ordine che torna da "completato" a un altro stato mantiene `data_completamento` (O17 oggi controlla solo lo stato). In 2e (token) vanno aggiornati gli helper e il `conftest.py`.

## 4. Note per il tester

**Fuori dal perimetro**
- Autenticazione e autorizzazione: non implementate (fase 2).
- Ricerca nei manuali (RAG) e agente: non implementati (fasi 3 e 4).
- Test di carico, concorrenza e sicurezza. In particolare non sono coperti i rami di gestione degli errori del database che scattano solo se un record viene eliminato tra il controllo e il salvataggio (stato di competizione tra richieste).

**Limiti noti: il comportamento attuale non è quello definitivo**
- **Valori non validati in ingresso → 500.** Una priorità di guasto non valida (TC-G04) o una specializzazione di tecnico non valida o vuota (TC-T05) superano la validazione dei dati e vengono rifiutate dal vincolo CHECK del database, che produce un errore 500. La validazione con tipi a valori ammessi è prevista in fase 2 (restituirà 422).
- **Filtri non validati.** `GET /ordini-lavoro?stato=...` con uno stato inesistente risponde 200 con elenco vuoto (TC-O11).
- **Nessun controllo sulle transizioni di stato.** `PATCH` su guasti e ordini accetta qualunque stato valido a partire da qualunque stato. Le date restano valorizzate quando lo stato torna indietro: `data_chiusura` del guasto dopo una riapertura (TC-G14) e `data_completamento` dell'ordine dopo un ritorno a "da_assegnare"; un nuovo completamento sovrascrive la data (TC-O17).
- **Coerenza stato/date.** Il database non verifica che le date siano coerenti con lo stato: la coerenza è affidata alle rotte.
- **Nomi vuoti.** Il nome di un reparto e la descrizione di un macchinario accettano la stringa vuota (`POST /reparti` con `{"nome": ""}` risponde 201).
- **Tecnici non attivi.** `POST /ordini-lavoro` accetta anche un tecnico con `attivo` `false`. Non esiste una rotta per disattivare un tecnico.
- **Ordine degli elenchi.** Nessun elenco ha un ordinamento esplicito: l'ordine dei risultati non è garantito e i casi non devono dipendere da esso.
- **Altri errori di integrità in `POST /macchinari`.** Qualunque violazione di integrità diversa dalla chiave esterna del reparto viene riportata come 409 "matricola già usata".
- **Identificativi non consecutivi.** Un inserimento fallito (409 o 500) consuma comunque un numero della sequenza degli identificativi, quindi dopo i casi negativi compaiono "buchi" negli `id`. Non è un difetto.
- **Documentazione OpenAPI.** Le risposte 404, 409 e 422 non sono ancora dichiarate nella documentazione interattiva (`/docs`): compaiono solo nelle docstring e nel comportamento reale.

**Verifiche sul database dopo una sessione**
- Nessun record creato dai casi negativi (409, 422, 500, 404): ad esempio dopo TC-R04 deve esistere un solo reparto "Pressatura", dopo TC-G04 e TC-T05 nessun guasto o tecnico con i valori non validi.
- Ogni `ordine_lavoro` con `guasto_id` valorizzato ha lo stesso `macchinario_id` del guasto.
- Nessun guasto "risolto" o "annullato" con ordini di lavoro ancora aperti, se creati solo tramite l'API.

**Log**
- L'applicazione scrive nel terminale in cui gira `uvicorn`, comprese le istruzioni SQL (l'engine ha `echo` attivo). In caso di 500 la traccia dell'eccezione è lì.

**Ordine di esecuzione consigliato**
1. TC-A (applicazione attiva) e TC-R (i reparti servono ai macchinari).
2. TC-M (i macchinari servono a guasti e ordini).
3. TC-T (i tecnici servono agli ordini assegnati).
4. TC-G dal 01 al 07 (creazione e lettura dei guasti).
5. TC-O dal 01 all'11 (creazione e lettura degli ordini).
6. TC-G08-G09 e TC-O12-O17, poi TC-G10, TC-G11 e TC-G14 (aggiornamenti di stato; TC-G10 e TC-G11 richiedono l'ordine di TC-O03).
7. I casi di limiti noti (TC-G04, TC-T05, TC-O11) in qualunque momento: non cambiano i dati.

## 5. Tracciamento dell'esito

Per ogni caso eseguito, registrare:

| Campo | Contenuto |
|---|---|
| ID test | es. TC-O03 |
| Esito | PASS / FAIL / BLOCKED / N.A. |
| Data e ora | es. 2026-11-12 14:35 |
| Evidenza | Richiesta e risposta, oppure screenshot |
| Errori | Codice di stato, messaggio, riga di log |
| Riferimento ai dati | ID dei record coinvolti (utile per il debug sul database) |
| Note | Differenze rispetto all'atteso, soluzioni temporanee |

In caso di **FAIL** indicare sempre: richiesta esatta, risposta ricevuta (codice e corpo), eventuali errori nei log.

Tabella degli esiti. Le prove manuali sono state eseguite durante lo sviluppo di ciascuna rotta; data e ora e riferimenti ai dati non sono stati registrati. Da compilare per intero a ogni sessione successiva. **Nota:** `TC-R01`..`TC-R08`, `TC-M01`..`TC-M12`, `TC-T01`..`TC-T08` e `TC-G01`..`TC-G09`, `TC-G12`..`TC-G14` sono coperti anche dai test automatici di `tests/test_reparti.py`, `tests/test_macchinari.py`, `tests/test_tecnici.py` e `tests/test_guasti.py` (sezione 3; 12 test dei guasti passati il 25/11/2026). Dal 28/11/2026 sono coperti anche dai test automatici di `tests/test_ordini_lavoro.py` i casi `TC-O01`..`TC-O17`, `TC-G10` e `TC-G11` (19 test, **19 passed** il 28/11/2026, esito riferito dal terminale di Ivan); le righe della tabella qui sotto restano quelle delle prove manuali.


| ID test | Esito | Data e ora | Evidenza | Errori | Riferimento ai dati | Note |
|---|---|---|---|---|---|---|
| TC-A01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R02 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R03 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R04 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R05 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R06 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R07 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-R08 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M02 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M03 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M04 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M05 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M06 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M07 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M08 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M09 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M10 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M11 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-M12 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T02 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T03 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T04 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T05 | PASS | | Prova manuale | 500 (atteso, limite noto) | | Provato durante lo sviluppo della rotta |
| TC-T06 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T07 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-T08 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G02 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G03 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G04 | PASS | | Prova manuale | 500 (atteso, limite noto) | | Provato durante lo sviluppo della rotta |
| TC-G05 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G06 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G07 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G08 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G09 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G10 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G11 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G12 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G13 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-G14 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O01 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O02 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O03 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O04 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O05 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O06 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O07 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O08 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O09 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O10 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O11 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O12 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O13 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O14 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O15 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O16 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
| TC-O17 | PASS | | Prova manuale |  | | Provato durante lo sviluppo della rotta |
