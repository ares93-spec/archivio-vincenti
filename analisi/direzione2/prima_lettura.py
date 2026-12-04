"""Direzione 2, prima lettura intermedia (README, sezioni 3 e 4: venerdì 4/12/2026). Il verdetto resta all'8/1/2027.

Legge solo il repository (dati/apewisdom, dati/cboe) più, se esiste, il file delle date degli utili
analisi/direzione2/utili_nasdaq.csv scaricato da utili.py con il workflow "Analisi una tantum".
Uso: python analisi/direzione2/prima_lettura.py > analisi/direzione2/risultati_prima_lettura.txt

Regole: quelle della sezione 3 del README, non toccate. Dove il README non scende nel dettaglio, la scelta è
scritta qui sotto PRIMA di calcolare le misure (commit precedente all'esecuzione) e non si cambia dopo:
  - sedute = date con il file Cboe dei sottostanti; il gruppo "picco" esiste solo nei giorni feriali,
    perché la selezione gira solo quando gira la Cboe (raccolta.py, funzione cboe);
  - picco del giorno = regola della sezione 3 ricalcolata dai file ApeWisdom (all-stocks, ESCLUSI e AMBIGUI di
    raccolta.py), così entrano anche i titoli senza catena; si controlla che coincida con gruppo_oggi della Cboe;
  - evento = titolo nel picco alla seduta t e in nessuna seduta dei 35 giorni di calendario precedenti; l'archivio
    parte il 9/10/2026, quindi per gli eventi prima del 13/11/2026 la storia a ritroso è incompleta (si segnala);
  - "20 sedute successive" = la seduta t+20 esiste nell'archivio Cboe; le misure richiedono anche la riga del titolo;
  - prezzo = close (chiusura ufficiale: coincide con prev_day_close della seduta dopo);
  - M1 = |close(t+5)/close(t) - 1| / mossa_implicita(t) della prima scadenza con gg >= 5;
  - M2 = iv_atm(t+k) - iv_atm(t), dove a ogni data si prende la prima scadenza con 20 <= gg <= 50 (scadenza
    a durata quasi costante: quella scelta a t a t+20 sarebbe spesso già scaduta); in punti di volatilità;
  - M3 = close(t+k)/close(t) - 1;
  - statistica = media, sugli eventi, di (misura dell'evento - media dei controlli dello stesso giorno), solo nei
    giorni con almeno un evento e un controllo con la misura; controllo = titoli con gruppo "controllo" quel giorno
    (estratti a caso, senza picco). CORREZIONE del 4/12/2026, dopo la prima esecuzione: la versione committata
    prima confrontava la media di tutti gli eventi con la media di tutti i controlli; con giorni molto sbilanciati
    (12 eventi il 12/10) mescola l'effetto del giorno, e il README chiede il confronto con i controlli dello stesso
    giorno. La vecchia statistica resta stampata accanto ("diff aggregata") per trasparenza;
  - permutazione: 10.000 rimescolamenti delle etichette evento/controllo dentro lo stesso giorno, seme 20261204;
    p a due code (principale) e a una coda nella direzione dell'ipotesi;
  - due metà: eventi ordinati per data e divisi per giorni interi, al taglio più vicino alla metà degli eventi
    (CORREZIONE del 4/12/2026: la prima versione tagliava al primo giorno oltre la metà, 27 contro 14);
  - utili: si escludono gli eventi con una data utili a meno di 7 giorni di calendario (prima o dopo) da t.
"""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE))
# stesse costanti del raccoglitore (raccolta.py importa requests: lo si legge come testo per non dipendere dalla rete)
_src = (RADICE / 'raccolta.py').read_text()
_ns = {}
exec(_src[_src.index('ESCLUSI = {'):_src.index('MASSIMO_SEGUITI')], _ns)
ESCLUSI, AMBIGUI = _ns['ESCLUSI'], _ns['AMBIGUI']
PICCO_MENZIONI, PICCO_MULTIPLO = _ns['PICCO_MENZIONI'], _ns['PICCO_MULTIPLO']

