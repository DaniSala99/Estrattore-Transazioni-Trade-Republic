# Estrattore Transazioni Trade Republic

Script Python per l'estrazione automatica delle transazioni dai file PDF degli estratti conto di Trade Republic e la loro conversione in formato CSV strutturato.

## 📋 Descrizione

Questo strumento automatizza l'estrazione e l'analisi delle transazioni dagli estratti conto PDF di Trade Republic, convertendoli in file CSV facilmente analizzabili. Lo script include funzionalità avanzate di validazione matematica per garantire la coerenza dei saldi e supporta una modalità debug dettagliata per il troubleshooting.

### Caratteristiche principali

- **Estrazione intelligente**: Parsing robusto delle transazioni con supporto per formati complessi
- **Validazione automatica**: Verifica matematica della coerenza dei saldi tra transazioni consecutive
- **Correzione automatica**: Ricalcolo dei movimenti per transazioni di tipo "Commercio" basato sulla differenza di saldo
- **Categorizzazione**: Distinzione automatica tra entrate e uscite in base al tipo di transazione
- **Modalità debug**: Log dettagliati per diagnosticare problemi di parsing
- **Gestione errori**: Generazione del CSV anche in presenza di anomalie per analisi successive

## 🚀 Installazione

### Prerequisiti

- Python 3.7 o superiore
- pip (gestore pacchetti Python)

### Dipendenze

Installa le dipendenze necessarie:

```bash
pip install PyPDF2
```

### Download

Clona la repository:

```bash
git clone https://github.com/tuousername/estrattore-trade-republic.git
cd estrattore-trade-republic
```

Oppure scarica direttamente lo script `estrattore_debug.py`.

## 💻 Utilizzo

### Uso base

Lo script può essere utilizzato in due modalità:

#### 1. Con percorsi hardcoded (modifica nel codice)

Modifica le variabili `PDF_INPUT` e `CSV_OUTPUT` nel file:

```python
PDF_INPUT = 'percorso/del/tuo/Account_statement.pdf'
CSV_OUTPUT = 'percorso/output/trade.csv'
```

Poi esegui:

```bash
python estrattore_debug.py
```

#### 2. Con argomenti da riga di comando

```bash
python estrattore_debug.py input.pdf output.csv
```

### Esempio

```bash
python estrattore_debug.py Account_statement.pdf transazioni_trade.csv
```

### Output

Lo script genererà un file CSV con le seguenti colonne:

- **Data**: Data della transazione (formato: `gg mmm aaaa`)
- **Tipo**: Tipo di transazione (Trasferimento, Commercio, Pagamento degli interessi, ecc.)
- **Descrizione**: Descrizione della transazione (prime 4 parole)
- **In entrata**: Importo in entrata (se applicabile)
- **In uscita**: Importo in uscita (se applicabile)
- **Saldo**: Saldo del conto dopo la transazione

## 🔧 Configurazione

### Modalità Debug

La modalità debug è attiva per impostazione predefinita. Per disattivarla, modifica la variabile nel codice:

```python
DEBUG = False  # Disattiva i log di debug
```

### Tipi di transazione supportati

Lo script riconosce automaticamente i seguenti tipi di transazione:

- Trasferimento (Incoming/Outgoing)
- Transazione con carta
- Pagamento degli interessi
- Commissione
- Commercio (compravendita titoli)
- Premio
- Imposte

## 📊 Validazione e correzione

### Sistema di validazione

Lo script include un sistema di validazione a tre livelli:

1. **Validazione durante l'estrazione**: Verifica della presenza di tutti gli importi necessari
2. **Correzione automatica**: Per transazioni di tipo "Commercio", ricalcola i movimenti basandosi sulla differenza di saldo effettiva
3. **Validazione finale**: Verifica matematica rigorosa della coerenza di tutti i saldi

### Gestione degli errori

Se vengono rilevate incongruenze:
- Gli errori vengono stampati a console con dettagli specifici
- Il CSV viene comunque generato per consentire un'analisi manuale
- Ogni errore include il numero di riga, la data e i calcoli attesi vs effettivi

## 🐛 Troubleshooting

### Problema: "Nessuna transazione trovata"

- Verifica che il PDF sia un estratto conto Trade Republic valido
- Controlla che il PDF non sia protetto da password
- Assicurati che il PDF contenga testo estraibile (non solo immagini)

### Problema: Importi mancanti o errati

- Attiva la modalità debug (`DEBUG = True`)
- Analizza i log per identificare dove il parsing fallisce
- Verifica la presenza di caratteri speciali o formati non standard

### Problema: Errori di validazione matematica

- Gli errori di validazione vengono stampati con dettagli specifici
- Il CSV viene comunque generato per analisi manuale
- Controlla le transazioni indicate negli errori nel PDF originale

## 📝 Note tecniche

### Algoritmo di estrazione importi

Lo script utilizza un algoritmo "da destra a sinistra" per estrarre gli importi:
- L'ultimo importo trovato è sempre il saldo
- Il penultimo importo (se presente) è il movimento

### Gestione del formato valuta

Supporta il formato italiano/europeo:
- Formato input: `1.234,56 €` (punto per le migliaia, virgola per i decimali)
- Formato output CSV: `1234.56` (formato decimale standard)

### Limitazioni note

- Descrizioni troncate alle prime 4 parole per compatibilità CSV
- Richiede che il PDF sia in formato testo estraibile
- Ottimizzato per estratti conto Trade Republic in lingua italiana

## 🤝 Contribuire

I contributi sono benvenuti! Per favore:

1. Fai un fork del progetto
2. Crea un branch per la tua feature (`git checkout -b feature/NuovaFunzionalita`)
3. Commit le tue modifiche (`git commit -m 'Aggiunge NuovaFunzionalita'`)
4. Push al branch (`git push origin feature/NuovaFunzionalita`)
5. Apri una Pull Request

## 📄 Licenza

Questo progetto è distribuito sotto licenza MIT. Vedi il file `LICENSE` per maggiori dettagli.

## ⚠️ Disclaimer

Questo strumento è fornito "così com'è", senza garanzie di alcun tipo. L'autore non si assume responsabilità per eventuali errori nell'estrazione o nell'elaborazione dei dati finanziari. Si consiglia sempre di verificare manualmente i dati estratti confrontandoli con gli estratti originali.

## 📧 Contatti

Per domande, suggerimenti o segnalazioni di bug, apri una issue su GitHub.

---

**Nota**: Questo script è stato sviluppato per uso personale e non è affiliato con Trade Republic Bank GmbH.
