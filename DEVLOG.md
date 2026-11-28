# DEVLOG – Maintena

Diario di sviluppo: per ogni passo annoto la data, cosa ho deciso, perché e cosa ho scartato.

## 2026-10-28 – Schema dati a cinque tabelle

**Decisione:** il gestionale parte con `reparto`, `macchinario`, `guasto`, `tecnico`, `ordine_lavoro`.
**Motivo:** coprono il dominio minimo (dove sono le macchine, cosa si rompe, chi interviene). Lo stato del guasto lo salvo nella tabella invece di calcolarlo dagli ordini, perché "risolto" lo decide una persona. Il tecnico non lo cancello ma lo disattivo (`attivo`), così non perdo lo storico degli ordini.
**Alternative scartate:** tabelle per componenti e ruoli (non serve ancora); `tipo` correttiva/preventiva nell'ordine (si ricava da `guasto_id`); `reparto_id` nell'ordine (si ricava dal macchinario).

## 2026-10-28 – SQLAlchemy 2.0 come ORM

**Decisione:** accesso al database con SQLAlchemy 2.0.
**Motivo:** è lo strumento più usato in Python e tiene separati i modelli del database da quelli dell'API (Pydantic), come vuole l'architettura a strati. Così posso sempre controllare l'SQL che genera.
**Alternative scartate:** SQLModel (unisce i due tipi di modello e nasconde di più); Django ORM (legato a Django); SQL scritto a mano (più istruttivo, ma meno usato nei progetti reali).

## 2026-10-28 – PostgreSQL 18 installato in nativo su Windows

**Decisione:** PostgreSQL 18 con l'installer ufficiale, database `maintena`.
**Motivo:** è il modo più semplice per cominciare, senza niente in mezzo.
**Alternative scartate:** WSL2 e Docker (Docker arriverà con la fase di produzione).

## 2026-10-30 – Creazione del repository

**Decisione:** repository Git in `maintena_code/`, ambiente virtuale Python (3.13) in `maintena_code/venv`, ramo `main`.
**Motivo:** il codice sta in un repository suo, separato dalla documentazione di lavoro.
**Dettagli:**
- `.gitignore` esclude `venv/`, `.env`, `__pycache__/` e `*.pyc`, così ambiente virtuale, segreti e file generati non finiscono mai nel repository.
- Primo commit: "Inizializza il repository con .gitignore".
**Errore e correzione:** al primo tentativo `git init` e il venv li avevo creati nella cartella sopra, perché avevo saltato un `cd`. Dopo aver controllato che il venv fosse appena creato, li ho eliminati e rifatti nel posto giusto.

**Prossimo passo:** definire le cinque tabelle con SQLAlchemy 2.0 (installando anche il driver PostgreSQL) e configurare la connessione con un file `.env` (escluso da Git) e un `.env.example` con valori finti.

## 2026-10-30 – Driver psycopg 3 e configurazione della connessione

**Decisione:** SQLAlchemy 2.x con il driver `psycopg` (versione 3, pacchetto `psycopg[binary]`); la stringa di connessione sta in `DATABASE_URL`, letta da un file `.env` con `python-dotenv`. Il repository contiene solo `.env.example` con valori finti; `.env` è escluso da Git.
**Motivo:** psycopg 3 è la versione attuale del driver; la variante `[binary]` è precompilata e non richiede un compilatore su Windows. Tenere la stringa in `.env` evita password nel codice. Formato dell'URL: `postgresql+psycopg://utente:password@host:porta/database`.
**Alternative scartate:** psycopg2 (versione precedente del driver).
**Verifica:** una query `SELECT version()` dal venv restituisce PostgreSQL 18.6. Con `echo=True` si vede l'SQL eseguito, compresi `BEGIN`, `SELECT version()` e `ROLLBACK` (la transazione si chiude senza `commit()` perché non scriviamo nulla). Le dipendenze sono fissate in `requirements.txt`.
**Errore e correzione:** le prime installazioni erano finite fuori dall'ambiente virtuale; ho controllato il prefisso di Python con `sys.prefix` e ho reinstallato i pacchetti nel venv.

**Prossimo passo:** prima tabella (`reparto`) come classe SQLAlchemy 2.0 e creazione nel database.

## 2026-10-30 – Primo modello `Reparto` e creazione della tabella

**Decisione:** i modelli stanno in `app/models.py` come classi SQLAlchemy 2.0 (`Mapped` + `mapped_column`); `engine` e `Base` stanno in `app/database.py`; le tabelle si creano con lo script `crea_tabelle.py` (`Base.metadata.create_all(engine)`).
**Motivo:** una classe per tabella, con tipo e obbligatorietà dichiarati insieme (`Mapped[str]` obbligatorio, `Mapped[str | None]` facoltativo). `engine` e `Base` in un file separato evitano import circolari tra modelli e script. `create_all` basta finché le tabelle sono nuove.
**Dettagli:**
- `reparto`: `id` chiave primaria, `nome` `VARCHAR(100)` obbligatorio e unico, `descrizione` `TEXT` facoltativa. SQL generato: `CREATE TABLE reparto (id SERIAL NOT NULL, nome VARCHAR(100) NOT NULL, descrizione TEXT, PRIMARY KEY (id), UNIQUE (nome))`.
- In `crea_tabelle.py` l'import `from app import models` è necessario: senza, le classi non si registrano e `create_all` non crea nulla, senza errori.
- `echo=True` resta attivo in sviluppo per leggere l'SQL.
**Limite noto:** `create_all` crea solo le tabelle mancanti e non modifica quelle esistenti; per cambiare una tabella già creata serviranno le migrazioni.
**Alternative scartate:** per ora nessuna strumentazione di migrazioni (non serve finché le tabelle sono nuove).

**Prossimo passo:** tabella `macchinario`, con la prima chiave esterna (`reparto_id`).

## 2026-10-30 – Modello Macchinario e prima chiave esterna

**Decisione:** la classe `Macchinario` in `app/models.py` collega ogni macchinario a un reparto con `reparto_id` (`ForeignKey("reparto.id", ondelete="RESTRICT")`); `stato` è una `String(20)` con valore predefinito `attivo` impostato dal database (`server_default`) e un `CheckConstraint` (`ck_macchinario_stato`) che ammette solo `attivo`, `fermo`, `dismesso`.
**Motivo:**
- `RESTRICT`: un reparto che ha macchinari non può essere cancellato per errore.
- `String` + `CHECK`: elenco di valori fisso, ma più facile da cambiare di un tipo `Enum` del database (basta modificare la condizione).
- `server_default`: il valore predefinito vale per chiunque scriva nella tabella, non solo per questo codice.
- `modello` facoltativo (`Mapped[str | None]`): servirà per collegare i manuali tecnici, ma non tutti i macchinari lo avranno.
**Alternative scartate:** `ondelete="CASCADE"` (cancellerebbe anche macchinari e, in futuro, guasti e ordini); `SET NULL` (non applicabile: `reparto_id` è obbligatorio); `Enum` per `stato`.
**Nota:** `create_all` ha creato solo la tabella nuova e ha lasciato intatta `reparto`: non modifica le tabelle esistenti, per cambiarle serviranno le migrazioni.

**Prossimo passo:** da definire (altre tabelle del gestionale, poi la prima API).

## 2026-10-31 – Modello Tecnico e cancellazione logica

**Decisione:** la classe `Tecnico` in `app/models.py` ha `codice_dipendente` (unico, `String(50)`), `nome` e `cognome` (`String(100)`), `specializzazione` (`String(20)`, con `CheckConstraint` `ck_tecnico_specializzazione` sui valori `meccanica`, `elettrica`, `idraulica`, `elettronica`) e `attivo` (`Mapped[bool]` con `server_default="true"`).
**Motivo:**
- `attivo` al posto della cancellazione: un tecnico ha ordini di lavoro nello storico, che non devono perdersi né impedire l'operazione. Si disattiva e non lo si propone più per nuovi interventi; gli elenchi dovranno filtrare `attivo = true`.
- `Mapped[bool]` basta a SQLAlchemy per creare una colonna `BOOLEAN`; il predefinito sta nella tabella (`server_default`), come per `stato` di `macchinario`.
- `String` + `CHECK` per `specializzazione`, come per gli altri elenchi fissi: più facile da modificare di un `Enum`.
**Errori e correzioni:** il `CHECK` era stato scritto su `attivo` (inutile su una colonna già booleana, e confrontava una stringa invece di un booleano): spostato su `specializzazione`. Un refuso nel nome del vincolo e le lunghezze di `cognome` e `specializzazione` sono stati corretti prima di lanciare `create_all`, che non modifica le tabelle già create.
**Alternative scartate:** cancellare i tecnici (perderebbe lo storico o sarebbe bloccato dalla chiave esterna); `Enum` per `specializzazione`.
**Correzione (stesso giorno):** `specializzazione` doveva essere facoltativa, come nello schema iniziale, ma nel codice era obbligatoria (svista). Modello cambiato in `Mapped[str | None]` e colonna resa facoltativa con `ALTER TABLE tecnico ALTER COLUMN specializzazione DROP NOT NULL`, verificata con un inserimento senza specializzazione. Il `CHECK` resta valido: un valore `NULL` lo supera.
**Limite noto:** modificare una tabella già creata richiede oggi un intervento manuale sul database, oltre alla modifica del modello; con dati veri serviranno le migrazioni.