INIZIO_ARCHIVIO = dt.date(2026, 10, 9)
RIPETIZIONI = 10_000
SEME = 20261204
UTILI = RADICE / 'analisi/direzione2/utili_nasdaq.csv'


def data_file(p):
    return dt.date.fromisoformat(p.name[:10])


# ---------------------------------------------------------------- dati
sotto = {}
for p in sorted((RADICE / 'dati/cboe').glob('*/*_sottostanti.csv.gz')):
    sotto[data_file(p)] = pd.read_csv(p)
scad = {}
for p in sorted((RADICE / 'dati/cboe').glob('*/*_scadenze.csv.gz')):
    scad[data_file(p)] = pd.read_csv(p)
SEDUTE = sorted(sotto)
IDX = {d: i for i, d in enumerate(SEDUTE)}

print('=== 0. Archivio Cboe ===')
print(f'sedute con file Cboe: {len(SEDUTE)}, dal {SEDUTE[0]} al {SEDUTE[-1]}')
feriali = pd.bdate_range(SEDUTE[0], max(dt.date(2026, 12, 3), SEDUTE[-1])).date
mancanti = [d for d in feriali if d not in IDX]
print(f'giorni feriali senza file Cboe fino al 2026-12-03: {len(mancanti)} '
      f'({", ".join(str(d) for d in mancanti)}) [26/11 Thanksgiving: borsa chiusa]')


def picco_da_ape(d):
    p = RADICE / f'dati/apewisdom/{d.year}/{d.isoformat()}_menzioni.csv.gz'
    if not p.exists():
        return None
    a = pd.read_csv(p)
    a = a[a.filtro == 'all-stocks'].copy()
    a['ticker'] = a.ticker.astype(str).str.upper().str.strip()
    a = a[a.ticker.str.fullmatch(r'[A-Z][A-Z.]{0,5}') & ~a.ticker.isin(ESCLUSI | AMBIGUI)]
    a['m'] = pd.to_numeric(a.mentions, errors='coerce').fillna(0)
    a['m24'] = pd.to_numeric(a.mentions_24h_ago, errors='coerce').fillna(0)
    a = a.drop_duplicates('ticker')
    return set(a[(a.m >= PICCO_MENZIONI) & (a.m >= PICCO_MULTIPLO * a.m24.clip(lower=1))].ticker)


picco, controllo = {}, {}
diverse = 0
for d in SEDUTE:
    s = sotto[d]
    g = s.gruppo_oggi.fillna('')
    cboe_picco = set(s.ticker[g.str.contains('picco')])
    controllo[d] = set(s.ticker[g.str.contains('controllo')])
    ape = picco_da_ape(d)
    picco[d] = (ape or set()) | cboe_picco
    if ape is not None and not cboe_picco <= ape:
        diverse += 1
print(f'sedute in cui il picco della Cboe non è contenuto nel picco ricalcolato da ApeWisdom: {diverse}')
print(f'titoli nel picco per seduta: media {np.mean([len(v) for v in picco.values()]):.1f}; '
      f'controlli con catena per seduta: media {np.mean([len(v) for v in controllo.values()]):.1f}')

# ---------------------------------------------------------------- eventi
eventi = []
for d in SEDUTE:
    prima = [x for x in SEDUTE if d - dt.timedelta(days=35) <= x < d]
    gia = set().union(*[picco[x] for x in prima]) if prima else set()
    for tk in sorted(picco[d] - gia):
        eventi.append(dict(data=d, ticker=tk, storia_completa=(d - dt.timedelta(days=35) >= INIZIO_ARCHIVIO),
                           con_catena=tk in set(sotto[d].ticker), t20=IDX[d] + 20 < len(SEDUTE)))
