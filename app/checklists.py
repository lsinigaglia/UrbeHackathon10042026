"""Hardcoded regulatory checklists for OSP Eventi — Municipio V Roma."""

# Based on actual Municipio V modulistica and Roma Capitale regulations
# Source: comune.roma.it/web/it/scheda-servizi.page?tipo=mun&municipio=mun_v&contentId=INF1340651

OSP_EVENTO_MUNICIPALE = {
    "name": "OSP Temporanea per Eventi / Manifestazioni Pubbliche",
    "office": "Ufficio Eventi Municipali — Municipio V",
    "reference": "DAC 91/2019, DAC 39/2014, Circolare Gabrielli 2017",
    "modulistica_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?tipo=mun&municipio=mun_v&contentId=INF1340651&stem=occupazione_suolo_pubblico",
    "documents": [
        {
            "id": "modulo_osp",
            "name": "Modulo richiesta OSP eventi pubbliche manifestazioni",
            "required": True,
            "condition": None,
            "description": "Compilato e firmato dal richiedente, con marca da bollo €16,00",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/modello_richiesta_OSP_eventi_pubbliche_manifestazioni.pdf",
            "reference_label": "Scarica modulo OSP eventi (PDF) — Municipio V",
        },
        {
            "id": "documento_identita",
            "name": "Copia documento di identità in corso di validità",
            "required": True,
            "condition": None,
            "description": "Del richiedente o del legale rappresentante",
            "reference_url": None,
            "reference_label": None,
        },
        {
            "id": "ricevuta_istruttoria",
            "name": "Ricevuta versamento diritti di istruttoria (€81,20)",
            "required": True,
            "condition": "Non richiesta per ONLUS o manifestazioni di volontariato",
            "description": "Bonifico bancario a Roma Capitale — IBAN: IT 69 P 02008 05117 000400017084",
            "reference_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?tipo=mun&municipio=mun_v&contentId=INF1340651&stem=occupazione_suolo_pubblico",
            "reference_label": "Info pagamento diritti istruttoria — Municipio V",
        },
        {
            "id": "planimetria_stralcio",
            "name": "Stralcio planimetrico (scala 1:50)",
            "required": True,
            "condition": None,
            "description": "Con indicazione della strada/piazza",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DAC_Delib_91_05_12_2019_Regolamento_OSP_2019.pdf",
            "reference_label": "Regolamento OSP 2019 (DAC 91/2019) — specifiche elaborati tecnici",
        },
        {
            "id": "planimetria_strada",
            "name": "Pianta della strada/piazza (scala 1:200)",
            "required": True,
            "condition": None,
            "description": "Con OSP esistenti, arredi urbani, rampe accessibilità, "
                          "percorsi tattili, marciapiedi. Su percorsi TPL: fermate bus e transitabilità",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DAC_Delib_91_05_12_2019_Regolamento_OSP_2019.pdf",
            "reference_label": "Regolamento OSP 2019 — art. 3-ter requisiti planimetrici",
        },
        {
            "id": "planimetria_occupazione",
            "name": "Pianta e prospetto dell'occupazione (scala 1:100)",
            "required": True,
            "condition": None,
            "description": "Con tipologia e forme degli allestimenti previsti",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DAC_Delib_91_05_12_2019_Regolamento_OSP_2019.pdf",
            "reference_label": "Regolamento OSP 2019 — requisiti pianta occupazione",
        },
        {
            "id": "dettagli_allestimenti",
            "name": "Particolari di dettaglio degli allestimenti (scala 1:50)",
            "required": True,
            "condition": None,
            "description": "Per strutture temporanee, palchi, gazebi, etc.",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DAC_Delib_91_05_12_2019_Regolamento_OSP_2019.pdf",
            "reference_label": "Regolamento OSP 2019 — dettagli allestimenti",
        },
        {
            "id": "foto_ambientali",
            "name": "Documentazione fotografica (3 foto ambientali + 3 di dettaglio)",
            "required": True,
            "condition": None,
            "description": "Formato minimo 18x24 cm",
            "reference_url": None,
            "reference_label": None,
        },
        {
            "id": "relazione_tecnica",
            "name": "Relazione tecnica",
            "required": True,
            "condition": None,
            "description": "Descrizione dell'evento e degli allestimenti",
            "reference_url": None,
            "reference_label": None,
        },
        {
            "id": "tabella_rischio",
            "name": "Tabella per la classificazione/valutazione del rischio (Safety)",
            "required": True,
            "condition": None,
            "description": "Compilata dall'organizzatore. Punteggio: basso <15, medio 15-25, elevato >30",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DD_1195_Allegato_G_Valutazione_Rischio_Manifestazioni_Pubbliche.pdf",
            "reference_label": "Scarica tabella valutazione rischio (PDF) — Allegato G",
        },
        {
            "id": "piano_emergenza",
            "name": "Piano di emergenza ed evacuazione",
            "required": True,
            "condition": None,
            "description": "Redatto da tecnico abilitato ex D.Lgs. 81/2008, "
                          "conforme alla Circolare Gabrielli",
            "reference_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?tipo=mun&municipio=mun_v&contentId=INF1340651&stem=occupazione_suolo_pubblico",
            "reference_label": "Scarica modelli piano emergenza (Modello 1 e 2) — Municipio V",
        },
        {
            "id": "polizza_assicurativa",
            "name": "Polizza assicurativa RCT/O",
            "required": True,
            "condition": "Per associazioni/enti/società che organizzano manifestazioni ricreative/culturali",
            "description": "Copertura danni a proprietà e beni di Roma Capitale",
            "reference_url": None,
            "reference_label": None,
        },
        {
            "id": "privacy",
            "name": "Informativa privacy firmata",
            "required": True,
            "condition": None,
            "description": "Commercio e attività produttive (SUAP)",
            "reference_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?tipo=mun&municipio=mun_v&contentId=INF1340651&stem=occupazione_suolo_pubblico",
            "reference_label": "Scarica informativa privacy (PDF) — Municipio V",
        },
        {
            "id": "marca_bollo_concessione",
            "name": "Seconda marca da bollo €16,00 (per l'atto di concessione)",
            "required": True,
            "condition": "Salvo esenzione",
            "description": "Da applicare sull'atto di concessione",
            "reference_url": None,
            "reference_label": None,
        },
    ],
    "conditional_documents": [
        {
            "id": "docs_ente",
            "name": "Documentazione ente/associazione (statuto, CF, P.IVA, dati legale rappresentante)",
            "condition": "Se il richiedente è un ente, associazione o ONLUS",
            "reference_url": None,
        },
        {
            "id": "firma_tecnico",
            "name": "Elaborati tecnici firmati da tecnico abilitato iscritto all'albo",
            "condition": "Per gli elaborati da a) a d). Minimo 3 copie (6 in Città Storica)",
            "reference_url": "https://www.comune.roma.it/web-resources/cms/documents/DAC_Delib_91_05_12_2019_Regolamento_OSP_2019.pdf",
        },
        {
            "id": "scia_alimentare",
            "name": "SCIA somministrazione alimenti e bevande",
            "condition": "Se l'evento prevede vendita/somministrazione cibo o bevande",
            "reference_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?contentId=INF30498",
        },
        {
            "id": "nulla_osta_soprintendenza",
            "name": "Nulla osta Soprintendenza",
            "condition": "Se l'area è soggetta a vincolo culturale/paesaggistico",
            "reference_url": "https://www.comune.roma.it/web/it/scheda-servizi.page?contentId=INF59788",
        },
    ],
}

