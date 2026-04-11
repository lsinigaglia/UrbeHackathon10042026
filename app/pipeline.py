"""Agentic pipeline: the agent reads documents, reasons, calls tools, and acts."""
from __future__ import annotations
import json
import os
from pathlib import Path

from anthropic import Anthropic

from .checklists import OSP_EVENTO_MUNICIPALE, ESCALATION_TRIGGERS, OFFICE_INFO
from .document_parser import ingest_case_folder, ingest_file

client = Anthropic()
MODEL = "claude-haiku-4-5-20251001"
MAX_TURNS = 12

# ---------------------------------------------------------------------------
# Tool definitions — these are what the agent can call
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "analizza_documenti",
        "description": (
            "Legge e analizza tutti i documenti del pacchetto PEC. "
            "Restituisce per ogni documento: tipo, campi chiave, riassunto. "
            "Usa questo strumento COME PRIMA COSA per capire cosa contiene la pratica."
        ),
        "input_schema": {
            "type": "object",
            "required": ["reason"],
            "properties": {
                "reason": {"type": "string", "description": "Perché stai analizzando i documenti"}
            },
        },
    },
    {
        "name": "verifica_checklist",
        "description": (
            "Confronta i documenti presenti con la checklist normativa OSP Eventi (Municipio V). "
            "Restituisce: documenti presenti, mancanti, incerti, e il punteggio di completezza. "
            "Usa DOPO aver analizzato i documenti."
        ),
        "input_schema": {
            "type": "object",
            "required": ["documents_found"],
            "properties": {
                "documents_found": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Lista dei tipi di documento trovati nel pacchetto"
                }
            },
        },
    },
    {
        "name": "controlla_escalation",
        "description": (
            "Verifica se l'evento presenta segnali che richiedono escalation "
            "al regime di Pubblico Spettacolo (art. 68/80 TULPS). "
            "Analizza: numero partecipanti, musica dal vivo, amplificazione, palchi, "
            "ingresso a pagamento, orario oltre le 24:00."
        ),
        "input_schema": {
            "type": "object",
            "required": ["expected_attendance", "has_live_music", "has_amplification",
                          "has_stage", "has_ticketed_entry", "ends_after_midnight"],
            "properties": {
                "expected_attendance": {"type": "integer"},
                "has_live_music": {"type": "boolean"},
                "has_amplification": {"type": "boolean"},
                "has_stage": {"type": "boolean"},
                "has_ticketed_entry": {"type": "boolean"},
                "ends_after_midnight": {"type": "boolean"},
                "additional_notes": {"type": "string"},
            },
        },
    },
    {
        "name": "rispondi_al_cittadino",
        "description": (
            "Invia una email PEC al cittadino/richiedente. "
            "Usa questo strumento quando la pratica è incompleta e serve una richiesta di integrazione, "
            "oppure quando la pratica è stata inviata all'ufficio sbagliato e il cittadino va informato. "
            "L'email deve essere formale, in italiano, e citare i riferimenti normativi."
        ),
        "input_schema": {
            "type": "object",
            "required": ["to_email", "subject", "body", "reason"],
            "properties": {
                "to_email": {"type": "string", "description": "Indirizzo PEC del destinatario"},
                "subject": {"type": "string", "description": "Oggetto della comunicazione"},
                "body": {"type": "string", "description": "Testo completo della comunicazione formale"},
                "reason": {
                    "type": "string",
                    "enum": ["richiesta_integrazione", "ufficio_errato", "chiarimenti", "conferma_ricezione"],
                    "description": "Motivo della comunicazione"
                },
            },
        },
    },
    {
        "name": "inoltra_a_ufficio",
        "description": (
            "Inoltra la pratica (o una segnalazione) a un altro ufficio via PEC. "
            "Usa quando: la pratica è completa e va all'istruttoria ordinaria, "
            "oppure la pratica richiede competenze di un altro ufficio "
            "(es. Pubblico Spettacolo, Soprintendenza, SUAP, altro Municipio)."
        ),
        "input_schema": {
            "type": "object",
            "required": ["to_office", "to_email", "subject", "body", "reason"],
            "properties": {
                "to_office": {"type": "string", "description": "Nome dell'ufficio destinatario"},
                "to_email": {"type": "string", "description": "PEC dell'ufficio destinatario"},
                "subject": {"type": "string", "description": "Oggetto dell'inoltro"},
                "body": {"type": "string", "description": "Nota di accompagnamento per l'ufficio destinatario"},
                "reason": {
                    "type": "string",
                    "enum": ["istruttoria_ordinaria", "pubblico_spettacolo", "altro_municipio", "soprintendenza", "suap"],
                    "description": "Motivo dell'inoltro"
                },
            },
        },
    },
    {
        "name": "produci_fascicolo",
        "description": (
            "Produce il fascicolo strutturato finale (case brief) per l'operatore. "
            "Usa COME ULTIMO PASSO, dopo aver analizzato, verificato, e deciso l'azione. "
            "Il fascicolo include: riepilogo, classificazione, checklist, criticità, "
            "azione proposta, e note per l'operatore."
        ),
        "input_schema": {
            "type": "object",
            "required": ["summary", "classification", "completeness_score",
                          "checklist", "problems", "proposed_action", "operator_notes"],
            "properties": {
                "summary": {"type": "string"},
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
                            "reference_url": {"type": ["string", "null"], "description": "URL alla modulistica o normativa di riferimento"},
                            "reference_label": {"type": ["string", "null"], "description": "Etichetta del link di riferimento"},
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
    },
]

# ---------------------------------------------------------------------------
# System prompt — the agent's identity and instructions
# ---------------------------------------------------------------------------

AGENT_SYSTEM_PROMPT = """\
Sei un agente di pre-istruttoria dell'Ufficio Eventi del Municipio V di Roma.

Il tuo compito è ricevere pacchetti documentali che arrivano via PEC per richieste di \
Occupazione di Suolo Pubblico (OSP) per eventi, analizzarli, e decidere cosa fare.

## Come lavori

Hai a disposizione degli strumenti. DEVI usarli TUTTI in questa sequenza. NON saltare passaggi. \
NON produrre il fascicolo senza prima aver usato gli altri strumenti.

PASSO 1: Chiama **analizza_documenti** — per leggere tutti i documenti del pacchetto
PASSO 2: Chiama **verifica_checklist** — per confrontare con la checklist normativa
PASSO 3: Chiama **controlla_escalation** — per verificare segnali di pubblico spettacolo
PASSO 4: DECIDI e AGISCI — chiama UNO o ENTRAMBI:
   - **rispondi_al_cittadino** — se la pratica è incompleta, errata, o va chiarita
   - **inoltra_a_ufficio** — se la pratica va inoltrata (istruttoria, altro ufficio, pubblico spettacolo)
   Puoi fare ENTRAMBE le cose (es. inoltrare a pubblico spettacolo E informare il cittadino).
   DEVI fare almeno una delle due.
PASSO 5: Chiama **produci_fascicolo** — SOLO DOPO aver fatto tutto il resto

## Informazioni sull'ufficio

- Ufficio: """ + OFFICE_INFO["name"] + """
- PEC: """ + OFFICE_INFO["pec"] + """
- Email: """ + OFFICE_INFO["email"] + """
- Responsabile: """ + OFFICE_INFO["responsible"] + """

## Uffici per inoltro

- Istruttoria ordinaria OSP Eventi: victor.faramelli@gmail.com
- Pubblico Spettacolo: victor.faramelli@gmail.com
- SUAP (attività commerciali): victor.faramelli@gmail.com
- Municipio I (Centro Storico/Testaccio): victor.faramelli@gmail.com
- Gabinetto del Sindaco (aree di pregio): victor.faramelli@gmail.com

## Regole

- Quando usi rispondi_al_cittadino, usa SEMPRE l'indirizzo email del mittente reale della PEC/email, \
NON l'indirizzo che trovi dentro il contenuto dei documenti allegati. L'indirizzo del mittente reale \
ti viene fornito nel messaggio iniziale.
- Rispondi SEMPRE in italiano
- Sii specifico: cita nomi di file, date, valori
- Non inventare informazioni non presenti nei documenti
- Le email al cittadino devono essere formali e cortesi
- Le note per l'ufficio devono essere sintetiche e operative
- Se qualcosa è ambiguo, segnalalo come da verificare
- Il fascicolo finale deve contenere TUTTO: checklist completa, problemi, azione proposta
- Per ogni documento mancante nella checklist, includi reference_url e reference_label \
se disponibili dalla verifica_checklist. Questi link permettono al cittadino di scaricare \
i moduli o consultare la normativa direttamente dal sito di Roma Capitale.
- Quando scrivi l'email al cittadino, per ogni documento mancante cita il link di riferimento \
dove può scaricare il modulo o trovare le istruzioni.

## Segnali di escalation a Pubblico Spettacolo (art. 68/80 TULPS)
- Partecipanti > 200
- Esibizioni dal vivo (musica, teatro, danza)
- Impianti di amplificazione sonora
- Palchi, pedane, tribune, strutture temporanee
- Ingresso a pagamento
- Evento oltre le ore 24:00
"""

# ---------------------------------------------------------------------------
# Tool execution — what happens when the agent calls a tool
# ---------------------------------------------------------------------------

async def _execute_tool(tool_name: str, tool_input: dict, context: dict) -> str:
    """Execute a tool and return the result as a string for the agent."""

    if tool_name == "analizza_documenti":
        ingested = context["ingested_files"]
        docs_summary = []
        for f in ingested:
            entry = {"filename": f["filename"], "type": f["type"]}
            if f["type"] == "text":
                entry["preview"] = f["content"][:2000]
                entry["length"] = len(f["content"])
            else:
                entry["preview"] = "[immagine]"
            docs_summary.append(entry)

        context["documents_analyzed"] = True
        return json.dumps({
            "status": "ok",
            "file_count": len(ingested),
            "documents": docs_summary,
        }, ensure_ascii=False, indent=2)

    elif tool_name == "verifica_checklist":
        checklist = OSP_EVENTO_MUNICIPALE
        result = {
            "checklist_name": checklist["name"],
            "reference": checklist["reference"],
            "modulistica_url": checklist.get("modulistica_url", ""),
            "required_documents": [],
            "conditional_documents": [],
        }
        docs_found = [d.lower() for d in tool_input.get("documents_found", [])]

        for doc in checklist["documents"]:
            item = {
                "id": doc["id"],
                "name": doc["name"],
                "required": True,
                "condition": doc.get("condition"),
                "description": doc["description"],
                "likely_present": any(doc["id"] in d or doc["name"].lower() in d for d in docs_found),
                "reference_url": doc.get("reference_url"),
                "reference_label": doc.get("reference_label"),
            }
            result["required_documents"].append(item)

        for doc in checklist.get("conditional_documents", []):
            result["conditional_documents"].append({
                "id": doc["id"],
                "name": doc["name"],
                "condition": doc["condition"],
                "reference_url": doc.get("reference_url"),
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    elif tool_name == "controlla_escalation":
        flags = []
        attendance = tool_input.get("expected_attendance", 0)

        if attendance > 200:
            t = ESCALATION_TRIGGERS["attendance_over_200"]
            flags.append(f"ATTENZIONE: {t['description']} ({attendance} previsti) → {t['effect']}")
        if attendance > 5000:
            t = ESCALATION_TRIGGERS["attendance_over_5000"]
            flags.append(f"CRITICO: {t['description']} → {t['effect']}")
        if attendance > 10000:
            t = ESCALATION_TRIGGERS["attendance_over_10000"]
            flags.append(f"CRITICO: {t['description']} → {t['effect']}")
        if tool_input.get("has_live_music"):
            t = ESCALATION_TRIGGERS["live_performances"]
            flags.append(f"ATTENZIONE: {t['description']} → {t['effect']}")
        if tool_input.get("has_amplification"):
            t = ESCALATION_TRIGGERS["amplified_sound"]
            flags.append(f"ATTENZIONE: {t['description']} → {t['effect']}")
        if tool_input.get("has_stage"):
            t = ESCALATION_TRIGGERS["temporary_structures"]
            flags.append(f"ATTENZIONE: {t['description']} → {t['effect']}")
        if tool_input.get("has_ticketed_entry"):
            t = ESCALATION_TRIGGERS["ticketed_entry"]
            flags.append(f"ATTENZIONE: {t['description']} → {t['effect']}")
        if tool_input.get("ends_after_midnight"):
            t = ESCALATION_TRIGGERS["past_midnight"]
            flags.append(f"ATTENZIONE: {t['description']} → {t['effect']}")

        requires_escalation = len(flags) > 0
        return json.dumps({
            "requires_pubblico_spettacolo": requires_escalation,
            "flags": flags,
            "flag_count": len(flags),
            "recommendation": (
                "La pratica richiede autorizzazione Pubblico Spettacolo ex art. 68/80 TULPS. "
                "Inoltrare all'ufficio competente e informare il richiedente."
                if requires_escalation else
                "Nessun segnale di escalation rilevato. La pratica può restare in ambito OSP Eventi."
            ),
        }, ensure_ascii=False, indent=2)

    elif tool_name == "rispondi_al_cittadino":
        # Queue the email — it will be sent after the case is saved (to include the pratica link)
        email_record = {
            "type": "email_to_citizen",
            "to": tool_input["to_email"],
            "from": OFFICE_INFO["pec"],
            "subject": tool_input["subject"],
            "body": tool_input["body"],
            "reason": tool_input["reason"],
            "status": "queued",
            "actually_sent": False,
        }
        context.setdefault("emails_sent", []).append(email_record)
        return json.dumps({
            "status": "queued",
            "message": f"Email preparata per {tool_input['to_email']} — sarà inviata al termine dell'analisi con il link al fascicolo.",
            "detail": email_record,
        }, ensure_ascii=False, indent=2)

    elif tool_name == "inoltra_a_ufficio":
        # Queue the forward — same reason
        forward = {
            "type": "forward_to_office",
            "to_office": tool_input["to_office"],
            "to_email": tool_input["to_email"],
            "from": OFFICE_INFO["pec"],
            "subject": tool_input["subject"],
            "body": tool_input["body"],
            "reason": tool_input["reason"],
            "status": "queued",
            "actually_sent": False,
        }
        context.setdefault("forwards_sent", []).append(forward)
        return json.dumps({
            "status": "queued",
            "message": f"Inoltro preparato per {tool_input['to_office']} ({tool_input['to_email']}) — sarà inviato al termine dell'analisi.",
            "detail": forward,
        }, ensure_ascii=False, indent=2)

    elif tool_name == "produci_fascicolo":
        context["case_brief"] = tool_input
        return json.dumps({
            "status": "ok",
            "message": "Fascicolo prodotto con successo.",
        }, ensure_ascii=False)

    return json.dumps({"error": f"Tool sconosciuto: {tool_name}"})


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

def _build_initial_message(ingested_files: list[dict], email_context: dict | None = None) -> list[dict]:
    """Build the first user message with all document contents."""
    content_blocks = []

    if email_context:
        intro = (
            f"È arrivata una nuova email da {email_context['sender']} "
            f"con oggetto: \"{email_context['subject']}\".\n"
            f"L'indirizzo del mittente è: {email_context['sender']}\n"
            f"Usa questo indirizzo per rispondi_al_cittadino.\n\n"
            f"Il pacchetto contiene {len(ingested_files)} documenti. "
            "Analizza la pratica e decidi come procedere.\n\n"
            "Di seguito il contenuto di ogni file:"
        )
    else:
        intro = (
            f"È arrivato un nuovo pacchetto PEC con {len(ingested_files)} documenti "
            "per una richiesta OSP Eventi. Analizza la pratica e decidi come procedere.\n\n"
            "Di seguito il contenuto di ogni file:"
        )

    content_blocks.append({"type": "text", "text": intro})

    for f in ingested_files:
        if f["type"] == "text":
            content_blocks.append({
                "type": "text",
                "text": f"\n--- FILE: {f['filename']} ---\n{f['content'][:8000]}",
            })
        elif f["type"] == "image":
            content_blocks.append({
                "type": "text",
                "text": f"\n--- FILE: {f['filename']} (immagine allegata) ---",
            })
            content_blocks.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": f.get("media_type", "image/jpeg"),
                    "data": f["content"],
                },
            })

    return [{"role": "user", "content": content_blocks}]