ev = pd.DataFrame(eventi)
print()
print('=== 1. Conteggio degli eventi (sezione 3) ===')
print(f'eventi totali (archivio 9/10-{SEDUTE[-1]}): {len(ev)}; con catena Cboe a t: {ev.con_catena.sum()}')
print(f'eventi con la seduta t+20 nell\'archivio: {ev.t20.sum()} (con catena a t: {(ev.t20 & ev.con_catena).sum()})')
print(f'  di cui con storia di 35 giorni completa (t >= 13/11/2026): {(ev.t20 & ev.storia_completa).sum()}')
print(f'  di cui il primo giorno dell\'archivio (9/10, nessuna storia): {(ev.t20 & (ev.data == INIZIO_ARCHIVIO)).sum()}')
per_giorno = ev.groupby('data').size().reindex(SEDUTE, fill_value=0)
print('eventi per seduta:', ', '.join(f'{d:%d/%m} {n}' for d, n in per_giorno.items()))
dopo = per_giorno[[d for d in SEDUTE if d - dt.timedelta(days=35) >= INIZIO_ARCHIVIO]]
media_tutte = per_giorno.iloc[1:].mean()
print(f'media eventi per seduta, escluso il 9/10: {media_tutte:.2f}; '
      f'solo sedute con storia completa ({len(dopo)}): {dopo.mean() if len(dopo) else float("nan"):.2f}')


# ---------------------------------------------------------------- misure
def riga(d, tk):
    s = sotto[d]
    r = s[s.ticker == tk]
    return r.iloc[0] if len(r) else None


def scadenza(d, tk, gmin, gmax=None):
    c = scad[d]
    c = c[(c.ticker == tk) & (c.gg >= gmin)]
    if gmax is not None:
        c = c[c.gg <= gmax]
    c = c.sort_values('gg')
    return c.iloc[0] if len(c) else None


def misure(d, tk):
    i = IDX[d]
    out = {}
    r0 = riga(d, tk)
    if r0 is None or not (r0.close > 0):
        return out
    s0 = scadenza(d, tk, 5)
    a0 = scadenza(d, tk, 20, 50)
    for k in (5, 20):
        if i + k >= len(SEDUTE):
            continue
        dk = SEDUTE[i + k]
        rk = riga(dk, tk)
        if rk is None or not (rk.close > 0):
            continue
        rend = rk.close / r0.close - 1
        out[f'M3_{k}'] = rend
        if k == 5 and s0 is not None and pd.notna(s0.mossa_implicita) and s0.mossa_implicita > 0:
            out['M1'] = abs(rend) / s0.mossa_implicita
        ak = scadenza(dk, tk, 20, 50)
        if a0 is not None and ak is not None and pd.notna(a0.iv_atm) and pd.notna(ak.iv_atm):
            out[f'M2_{k}'] = (ak.iv_atm - a0.iv_atm) * 100
    return out


MISURE = ['M1', 'M2_5', 'M2_20', 'M3_5', 'M3_20']
SEGNO_IPOTESI = {'M1': -1, 'M2_5': -1, 'M2_20': -1, 'M3_5': -1, 'M3_20': -1}

righe = []
for e in ev[ev.t20].itertuples():
    righe.append(dict(data=e.data, ticker=e.ticker, evento=1, **misure(e.data, e.ticker)))
giorni_ev = sorted(set(ev[ev.t20].data))
for d in giorni_ev:
    for tk in sorted(controllo[d]):
        righe.append(dict(data=d, ticker=tk, evento=0, **misure(d, tk)))
tab = pd.DataFrame(righe)
for m in MISURE:
    if m not in tab:
        tab[m] = np.nan

# date utili
utili = None
if UTILI.exists():
    u = pd.read_csv(UTILI)
    u['data'] = pd.to_datetime(u.data).dt.date
    utili = u.groupby('ticker').data.apply(list).to_dict()


def vicino_utili(r):
    if utili is None:
        return np.nan
    return any(abs((x - r.data).days) < 7 for x in utili.get(r.ticker, []))


tab['utili7'] = tab.apply(vicino_utili, axis=1)
tab.to_csv(RADICE / 'analisi/direzione2/misure_prima_lettura.csv', index=False, float_format='%.6g')

