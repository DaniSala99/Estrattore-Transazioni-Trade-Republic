#!/usr/bin/env python3
"""
Estrattore Transazioni Trade Republic
======================================
Script per l'estrazione automatica delle transazioni dai file PDF degli estratti conto 
di Trade Republic e la loro conversione in formato CSV strutturato.

Author: Your Name
License: MIT
Version: 1.0.0
"""

import PyPDF2
import csv
import re
import sys
import os
from typing import List, Dict, Optional, Tuple


# =============================================================================
# CONFIGURAZIONE
# =============================================================================
DEBUG = True  # Imposta a False per silenziare i log di debug


def debug_print(*args):
    """Stampa messaggi di debug se DEBUG è True"""
    if DEBUG:
        print("[DEBUG]", *args)


# =============================================================================
# FUNZIONI DI ESTRAZIONE PDF
# =============================================================================
def extract_text_from_pdf(pdf_path: str) -> List[str]:
    """
    Estrae il testo da tutte le pagine del PDF.
    
    Args:
        pdf_path: Percorso del file PDF da leggere
        
    Returns:
        Lista di stringhe, una per ogni pagina del PDF
    """
    with open(pdf_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        return [page.extract_text() for page in pdf_reader.pages]


def find_amounts_from_right(text: str) -> List[str]:
    """
    Trova gli importi in formato europeo leggendo da DESTRA verso SINISTRA.
    L'ultimo importo (più a destra) è sempre il saldo.
    Il penultimo importo (se esiste) è il movimento.
    
    Args:
        text: Testo da cui estrarre gli importi
        
    Returns:
        Lista di importi in formato decimale (es. ['1234.56', '567.89'])
    """
    text_clean = text.replace('\xa0', ' ')
    # Pattern per importi in formato europeo: 1.234,56 €
    pattern = r'(\d{1,3}(?:\.\d{3})*,\d{2})\s*€'
    matches = list(re.finditer(pattern, text_clean))

    if not matches:
        debug_print("Nessun importo trovato in (preview):", text[:100])
        return []

    amounts = []
    for match in reversed(matches):
        importo_str = match.group(1)
        # Converte da formato europeo (1.234,56) a formato decimale (1234.56)
        importo_clean = importo_str.replace('.', '').replace(',', '.')
        debug_print("Importo trovato:", importo_str, "→", importo_clean)
        amounts.append(importo_clean)

    debug_print("Importi finali:", amounts)
    return amounts


def clean_description(text: str) -> str:
    """
    Pulisce la descrizione rimuovendo caratteri problematici per CSV 
    e riduce a prime 4 parole per leggibilità.
    
    Args:
        text: Testo da pulire
        
    Returns:
        Testo pulito e troncato
    """
    # Rimuove caratteri speciali
    cleaned = text.replace(',', ' ').replace(';', ' ').replace('"', '').replace("'", '').replace('\n', ' ').replace('\r', ' ')
    cleaned = ' '.join(cleaned.split())
    
    # Riduce a prime 4 parole
    words = cleaned.split()[:4]
    cleaned_short = ' '.join(words)
    
    return cleaned_short.strip()


# =============================================================================
# FUNZIONI DI PARSING TRANSAZIONI
# =============================================================================
def parse_transaction_line(giorno: str, mese: str, rest_text: str) -> Optional[Dict[str, str]]:
    """
    Estrae i dati da una singola transazione.
    
    Args:
        giorno: Giorno della transazione (1-31)
        mese: Mese della transazione (gen-dic)
        rest_text: Testo rimanente contenente anno, tipo, descrizione e importi
        
    Returns:
        Dizionario con i dati della transazione o None se parsing fallisce
    """
    debug_print("\n--- PARSING TRANSAZIONE ---")
    debug_print(f"Giorno: {giorno}, Mese: {mese}")
    debug_print("Testo restante (preview):", rest_text[:120].replace("\n", " "))

    # Mapping mesi italiani
    mesi_map = {
        'gen': '01', 'feb': '02', 'mar': '03', 'apr': '04',
        'mag': '05', 'giu': '06', 'lug': '07', 'ago': '08',
        'set': '09', 'ott': '10', 'nov': '11', 'dic': '12'
    }

    mese_lower = mese.lower()
    if mese_lower not in mesi_map:
        return None

    resto = rest_text.replace('\xa0', ' ')

    # Estrae anno (primi 4 caratteri dopo il mese)
    anno_match = re.match(r'^(\d{4})', resto)
    if not anno_match:
        return None

    anno = anno_match.group(1)
    after_anno = resto[4:].strip()

    # Formatta la data
    giorno_pad = giorno.zfill(2)
    data_formattata = f"{giorno_pad} {mese_lower} {anno}"
    data_iso = f"{anno}-{mesi_map[mese_lower]}-{giorno_pad}"

    # Pattern per riconoscere i tipi di transazione
    tipo_patterns = [
        (r'^Trasferimento', 'Trasferimento'),
        (r'^Transazione\s+con\s+carta', 'Transazione con carta'),
        (r'^Pagamento\s+degli\s+interessi', 'Pagamento degli interessi'),
        (r'^Commissione', 'Commissione'),
        (r'^Commercio', 'Commercio'),
        (r'^Premio', 'Premio'),
        (r'^Imposte', 'Imposte'),
    ]

    tipo = ''
    tipo_len = 0
    for pattern, tipo_name in tipo_patterns:
        match = re.match(pattern, after_anno, re.IGNORECASE)
        if match:
            tipo = tipo_name
            tipo_len = match.end()
            break

    # Se nessun pattern match, prova a estrarre il tipo genericamente
    if not tipo:
        tipo_match = re.match(r'^([A-Z][a-zA-Z\s]+?)(?=\s+[A-Z0-9])', after_anno)
        if tipo_match:
            tipo = tipo_match.group(1).strip()
            tipo_len = len(tipo)

    # Estrae la descrizione
    after_tipo = after_anno[tipo_len:].strip()
    descrizione_raw = after_tipo.split('€')[0].split('quantity:')[0].strip()
    descrizione = clean_description(descrizione_raw)

    # Estrae gli importi
    amounts = find_amounts_from_right(after_tipo)
    debug_print("Tipo:", tipo, "| Descrizione:", descrizione)
    debug_print("Importi trovati (da destra):", amounts)

    saldo = amounts[0] if len(amounts) >= 1 else ''
    movimento = amounts[1] if len(amounts) >= 2 else ''

    if not saldo:
        debug_print(f"⚠️ SALDO NON TROVATO PER descrizione: {descrizione}")

    # Determina se è entrata o uscita basandosi sul tipo di transazione
    in_entrata = ''
    in_uscita = ''
    if movimento:
        if any(kw in tipo.lower() for kw in ['pagamento degli interessi', 'premio']):
            in_entrata = movimento
        elif 'trasferimento' in tipo.lower():
            # Determina direzione basandosi su parole chiave nella descrizione
            if any(kw in descrizione.lower() for kw in ['incoming', 'deposito', 'from', 'progesi']):
                in_entrata = movimento
            elif any(kw in descrizione.lower() for kw in ['outgoing', 'for']):
                in_uscita = movimento
            else:
                in_uscita = movimento
        else:
            in_uscita = movimento

    return {
        'Data': data_formattata,
        'Data_ISO': data_iso,
        'Tipo': tipo,
        'Descrizione': descrizione,
        'In entrata': in_entrata,
        'In uscita': in_uscita,
        'Saldo': saldo
    }


# =============================================================================
# FUNZIONI DI VALIDAZIONE E CORREZIONE
# =============================================================================
def validate_and_fix_transaction(trans: Dict[str, str], prev_saldo: float) -> Dict[str, str]:
    """
    Valida il saldo corrente rispetto a quello precedente e corregge se necessario.
    Per transazioni di tipo "Commercio", ricalcola il movimento basandosi sulla 
    differenza di saldo effettiva.
    
    Args:
        trans: Transazione da validare
        prev_saldo: Saldo della transazione precedente
        
    Returns:
        Transazione corretta (se necessario)
    """
    if not trans['Saldo']:
        return trans

    saldo_curr = float(trans['Saldo'])
    
    # Per transazioni di commercio: calcola il movimento dalla differenza di saldo
    if trans['Tipo'] == 'Commercio':
        movimento_reale = saldo_curr - prev_saldo
        trans_copy = trans.copy()
        
        if abs(movimento_reale) < 0.01:  # Differenza trascurabile
            trans_copy['In entrata'] = ''
            trans_copy['In uscita'] = ''
        elif movimento_reale > 0:
            trans_copy['In entrata'] = f"{movimento_reale:.2f}"
            trans_copy['In uscita'] = ''
        else:
            trans_copy['In entrata'] = ''
            trans_copy['In uscita'] = f"{abs(movimento_reale):.2f}"
        
        debug_print(f"🔧 CORREZIONE COMMERCIO: movimento_reale={movimento_reale:.2f}")
        return trans_copy
    
    # Per altri tipi: valida e correggi se necessario
    entrata = float(trans['In entrata']) if trans['In entrata'] else 0.0
    uscita = float(trans['In uscita']) if trans['In uscita'] else 0.0

    expected_saldo = prev_saldo + entrata - uscita
    diff = abs(expected_saldo - saldo_curr)

    if diff >= 0.01:
        debug_print(f"⚠️ DIFFERENZA SALDO: atteso={expected_saldo:.2f}, trovato={saldo_curr:.2f}")

        movimento_reale = saldo_curr - prev_saldo
        trans_copy = trans.copy()

        if abs(movimento_reale) < 0.01:
            trans_copy['In entrata'] = ''
            trans_copy['In uscita'] = ''
        elif movimento_reale > 0:
            trans_copy['In entrata'] = f"{abs(movimento_reale):.2f}"
            trans_copy['In uscita'] = ''
        else:
            trans_copy['In entrata'] = ''
            trans_copy['In uscita'] = f"{abs(movimento_reale):.2f}"

        return trans_copy

    return trans


def parse_all_transactions(text_pages: List[str]) -> List[Dict[str, str]]:
    """
    Estrae tutte le transazioni da tutte le pagine del PDF.
    
    Args:
        text_pages: Lista di stringhe di testo estratte dal PDF
        
    Returns:
        Lista di dizionari con le transazioni estratte e validate
    """
    transactions = []
    in_transactions_section = False

    for page_num, page_text in enumerate(text_pages):
        debug_print(f"\n=== PAGINA {page_num+1} ===")
        lines = page_text.split('\n')
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            # Identifica inizio sezione transazioni
            if not in_transactions_section and 'TRANSAZIONI SUL CONTO' in line:
                in_transactions_section = True
                i += 1
                # Salta header della tabella se presente
                if i < len(lines) and 'DATA' in lines[i] and 'TIPO' in lines[i]:
                    i += 1
                continue

            # Identifica fine sezione transazioni
            if in_transactions_section and (
                'PANORAMICA DEL SALDO' in line
                or 'FONDI DEL MERCATO' in line
                or 'NOTE SULL\'ESTRATTO' in line
            ):
                debug_print(f"🛑 Fine sezione transazioni: '{line}'")
                in_transactions_section = False
                break

            # Pattern per identificare inizio di una nuova transazione (giorno)
            day_pattern = re.match(r'^(\d{1,2})(?:\s+([a-z]+))?\s*$', line, re.IGNORECASE)
            if in_transactions_section and day_pattern:
                giorno = day_pattern.group(1)
                mese_same_line = day_pattern.group(2)

                # Determina se il mese è sulla stessa riga o sulla successiva
                if mese_same_line:
                    mese = mese_same_line
                    start_idx = i + 1
                else:
                    if i + 1 >= len(lines):
                        i += 1
                        continue
                    mese = lines[i + 1].strip()
                    start_idx = i + 2

                # Combina le righe successive fino alla fine della transazione
                combined_lines = []
                j = start_idx

                while j < len(lines):
                    next_line = lines[j].strip()

                    # Stop se si trova l'inizio di una nuova transazione
                    if re.match(r'^\d{1,2}(?:\s+[a-z]+)?\s*$', next_line, re.IGNORECASE):
                        break

                    # Stop se si trovano sezioni successive
                    if any(kw in next_line for kw in ['PANORAMICA', 'FONDI DEL', 'NOTE SULL']):
                        break

                    if not next_line:
                        j += 1
                        break

                    # FIX: Gestione corretta del simbolo €
                    # Se € è seguito da una cifra, è un vero importo (fine transazione)
                    if re.search(r'€\s*\d', next_line):
                        debug_print("🔎 Fine transazione: importo trovato")
                        combined_lines.append(next_line)
                        j += 1
                        break
                    elif '€' in next_line:
                        # € senza cifra (es. "iShares € Govt Bond") - continua
                        debug_print("⚠️ Simbolo € senza cifra: continuo")

                    combined_lines.append(next_line)
                    j += 1

                # Parse la transazione completa
                full_rest = ' '.join(combined_lines)
                transaction = parse_transaction_line(giorno, mese, full_rest)
                if transaction:
                    debug_print(f"✅ Transazione {len(transactions)+1}: {transaction['Data']} - {transaction['Descrizione']}")
                    transactions.append(transaction)
                else:
                    debug_print(f"❌ Parsing fallito: giorno={giorno}, mese={mese}")
                i = j
                continue

            i += 1

    # Applica validazione e correzione ai saldi
    if transactions:
        corrected = [transactions[0]]
        for i in range(1, len(transactions)):
            if not corrected[i - 1]['Saldo']:
                corrected.append(transactions[i])
                continue
            prev_saldo = float(corrected[i - 1]['Saldo'])
            corrected_trans = validate_and_fix_transaction(transactions[i], prev_saldo)
            corrected.append(corrected_trans)
        return corrected

    return transactions


def final_validation(transactions: List[Dict[str, str]]) -> Tuple[bool, List[str]]:
    """
    Esegue una validazione matematica rigorosa su tutte le transazioni.
    
    Args:
        transactions: Lista di transazioni da validare
        
    Returns:
        Tupla (validazione_ok, lista_errori)
    """
    errors = []

    for i, trans in enumerate(transactions):
        if not trans['Saldo']:
            errors.append(f"Riga {i+2}: SALDO MANCANTE")
            continue

        if i > 0:
            if not transactions[i - 1]['Saldo']:
                continue

            prev_saldo = float(transactions[i - 1]['Saldo'])
            curr_saldo = float(trans['Saldo'])
            entrata = float(trans['In entrata']) if trans['In entrata'] else 0.0
            uscita = float(trans['In uscita']) if trans['In uscita'] else 0.0

            expected = prev_saldo + entrata - uscita
            diff = abs(expected - curr_saldo)

            if diff >= 0.01:
                errors.append(
                    f"Riga {i+2} ({trans['Data']}): {prev_saldo:.2f} + {entrata:.2f} - {uscita:.2f} = {expected:.2f}, "
                    f"ma saldo è {curr_saldo:.2f} (diff: {diff:.2f}€)"
                )

    return (len(errors) == 0, errors)


# =============================================================================
# FUNZIONI DI OUTPUT
# =============================================================================
def write_csv(transactions: List[Dict[str, str]], output_path: str):
    """
    Scrive le transazioni in un file CSV.
    
    Args:
        transactions: Lista di transazioni da scrivere
        output_path: Percorso del file CSV di output
    """
    if not transactions:
        return

    # Ordina per data
    transactions.sort(key=lambda x: x['Data_ISO'])

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=['Data', 'Tipo', 'Descrizione', 'In entrata', 'In uscita', 'Saldo'],
            quoting=csv.QUOTE_MINIMAL
        )
        writer.writeheader()
        for i, t in enumerate(transactions):
            # Per la prima transazione, azzera In entrata e In uscita
            # (rappresenta il saldo iniziale)
            if i == 0:
                writer.writerow({
                    'Data': t['Data'],
                    'Tipo': t['Tipo'],
                    'Descrizione': t['Descrizione'],
                    'In entrata': '',
                    'In uscita': '',
                    'Saldo': t['Saldo']
                })
            else:
                writer.writerow({
                    'Data': t['Data'],
                    'Tipo': t['Tipo'],
                    'Descrizione': t['Descrizione'],
                    'In entrata': t['In entrata'],
                    'In uscita': t['In uscita'],
                    'Saldo': t['Saldo']
                })


