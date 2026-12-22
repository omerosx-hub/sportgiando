# Manuale d'Uso - Giando'S Predictor AI

Benvenuto su **Giando's Predictor**, l'analizzatore statistico automatizzato per il calcio europeo che combina modelli matematici (**Poisson + Dixon-Coles**), dati storici ponderati sulla forma recente, scontri diretti, stanchezza e **auto-calibrazione AI**.

---

## 1. Competizioni Coperte (20 Tornei)
L'app analizza automaticamente i prossimi 8 giorni di gare per:
* **Campionati (11):** Serie A, Serie B, Premier League, Championship, Bundesliga, 2. Bundesliga, La Liga, La Liga 2, Ligue 1, Ligue 2, Eredivisie.
* **Coppe Europee (3):** Champions League, Europa League, Conference League.
* **Coppe Nazionali (6):** Coppa Italia, FA Cup, EFL Cup, Copa del Rey, DFB-Pokal, Coupe de France.

---

## 2. Scheda "Pronostici"
In questa sezione trovi tutte le partite in programma ordinate cronologicamente.

### Barra Ricerca e Filtri Rapidi
* **Cerca squadra:** digita il nome della squadra di casa o ospite per filtrare all'istante.
* **Campionati & Coppe:** filtra per singola competizione, oppure seleziona **Solo Top Pick** (gare ad altissima affidabilita') o **Solo Quote Value** (partite con vantaggio matematico rispetto al bookmaker).
* **Classifiche:** apri in qualsiasi momento la classifica aggiornata con punti, differenza reti e forma delle ultime 5 gare (V-N-P) per ognuna delle 20 competizioni.
* **Tutte le date & Salva PDF:** filtra per singolo giorno (Oggi, Domani, ecc.) ed esporta i pronostici filtrati in un file PDF pronto da stampare o condividere.
* **Filtro Stelle (Tutte, 5 stelle, 4+ stelle, 3+ stelle, 1-2 stelle):** seleziona solo le gare con il livello di confidenza desiderato.

### Come leggere la Card della singola partita
* **Stelle di Confidenza (1 - 5):** indicano quanto e' netto il divario probabilistico tra l'esito favorito e gli altri esiti.
* **xG Attesi e Risultato Esatto:** gol attesi stimati dall'AI per ciascuna squadra e i 3 risultati esatti piu' probabili.
* **Cal. Squadre (es. x1.04/0.95):** compare quando almeno una delle due squadre ha maturato almeno 4 partite verificate; indica i moltiplicatori correttivi applicati all'attacco (gol fatti) e alla difesa (gol subiti) della singola squadra.
* **Probabilita' 1X2 e Book: X.XX (AI: Y.YY):**
  * **Book:** quota reale offerta dai bookmaker.
  * **AI:** quota equa (*fair odd*) calcolata dall'AI. Se la quota **Book** e' superiore alla quota **AI** con un margine almeno del **+4%**, la gara ottiene il badge **Value**.
* **Mercati Secondari:** probabilita' calcolate per **Over/Under 2.5**, **Gol/NoGol**, **Multigol (1-3 / 2-4)**, **Corner (Over/Under 9.5)** e **Cartellini (Over/Under 4.5)**.
* **Tasto + Mia Schedina:** aggiunge la giocata consigliata della partita direttamente nella tua schedina personalizzata.

---

## 3. Scheda "Schedina" (3 Sotto-Sezioni)

### Schedina A.I.
Genera automaticamente una multipla ottimizzata in base ai tuoi parametri:
* **Settimana / Solo Oggi:** scegli se pescare gare da tutto il palinsesto o solo da quelle odierne.
* **Puntata (EUR) & Vincita Pot.:** imposta l'importo della puntata per vedere in tempo reale la vincita potenziale.
* **Filtri Selezione:** scegli il numero di gare, il torneo (o gruppo coppe), la **Quota minima** per singola selezione, le **Stelle minime** e l'interruttore **Value: ON/OFF**.
* **Tasti Azione:** puoi rigenerare nuove combinazioni, copiare la schedina formattata per **WhatsApp**, trasferirla in **Mia Schedina** per modificarla oppure cliccare su **Archivia Schedina A.I.** per salvarla nello storico.

### Mia Schedina
Costruisci manualmente la tua multipla selezionando le partite dalla scheda *Pronostici*:
* Per ogni evento puoi cambiare il mercato (es. passare da `1 Fisso` a `Over 2.5 Gol` o `Multigol 1-3`) tramite il menu a tendina.
* Anche qui puoi calcolare la vincita potenziale, copiare per WhatsApp o salvare con **Archivia in Storico**.

### Archivio
Conserva tutte le schedine che hai archiviato sul tuo dispositivo:
* **Verifica Automatica:** non appena le partite si concludono e vengono archiviate dall'AI, l'app confronta automaticamente i risultati reali con i tuoi pronostici, segnando ogni evento e ogni schedina come **VINTA**, **PERSA** o **IN CORSO**.
* **Bilancio Personale:** in alto mostra il riepilogo complessivo tra totale giocato, totale incassato e profitto netto in Euro.

---

## 4. Scheda "Verifica" (Trasparenza e Auto-Apprendimento)
Ogni mattina l'AI scarica i risultati reali delle gare concluse e li confronta con i pronostici emessi:
* **AI Calibrata per Campionato:** mostra il totale delle gare archiviate, il trend degli ultimi 7 giorni e i moltiplicatori **Casa / Trasferta** (`xHome/Away`) di tutte le 20 competizioni. Valori inferiori a `1` indicano che l'AI ha ridotto i gol attesi per allinearsi alla media reale del torneo; valori superiori a `1` indicano un aumento.
* **Bilancio Singole & ROI:** simula una giocata singola da 1 unita' su ogni pronostico consigliato, mostrando rendimento netto in unita', in Euro e **ROI %**.
* **Filtro Campionato & Accuratezza:** permette di controllare le percentuali di successo su **Schedina Calcio**, **Esito 1X2**, **Over/Under 2.5** e **Gol/NoGol** per singolo torneo o sul totale.