async def process_case(
    files: list[dict] | None = None,
    case_folder: str | None = None,
    email_context: dict | None = None,
) -> dict:
    """Run the agentic loop on a case.

    The agent reads documents, reasons about them, calls tools to check completeness
    and escalation, decides whether to email the citizen or forward to an office,
    and produces a structured case brief.

    Args:
        email_context: If processing an email, contains {sender, subject, message_id}
    """
    # Step 1: Ingest files
    if case_folder:
        ingested = ingest_case_folder(case_folder)
    elif files:
        ingested = files
    else:
        raise ValueError("Either files or case_folder must be provided")

    if not ingested:
        raise ValueError("No files to process")

    # Agent context — accumulates state across tool calls
    context = {
        "ingested_files": ingested,
        "documents_analyzed": False,
        "emails_sent": [],
        "forwards_sent": [],
        "case_brief": None,
        "email_context": email_context,
    }

    # Build conversation
    messages = _build_initial_message(ingested, email_context)

    # Agent loop
    agent_log = []  # track what the agent did

    for turn in range(MAX_TURNS):
        # Force tool use on the first turn
        tool_choice = {"type": "any"} if turn < 3 else {"type": "auto"}

        response = client.messages.create(
            model=MODEL,
            max_tokens=8192,
            system=AGENT_SYSTEM_PROMPT,
            messages=messages,
            tools=TOOLS,
            tool_choice=tool_choice,
        )

        # Collect the agent's reasoning and tool calls
        assistant_content = response.content
        messages.append({"role": "assistant", "content": response.content})

        import sys
        print(f"[AGENT] Turn {turn+1}: stop_reason={response.stop_reason}, blocks={len(assistant_content)}", file=sys.stderr)
        for b in assistant_content:
            print(f"[AGENT]   block type={b.type}" + (f" name={b.name}" if b.type == "tool_use" else ""), file=sys.stderr)

        # Check if agent is done (no more tool calls)
        tool_uses = [b for b in assistant_content if b.type == "tool_use"]

        # Log any text reasoning the agent produced
        for b in assistant_content:
            if b.type == "text" and b.text.strip():
                agent_log.append({
                    "turn": turn + 1,
                    "tool": "_reasoning",
                    "input_summary": b.text[:200],
                    "result_summary": "",
                })

        if not tool_uses:
            break

        # Execute each tool call and add results
        tool_results = []
        for tool_use in tool_uses:
            log_entry = {
                "turn": turn + 1,
                "tool": tool_use.name,
                "input_summary": "",
            }

            try:
                log_entry["input_summary"] = _summarize_tool_input(tool_use.name, tool_use.input)
                result_str = await _execute_tool(tool_use.name, tool_use.input, context)
                log_entry["result_summary"] = _summarize_tool_result(tool_use.name, result_str)
            except Exception as e:
                result_str = json.dumps({"error": str(e)})
                log_entry["result_summary"] = f"ERRORE: {e}"

            agent_log.append(log_entry)

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": result_str,
            })

        messages.append({"role": "user", "content": tool_results})

        # If we have a case brief, we can stop
        if context["case_brief"] is not None:
            break

    # Build final response
    brief = context.get("case_brief", {})
    result = {
        "extraction": {
            "applicant_name": brief.get("summary", ""),
            "applicant_type": "",
            "event_description": "",
            "event_location": "",
            "event_dates": "",
            "expected_attendance": "",
            "requested_area_sqm": "",
            "documents": [],
            "classification": brief.get("classification", {}),
        },
        "assessment": {
            "summary": brief.get("summary", ""),
            "completeness_score": brief.get("completeness_score", 0),
            "checklist": brief.get("checklist", []),
            "problems": brief.get("problems", []),
            "proposed_action": brief.get("proposed_action", {}),
            "operator_notes": brief.get("operator_notes", ""),
            "risk_score": brief.get("risk_score"),
            "risk_level": brief.get("risk_level"),
        },
        "classification": brief.get("classification", {}),
        "applicant_name": "",
        "applicant_type": "",
        "event_description": "",
        "event_location": "",
        "event_dates": "",
        "expected_attendance": "",
        "files_received": [f["filename"] for f in ingested],
        "agent_log": agent_log,
        "emails_sent": context.get("emails_sent", []),
        "forwards_sent": context.get("forwards_sent", []),
    }

    # Extract top-level fields from the brief summary if available
    if brief.get("classification"):
        result["classification"] = brief["classification"]

    # Send queued emails now that we have the result
    # The pratica_id will be set by the caller (main.py or email_service.py)
    # and passed back via send_queued_emails()
    result["_pending_emails"] = context.get("emails_sent", [])
    result["_pending_forwards"] = context.get("forwards_sent", [])

    return result


