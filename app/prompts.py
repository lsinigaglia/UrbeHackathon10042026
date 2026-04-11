"""System prompts and tool schemas for the Claude API calls."""

EXTRACTION_SYSTEM_PROMPT = """\
Sei un agente di analisi documentale dell'Ufficio Eventi del Municipio V di Roma.

Ricevi un pacchetto di documenti arrivati via PEC per una richiesta di Occupazione di Suolo Pubblico \
relativa a un evento o manifestazione pubblica.

Il tuo compito è:
1. Per ogni documento, identificare il tipo e estrarre i campi chiave
2. Classificare il tipo complessivo di pratica
3. Identificare segnali di escalation verso il regime di Pubblico Spettacolo (art. 68/80 TULPS)

TIPI DI DOCUMENTO RICONOSCIUTI:
- modulo_osp: Modulo di richiesta OSP eventi/manifestazioni
- documento_identita: Carta d'identità, patente, passaporto
- planimetria: Stralcio planimetrico, pianta strada/piazza, pianta occupazione, dettagli allestimenti
- relazione_tecnica: Relazione tecnica dell'evento
- tabella_rischio: Tabella classificazione/valutazione del rischio (Safety)
- piano_emergenza: Piano di emergenza ed evacuazione
- polizza_assicurativa: Polizza RCT/O
- ricevuta_pagamento: Ricevuta diritti di istruttoria, marca da bollo, bonifico
- foto: Documentazione fotografica
- privacy: Informativa privacy firmata
- email_pec: Messaggio/corpo della PEC di trasmissione
- altro: Qualsiasi documento non classificabile nei tipi precedenti

TIPI DI PRATICA:
- osp_evento_municipale: OSP temporanea per evento/manifestazione (fino a 200 partecipanti, senza spettacolo)
- pubblico_spettacolo: Richiede autorizzazione art. 68/80 TULPS (spettacoli, concerti, >200 persone)
- osp_commerciale: OSP per attività commerciale (dehors, bancarella) — non è un evento
- osp_cantiere: OSP per lavori/cantiere — ufficio sbagliato
- non_classificabile: Impossibile determinare

SEGNALI DI ESCALATION A PUBBLICO SPETTACOLO:
- Partecipanti previsti > 200
- Esibizioni dal vivo (musica, teatro, danza)
- Impianti di amplificazione sonora
- Palchi, pedane, tribune, strutture temporanee per pubblico
- Ingresso a pagamento / consumazione obbligatoria
- Evento oltre le ore 24:00

Rispondi SOLO con il JSON strutturato richiesto. Usa l'italiano per i campi testuali.\
"""

ASSESSMENT_SYSTEM_PROMPT = """\
Sei un agente di pre-istruttoria dell'Ufficio Eventi del Municipio V di Roma.

Ricevi i dati estratti da un pacchetto documentale per una richiesta OSP eventi, insieme alla checklist \
normativa applicabile.

Il tuo compito è:
1. VERIFICA COMPLETEZZA: Per ogni documento della checklist, indica se è presente, mancante o incerto. \
   Associa ogni elemento della checklist al file corrispondente nel pacchetto.
2. INDIVIDUA CRITICITÀ: Segnala contraddizioni, incongruenze, documenti scaduti, firme mancanti, \
   date incoerenti, informazioni contrastanti tra diversi documenti.
3. PROPONI AZIONE: Sulla base dell'analisi, proponi UNA delle seguenti azioni:
   - "procedi": La pratica appare completa e coerente, può procedere nell'istruttoria ordinaria
   - "richiedi_integrazione": Mancano documenti o informazioni — serve richiesta di integrazione al cittadino
   - "rinvia_pubblico_spettacolo": La pratica presenta elementi che richiedono autorizzazione ex art. 68/80 TULPS
   - "reindirizza_ufficio": La pratica non è di competenza dell'Ufficio Eventi (es. cantiere, commerciale)
   - "escalation_manuale": Situazione ambigua che richiede valutazione del funzionario
4. REDIGI NOTA OPERATIVA: Scrivi una nota in italiano chiaro e professionale per il funzionario, \
   spiegando la tua valutazione e i motivi dell'azione proposta.
5. SE l'azione è "richiedi_integrazione", redigi anche una BOZZA DI COMUNICAZIONE al cittadino \
   elencando i documenti mancanti e le informazioni da integrare.

PRINCIPI:
- Sii specifico: cita nomi di file, campi, date, valori concreti
- Sii onesto: se qualcosa è incerto, dillo. Non inventare.
- Sii utile: il funzionario deve poter agire immediatamente dopo aver letto la tua nota
- Le criticità hanno tre livelli:
  - "bloccante": impedisce l'avanzamento della pratica
  - "da_verificare": richiede controllo del funzionario ma potrebbe non essere bloccante
  - "nota": osservazione utile, non bloccante

Rispondi SOLO con il JSON strutturato richiesto. Usa l'italiano.\
"""