**Prossimo passo:** tabella `guasto`, con chiave esterna verso `macchinario` e i campi data.

## 2026-10-31 – Modello Guasto, date con fuso orario

**Decisione:** la classe `Guasto` in `app/models.py` collega ogni guasto a un macchinario con `macchinario_id` (`ForeignKey("macchinario.id", ondelete="RESTRICT")`). `priorita` e `stato` sono `String(20)` con due `CheckConstraint` nominati (`ck_guasto_priorita`: `bassa`, `media`, `alta`, `critica`; `ck_guasto_stato`: `aperto`, `in_lavorazione`, `risolto`, `annullato`); `stato` ha predefinito `aperto` (`server_default`). Le date sono `DateTime(timezone=True)`: `data_segnalazione` ha `server_default=func.now()`, `data_chiusura` è facoltativa. `segnalato_da` è un testo provvisorio (`String(100)`), da rivedere quando arriveranno gli utenti.
**Motivo:**
- `RESTRICT`: un macchinario con guasti non si cancella, per non perdere lo storico (si usa lo stato `dismesso`).
- `timezone=True`: la colonna conserva un istante preciso, senza ambiguità di fuso o ora legale.
- `func.now()` come `server_default`: la data di segnalazione la mette il database, anche per chi inserisce con SQL a mano.
- Lo stato è salvato e non calcolato dagli ordini: "risolto" è una decisione di una persona. La coerenza con gli ordini aperti sarà una regola dello strato servizi.
- `data_chiusura` facoltativa: un guasto aperto non ha ancora una chiusura.
**Alternative scartate:** `Enum` per `priorita` e `stato` (più difficile da modificare); data senza fuso orario; `ondelete="CASCADE"` (cancellerebbe lo storico dei guasti).
**Errori e correzioni:** valori e virgola finale nei `CHECK`, `Mapped[DateTime]` al posto di `Mapped[datetime]` (con import mancante), `server_default=func` al posto di `func.now()`, `data_chiusura` e `descrizione` con obbligatorietà e tipo sbagliati: tutti corretti prima di lanciare `create_all`.
**Decisione `segnalato_da`:** resta obbligatorio, anche se lo schema iniziale non lo indicava come tale. Motivo: un guasto senza segnalante è un dato povero, e in seguito il campo diventerà il collegamento all'utente. Alternativa scartata: facoltativo (serve solo per segnalazioni anonime). Limite: `NOT NULL` non vieta il testo vuoto.

**Prossimo passo:** tabella `ordine_lavoro`, con tre chiavi esterne (macchinario, guasto e tecnico facoltativi dove previsto) e le date.

## 2026-10-31 – Modello OrdineLavoro e schema della fase 1 completo

**Decisione:** la classe `OrdineLavoro` in `app/models.py` ha tre chiavi esterne con `ondelete="RESTRICT"`: `macchinario_id` (obbligatoria), `guasto_id` e `tecnico_id` (facoltative, `Mapped[int | None]`). `descrizione` è obbligatoria (`Text`); `stato` è una `String(20)` con predefinito `da_assegnare` e un `CheckConstraint` (`ck_ordine_lavoro_stato`: `da_assegnare`, `assegnato`, `in_corso`, `completato`, `annullato`); `data_creazione` ha `server_default=func.now()`; `data_pianificata`, `data_completamento` ed `esito` sono facoltativi. Con questa tabella lo schema della fase 1 è completo: cinque tabelle.
**Motivo:**
- `guasto_id` facoltativo: una manutenzione programmata non nasce da un guasto, quindi il vuoto significa "preventiva". Per questo non c'è una colonna `tipo`.
- `tecnico_id` facoltativo: l'assegnazione avviene dopo la creazione dell'ordine; il vuoto significa "non ancora assegnato".
- `RESTRICT` anche sulle chiavi facoltative: conserva lo storico. `SET NULL` cambierebbe in silenzio il significato di un ordine (da correttivo a preventivo) quando si cancella un guasto.
- `data_completamento` ed `esito` si compilano a lavoro finito, come `data_chiusura` del guasto; `data_pianificata` si può decidere dopo la creazione.
**Alternative scartate:** `SET NULL` su `guasto_id` e `tecnico_id`; una colonna `tipo` correttiva/preventiva (si ricava da `guasto_id`); `reparto_id` nell'ordine (si ricava dal macchinario).
**Errori e correzioni:** nel `CHECK` mancava `'annullato'` (senza, un ordine non si sarebbe potuto annullare) e una riga aveva `=` al posto dei due punti dopo il nome dell'attributo; entrambi corretti prima di lanciare `create_all`.
**Limite noto:** il database controlla le colonne una per una, non le combinazioni. Accetta, per esempio, un ordine `completato` senza `data_completamento`, un ordine `assegnato` senza tecnico o un macchinario diverso da quello del guasto. Sono regole dello strato servizi, da progettare.

**Prossimo passo:** da decidere tra le regole di coerenza dei servizi e la prima API FastAPI.

## 2026-10-31 – Prima app FastAPI

**Decisione:** `app/main.py` crea l'applicazione con `FastAPI(title="Maintena")` ed espone una sola rotta, `GET /`, che restituisce `{"applicazione": "Maintena", "stato": "attiva"}`. FastAPI è installato con `pip install "fastapi[standard]"` (include Uvicorn e Pydantic) e si avvia in sviluppo con `fastapi dev app/main.py`; la documentazione interattiva è su `/docs`.
**Motivo:**
- Ho iniziato con una rotta minima che non usa il database: così controllo che l'installazione funzioni e capisco come vanno richiesta, funzione e risposta JSON, prima di aggiungere sessione e schemi.
- FastAPI restituisce JSON e genera da solo la documentazione `/docs`, utile per provare le rotte senza un client.
**Alternative scartate:** Flask (già noto, ma senza validazione e documentazione automatiche); aggiungere subito `GET /reparti` (richiede la sessione del database e uno schema, due concetti nuovi in un passo solo).

**Prossimo passo:** `GET /reparti`, che legge i reparti dal database.

## 2026-10-31 – Prima rotta sui dati: GET /reparti

**Decisione:** `GET /reparti` restituisce l'elenco dei reparti. La sessione del database si ottiene con `get_db` (in `app/database.py`, un generatore con `yield` che chiude la sessione nel `finally`), iniettata nella rotta con `Depends(get_db)`. La forma della risposta è uno schema Pydantic, `RepartoLettura` (in `app/schemas.py`, con `from_attributes=True`), indicato in `response_model=list[RepartoLettura]`.
**Motivo:**
- Una sessione per richiesta, chiusa sempre (anche in caso di errore), evita connessioni lasciate aperte e sessioni condivise tra richieste.
- `Depends` toglie dalla rotta il codice di apertura e chiusura, e rende la sessione sostituibile nei test.
- Modello SQLAlchemy e schema Pydantic restano separati: il primo descrive la tabella, il secondo i dati che escono dall'API, così la risposta non espone per forza tutte le colonne.
- Lo schema deve avere gli stessi campi facoltativi del modello (`descrizione` può essere vuota), altrimenti la validazione della risposta fallisce.
**Alternative scartate:** una sessione globale unica; aprire e chiudere la sessione a mano in ogni rotta (ripetizione e rischio di dimenticare `close`); restituire direttamente gli oggetti SQLAlchemy senza schema.
**Limite noto:** per ora la rotta esegue la query da sola; quando nasceranno repository e servizi la query si sposterà nello strato repository. Con la tabella vuota la risposta è `[]`.

**Prossimo passo:** `POST /reparti`, per creare reparti e provare la lettura con dati veri.

## 2026-11-04 – Creazione di reparti: POST /reparti