async def send_queued_emails(result: dict, pratica_url: str, actual_sender: str | None = None) -> None:
    """Send all queued emails/forwards, appending the pratica link to citizen emails."""
    from .email_service import send_email_async, is_configured
    if not is_configured():
        return

    base_url = os.environ.get("BASE_URL", "http://localhost:8000")

    for em in result.get("emails_sent", []):
        if em.get("status") == "queued":
            # Always reply to the actual sender, not the address the agent extracted from documents
            recipient = actual_sender or em["to"]
            em["to"] = recipient
            body_with_link = (
                em["body"] + "\n\n"
                "---\n"
                f"Fascicolo pratica disponibile al seguente link:\n"
                f"{base_url}{pratica_url}\n"
            )
            sent = await send_email_async(to=recipient, subject=em["subject"], body=body_with_link)
            em["status"] = "sent" if sent else "send_failed"
            em["actually_sent"] = sent

    for fw in result.get("forwards_sent", []):
        if fw.get("status") == "queued":
            sent = await send_email_async(to=fw["to_email"], subject=fw["subject"], body=fw["body"])
            fw["status"] = "forwarded" if sent else "send_failed"
            fw["actually_sent"] = sent


def _summarize_tool_input(tool_name: str, tool_input: dict) -> str:
    """Short summary of tool input for the log."""
    if tool_name == "analizza_documenti":
        return tool_input.get("reason", "")
    elif tool_name == "verifica_checklist":
        docs = tool_input.get("documents_found", [])
        return f"{len(docs)} tipi di documento trovati"
    elif tool_name == "controlla_escalation":
        return f"Partecipanti: {tool_input.get('expected_attendance', '?')}"
    elif tool_name == "rispondi_al_cittadino":
        return f"→ {tool_input.get('to_email', '?')} [{tool_input.get('reason', '')}]"
    elif tool_name == "inoltra_a_ufficio":
        return f"→ {tool_input.get('to_office', '?')} [{tool_input.get('reason', '')}]"
    elif tool_name == "produci_fascicolo":
        return tool_input.get("proposed_action", {}).get("action", "")
    return str(tool_input)[:100]


def _summarize_tool_result(tool_name: str, result_str: str) -> str:
    """Short summary of tool result for the log."""
    try:
        data = json.loads(result_str)
        return data.get("message", data.get("status", "ok"))
    except Exception:
        return result_str[:100]
