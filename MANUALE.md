# ⚽ Sport Giando — Manuale d'Uso Completo

Guida rapida e completa a tutte le funzionalità della web app **Sport Giando**.

---

## 1. Barra Superiore e Navigazione

In alto trovi tre indicatori in tempo reale:
- **📊 Storico 3 Anni**: Profondità dei dati statistici elaborati dall'algoritmo.
- **🎯 Contatore Gare / Quota Tot**: Mostra il numero di partite filtrate oppure la quota totale della schedina aperta.
- **🕒 Orario di aggiornamento**: Data e ora dell'ultimo aggiornamento dei pronostici.

Subito sotto si trovano le **3 schede principali**:
1. **🔮 Pronostici** — Elenco completo delle gare analizzate con filtri e statistiche.
2. **🎫 Schedina** — Generatore automatico A.I. e schedina personalizzata.
3. **✅ Verifica** — Storico dei risultati reali confrontati con i pronostici passati.

---

## 2. Scheda 🔮 Pronostici

### Ricerca e Filtri
- **Cerca squadra**: Digita il nome (anche parziale) di una squadra per filtrare subito le sue gare (`✕` per azzerare).
- **Campionati**: Seleziona un singolo torneo (*Serie A, Premier League, NBA*, ecc.) oppure usa i filtri rapidi:
  - **🔥 Solo Top Pick**: Partite in cui una squadra ha probabilità di vittoria **≥ 64%**.
  - **💎 Solo Quote Value**: Gare in cui la quota del bookmaker supera la quota equa calcolata dall'AI.
- **Date**: Filtra per singolo giorno (*Oggi*, *Domani*, ecc.) o mostra tutta la settimana.
- **📄 Salva PDF Risultati Filtrati**: Esporta in PDF tutte le partite attualmente visualizzate.

### Lettura della Card Partita
- **Intestazione**: Sport, campionato, badge (**🔥 TOP** / **💎 VALUE**) e orario d'inizio.
- **Risultato Esatto Previsto**: Punteggio più probabile al centro, con **Gol/Punti attesi (xG)** e **Top 3 risultati esatti**.
- **Probabilità e Quote (`1` / `X` / `2`)**:
  - **Percentuale**: Probabilità stimata dal modello matematico.
  - **Book**: Quota reale proposta dai bookmaker.
  - **AI**: Quota teorica equa (`100 / probabilità`). Quando **Book > AI**, l'esito ha valore matematico positivo.
- **Statistiche Secondarie**:
  - *Calcio*: Gol Over/Under, Gol/NoGol, Multigol consigliato, media Corner e Cartellini.
  - *Basket*: Over/Under Punti, Differenza Punti prevista, Medie Offesa e Linea Spread.
- **Pulsante `➕ Aggiungi a schedina`**: Inserisce l'esito consigliato nella tua **Mia Schedina** (diventa verde **✅ In Mia Schedina**).

---

## 3. Scheda 🎫 Schedina

La sezione offre due modalità selezionabili in alto:

### 🤖 Schedina A.I. (Automatica)
Seleziona automaticamente gli esiti più probabili in base ai filtri impostati:
- **Periodo**: `Settimana` o `Solo Oggi`.
- **Sport**: `Tutti sport`, `Solo Calcio` o `Solo Basket`.
- **Numero gare**: Da 2 a 8 partite.
- **Quota minima**: Quota minima per singolo evento (es. `Min @1.35`).
- **Tasto `X Cambia`**: Scarta una partita e la sostituisce subito con la successiva migliore (puoi ripristinare le gare escluse dal link in basso).
- **Tasto `➕ Aggiungi a Mia Schedina`**: Copia la selezione nella tua schedina personale.

### 📝 Mia Schedina (Personalizzata)
- Raccoglie tutte le partite aggiunte manualmente dai **Pronostici** o dalla **Schedina A.I.**.
- Resta salvata nella memoria del browser anche chiudendo l'app.
- Permette di rimuovere singole gare (`X Rimuovi`) o svuotare tutto (`Svuota Mia Schedina`).

### Calcolo Vincita e Condivisione
- **Puntata (€)**: Simula l'importo giocato e calcola in tempo reale **Quota Totale** e **Vincita Potenziale**.
- **📋 Copia Schedina per WhatsApp**: Copia negli appunti un riepilogo formattato pronto da incollare su WhatsApp o Telegram.

---

## 4. Scheda ✅ Verifica

- **Banner AI Calibrata**: Mostra il numero di gare storiche analizzate, i moltiplicatori casa/trasferta per campionato e il **Trend degli ultimi 7 giorni**.
- **Filtro Campionato**: Permette di analizzare l'accuratezza globale o su un singolo torneo.
- **Riepilogo Percentuali**: Percentuale storica di successo su **Esito 1X2**, **Over/Under 2.5** e **Gol/NoGol**.
- **Storico Gare**: Confronta il risultato finale reale con quello previsto (`Prev:`), indicando **✅ PRESO** o **❌ PERSO**.

---

## 5. Uso come App su Smartphone

- **iPhone (Safari)**: Tocca *Condividi* → *Aggiungi alla schermata Home*.
- **Android (Chrome)**: Tocca *Menu (⋮)* → *Aggiungi a schermata Home*.
- **Aggiornamento forzato**: Chiudi e riapri l'app (o ricarica la pagina) dopo eventuali modifiche al codice per caricare subito l'ultima versione.