# Escalation triggers from OSP evento to Pubblico Spettacolo
ESCALATION_TRIGGERS = {
    "attendance_over_200": {
        "description": "Partecipanti previsti superiori a 200",
        "effect": "Richiesta licenza art. 68 TULPS (non basta SCIA) + Commissione Comunale di Vigilanza",
        "threshold": 200,
    },
    "live_performances": {
        "description": "Esibizioni dal vivo (musica, teatro, danza) davanti a un pubblico",
        "effect": "Attiva regime art. 68 TULPS — autorizzazione pubblico spettacolo",
    },
    "amplified_sound": {
        "description": "Impianti di amplificazione sonora o luminosa",
        "effect": "Attiva regime art. 68 TULPS + certificazione conformità impianti",
    },
    "temporary_structures": {
        "description": "Palchi, pedane, tribune, strutture temporanee per il pubblico",
        "effect": "Attiva art. 80 TULPS — verifica agibilità + certificazione strutturale",
    },
    "ticketed_entry": {
        "description": "Ingresso a pagamento o consumazione obbligatoria",
        "effect": "Conferma carattere imprenditoriale — pieno regime art. 68 TULPS",
    },
    "past_midnight": {
        "description": "Evento che si protrae oltre le ore 24:00 del giorno di inizio",
        "effect": "Non è possibile usare SCIA — serve licenza piena",
    },
    "attendance_over_5000": {
        "description": "Partecipanti previsti superiori a 5.000",
        "effect": "Competenza passa a Commissione Provinciale di Vigilanza (Prefettura)",
    },
    "attendance_over_10000": {
        "description": "Partecipanti previsti superiori a 10.000",
        "effect": "Rischio automaticamente classificato come ELEVATO indipendentemente dal punteggio",
    },
}

# Risk score thresholds from Municipio V risk assessment table
RISK_THRESHOLDS = {
    "basso": {"max": 14, "label": "Basso", "color": "green"},
    "medio": {"min": 15, "max": 25, "label": "Medio", "color": "orange"},
    "elevato": {"min": 26, "label": "Elevato", "color": "red"},
}

# Submission deadlines
DEADLINES = {
    "standard": "45-60 giorni prima dell'evento",
    "vincoli_ambientali": "60-75 giorni (se serve parere ambientale/archeologico/Soprintendenza)",
    "centro_storico": "120 giorni (Centro Storico, beni culturali, eventi cittadini)",
}

# Office info
OFFICE_INFO = {
    "name": "Ufficio Eventi Municipali — Municipio Roma V",
    "address": "Via Torre Annunziata 1, Roma",
    "phone": ["06/69606862", "06/69606868", "06/69606863"],
    "email": "ufficioeventi.mun05@comune.roma.it",
    "pec": "protocollo.municipioroma05@pec.comune.roma.it",
    "responsible": "Stefania Sodano — Funzionario Incaricato di Elevata Qualificazione",
    "hours": "Martedì 09:00-12:00; Giovedì 09:00-12:00 e 14:00-16:00 (su appuntamento)",
}
