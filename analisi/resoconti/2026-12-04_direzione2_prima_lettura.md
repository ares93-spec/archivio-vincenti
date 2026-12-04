# Direzione 2, prima lettura (4/12/2026)

Lettura intermedia prevista dalla sezione 4 del README. Il verdetto resta all'8/1/2027 (che però, vedi sotto, non potrà
avere 100 eventi). Script: [`analisi/direzione2/prima_lettura.py`](../direzione2/prima_lettura.py); risultati completi:
[`risultati_prima_lettura.txt`](../direzione2/risultati_prima_lettura.txt); misure evento per evento:
[`misure_prima_lettura.csv`](../direzione2/misure_prima_lettura.csv). Tutti i numeri qui sotto vengono da
quell'esecuzione.

## In breve

- **41 eventi** con almeno 20 sedute di dati Cboe successive (40 con la catena a t). **Sotto i 100 richiesti**: la
  prima lettura formale non si fa, il verdetto slitta.
- **La raccolta Cboe è ferma dal 19/11/2026**: ogni titolo risponde `403 Forbidden`. L'ultima seduta salvata è il
  18/11. I 66 eventi dal 22/10 in poi non avranno mai le 20 sedute: quei giorni non si recuperano.
- A titolo descrittivo, le differenze picco − controllo vanno nella direzione dell'ipotesi per M2 e M3, non per M1,
  ma nessuna è vicina alla significatività (p a due code fra 0,30 e 0,95) e M1 e M2 cambiano segno fra le due metà.

## 1. Conteggio (punto 3 del compito: meno di 100 eventi)

| Voce | Valore |
|---|---|
| Sedute con file Cboe | 29, dal 9/10 al 18/11/2026 |
| Giorni feriali senza file Cboe | 11 (dal 19/11 al 3/12; il 26/11 la borsa era chiusa) |
| Eventi totali nell'archivio (titolo nel picco, assente dal picco nei 35 giorni precedenti) | 107 (101 con catena Cboe) |
| **Eventi con la seduta t+20 nell'archivio** | **41** (40 con catena), tutti fra il 9/10 e il 21/10 |
| di cui il 9/10, primo giorno, senza alcuna storia a ritroso | 4 |
| di cui con 35 giorni di storia completa (t dal 13/11) | 0 |
| Eventi per seduta, media escluso il 9/10 | 3,68 |
| Eventi per seduta, sedute con storia completa (13-18/11, solo 4 sedute) | 1,50 |
| Eventi per seduta dal 3/11 (almeno 25 giorni di storia) | 2,75 |

Il ritmo di 3,68 è gonfiato: fino al 13/11 la storia a ritroso è più corta di 35 giorni, quindi titoli già in picco a
settembre contano come nuovi. Due giorni pesano molto: il 12/10 (12 eventi, lunedì: le menzioni "di 24 ore prima"
sono quelle della domenica) e il 5/11 (18 eventi: quel giorno ApeWisdom ha contato 8.366 menzioni contro 1.650 del
giorno prima).

Il picco ricalcolato dai file ApeWisdom coincide con il gruppo `picco` registrato dalla Cboe in tutte le 29 sedute.

### Data stimata per arrivare a 100

Mancano 59 eventi. Con il buco della Cboe nessun evento nuovo può maturare finché la raccolta non riparte.

| Se la Cboe riparte il | ritmo 1,50/seduta | ritmo 2,75/seduta | ritmo 3,68/seduta (sovrastima) |
|---|---|---|---|
| lunedì 7/12/2026 | 4/3/2027 | 5/2/2027 | 29/1/2027 |
| lunedì 4/1/2027 | 31/3/2027 | 4/3/2027 | 25/2/2027 |

(data in cui il centesimo evento ha 20 sedute; calendario NYSE con Natale, Capodanno, MLK, Presidents Day e Venerdì
santo). In ogni caso **l'8/1/2027 non ci saranno 100 eventi**: con la ripresa a breve, la data realistica è
**febbraio-marzo 2027**.

## 2. Numeri descrittivi (non sono la lettura formale)

Il test non era dovuto (meno di 100 eventi), ma lo script lo esegue già come scritto nella sezione 3; i numeri si
riportano solo come direzione, su 40 eventi in 8 giorni e 113 controlli degli stessi giorni.
Differenza = media sugli eventi di (evento − media dei controlli dello stesso giorno); permutazione con 10.000
rimescolamenti delle etichette dentro lo stesso giorno.

