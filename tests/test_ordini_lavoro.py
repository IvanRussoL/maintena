def crea_reparto(client, nome="Pressatura"):
    risposta = client.post("/reparti", json={
        "nome": nome,
    })

    assert risposta.status_code == 201
    return risposta.json()["id"]


def crea_macchinario(client, matricola, reparto_id, nome="Pressa"):
    risposta = client.post("/macchinari", json={
        "matricola": matricola,
        "reparto_id": reparto_id,
        "nome": nome,
    })

    assert risposta.status_code == 201
    return risposta.json()["id"]


def crea_guasto(client, macchinario_id, priorita="alta"):
    risposta = client.post("/guasti", json={
        "macchinario_id": macchinario_id,
        "descrizione": "Perdita olio",
        "priorita": priorita,
        "segnalato_da": "Mario",
    })

    assert risposta.status_code == 201
    return risposta.json()["id"]


def crea_tecnico(client, codice, nome="Luca", cognome="Rossi", specializzazione=None):
    corpo = {"codice_dipendente": codice, "nome": nome, "cognome": cognome}
    if specializzazione is not None:
        corpo["specializzazione"] = specializzazione
    risposta = client.post("/tecnici", json=corpo)

    assert risposta.status_code == 201
    return risposta.json()["id"]


def crea_ordine_lavoro(client, macchinario_id, **altri):
    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "descrizione": "Cambio olio",
        **altri,
    })

    assert risposta.status_code == 201
    return risposta.json()


# POST /ordini-lavoro


def test_TC_O01_creazione_ordine_senza_tecnico(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "descrizione": "Sostituire guarnizione",
    })

    assert risposta.status_code == 201
    dati = risposta.json()
    assert dati["stato"] == "da_assegnare"
    assert dati["guasto_id"] is None
    assert dati["tecnico_id"] is None
    assert dati["data_pianificata"] is None
    assert dati["data_completamento"] is None
    assert dati["esito"] is None
    assert dati["data_creazione"] is not None


def test_TC_O02_creazione_ordine_con_tecnico(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    tecnico_id = crea_tecnico(client, "T-1")

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "tecnico_id": tecnico_id,
        "descrizione": "Cambio olio",
    })

    assert risposta.status_code == 201
    dati = risposta.json()
    assert dati["stato"] == "assegnato"
    assert dati["tecnico_id"] == tecnico_id


def test_TC_O03_creazione_ordine_con_guasto(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    guasto_id = crea_guasto(client, macchinario_id)

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "guasto_id": guasto_id,
        "descrizione": "Riparare",
        "data_pianificata": "2026-12-01T09:00:00Z",
    })

    assert risposta.status_code == 201
    dati = risposta.json()
    assert dati["macchinario_id"] == macchinario_id
    assert dati["guasto_id"] == guasto_id
    assert dati["data_pianificata"] is not None
    assert dati["stato"] == "da_assegnare"


def test_TC_O04_ordine_con_macchinario_inesistente(client):
    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": 999999,
        "descrizione": "Riparare",
    })

    assert risposta.status_code == 404
    assert risposta.json()["detail"] == "Macchinario non trovato"


def test_TC_O05_ordine_con_guasto_inesistente(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "guasto_id": 999999,
        "descrizione": "Riparare",
    })

    assert risposta.status_code == 404
    assert risposta.json()["detail"] == "Guasto non trovato"


def test_TC_O06_ordine_con_tecnico_inesistente(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "tecnico_id": 999999,
        "descrizione": "Riparare",
    })

    assert risposta.status_code == 404
    assert risposta.json()["detail"] == "Tecnico non trovato"


def test_TC_O07_guasto_di_altro_macchinario(client):
    reparto_id = crea_reparto(client)
    macchinario_A = crea_macchinario(client, "M-A", reparto_id)
    macchinario_B = crea_macchinario(client, "M-B", reparto_id)
    guasto_A = crea_guasto(client, macchinario_A)

    risposta = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_B,
        "guasto_id": guasto_A,
        "descrizione": "Ripara",
    })

    assert risposta.status_code == 409
    assert risposta.json()["detail"] == "Il guasto non corrisponde al macchinario"

    elenco = client.get("/ordini-lavoro")
    assert elenco.json() == []


def test_TC_O08_campi_non_validi_o_mancanti(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)

    risposta_A = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
    })

    assert risposta_A.status_code == 422
    assert risposta_A.json()["detail"][0]["loc"] == ["body", "descrizione"]

    risposta_B = client.post("/ordini-lavoro", json={
        "macchinario_id": macchinario_id,
        "descrizione": "Ripara",
        "data_pianificata": "ciao",
    })

    assert risposta_B.status_code == 422
    assert risposta_B.json()["detail"][0]["loc"] == ["body", "data_pianificata"]


# GET /ordini-lavoro


def test_TC_O09_elenco_ordini_di_lavoro(client):
    reparto_id = crea_reparto(client)
    macchinario_A = crea_macchinario(client, "M-A", reparto_id)
    macchinario_B = crea_macchinario(client, "M-B", reparto_id)
    ordine_lavoroA = crea_ordine_lavoro(client, macchinario_A)
    ordine_lavoroB = crea_ordine_lavoro(client, macchinario_B)

    risposta = client.get("/ordini-lavoro")

    assert risposta.status_code == 200
    ids = [o["id"] for o in risposta.json()]
    assert ordine_lavoroA["id"] in ids
    assert ordine_lavoroB["id"] in ids