ne = tab[tab.evento == 1]
print()
print('=== 2. Eventi utilizzabili per le misure ===')
print(f'eventi con t+20 nell\'archivio: {len(ne)}; giorni con eventi: {len(giorni_ev)}; '
      f'controlli in quei giorni: {(tab.evento == 0).sum()}')
for m in MISURE:
    print(f'  {m}: eventi con la misura {ne[m].notna().sum()}, controlli {tab.loc[tab.evento == 0, m].notna().sum()}')


def prepara(t, m):
    t = t[t[m].notna()]
    giorni = t.groupby('data').evento.agg(['sum', 'count'])
    buoni = giorni[(giorni['sum'] > 0) & (giorni['sum'] < giorni['count'])].index
    return t[t.data.isin(buoni)], buoni


def stat_giorno(x, lab, gruppi):
    """media sugli eventi di (evento - media dei controlli dello stesso giorno)"""
    tot, n = 0.0, 0
    for g in gruppi:
        e, c = x[g][lab[g] == 1], x[g][lab[g] == 0]
        tot += (e - c.mean()).sum()
        n += len(e)
    return tot / n


def differenza(t, m, perm=False, rng=None):
    t, buoni = prepara(t, m)
    if t.empty:
        return np.nan, np.nan, 0, 0, None
    x, lab = t[m].to_numpy(), t.evento.to_numpy()
    gruppi = [np.flatnonzero(t.data.to_numpy() == d) for d in buoni]
    oss = stat_giorno(x, lab, gruppi)
    aggr = x[lab == 1].mean() - x[lab == 0].mean()
    if not perm:
        return oss, aggr, int(lab.sum()), int((lab == 0).sum()), None
    dist = np.empty(RIPETIZIONI)
    for j in range(RIPETIZIONI):
        l2 = lab.copy()
        for g in gruppi:
            l2[g] = rng.permutation(lab[g])
        dist[j] = stat_giorno(x, l2, gruppi)
    return oss, aggr, int(lab.sum()), int((lab == 0).sum()), dist


def tabella(t, titolo, perm=True):
    print()
    print(f'--- {titolo} ---')
    print(f'{"misura":7} {"n ev":>5} {"n ctr":>5} {"media ev":>9} {"media ctr":>9} {"diff g.":>8} {"diff aggr":>9} '
          f'{"med ev":>8} {"med ctr":>8} {"p 2 code":>8} {"p 1 coda":>8}  segno atteso')
    rng = np.random.default_rng(SEME)
    for m in MISURE:
        oss, aggr, n1, n0, dist = differenza(t, m, perm=perm, rng=rng)
        if not n1:
            print(f'{m:7} nessun dato')
            continue
        tt, _ = prepara(t, m)
        ev_, ct_ = tt[tt.evento == 1][m], tt[tt.evento == 0][m]
        p2 = p1 = np.nan
        if dist is not None:
            p2 = (np.sum(np.abs(dist) >= abs(oss)) + 1) / (RIPETIZIONI + 1)
            p1 = (np.sum(SEGNO_IPOTESI[m] * dist >= SEGNO_IPOTESI[m] * oss) + 1) / (RIPETIZIONI + 1)
        k = 100 if m.startswith('M3') else 1
        print(f'{m:7} {n1:5d} {n0:5d} {ev_.mean() * k:9.3f} {ct_.mean() * k:9.3f} {oss * k:8.3f} {aggr * k:9.3f} '
              f'{ev_.median() * k:8.3f} {ct_.median() * k:8.3f} {p2:8.4f} {p1:8.4f}  '
              f'{"negativo" if SEGNO_IPOTESI[m] < 0 else "positivo"} -> {"sì" if np.sign(oss) == SEGNO_IPOTESI[m] else "no"}')


print()
print('=== 3. Test (lettura intermedia: il verdetto resta all\'8/1/2027) ===')
print('M1 in multipli del movimento implicito; M2 in punti di volatilità (IV x 100); M3 in %.')
print('diff g. = media sugli eventi di (evento - media controlli dello stesso giorno), statistica del test;')
print('diff aggr = media eventi - media controlli senza appaiare i giorni (prima versione, solo per trasparenza).')
tabella(tab, 'tutti gli eventi con t+20')