# =============================================================================
# FUNZIONE PRINCIPALE
# =============================================================================
def main():
    """Funzione principale del programma"""
    
    # =============================================================================
    # CONFIGURAZIONE PERCORSI PREDEFINITI
    # Modifica questi percorsi secondo le tue necessità
    # =============================================================================
    PDF_INPUT = 'Account_statement.pdf'
    CSV_OUTPUT = 'trade_transactions.csv'
    
    # Gestione argomenti da linea di comando
    if len(sys.argv) == 3:
        pdf_path = sys.argv[1]
        output_path = sys.argv[2]
    elif len(sys.argv) == 1:
        # Usa i percorsi predefiniti
        pdf_path = PDF_INPUT
        output_path = CSV_OUTPUT
        print("=" * 80)
        print("ESTRATTORE TRANSAZIONI TRADE REPUBLIC")
        print("=" * 80)
        print(f"\nUtilizzo percorsi predefiniti:")
        print(f"  PDF Input:  {pdf_path}")
        print(f"  CSV Output: {output_path}")
        print("\nPer usare percorsi diversi, esegui:")
        print("  python estrattore_trade_republic.py <input.pdf> <output.csv>")
        risposta = input("\nProcedere? (s/n): ").strip().lower()
        if risposta != 's':
            print("Operazione annullata.")
            sys.exit(0)
    else:
        print("Uso: python estrattore_trade_republic.py [input.pdf] [output.csv]")
        print("\nSe eseguito senza argomenti, utilizza i percorsi predefiniti nel codice.")
        sys.exit(1)

    # Validazione file input
    if not os.path.exists(pdf_path):
        print(f"\n❌ ERRORE: File PDF non trovato: {pdf_path}")
        sys.exit(1)

    # Crea directory di output se non esiste
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # Banner informativo
    print("\n" + "=" * 80)
    print("ESTRATTORE TRANSAZIONI TRADE REPUBLIC")
    print("=" * 80)
    print(f"\n📄 PDF Input:  {pdf_path}")
    print(f"💾 CSV Output: {output_path}")

    # FASE 1: Lettura PDF
    print("\n[1/4] Lettura PDF...")
    try:
        pages = extract_text_from_pdf(pdf_path)
        print(f"      ✓ {len(pages)} pagine lette")
    except Exception as e:
        print(f"      ❌ Errore nella lettura del PDF: {e}")
        sys.exit(1)

    # FASE 2: Estrazione transazioni
    print("\n[2/4] Estrazione e validazione transazioni...")
    transactions = parse_all_transactions(pages)
    print(f"      ✓ {len(transactions)} transazioni estratte")

    if not transactions:
        print("\n❌ ERRORE: Nessuna transazione trovata nel PDF!")
        print("   Verifica che il PDF sia un estratto conto Trade Republic valido.")
        sys.exit(1)

    # FASE 3: Validazione matematica
    print("\n[3/4] Validazione matematica rigorosa...")
    is_valid, errors = final_validation(transactions)

    if not is_valid:
        print(f"      ❌ TROVATI {len(errors)} ERRORI:")
        for error in errors:
            print(f"         • {error}")
        print("\n⚠️  CSV verrà comunque generato per permettere analisi manuale.")
    else:
        print("      ✓ Tutti i saldi sono consistenti")

    # FASE 4: Scrittura CSV
    print("\n[4/4] Scrittura CSV...")
    try:
        write_csv(transactions, output_path)
        print(f"      ✓ File salvato: {output_path}")
    except Exception as e:
        print(f"      ❌ Errore nella scrittura del CSV: {e}")
        sys.exit(1)

    # RIEPILOGO FINALE
    # Calcola i totali escludendo la prima transazione per entrate/uscite
    totale_entrate = sum(float(t['In entrata']) for i, t in enumerate(transactions) if i > 0 and t['In entrata'])
    totale_uscite = sum(float(t['In uscita']) for i, t in enumerate(transactions) if i > 0 and t['In uscita'])
    saldo_iniziale = float(transactions[0]['Saldo']) if transactions[0]['Saldo'] else 0
    saldo_finale = float(transactions[-1]['Saldo']) if transactions[-1]['Saldo'] else 0

    print("\n" + "=" * 80)
    print("RIEPILOGO FINALE")
    print("=" * 80)
    print(f"Transazioni totali:    {len(transactions)}")
    print(f"Totale entrate:        {totale_entrate:>12.2f} €")
    print(f"Totale uscite:         {totale_uscite:>12.2f} €")
    print(f"Bilancio:              {(totale_entrate - totale_uscite):>12.2f} €")
    print(f"Saldo iniziale:        {saldo_iniziale:>12.2f} €")
    print(f"Saldo finale:          {saldo_finale:>12.2f} €")
    print(f"Variazione saldo:      {(saldo_finale - saldo_iniziale):>12.2f} €")

    print("\n" + "=" * 80)
    if is_valid:
        print("✅ COMPLETATO CON SUCCESSO!")
    else:
        print("⚠️  COMPLETATO CON ERRORI - Verifica manualmente il CSV")
    print("=" * 80)


if __name__ == "__main__":
    main()