**Decisione:** `POST /reparti` crea un reparto. I dati in ingresso sono descritti da uno schema Pydantic separato, `RepartoCreazione` (`nome: str`, `descrizione: str | None = None`), diverso da `RepartoLettura`, che descrive la risposta. La rotta ha `status_code=201` e `response_model=RepartoLettura`. Crea l'oggetto `Reparto`, poi `db.add`, `db.commit` e `db.refresh`, e lo restituisce.
**Motivo:**
- Schema di ingresso e di uscita separati: il client non deve mandare l'`id`, che assegna il database, mentre nella risposta l'`id` serve.
- `descrizione: str | None = None`: il tipo dichiara che il valore può essere assente o `null`, e il predefinito la rende facoltativa. `str = None` dichiarerebbe un tipo falso e rifiuterebbe un `null` esplicito con un errore 422.
- `201 Created` e non `200`: la richiesta ha creato una risorsa.
- `db.add` mette l'oggetto in sessione, `db.commit` scrive nel database, `db.refresh` rilegge la riga per avere i valori assegnati dal database (l'`id`).
- `response_model=RepartoLettura` filtra la risposta ai soli campi dello schema; senza di esso (o con lo schema sbagliato) la risposta non ha l'`id`.
**Alternative scartate:** riusare `RepartoLettura` anche in ingresso (obbligherebbe a mandare l'`id`); rispondere 200; restituire solo un messaggio di conferma senza il reparto creato.
**Errori e correzioni:** `descrizione: str = None` (tipo falso); `response_model` iniziale sbagliato (risposta senza `id`); `git add /app` fallito perché il percorso era assoluto (`git add app` funziona): tutti corretti.
**Limiti noti:** un nome già esistente fa fallire l'`INSERT` sul vincolo `UNIQUE` e la rotta risponde 500 (`IntegrityError` non gestito); l'`id` della riga fallita viene comunque consumato, perché le sequenze di PostgreSQL non tornano indietro. Un nome vuoto (`""`) è accettato: validazione in fase 2. La rotta scrive ancora direttamente nel database, senza servizi né repository.

**Prossimo passo:** rispondere 409 Conflict quando il nome del reparto esiste già.

## 2026-11-04 – Nome reparto duplicato: 409 Conflict

**Decisione:** in `POST /reparti` il `db.commit()` è dentro un `try`; se solleva `IntegrityError` (vincolo `UNIQUE` su `nome`) la rotta fa `db.rollback()` e solleva `HTTPException(status_code=409, detail="Esiste già un reparto con questo nome")`. `db.add` resta fuori dal `try`: non parla col database, l'errore nasce al `commit`.
**Motivo:**
- 409 Conflict dice che la richiesta è valida ma in conflitto con lo stato dei dati; 500 indicherebbe un guasto del server, mentre qui la causa è la richiesta.
- Dopo un errore la transazione è fallita: il `rollback` riporta la sessione in uno stato utilizzabile.
- `HTTPException` interrompe la funzione e FastAPI la trasforma nella risposta con il codice e il messaggio scelti.
**Alternative scartate:** controllare prima con una `SELECT` se il nome esiste (due richieste simultanee possono passare entrambe il controllo e una fallisce comunque sul `UNIQUE`: il vincolo del database serve comunque); lasciare il 500.
**Limiti noti:** `IntegrityError` copre qualunque vincolo violato, non solo il `UNIQUE`: va bene finché `reparto` ha solo quello; per tabelle con chiavi esterne servirà distinguere. L'`INSERT` fallito consuma comunque un id. Il 409 non è ancora documentato in Swagger (parametro `responses=`): rinviato alla fase 2. La rotta scrive ancora direttamente nel database, senza servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-04 – Lettura di un reparto: GET /reparti/{reparto_id}

**Decisione:** `GET /reparti/{reparto_id}` restituisce un solo reparto. L'id è un parametro di percorso tipizzato (`reparto_id: int`); la ricerca usa `db.get(Reparto, reparto_id)`; se il risultato è `None` la rotta solleva `HTTPException(status_code=404, detail="Reparto non trovato")`. La risposta usa `response_model=RepartoLettura`.
**Motivo:**
- `db.get` cerca per chiave primaria ed è il modo diretto per leggere una riga dall'id; restituisce `None` se non esiste.
- 404 Not Found dice che la risorsa richiesta non esiste; 200 con corpo vuoto nasconderebbe l'errore a chi usa l'API.
- Il tipo `int` fa validare l'id a FastAPI: con un valore non numerico (`/reparti/abc`) risponde da solo 422 e la funzione non parte.
- Lo schema di uscita è lo stesso della lista, così le due letture hanno la stessa forma.
**Alternative scartate:** `select(Reparto).where(Reparto.id == reparto_id)` con `scalar_one_or_none()` (più lungo per una ricerca per chiave); restituire `None` o 200 con corpo vuoto.
**Verifica:** id esistente → 200; id inesistente → 404 (gli id possono avere buchi: la sequenza di PostgreSQL non torna indietro dopo un `INSERT` fallito); id non numerico → 422 (visibile con una richiesta diretta; l'interfaccia `/docs` blocca prima l'invio).
**Limite noto:** la query sta ancora nella rotta; quando nasceranno repository e servizi si sposterà nello strato repository.

**Prossimo passo:** da decidere.

## 2026-11-04 – Creazione di un macchinario: POST /macchinari

**Decisione:** `POST /macchinari` crea un macchinario. I dati in ingresso sono descritti da `MacchinarioCreazione` (`matricola`, `nome`, `reparto_id`; `modello` e `descrizione` facoltativi; `stato` con predefinito `"attivo"`), la risposta da `MacchinarioLettura` (gli stessi campi più `id`). In entrambi gli schemi `stato` è un `Literal["attivo", "fermo", "dismesso"]`. La rotta risponde 201 e, in ordine: controlla con `db.get(Reparto, dati.reparto_id)` che il reparto esista (altrimenti 404 "Reparto non trovato"); crea `Macchinario(**dati.model_dump())`; fa `db.commit()` dentro un `try` (su `IntegrityError`: `rollback` e 409 "Esiste già un macchinario con questa matricola"); infine `db.refresh` e restituisce l'oggetto.
**Motivo:**
- `Literal` fa rifiutare a Pydantic uno stato fuori elenco con 422, prima che la richiesta arrivi al database; il `CHECK` del database resta come seconda barriera.
- Il reparto si controlla prima dell'`INSERT`: una chiave esterna violata darebbe un `IntegrityError` uguale a quello della matricola doppia, e il 409 avrebbe un messaggio falso. Con il controllo, il reparto inesistente ha il suo 404 e l'`IntegrityError` che resta è quello della matricola.
- 404 per il reparto: la risorsa a cui la richiesta si riferisce non esiste.
- `dati.model_dump()` trasforma lo schema in dizionario e `**` lo passa come argomenti con nome, senza ricopiare i campi uno a uno; funziona finché schema e modello usano gli stessi nomi.
**Alternative scartate:** affidarsi alla sola chiave esterna del database (non permette di distinguere la causa dell'errore).
**Verifica (da `/docs`):** dati validi → 201 (id 1); matricola già esistente → 409; `reparto_id` 10 → 404; stato "rotto" → 422 (`literal_error`).
**Errori e correzioni:** `reparto_id: str` invece di `int` in `MacchinarioLettura` (con Pydantic v2 avrebbe dato un 500 al momento della risposta); 500 invece di 404 per il reparto inesistente; `db.refresh()` senza argomento.
**Limiti noti / da fare:**
- Il controllo del reparto e l'`INSERT` sono due operazioni separate, non atomiche. Se tra le due il reparto venisse cancellato, la chiave esterna darebbe un `IntegrityError` e il messaggio 409 sarebbe sbagliato. I dati non si rovinano (il database rifiuta comunque l'`INSERT`); sbaglia solo il messaggio. Oggi non esiste una rotta per cancellare i reparti e la chiave esterna è `RESTRICT`, quindi il caso non si può provocare. Risolto il 2026-11-04 leggendo il codice SQLSTATE dell'errore (voce successiva).
- `matricola` e `descrizione` vuote (`""`) sono accettate: Swagger invia `descrizione` come `""` e nel database finisce una stringa vuota invece di `NULL` (stesso caso del nome vuoto dei reparti): validazione in fase 2.
- L'elenco degli stati è scritto in tre punti (due schemi e il `CHECK`): se cambia, vanno aggiornati tutti.
- Il 404 e il 409 non sono ancora documentati in Swagger (`responses=`): fase 2.
- La rotta scrive ancora direttamente nel database, senza servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-04 – Distinzione 404/409 con il codice SQLSTATE

**Decisione:** in `POST /macchinari`, nell'`except IntegrityError as e`, dopo il `rollback` la rotta legge `codice = e.orig.sqlstate`. Se il codice è `"23503"` (violazione di chiave esterna) risponde 404 "Reparto non trovato"; altrimenti 409 "Esiste già un macchinario con questa matricola". Il controllo iniziale con `db.get` resta per il caso normale.
**Motivo:**
- `IntegrityError` copre qualunque vincolo violato, ma PostgreSQL indica quale con un codice SQLSTATE standard: `23505` per `UNIQUE`, `23503` per chiave esterna.
- Controllo e `INSERT` sono due operazioni separate: se il reparto sparisse tra le due, il solo `db.get` non basterebbe e il 409 avrebbe un messaggio falso. Leggendo il vincolo realmente violato, la risposta è corretta anche in quel caso.
- Con il driver psycopg 3 l'attributo è `sqlstate`; con psycopg2 sarebbe `pgcode`.
**Alternative scartate:** togliere il `db.get` (nel caso normale si tenterebbe un `INSERT` destinato a fallire); un solo `except` con 409 (messaggio falso quando la causa è il reparto); confrontare il testo del messaggio d'errore (dipende dalla lingua e dalla versione del database).
**Verifica:** togliendo temporaneamente le righe del `db.get`, `reparto_id` 10 → 404 dall'`except`; con le righe ripristinate, matricola già esistente → 409.
**Limiti noti:** qualunque altro `IntegrityError` (`NOT NULL` `23502`, `CHECK` `23514`) finirebbe nel 409 con il messaggio della matricola; oggi la validazione Pydantic li blocca prima. La rotta scrive ancora direttamente nel database, senza servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-04 – Elenco dei macchinari con filtro facoltativo: GET /macchinari

**Decisione:** `GET /macchinari` restituisce l'elenco dei macchinari. Un filtro facoltativo `reparto_id`, passato come parametro di query (`/macchinari?reparto_id=1`), restringe l'elenco ai macchinari di quel reparto. La funzione è `elenca_macchinari(reparto_id: int | None = None, db: Session = Depends(get_db))` con `response_model=list[MacchinarioLettura]`. La query si costruisce a pezzi: `query = select(Macchinario)`; solo se `reparto_id is not None` si aggiunge `query = query.where(Macchinario.reparto_id == reparto_id)`; poi `return db.scalars(query).all()`.
**Motivo:**
- Il filtro è un parametro di **query** e non di percorso: il percorso (`/reparti/{reparto_id}`) identifica una risorsa precisa, la query restringe un elenco e può mancare.
- `int | None = None` dice che il parametro è facoltativo e che, se manca, vale `None`; il tipo dichiarato ammette il valore predefinito.
- `select(...)` descrive la query ma non la esegue, e `.where(...)` ne restituisce una nuova: così il filtro si aggiunge solo quando serve e l'esecuzione resta una sola, in `db.scalars(...)`.
- Se il filtro non trova niente rispondo 200 con `[]`, non 404: l'elenco esiste, è solo vuoto. Il 404 serve quando manca una risorsa precisa.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** senza filtro 3 macchinari (id 1 e 4 nel reparto 1, id 6 nel reparto 3); `reparto_id=1` → 2 macchinari; `reparto_id=10` → `[]`; `reparto_id=abc` → 422 (`loc: query`). Il primo tentativo non dimostrava il filtro, perché tutti i macchinari erano nel reparto 1 e il risultato sarebbe stato identico anche con un filtro che non filtra; il test è stato rifatto aggiungendo un macchinario nel reparto 3.
**Errori e correzioni:** `select(reparto_id)` invece di `select(Macchinario)` (si seleziona la classe del modello, non il valore del filtro); `int = None` invece di `int | None = None`.
**Limiti noti:**
- Un `reparto_id` inesistente non dà 404 ma `[]`: la rotta non controlla che il reparto esista.
- L'elenco è completo, senza paginazione.
- La query sta ancora nella rotta; quando nasceranno repository e servizi si sposterà nello strato repository.

**Prossimo passo:** da decidere.

## 2026-11-07 – Docstring alle rotte e lettura di un macchinario: GET /macchinari/{macchinario_id}

**Decisione:** (1) il modulo `app/main.py` e ogni rotta hanno un docstring; nelle rotte che possono rispondere con un errore il docstring elenca i codici (404, 409). (2) `GET /macchinari/{macchinario_id}` restituisce un macchinario per id: `db.get(Macchinario, macchinario_id)`; se non esiste risponde 404 "Macchinario non trovato". Risposta con `response_model=MacchinarioLettura`.
**Motivo:**
- Il docstring spiega cosa fa la rotta e quali errori può dare; non cambia il comportamento.
- Per leggere una risorsa precisa l'id va nel percorso (`/macchinari/{macchinario_id}`); `db.get` cerca per chiave primaria. Un id che non esiste è un 404, non un elenco vuoto.
- Il nome tra graffe nel percorso deve coincidere con il nome del parametro della funzione: FastAPI li collega per nome. Se differiscono, il parametro della funzione diventa un parametro di query obbligatorio e la richiesta risponde 422.
- A `Depends` si passa la funzione (`Depends(get_db)`), non il suo risultato: FastAPI la chiama a ogni richiesta.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** id esistente → 200; id 200 (inesistente) → 404 "Macchinario non trovato".
**Errori e correzioni:** nome nel percorso `{macchinari_id}` diverso dal parametro `macchinario_id`; `Depends(get_db())` con le parentesi.
**Limiti noti:** il 404 compare in Swagger come "Undocumented": si documenta con `responses=` in fase 2. La lettura sta ancora nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-07 – Segnalazione di un guasto: POST /guasti

**Decisione:** `POST /guasti` crea un guasto su un macchinario esistente e risponde 201 con `GuastoLettura`. Schema d'ingresso `GuastoCreazione` (`macchinario_id`, `descrizione`, `priorita`, `segnalato_da`); `stato` (`aperto`) e `data_segnalazione` non vengono dal client: li scrive il database. Se il macchinario non esiste risponde 404 "Macchinario non trovato".
**Motivo:**
- Due schemi, come per reparti e macchinari: uno d'ingresso (senza `id`, `stato`, date automatiche) e uno di lettura (con tutti i campi, `from_attributes=True`). Entrambi sono oggetti di trasferimento dati, separati dal modello SQLAlchemy.
- `priorita` è obbligatoria nello schema perché la colonna non ha un valore predefinito.
- Il macchinario si controlla prima con `db.get` (messaggio chiaro, nessun `INSERT` inutile); l'`except IntegrityError` con SQLSTATE `23503` copre il caso in cui il macchinario sparisca tra il controllo e il `commit`, come in `POST /macchinari`.
- Ogni altro `IntegrityError` viene rilanciato con `raise`: senza, la funzione restituirebbe un guasto mai salvato.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** dati validi → 201 con `stato` "aperto", `data_segnalazione` valorizzata e `data_chiusura` null; `macchinario_id` 99 → 404; `priorita` "lorenzo" → 500.
**Errori e correzioni:** schema d'ingresso sbagliato nella firma (`MacchinarioCreazione`); `macchinario_id` mancante in `GuastoLettura`; `db.refresh()` senza argomento; `except` che non rilanciava gli errori diversi da 23503.
**Limiti noti:**
- Una priorità non valida dà 500 invece di 422: il `CHECK` del database scatta e l'errore viene rilanciato. Da risolvere in fase 2 con `Literal["bassa", "media", "alta", "critica"]` nello schema.
- `descrizione` e `segnalato_da` accettano la stringa vuota (fase 2).
- Controllo e scrittura sono nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-07 – Elenco dei guasti: GET /guasti

**Decisione:** `GET /guasti` restituisce l'elenco dei guasti, con filtro facoltativo `?macchinario_id=`. Risposta 200 con `list[GuastoLettura]`; senza filtro tutti i guasti, con filtro solo quelli del macchinario indicato.
**Motivo:**
- Faccio come in `GET /macchinari`: il parametro facoltativo è `int | None = None`, la query si costruisce a pezzi (`query = query.where(...)`) e si esegue una volta sola alla fine.
- Il filtro si applica con `is not None`, non con un controllo di verità: così anche un valore come 0 sarebbe un filtro valido.
- Un macchinario senza guasti (o inesistente) dà `[]` con 200, non 404: un elenco vuoto è una risposta valida, il 404 lo riservo alla singola risorsa che non esiste.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** senza filtro tutti i guasti; `macchinario_id=1` solo i guasti di quel macchinario; `macchinario_id=99` lista vuota.
**Errori e correzioni:** percorso `/macchinari` al posto di `/guasti` (rotta duplicata); condizione `is None` invertita; `.all` senza parentesi; docstring con la frase invertita.
**Note:** gli id dei guasti non sono consecutivi (manca il 2): probabile effetto della sequenza di PostgreSQL, che non torna indietro dopo un `INSERT` fallito (ipotesi, non verificata). Non è un errore.
**Limiti noti:** nessun ordinamento né paginazione; la query sta ancora nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-07 – Creazione di un tecnico: POST /tecnici

**Decisione:** `POST /tecnici` crea un tecnico e risponde 201 con `TecnicoLettura`. Schema d'ingresso `TecnicoCreazione` (`codice_dipendente`, `nome`, `cognome`, `specializzazione` facoltativa); `attivo` non viene dal client: lo scrive il database (`true`). Se il codice dipendente esiste già risponde 409 "Esiste già un tecnico con questo codice".
**Motivo:**
- Il codice dipendente ha un vincolo `UNIQUE` nel database: è lui la garanzia, quindi la rotta non fa un controllo preventivo ma intercetta l'`IntegrityError` al `commit`.
- Nell'`except` il `rollback` va per primo (rende di nuovo utilizzabile la sessione); poi il codice SQLSTATE `23505` (`UNIQUE`) diventa 409 e ogni altro errore viene rilanciato con `raise`, come in `POST /guasti`.
- `attivo` non sta nello schema d'ingresso perché nel modello ha `server_default="true"`; sta nello schema di lettura (`bool`), riletto da `db.refresh`.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** dati validi → 201 con `attivo` true; codice già esistente → 409; `specializzazione` fuori elenco o stringa vuota → 500; `specializzazione` omessa → 201 con `null`.
**Errori e correzioni:** `id = int` al posto di `id: int`; `from_attributes` mancante; `attivo` nello schema d'ingresso e poi dichiarato `str` invece di `bool`; codice doppio non gestito (500); nell'`except`, `23514` al posto di `23505` e `rollback` dopo l'`if`.
**Limiti noti:**
- Una `specializzazione` non valida dà 500 invece di 422: il `CHECK` del database scatta e l'errore viene rilanciato. La stringa vuota non è `null` e viola lo stesso `CHECK`. Da risolvere in fase 2 con `Literal["meccanica", "elettrica", "idraulica", "elettronica"] | None = None` nello schema.
- `nome`, `cognome` e `codice_dipendente` accettano la stringa vuota (fase 2).
- Controllo e scrittura sono nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Elenco dei tecnici: GET /tecnici

**Decisione:** `GET /tecnici` restituisce i tecnici (`list[TecnicoLettura]`) con un filtro facoltativo `?attivo=true|false`. Senza parametro risponde con **tutti** i tecnici, anche quelli disattivati.
**Motivo:**
- `attivo: bool | None = None` rende il parametro di query facoltativo con tre stati: assente (nessun filtro), `true`, `false`. Il filtro si aggiunge con `is not None` e non con `if attivo:`, perché con `if attivo:` il valore `false` verrebbe ignorato.
- `Tecnico.attivo == attivo` costruisce un'espressione SQL (`WHERE tecnico.attivo = :attivo`), non un booleano: la colonna sta a sinistra. Stessa struttura di `GET /macchinari` e `GET /guasti`.
- Il default "tutti" è una scelta provvisoria: i tecnici disattivati (soft delete) restano visibili finché non serve altro.
**Alternative scartate:** mostrare di default solo i tecnici attivi (scartata per ora).
**Verifica (da `/docs`):** senza filtro 3 tecnici; `attivo=true` gli stessi 3; `attivo=false` lista vuota (nessun tecnico disattivato, quindi il ramo `false` è provato solo sul caso vuoto).
**Limiti noti:** nessun ordinamento (come le altre liste) né paginazione; la query sta ancora nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Creazione di un ordine di lavoro: POST /ordini-lavoro

**Decisione:** `POST /ordini-lavoro` crea un ordine di lavoro e risponde 201 con `OrdineLavoroLettura`. Schema d'ingresso `OrdineLavoroCreazione` (`macchinario_id`, `descrizione`, `guasto_id`, `tecnico_id` e `data_pianificata` facoltativi). Se è indicato un tecnico l'ordine nasce `assegnato`, altrimenti `da_assegnare`. Se un id non esiste risponde 404 "Macchinario, guasto o tecnico non trovato".
**Motivo:**
- Nello schema d'ingresso metto solo quello che si sa quando l'ordine viene creato. `stato` è il ciclo di vita e lo controlla il server: il client non deve poter creare un ordine già completato. `data_creazione` la scrive il database (`server_default now()`). `data_completamento` ed `esito` esistono solo a lavoro finito.
- La regola dello stato sta nella rotta: un `server_default` è un valore fisso e non può dipendere da un altro campo (`tecnico_id`).
- Le chiavi esterne sono tre e il codice SQLSTATE `23503` non dice quale è scattata, quindi il messaggio 404 è generico. Le chiavi con valore `NULL` non vengono controllate: un `guasto_id` o `tecnico_id` assente non è un errore.
- Nell'`except` il `rollback` va per primo; `23503` diventa 404 e ogni altro errore viene rilanciato con `raise`.
- `OrdineLavoroLettura` ha `from_attributes=True` e i campi facoltativi del modello dichiarati `| None`, altrimenti la risposta darebbe 500.
**Alternative scartate:** controlli preventivi con `db.get` prima del `db.add` per avere messaggi 404 specifici (li ho rimandati a un passo successivo; non vanno messi dentro l'`except`, dove nel caso utile non li raggiungerei mai).
**Verifica (da `/docs`):** senza tecnico 201 `da_assegnare`; con tecnico 201 `assegnato`; `macchinario_id` inesistente → 404; `tecnico_id` inesistente → 404.
**Limiti noti:**
- Si può assegnare un tecnico con `attivo=false`.
- `data_completamento` non viene impostata da nessuna rotta: servirà una rotta di aggiornamento.
- Non c'è ancora la regola "il macchinario dell'ordine è quello del guasto".
- Un `guasto_id` inesistente e un `macchinario_id` inesistente danno lo stesso 404 generico.
- La scrittura sta nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Controlli preventivi e regola macchinario-guasto in POST /ordini-lavoro

**Decisione:** prima di scrivere l'ordine, `POST /ordini-lavoro` cerca con `db.get` le entità collegate e risponde con un messaggio specifico: 404 "Macchinario non trovato", 404 "Guasto non trovato", 404 "Tecnico non trovato". Se il guasto appartiene a un macchinario diverso da quello dell'ordine risponde 409 "Il guasto non corrisponde al macchinario".
**Motivo:**
- Il codice SQLSTATE `23503` non dice quale delle tre chiavi esterne è scattata; i controlli prima del `db.add` permettono un messaggio preciso. Nell'`except` non si può fare: il codice dopo il `raise` nel caso utile non viene mai eseguito.
- Il macchinario è obbligatorio e si cerca sempre. Guasto e tecnico sono facoltativi e si cercano solo se l'id è presente: PostgreSQL non controlla una chiave esterna con valore `NULL`.
- La regola "il guasto appartiene al macchinario dell'ordine" non è garantita dal database (le due chiavi esterne sono indipendenti): è un controllo del codice. 409 perché gli id esistono entrambi ma non sono compatibili.
- Il `try`/`except IntegrityError` con `23503` → 404 resta come ultima difesa: controllo e scrittura non sono atomici, e se tra il `db.get` e il `commit` un'altra richiesta elimina un'entità (race condition) la chiave esterna fa fallire l'INSERT. Il commento nel codice lo spiega.
**Alternative scartate:** nessuna, in questo passo non ne ho valutate.
**Verifica (da `/docs`):** macchinario inesistente → 404; tecnico inesistente → 404; macchinario 6 con guasto di un altro macchinario → 409; casi validi → 201. Guasto inesistente → 404 provato prima e dopo la modifica. Non provata la race condition.
**Errori e correzioni:** un `db.get` dentro l'`except` (irraggiungibile); commenti copiati da `POST /guasti` e falsi per questa rotta; controllo del tecnico annidato nell'`if` del guasto, quindi saltato quando `guasto_id` mancava (portato allo stesso livello).
**Limiti noti:**
- Si può assegnare un tecnico con `attivo=false`.
- La regola macchinario-guasto vale solo alla creazione; non c'è ancora una rotta di aggiornamento.
- I controlli stanno nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Elenco degli ordini di lavoro: GET /ordini-lavoro

**Decisione:** `GET /ordini-lavoro` restituisce la lista degli ordini (`list[OrdineLavoroLettura]`) e accetta il parametro facoltativo `stato`: se lo indico, ottengo solo gli ordini con quello stato, altrimenti tutti.
**Motivo:**
- Ho seguito la struttura di `GET /guasti` e `GET /tecnici`: parametro di query facoltativo `str | None = None` e `where` aggiunto solo se il parametro c'è.
- Nell'`if` controllo il parametro (`stato is not None`) e non la colonna: `OrdineLavoro.stato` è un oggetto SQLAlchemy, mai `None`, quindi la condizione sarebbe sempre vera.
- Senza parametro non applico nessun filtro e restituisco tutti gli ordini.
**Alternative scartate:** validare `stato` subito con `Literal` o `Enum`, così un valore sconosciuto darebbe 422. Lo rimando alla fase 2, come ho già fatto per la priorità del guasto e la specializzazione del tecnico.
**Errori e correzioni:**
- Avevo scritto `stato: str = None`: il tipo giusto è `str | None = None`.
- L'`if` guardava la colonna invece del parametro.
- Avevo confrontato lo stato con `("da_assegnare" or "assegnato" or ...)`: in Python l'`or` restituisce il primo valore vero, quindi il confronto era sempre con `"da_assegnare"`. Il confronto giusto è con il valore del parametro.
**Verifica (da `/docs`):** senza filtro vedo tutti gli ordini; `assegnato` mostra solo quello con il tecnico; `da_assegnare` solo quello senza tecnico; `pippo` restituisce 200 con lista vuota.
**Limiti noti:**
- `?stato=pippo` non dà errore: FastAPI vede una `str` e non conosce i valori ammessi, il `CHECK` del database vale solo in scrittura. In fase 2 con `Literal` o `Enum` diventerà 422.
- Nessun ordinamento né paginazione, come le altre liste.
- La query sta nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Cambio di stato di un ordine: PATCH /ordini-lavoro/{id}

**Decisione:** aggiungo `PATCH /ordini-lavoro/{ordine_id}` per cambiare lo stato di un ordine. Il corpo ha un solo campo, `stato`, in un nuovo schema `OrdineLavoroAggiornamentoStato`, obbligatorio: una PATCH di stato senza stato non ha senso. Se l'ordine non esiste rispondo 404 "L'ordine non esiste"; se il nuovo stato è `completato` imposto `data_completamento` con `datetime.now(timezone.utc)`.
**Motivo:**
- La data di completamento la scrive il server, non il client: non voglio che si possa mandare una data a piacere o dimenticarla. Con questa rotta `data_completamento` smette di restare sempre vuota.
- Non c'è `db.add`: l'ordine preso con `db.get` è già nella sessione, SQLAlchemy vede che cambio `ordine.stato` e al `commit` genera da solo l'`UPDATE`.
- Uno stato fuori elenco (per esempio `pippo`) viene rifiutato dal `CHECK` del database. Il `commit` fallisce con `IntegrityError` e SQLSTATE `23514`: faccio `rollback` e rispondo 422 "Stato non valido". Per qualunque altro errore di integrità rilancio con `raise`.
**Alternative scartate:** validare lo stato subito con un `Literal` nello schema, così il 422 arriverebbe prima del database. Lo rimando alla fase 2, come per la priorità del guasto, la specializzazione del tecnico e il filtro `stato` di `GET /ordini-lavoro`.
**Errori e correzioni:**
- Nella firma avevo messo la classe dello schema al posto del parametro `dati`.
- Controllavo il SQLSTATE `23503` (chiave esterna) invece di `23514` (`CHECK`).
- Avevo scritto `OrdineLavoro(stato=dati.stato)`: serviva solo la stringa `dati.stato`, perché modifico un ordine che esiste già e non ne creo uno nuovo.
**Verifica (da `/docs`):** ordine 1 → `in_corso`: 200; ordine 1 → `completato`: 200 con `data_completamento` valorizzata; stato `pippo`: 422; id 999: 404.
**Limiti noti:**
- `23514` vuol dire un `CHECK` qualsiasi: oggi l'unico di `ordine_lavoro` è quello sullo stato, quindi il messaggio è giusto, ma con un altro `CHECK` non lo sarebbe più. In fase 2 lo sostituisce un `Literal` in Pydantic.
- Non controllo le transizioni: un ordine `completato` può tornare `da_assegnare`, e `data_completamento` resta valorizzata.
- Se completo di nuovo un ordine, la data viene sovrascritta.
- La scrittura sta nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-10 – Cambio di stato di un guasto: PATCH /guasti/{id}

**Decisione:** aggiungo `PATCH /guasti/{guasto_id}` per cambiare lo stato di un guasto. Il corpo ha il solo campo `stato`, obbligatorio, in un nuovo schema `GuastoAggiornamentoStato`. Se il guasto non esiste rispondo 404 "Guasto non trovato". Se il nuovo stato è `risolto` o `annullato` cerco gli ordini del guasto che non sono né `completato` né `annullato`: se ne trovo uno rispondo 409 "Il guasto ha ordini di lavoro aperti", altrimenti imposto `data_chiusura` con `datetime.now(timezone.utc)`.
**Motivo:**
- Era la regola di coerenza che mi mancava dal passo sugli ordini: il database non sa che un guasto non va chiuso se ha ancora lavoro aperto, quindi lo controllo io prima di scrivere.
- Il controllo scatta solo in chiusura. Portare un guasto a `in_lavorazione` o `aperto` è sempre permesso.
- Uso `not_in` per tenere fuori gli ordini finiti e `.first()` perché mi basta sapere se ce n'è almeno uno, non mi serve caricarli tutti.
- Ho scelto 409 perché la richiesta è valida e il guasto esiste, ma l'operazione è in conflitto con lo stato degli ordini.
- Conto `annullato` come chiusura: un guasto annullato non deve restare con ordini aperti e ha una data di chiusura come uno risolto.
- Come per l'ordine, uno stato fuori elenco viene rifiutato dal `CHECK` del database: `rollback` e 422 "Stato non valido" per SQLSTATE `23514`, `raise` per gli altri errori.
- Ho anche scritto gli import di `main.py` tra parentesi, uno schema per riga: erano diventati troppo lunghi.
**Alternative scartate:** controllare solo `risolto` e lasciare `annullato` libero. Spostare gli import lunghi in un file a parte lo rimando a quando divido le rotte in router.
**Errori e correzioni:**
- Avevo messo `status_code=402` al posto di 422.
- Lo schema non ereditava da `BaseModel`.
- La docstring diceva che il guasto non si può aggiornare, mentre si aggiorna sempre: è vietato solo chiuderlo con ordini aperti.
- Nella condizione sugli ordini avevo confuso l'id del guasto con l'id dell'ordine: `OrdineLavoro.guasto_id` è la colonna dell'ordine che punta al guasto, `guasto_id` è il parametro della rotta.
**Verifica (da `/docs`):** guasto 1, che ha un ordine aperto, a `risolto`: 409; guasto 3 a `risolto`: 200 con `data_chiusura` valorizzata; guasto 4 a `in_lavorazione`: 200 con `data_chiusura` nulla; stato `pippo`: 422; id 999: 404.
**Limiti noti:**
- Un guasto `risolto` che torna `in_lavorazione` mantiene `data_chiusura`: non controllo le transizioni, come per gli ordini.
- Chiudere di nuovo un guasto già chiuso sovrascrive la data.
- Tra il controllo degli ordini e il `commit` un altro client potrebbe creare un ordine aperto per lo stesso guasto.
- `23514` vuol dire un `CHECK` qualsiasi: oggi il messaggio è giusto, in fase 2 lo sostituisce un `Literal` in Pydantic.
- Controllo e scrittura stanno nella rotta, senza strato servizi né repository.

**Prossimo passo:** da decidere.

## 2026-11-11 – Divisione delle rotte in router (`APIRouter`)

**Decisione:** sposto le rotte da `app/main.py` in cinque file dentro `app/routers/`: `reparti.py`, `macchinari.py`, `guasti.py`, `tecnici.py` e `ordini_lavoro.py`. Ogni file ha il suo `APIRouter(prefix=..., tags=[...])`; `main.py` resta con l'app, `GET /` e cinque `include_router`. È un refactoring puro: gli URL e le risposte sono quelli di prima. Ho fatto un solo commit per tutto, ma ho riprovato le rotte dopo ogni router che spostavo.
**Motivo:**
- In `main.py` c'erano tutte e quindici le rotte con un import lunghissimo: trovare una rotta era diventato scomodo. Ora ogni argomento ha il suo file e l'import di `main.py` si riduce ai cinque router.
- Il prefisso lo scrivo una volta sola nel router (`prefix="/reparti"`), quindi nelle rotte il percorso è `""` oppure `"/{reparto_id}"`. I `tags` raggruppano le rotte per argomento in `/docs`.
- Non ho import circolari: `main.py` importa i router, i router importano `models`, `schemas` e `database`, e nessuno importa `main.py`. Ci riesco perché `get_db` sta già in `app/database.py`.
- Il file si chiama `ordini_lavoro.py` (un nome Python non può avere il trattino), l'URL resta `/ordini-lavoro`.
**Alternative scartate:** lasciare tutto in `main.py`; fare un commit per ogni router (per un refactoring che non cambia il comportamento ne basta uno); dividere subito anche in servizi e repository. I router sono solo il primo dei quattro strati: la logica sta ancora dentro le rotte.
**Errori e correzioni:**
- Nel primo router avevo scritto `prefix="/reparto"` e l'URL cambiava.
- In alcuni file avevo lasciato `@app` al posto di `@router`.
- Avevo scritto `include_router()` senza dire quale router.
- Avevo tolto da `main.py` l'import di `Reparto`, ma `POST /macchinari` lo usava: risposta 500.
- In `ordini_lavoro.py` mancava l'import di `Tecnico`: altro 500.
- Mi era sparita `GET /`.
**Verifica:** dopo ogni router ho riprovato da `/docs` le rotte spostate, controllando che gli URL fossero gli stessi di prima.
**Limiti noti:**
- Le rotte contengono ancora query, regole e scrittura: servizi e repository non esistono.
- I nomi delle funzioni sono incoerenti (`lista_reparti` e `lista_tecnici`, ma `elenca_...` altrove).

**Prossimo passo:** da decidere.

## 2026-11-12 – Piano di test dell'API (`docs/PIANO_TEST.md`)

**Decisione:** scrivo il piano di test delle quindici rotte in `docs/PIANO_TEST.md`, nel formato a cinque sezioni che uso per i piani di test: ambiente, casi manuali, test automatici, note per il tester, tracciamento degli esiti. I casi manuali sono 60, divisi per area (`TC-A` applicazione, `TC-R` reparti, `TC-M` macchinari, `TC-T` tecnici, `TC-G` guasti, `TC-O` ordini di lavoro), ciascuno con precondizione, passi e risultato atteso con il codice HTTP reale. La sezione dei test automatici è per ora vuota: arrivano con pytest in fase 2.
**Motivo:**
- Finora ho provato ogni rotta da `/docs` mentre la scrivevo, ma le prove stavano solo nei miei appunti. Così diventano una specifica scritta, che posso rieseguire dopo ogni modifica e che userò come punto di partenza per i test automatici: ogni caso ha un codice che potrà comparire nel nome del test.
- Il piano descrive il comportamento di oggi, non quello definitivo. Dove oggi c'è un limite noto, il caso lo dice (`TC-G04`, `TC-T05`, `TC-O11`, `TC-G14`, `TC-O17`) e quando il comportamento cambia va riscritto.
- Prima di scrivere gli attesi li ho riletti sul codice delle rotte e riprovati su un database PostgreSQL di prova, con dati inventati.
**Alternative scartate:** scrivere subito solo i test con pytest, togliendo i casi manuali: i casi manuali mi servono come specifica da cui scrivere i test e, a pytest pronto, ne tengo solo un piccolo elenco di controllo veloce. Tenere i casi solo nei miei appunti.
**Cose emerse scrivendo il piano:**
- Una priorità di guasto o una specializzazione di tecnico non valide (anche la stringa vuota) producono un 500: il `CHECK` del database le rifiuta e nessuna rotta traduce l'errore.
- `GET /ordini-lavoro?stato=...` con uno stato inesistente risponde 200 con elenco vuoto.
- Un ordine che torna da `completato` a `da_assegnare` mantiene `data_completamento`, e un nuovo completamento la sovrascrive; un guasto riaperto mantiene `data_chiusura`.
- Un inserimento fallito (409 o 500) consuma comunque un numero della sequenza degli id: dopo i casi negativi gli id non sono consecutivi, ed è normale.
- Per provare `?attivo=false` bisogna modificare un tecnico direttamente nel database di test, perché non esiste una rotta per disattivarlo.
**Verifica:** attesi riletti sul codice e riprovati su una copia con dati inventati; le prove manuali su ogni rotta le ho fatte durante lo sviluppo e nella tabella degli esiti i 60 casi risultano PASS. Non ho provato i rami di errore che scattano solo se un record sparisce tra il controllo e il `commit` (race condition).
**Limiti noti:**
- Il piano non ha ancora data e ora né riferimenti ai dati per le prove già fatte: la tabella degli esiti si compila per intero dalla prossima sessione.
- Non ci sono ancora test automatici, né utenti di test (arrivano con l'autenticazione, fase 2).

**Prossimo passo:** da decidere.

## 2026-11-12 – Chiusura della fase 1

**Decisione:** chiudo la fase 1 (gestionale) con quindici rotte funzionanti, il piano di test e la documentazione pubblica. Gli strati servizi e repository, le regole sulle transizioni di stato e la validazione con `Literal` passano alla fase 2.
**Motivo:**
- Servizi e repository sono un lavoro di qualità del codice, non di funzionalità: ha più senso farli insieme ai test automatici e alla validazione in ingresso, che li useranno.
- Le transizioni di stato (un ordine `completato` che torna `da_assegnare`, un guasto riaperto che conserva `data_chiusura`) vanno prima progettate. Oggi sono limiti noti e documentati in `docs/PIANO_TEST.md` (`TC-G14`, `TC-O17`).
**Cosa ho aggiunto per chiudere:**
- `README.md`: cos'è il progetto, stato per fasi, installazione, rotte, struttura e limiti noti.
- `docs/PROGETTAZIONE.md`: requisiti, regole di business, modello dei dati, scelte con l'alternativa scartata e scelte rinviate alla fase 2.
- `requirements.txt` ridotto alle quattro dipendenze dirette (`fastapi[standard]`, `SQLAlchemy`, `psycopg[binary]`, `python-dotenv`), che prima erano un `pip freeze` di una sessantina di righe. L'ho provato in un ambiente virtuale nuovo: l'app parte e `/docs` si apre.
- `.gitattributes` con `* text=auto eol=lf`: salvando `app/schemas.py` per correggere un commento l'editor aveva trasformato le righe a capo da LF a CRLF e `git diff` segnava 228 righe cambiate invece di una. Con questo file il repository tiene sempre LF, qualunque editor si usi.
- In `app/schemas.py` il commento di sezione dei tecnici diceva `# Guasto`: ora dice `# Tecnico`.
**Alternative scartate:** impostare solo l'editor su LF o usare `core.autocrlf` (sono impostazioni locali, `.gitattributes` vale per chiunque cloni il repository); aspettare di fare servizi e repository prima di chiudere la fase (la tabella delle fasi non li colloca nella fase 1).
**Limiti noti:** quelli elencati nel README e nella sezione 8 di `docs/PROGETTAZIONE.md`; non ho ancora test automatici né autenticazione.

**Prossimo passo:** fase 2 (qualità e sicurezza): da decidere da dove cominciare.

## 2026-11-13 – Fase 2: infrastruttura dei test con pytest

**Decisione:** apro la fase 2 con i test automatici, prima di toccare la struttura del codice. Ho aggiunto pytest, un database di test separato e un primo test sul reparto (`TC-R02`).
**Motivo:** i prossimi passi (servizi e repository, validazione con `Literal`, transizioni di stato) cambiano molto codice. Con i test già pronti vedo subito se rompo qualcosa che prima funzionava.
**Cosa ho fatto:**
- Creato un database PostgreSQL vuoto, `maintena_test`, e aggiunta la variabile `TEST_DATABASE_URL`.
- `requirements-dev.txt` con `-r requirements.txt` e `pytest==9.2.0`, così `requirements.txt` resta con le sole dipendenze dell'app.
- `tests/conftest.py`: una fixture `db` che crea le tabelle prima di ogni test e le cancella dopo, e una fixture `client` che usa `TestClient` e sostituisce `get_db` con la sessione di test (`dependency_overrides`).
- `tests/test_reparti.py` con `test_TC_R02_crea_reparto`: `POST /reparti` con un nome valido risponde 201. Il codice `TC-R02` nel nome rimanda al caso in `docs/PIANO_TEST.md`.
**Errore che ho fatto:** avevo scritto `dependency_overrides[db]` invece di `dependency_overrides[get_db]`: le rotte avrebbero scritto nel database vero. Dopo il test ho controllato con pgAdmin che in `maintena` non ci fosse la riga creata.
**Alternative scartate:** SQLite in memoria (veloce, ma `CHECK`, chiavi esterne `RESTRICT` e codici SQLSTATE di PostgreSQL non si comportano allo stesso modo); un commit unico con tutti i 60 casi (preferisco un commit per risorsa).
**Limiti noti:** per ora un solo test; gli altri casi del piano sono ancora da scrivere.

**Prossimo passo:** trasformare in test automatici i casi `TC-R` dei reparti.

## 2026-11-17 – Fase 2: test automatici dei reparti

**Decisione:** trasformo in test automatici gli otto casi `TC-R01..R08` del piano di test e li tengo con lo stesso codice nel nome (`test_TC_R04_nome_doppio`), così si ritrova subito il caso in `docs/PIANO_TEST.md`.
**Motivo:** i prossimi passi cambiano molto codice (servizi e repository, validazione, transizioni di stato). Con i test dei reparti già pronti, ogni modifica si controlla con un comando.
**Cosa ho fatto:**
- `tests/test_reparti.py`: una funzione di appoggio `crea_reparto` e otto test: elenco vuoto, creazione con e senza descrizione, nome doppio (409 e un solo reparto in elenco), corpo vuoto (422), lettura per id, id inesistente (404), id non numerico (422).
- Ho tolto da `tests/conftest.py` un commento che non serviva.
**Errore che ho fatto:** lanciando `pytest` da solo ottenevo `ModuleNotFoundError: No module named 'app'`, perché pytest aggiunge al percorso solo la cartella `tests/`. Con `python -m pytest tests/test_reparti.py -v` la cartella corrente è nel percorso e i test partono (8 passed).
**Alternative scartate:** aggiungere un `pytest.ini` con `pythonpath = .` (un file in più per un problema che il comando risolve); un test per più casi insieme (se fallisce non so quale caso del piano si è rotto).
**Limiti noti:**
- I test di questi casi fotografano il comportamento di oggi: per esempio un nome reparto `""` viene accettato. Quando correggerò i limiti noti, i test andranno riscritti.
- Mancano i test degli altri gruppi (macchinari, tecnici, guasti, ordini di lavoro).
- Per provare i test serve un database `maintena_test` raggiungibile con `TEST_DATABASE_URL`.

**Prossimo passo:** test automatici dei macchinari (casi `TC-M`).

## 2026-11-20 – Fase 2: test automatici dei macchinari

**Decisione:** trasformo in test automatici i dodici casi `TC-M01..M12` del piano di test, con lo stesso criterio dei reparti: un test per caso, con il codice del caso nel nome (`test_TC_M03_matricola_duplicata`).
**Motivo:** i macchinari hanno più regole dei reparti (reparto che deve esistere, matricola unica, stato ammesso, filtro per reparto). Con i test pronti, quando farò servizi e repository vedo subito se ne rompo una.
**Cosa ho fatto:**
- `tests/test_macchinari.py`: due funzioni di appoggio, `crea_reparto` e `crea_macchinario` (restituiscono l'id), e dodici test: creazione con i soli campi obbligatori (stato "attivo" di default) e con stato indicato; matricola doppia (409 e un solo macchinario); reparto inesistente (404); stato non valido e campi mancanti (422); elenco; filtro per reparto, anche su reparto vuoto o inesistente (200 e lista vuota); filtro non numerico (422); lettura per id, id inesistente (404) e non numerico (422).
- Negli elenchi confronto le matricole dopo averle ordinate con `sorted()`, perché la rotta non ordina i risultati.
**Errori che ho fatto:**
- Ho provato a leggere un macchinario con `params={"id": ...}`: diventa `/macchinari?id=1`, che arriva alla rotta dell'elenco; la rotta ignora il parametro e risponde 200 con tutta la lista. L'id va nell'indirizzo (`f"/macchinari/{macchinario_id}"`), perché nella rotta è un parametro di percorso; `params=` si usa solo per i filtri.
- Una chiave sbagliata (`"matricole"` invece di `"matricola"`), un confronto senza `.status_code` e un testo di errore diverso da quello della rotta (`"Macchinario non trovato"`).
**Alternative scartate:** nessuna nuova rispetto ai reparti (stessi helper basati sulle rotte vere, un caso del piano per test).
**Limiti noti:**
- Anche questi test fotografano il comportamento di oggi e andranno riscritti se cambiano le regole.
- Il test del filtro su un reparto senza macchinari (`TC-M09`) non crea macchinari in altri reparti: da solo non dimostra che il filtro funzioni (lo fa `TC-M08`).
- Mancano i test degli altri gruppi (tecnici, guasti, ordini di lavoro).

**Prossimo passo:** test automatici dei tecnici (casi `TC-T`).

## 2026-11-21 – Fase 2: test automatici dei tecnici

**Decisione:** trasformo in test automatici gli otto casi `TC-T01..T08` del piano di test, un test per caso con il codice nel nome (`test_TC_T03_codice_dipendente_duplicato`).
**Motivo:** come per reparti e macchinari, quando farò servizi e repository voglio vedere con un comando se rompo qualcosa. I tecnici hanno anche due casi particolari: un limite noto da fotografare e un filtro che non si può provare solo con le rotte.
**Cosa ho fatto:**
- `tests/test_tecnici.py`: la funzione di appoggio `crea_tecnico` (manda la specializzazione solo se la indico, e restituisce il corpo della risposta) e otto test: creazione con e senza specializzazione; codice dipendente doppio (409 e un solo tecnico); campi obbligatori mancanti (422 su `nome` e `cognome`); specializzazione non valida; elenco; filtro `attivo` true/false; filtro `attivo` non booleano (422).
- Nel test del filtro serve un tecnico non attivo, ma nessuna rotta lo disattiva. Lo preparo direttamente nel database di test con la fixture `db` (`tecnico.attivo = False` e `commit`), con un commento che spiega perché.
- Per la specializzazione non valida (`"magia"` e `""`) il `TestClient` non restituisce il 500 del piano: l'`IntegrityError` che la rotta rilancia esce dentro il test. Il test controlla quindi l'eccezione con `pytest.raises(IntegrityError)` e poi che l'elenco sia ancora vuoto.
**Errori che ho fatto:**
- Confronti scritti senza `assert` (non controllavano niente), `id` usato come nome di variabile, `["T1"] == "T1"` (lista contro stringa, sempre falso), `params` con un nome di parametro che la rotta non ha (viene ignorato e arriva un 200 con tutto l'elenco).
- Il secondo caso della specializzazione non valida l'avevo copiato dal primo, e il test restava verde anche senza provare metà del piano.
**Alternative scartate:** aggiungere una rotta per disattivare un tecnico solo per poter scrivere il test (non è un requisito del gestionale); cambiare `conftest.py` per far restituire il 500 al client, con `raise_server_exceptions=False` (non l'ho provato; il caso sparirà in 2c e non voglio toccare la configurazione condivisa per un test destinato a cambiare).
**Limiti noti:**
- Il test della specializzazione non valida fotografa il comportamento di oggi (eccezione dal `CHECK` del database) e andrà riscritto quando la specializzazione diventerà un `Literal` nello schema: allora il risultato sarà un 422.
- Non esiste una rotta per disattivare un tecnico: il caso `attivo=false` si prova solo scrivendo nel database dal test.
- Mancano i test degli altri gruppi (guasti, ordini di lavoro).

**Prossimo passo:** test automatici dei guasti (casi `TC-G`).

## 2026-11-25 – Fase 2: test automatici dei guasti

**Decisione:** trasformo in test automatici i casi `TC-G01..G09` e `TC-G12..G14` del piano di test, un test per caso con il codice nel nome (`test_TC_G06_filtro_per_macchinario`). `TC-G10` e `TC-G11` li rimando ai test degli ordini di lavoro.
**Motivo:** i guasti sono la risorsa con più regole dopo i macchinari (macchinario che deve esistere, stato che parte da "aperto", `data_chiusura` che si valorizza alla chiusura). Con i test pronti vedo con un comando se rompo qualcosa quando farò servizi e repository. G10 e G11 provano la chiusura bloccata da un ordine aperto: per scriverli serve creare un ordine di lavoro, e conviene farlo quando scrivo `test_ordini_lavoro.py`, con un suo helper.
**Cosa ho fatto:**
- `tests/test_guasti.py`: tre funzioni di appoggio (`crea_reparto`, `crea_macchinario`, `crea_guasto`, quest'ultima restituisce il dizionario della risposta) e dodici test: creazione (201, stato "aperto", `data_segnalazione` valorizzata, `data_chiusura` `None`); macchinario inesistente (404); `priorita` mancante (422); priorità non valida; elenco; filtro per macchinario, anche senza guasti, inesistente o non numerico; passaggio in lavorazione; chiusura senza ordini con `data_chiusura` valorizzata; stato non valido e corpo vuoto (422); guasto inesistente (404); riapertura di un guasto chiuso.
- Nel test della priorità non valida (G04) il `TestClient` non restituisce il 500 del piano: l'`IntegrityError` che la rotta rilancia esce dentro il test, come per la specializzazione dei tecnici. Uso `pytest.raises(IntegrityError)` e poi un `GET` con il filtro, che deve restituire `[]`: nessun guasto è stato creato.
- In G12 provo due richieste: lo stato "boh" (422 "Stato non valido", che arriva dal `CHECK` del database tradotto dalla rotta, e lo stato in elenco resta "aperto") e il corpo vuoto `{}` (422 di Pydantic, con `loc` `["body", "stato"]`).
**Errori che ho fatto:**
- Importato `IntegrityError` da `sqlalchemy.orm` invece che da `sqlalchemy.exc`.
- Dimenticata la `f` davanti agli indirizzi con `{id}`: la rotta riceve il testo `{guasto['id']}` e risponde 422 sul parametro di percorso.
- Confronti senza `assert`, `status` al posto di `status_code`, una virgola mancante in un dizionario e un `return` mancante nell'helper.
- Il filtro dell'elenco con `matricola` al posto di `macchinario_id`: la rotta ignora i parametri che non conosce e restituisce tutto.
**Alternative scartate:** scrivere G10 e G11 adesso con un ordine creato a mano nel test (duplicherei l'helper che servirà per gli ordini); un solo test per più casi (se fallisce non so quale caso del piano si è rotto).
**Limiti noti:**
- G04 fotografa il comportamento di oggi (eccezione dal `CHECK`) e andrà riscritto quando la priorità diventerà un `Literal` nello schema: allora sarà un 422.
- G14 fotografa l'assenza di controlli sulle transizioni: un guasto riaperto mantiene `data_chiusura`. Il test cambierà quando farò le transizioni di stato.
- G12 prova lo stato non valido solo attraverso il `CHECK` del database, perché `stato` nello schema è una `str` libera.
- Mancano `TC-G10`, `TC-G11` e i test degli ordini di lavoro.

**Prossimo passo:** test automatici degli ordini di lavoro (casi `TC-O`), insieme a `TC-G10` e `TC-G11`.

## 2026-11-28 – Fase 2: test automatici degli ordini di lavoro

**Decisione:** trasformo in test automatici i casi `TC-O01..O17` e, finalmente, anche `TC-G10` e `TC-G11`, che avevo rimandato dai guasti. Tutto in `tests/test_ordini_lavoro.py`, un test per caso con il codice nel nome.
**Motivo:** G10 e G11 provano la chiusura di un guasto con ordini collegati, quindi servono un ordine e l'helper che lo crea. Scriverli qui insieme agli altri ordini mi evita di duplicare l'helper.
**Cosa ho fatto:**
- Cinque funzioni di appoggio: `crea_reparto`, `crea_macchinario`, `crea_guasto`, `crea_tecnico` (vuole il codice dipendente, obbligatorio) e `crea_ordine_lavoro(client, macchinario_id, **altri)`, che restituisce il dizionario dell'ordine. Con `**altri` passo `tecnico_id` o `guasto_id` solo nei test che li richiedono.
- Creazione (O01-O08): ordine senza tecnico ("da_assegnare", i campi facoltativi a `None`), con tecnico ("assegnato"), con guasto e data pianificata; macchinario, guasto e tecnico inesistenti (404); guasto di un altro macchinario (409, e poi l'elenco resta vuoto); descrizione mancante e data non valida (422).
- Elenco e filtro (O09-O11): elenco, filtro per stato, e stato non valido che dà 200 con elenco vuoto.
- Cambio di stato (O12-O17): "in_corso", "completato" (con `data_completamento` valorizzata), "annullato" (senza data), stato non valido (422 "Stato non valido" dal `CHECK`), ordine inesistente (404 "L'ordine non esiste") e un ordine completato che torna "in_corso".
- G10 prova con un ciclo `for` sia "risolto" sia "annullato": con un ordine aperto la risposta deve essere la stessa, 409, e il guasto resta "aperto" senza `data_chiusura`. G11 porta prima l'ordine a "completato" e poi chiude il guasto: 200 con `data_chiusura` valorizzata.
- Esito: 19 passed con `python -m pytest tests/test_ordini_lavoro.py -v`.
**Errori che ho fatto:**
- `crea_tecnico` chiamato senza il codice obbligatorio, e `crea_macchinario` usato al posto di `crea_tecnico`.
- Argomento `reparto_id` dimenticato.
- Una variabile usata prima di definirla (`NameError`).
- Una lista indicizzata con una chiave (`stati["stato"]`).
- Il `detail` copiato da un altro file di test.
**Alternative scartate:** lasciare G10 e G11 solo manuali (resterebbe scoperta la regola che blocca la chiusura); creare l'ordine a mano dentro ogni test dei guasti (stesso codice ripetuto).
**Limiti noti:**
- O11 e O15 fotografano gli stati non validi di oggi (200 con elenco vuoto e 422 dal `CHECK`): andranno riscritti con i `Literal`, in 2c.
- O17 fotografa l'assenza di controlli sulle transizioni e si ribalterà in 2d.
- Nella `PATCH`, se un ordine torna da "completato" a "in_corso", `data_completamento` resta valorizzata. O17 non lo controlla: va affrontato in 2d.
- Quando aggiungerò l'autenticazione a token (2e) dovrò aggiornare gli helper e `conftest.py`.

**Prossimo passo:** chiudere la fase 2a e passare agli strati servizi e repository (2b), con questi test come rete di sicurezza. Il README lo aggiorno alla chiusura della fase 2.