# due metà per data (giorni interi)
cum = ne.groupby('data').size().cumsum()
taglio = cum.index[np.argmin(np.abs(cum.to_numpy() - len(ne) / 2))]
prima = tab[tab.data <= taglio]
seconda = tab[tab.data > taglio]
print()
print(f'Due metà: prima fino al {taglio} ({(prima.evento == 1).sum()} eventi), seconda dopo ({(seconda.evento == 1).sum()} eventi)')
tabella(prima, 'prima metà', perm=False)
tabella(seconda, 'seconda metà', perm=False)

# senza il primo giorno (nessuna storia a ritroso: non si sa se fossero "nuovi")
tabella(tab[tab.data > INIZIO_ARCHIVIO], 'controllo di robustezza: senza gli eventi del 9/10 (storia a ritroso assente)')

if utili is None:
    print()
    print('Utili: file delle date non disponibile, divisione con/senza utili saltata.')
else:
    print()
    print(f'Utili: date da {UTILI.name} ({len(utili)} titoli con almeno una data nel periodo)')
    vicini = ne.utili7.sum()
    print(f'eventi a meno di 7 giorni dagli utili: {int(vicini)} su {len(ne)}')
    tabella(tab[~((tab.evento == 1) & (tab.utili7 == True))], 'senza gli eventi a meno di 7 giorni dagli utili')
    tabella(tab[(tab.evento == 0) | (tab.utili7 == True)], 'solo gli eventi a meno di 7 giorni dagli utili')

print()
print('=== 4. Criteri della sezione 3 (stato alla prima lettura) ===')
print(f'eventi con 20 sedute: {len(ne)} (servono 100)')

print()
print('=== 5. Quando si arriva a 100 eventi con 20 sedute ===')
print(f'eventi dal {SEDUTE[IDX[SEDUTE[-1]] - 19]} in poi: la seduta t+20 cade dopo il {SEDUTE[-1]}, '
      f'quindi dentro il buco della Cboe: non avranno mai le 20 sedute ({(~ev.t20).sum()} eventi persi per M2_20 e M3_20)')
FESTIVI = {dt.date(2026, 12, 25), dt.date(2027, 1, 1), dt.date(2027, 1, 18), dt.date(2027, 2, 15),
           dt.date(2027, 3, 26), dt.date(2027, 5, 31)}       # NYSE: Natale, Capodanno, MLK, Presidents, Venerdì santo, Memorial


def sedute_da(inizio, n):
    out, d = [], inizio
    while len(out) < n:
        if d.weekday() < 5 and d not in FESTIVI:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


mancano = 100 - len(ne)
storia = per_giorno[[d for d in SEDUTE if d - dt.timedelta(days=35) >= INIZIO_ARCHIVIO]]
dal3nov = per_giorno[[d for d in SEDUTE if d >= dt.date(2026, 11, 3)]]
ritmi = {'storia di 35 giorni completa (13-18/11)': storia.mean(),
         'dal 3/11 (almeno 25 giorni di storia)': dal3nov.mean(),
         'tutte le sedute escluso il 9/10 (storia corta: sovrastima)': media_tutte}
for ripresa in (dt.date(2026, 12, 7), dt.date(2027, 1, 4)):
    print(f'se la raccolta Cboe riparte il {ripresa}: mancano {mancano} eventi')
    for nome, r in ritmi.items():
        n_sed = int(np.ceil(mancano / r))
        s_ev = sedute_da(ripresa, n_sed)
        ultimo_evento = s_ev[-1]
        fine = sedute_da(ultimo_evento + dt.timedelta(days=1), 20)[-1]
        print(f'  ritmo {r:.2f} eventi/seduta, {nome}: {n_sed} sedute di eventi (fino al {ultimo_evento}), '
              f'100° evento con 20 sedute il {fine}')