| Misura | Eventi | Controlli | Media eventi | Media controlli | Differenza | p (2 code) | Segno atteso |
|---|---|---|---|---|---|---|---|
| M1 (movimento realizzato / implicito, t→t+5) | 39 | 105 | 0,815 | 0,793 | +0,009 | 0,95 | negativo: **no** |
| M2 IV al denaro, t→t+5 (punti) | 40 | 113 | +4,30 | +4,30 | −0,50 | 0,80 | negativo: sì |
| M2 IV al denaro, t→t+20 (punti) | 40 | 112 | +5,13 | +7,51 | −1,17 | 0,88 | negativo: sì |
| M3 rendimento t→t+5 | 40 | 113 | −3,63% | −2,36% | −0,69% | 0,66 | negativo: sì |
| M3 rendimento t→t+20 | 40 | 113 | −13,24% | −10,28% | −4,19% | 0,30 | negativo: sì |

Due metà per data (prima fino al 13/10, 20 eventi; seconda dal 14/10, 21 eventi):

| Misura | Prima metà | Seconda metà | Stesso segno? |
|---|---|---|---|
| M1 | +0,196 | −0,170 | no |
| M2 t+5 | +0,75 | −1,76 | no |
| M2 t+20 | +3,16 | −5,50 | no |
| M3 t+5 | −0,04% | −1,35% | sì (la prima quasi zero) |
| M3 t+20 | −5,26% | −3,13% | sì |

Senza i 4 eventi del 9/10 (nessuna storia a ritroso) il quadro non cambia: M3 a 20 sedute −5,34%, p 0,20.

Note per leggere i numeri:
- Nel periodo 9/10-18/11 sia gli eventi sia i controlli hanno perso in media circa il 10% in 20 sedute e l'IV è salita
  di 4-8 punti: conta solo la differenza, non il livello.
- M2 non mostra "opzioni care che si sgonfiano": l'IV degli eventi sale, solo un po' meno di quella dei controlli.
- **Utili**: la divisione con e senza gli eventi a meno di 7 giorni dagli utili non è stata fatta. Non era dovuta (meno
  di 100 eventi) e dalla rete della sessione la fonte gratuita provata (calendario utili di Nasdaq) è bloccata; si farà
  con il workflow "Analisi una tantum" alla lettura formale.

## 3. Scelte di dettaglio e una correzione dichiarata

Le scelte che il README non specifica sono scritte in testa allo script e committate prima di calcolare le misure
(commit "Direzione 2: script della prima lettura..."): picco ricalcolato da ApeWisdom solo nei giorni feriali, prezzo di
chiusura ufficiale, scadenza per M1 = prima con almeno 5 giorni, scadenza per M2 = prima fra 20 e 50 giorni a ogni data,
p a due code come principale.

Dopo la prima esecuzione ho corretto due cose, entrambe dichiarate nello script:
1. la statistica confrontava la media di tutti gli eventi con quella di tutti i controlli, senza appaiare i giorni;
   il README chiede il confronto con i controlli **dello stesso giorno**, e con giorni sbilanciati (12 eventi il 12/10)
   la vecchia versione mescola l'effetto del giorno. La vecchia statistica resta stampata accanto ("diff aggr"): non
   cambia nessuna conclusione (stessi segni tranne M2 a 5 sedute, +0,007 contro −0,50; tutte le p sopra 0,29);
2. il taglio delle due metà cadeva al primo giorno oltre la metà (27 contro 14 eventi); ora cade al giorno più vicino
   alla metà (20 contro 21).

Verifica a mano su un evento (MH, 9/10): chiusure 13,37 → 14,20 (t+5) → 10,86 (t+20), cioè +6,21% e −18,77%; IV della
scadenza 20/11 da 54,2% a 73,3% a t+5 (+19,1 punti); M1 assente perché lo straddle a t non aveva prezzo. Coincide con
il file delle misure.

## 4. Problemi della raccolta trovati oggi (da sistemare, non toccati in questa sessione)

1. **Cboe**: dal 19/11 tutte le richieste rispondono `403 Forbidden` (l'indirizzo ora rimanda a `cdn-api.cboe.com`).
   Con 2 tentativi e 90 secondi di attesa per ognuno dei 260 titoli, la fase Cboe dura circa 41 minuti.
2. **Giri dei giorni feriali annullati**: per questo il job supera il limite di 45 minuti e viene annullato durante
   Polymarket. Dal 19/11 i giorni feriali salvano solo ApeWisdom e `stato/`: **Hyperliquid manca in tutti i giorni
   feriali dal 19/11** (ultimo file il 29/11, sabato) e **STATO.md è fermo al 30/11** e mostra ancora tutto verde per la
   Cboe ("saltata: borsa chiusa").
3. **Polymarket**: le classifiche rispondono `410 Gone` già dai primi di novembre; l'ultimo file delle classifiche e del
   pannello è del 1/11/2026.
4. **ApeWisdom**: mancano i file del 23/11 e del 30/11.

Correggere il raccoglitore cambia l'automazione, quindi va deciso dal proprietario: qui non è stato modificato nulla.