def test_TC_O10_filtro_per_stato(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    tecnico_id = crea_tecnico(client, "T-1")
    crea_ordine_lavoro(client, macchinario_id) # da_assegnare
    crea_ordine_lavoro(client, macchinario_id, tecnico_id=tecnico_id) # assegnato

    risposta = client.get("/ordini-lavoro", params={"stato":"assegnato"})

    assert risposta.status_code == 200
    stati = [s["stato"] for s in risposta.json()]
    assert len(stati) == 1
    assert stati[0] == "assegnato"


def test_TC_O11_filtro_per_stato_non_valido(client):
    risposta = client.get("/ordini-lavoro", params={"stato":"boh"})

    assert risposta.status_code == 200
    assert risposta.json() == []

# PATCH /ordini-lavoro/{id}

def test_TC_O12_passaggio_ordine_in_corso(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    tecnico_id = crea_tecnico(client, "T-1")
    ordine = crea_ordine_lavoro(client, macchinario_id, tecnico_id=tecnico_id)

    risposta = client.patch(f"/ordini-lavoro/{ordine['id']}", json={
        "stato": "in_corso",
    })

    assert risposta.status_code == 200
    assert risposta.json()["stato"] == "in_corso"
    assert risposta.json()["data_completamento"] is None


def test_TC_O13_completamento(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    tecnico_id = crea_tecnico(client, "T-1")
    ordine = crea_ordine_lavoro(client, macchinario_id, tecnico_id=tecnico_id)

    risposta_inCorso = client.patch(f"/ordini-lavoro/{ordine['id']}", json={
        "stato": "in_corso",
        })

    assert risposta_inCorso.status_code == 200
    assert risposta_inCorso.json()["stato"] == "in_corso"
    assert risposta_inCorso.json()["data_completamento"] is None

    risposta = client.patch(f"/ordini-lavoro/{ordine['id']}", json={
        "stato": "completato",
    })

    assert risposta.status_code == 200
    assert risposta.json()["stato"] == "completato"
    assert risposta.json()["data_completamento"] is not None


def test_TC_O14_annullamento(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    ordine = crea_ordine_lavoro(client, macchinario_id)

    risposta = client.patch(f"/ordini-lavoro/{ordine['id']}", json={
        "stato": "annullato",
    })

    assert risposta.status_code == 200
    assert risposta.json()["stato"] == "annullato"
    assert risposta.json()["data_completamento"] is None    


def test_TC_O15_stato_non_valido(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    ordine = crea_ordine_lavoro(client, macchinario_id)

    risposta = client.patch(f"/ordini-lavoro/{ordine['id']}", json={
        "stato": "volando",
    })

    assert risposta.status_code == 422
    assert risposta.json()["detail"] == "Stato non valido"


def test_TC_O16_aggiornamento_stato_ordine_inesistente(client):
    risposta = client.patch("/ordini-lavoro/999999", json={
        "stato": "in_corso",
    })

    assert risposta.status_code == 404
    assert risposta.json()["detail"] == "L'ordine non esiste"

def test_TC_O17_transazione_stato_senza_controllo(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    ordine = crea_ordine_lavoro(client, macchinario_id)
    url = f"/ordini-lavoro/{ordine['id']}"

    completato = client.patch(url, json={
        "stato": "completato",
    })
    assert completato.status_code == 200

    indietro = client.patch(url, json={
        "stato": "in_corso",
        })
    assert indietro.status_code == 200
    assert indietro.json()["stato"] == "in_corso"


# guasti con ordini collegati (rinviati da test_guasti.py)

def test_TC_G10_chiusura_bloccata_da_ordine_aperto(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    guasto_id = crea_guasto(client, macchinario_id)
    crea_ordine_lavoro(client, macchinario_id, guasto_id=guasto_id)
    url = f"/guasti/{guasto_id}"

    for stato in ["risolto", "annullato"]:
        risposta = client.patch(url, json={"stato": stato})
        assert risposta.status_code == 409
        assert risposta.json()["detail"] == "Il guasto ha ordini di lavoro aperti"

    elenco = client.get("/guasti", params={"macchinario_id": macchinario_id}).json()
    guasto = [g for g in elenco if g["id"] == guasto_id][0]
    assert guasto["stato"] == "aperto"            
    assert guasto["data_chiusura"] is None        


def test_TC_G11_chiusura_consentita_con_ordini_chiusi(client):
    reparto_id = crea_reparto(client)
    macchinario_id = crea_macchinario(client, "M-1", reparto_id)
    guasto_id = crea_guasto(client, macchinario_id)
    ordine = crea_ordine_lavoro(client, macchinario_id, guasto_id=guasto_id)

    # porto l'ordine a "completato", come in O13
    completato = client.patch(f"/ordini-lavoro/{ordine['id']}", json={  
        "stato": "completato",                                          
    })                                                                  
    assert completato.status_code == 200                                

    risposta = client.patch(f"/guasti/{guasto_id}", json={"stato": "risolto"})

    assert risposta.status_code == 200                
    assert risposta.json()["stato"] == "risolto"      
    assert risposta.json()["data_chiusura"] is not None  