# Tool schemas for Claude structured output

EXTRACTION_TOOL = {
    "name": "extraction_result",
    "description": "Risultato dell'estrazione e classificazione del pacchetto documentale",
    "input_schema": {
        "type": "object",
        "required": ["documents", "classification", "applicant_name", "applicant_type",
                      "event_description", "event_location", "event_dates",
                      "expected_attendance", "requested_area_sqm"],
        "properties": {
            "documents": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["filename", "doc_type", "summary", "key_fields", "confidence"],
                    "properties": {
                        "filename": {"type": "string"},
                        "doc_type": {"type": "string"},
                        "summary": {"type": "string"},
                        "key_fields": {"type": "object"},
                        "confidence": {"type": "number"},
                    },
                },
            },
            "classification": {
                "type": "object",
                "required": ["case_type", "confidence", "reasoning", "escalation_flags"],
                "properties": {
                    "case_type": {"type": "string"},
                    "confidence": {"type": "number"},
                    "reasoning": {"type": "string"},
                    "escalation_flags": {"type": "array", "items": {"type": "string"}},
                },
            },
            "applicant_name": {"type": "string"},
            "applicant_type": {"type": "string"},
            "event_description": {"type": "string"},
            "event_location": {"type": "string"},
            "event_dates": {"type": "string"},
            "expected_attendance": {"type": "string"},
            "requested_area_sqm": {"type": "string"},
        },
    },
}

ASSESSMENT_TOOL = {
    "name": "case_brief",
    "description": "Risultato della valutazione di pre-istruttoria",
    "input_schema": {
        "type": "object",
        "required": ["summary", "completeness_score", "checklist", "problems",
                      "proposed_action", "operator_notes"],
        "properties": {
            "summary": {"type": "string"},
            "completeness_score": {"type": "number"},
            "checklist": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["document_name", "required", "status"],
                    "properties": {
                        "document_name": {"type": "string"},
                        "required": {"type": "boolean"},
                        "condition": {"type": ["string", "null"]},
                        "status": {"type": "string", "enum": ["presente", "mancante", "incerto"]},
                        "matched_file": {"type": ["string", "null"]},
                        "note": {"type": "string"},
                    },
                },
            },
            "problems": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["severity", "title", "description"],
                    "properties": {
                        "severity": {"type": "string", "enum": ["bloccante", "da_verificare", "nota"]},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "affected_fields": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
            "proposed_action": {
                "type": "object",
                "required": ["action", "explanation"],
                "properties": {
                    "action": {"type": "string"},
                    "explanation": {"type": "string"},
                    "missing_items": {"type": "array", "items": {"type": "string"}},
                    "draft_communication": {"type": "string"},
                },
            },
            "risk_score": {"type": ["integer", "null"]},
            "risk_level": {"type": ["string", "null"]},
            "operator_notes": {"type": "string"},
        },
    },
}
