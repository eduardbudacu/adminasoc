# Distribuire Facturi Apa - Asociatia de Proprietari BL. MY11

## Informatii Generale

- **Bloc:** MY11, compus din **Scara A** (SC.1) si **Scara B** (SC.2)
- **Furnizor apa rece:** APA NOVA BUCURESTI S.A.
- **Furnizor incalzire apa:** COMPANIA MUNICIPALA TERMOENERGETICA BUCURESTI S.A.
- **Software:** BlocManagerNET
- **Portal facturi:** e-bloc.ro

## Skills Disponibile

### fetch-invoices
- **Când se folosește:** Când userul cere să descarce/fetch/download facturi de pe e-bloc.ro
- **Comandă:** `python D:\asociatii\.claude\skills\fetch-invoices\ebloc_fetch.py [my11|my5] [YYYY-MM] [--all|--water]`
- **Default:** asociatia `my11`, doar facturi apă (APA NOVA + TERMOENERGETICA)
- **Exemplu:** `python D:\asociatii\.claude\skills\fetch-invoices\ebloc_fetch.py my11 2025-10`

### fetch-index
- **Când se folosește:** Când userul cere să tragă indexul de la contoare/apometre și totalul consumului pe scări
- **Comandă:** `python D:\asociatii\.claude\skills\fetch-index\ebloc_index.py [my11|my5] [YYYY-MM]`
- **Default:** asociatia `my11`, luna curentă
- **Calculează:** consum per apartament (AR + ACM, mc = (index_nou - index_vechi) / 1000) și totalul pe scări (Scara A 1-27, Scara B 28-63 pentru my11; o singură scară pentru my5)
- **Config scări:** în `.claude/credentials.json`, cheia `scari` per asociație (intervale de numere de apartament)
- **Exemplu:** `python D:\asociatii\.claude\skills\fetch-index\ebloc_index.py my11 2026-04`

## Structura Facturilor

### Facturi primite lunar:
1. **APA NOVA** - o singura factura pentru intregul bloc (apa rece + canalizare + apa meteorica + TMAU + apa rece pt preparare apa calda pe fiecare scara)
2. **TERMOENERGETICA Scara A** - factura separata pentru SC.1 (energie termica incalzire + energie termica apa calda, sau doar apa calda vara)
3. **TERMOENERGETICA Scara B** - factura separata pentru SC.2 (energie termica incalzire + energie termica apa calda, sau doar apa calda vara)

### Identificarea facturilor din PDF-uri:
- Facturile APA NOVA au prefixul **ANB** in numarul facturii
- Facturile TERMOENERGETICA au prefixul **ET** in numarul facturii
- Scara se identifica din "Punct consum": `BL. MY11 SC. 1` = Scara A, `BL. MY11 SC. 2` = Scara B

## Structura Datelor din Facturi

### Factura APA NOVA - Pagina 2 (Detalii Factura)
Contine serviciile principale:

| Serviciu | Descriere |
|---|---|
| Servicii alimentare cu apa potabila (mc) | Apa rece - cantitatea de pe contorul general |
| Servicii apa rece potabila pentru preparare apa calda (mc) | Apa consumata pentru incalzire - total ambele scari |
| Servicii canalizare apa uzata (mc) | Canalizare pentru apa rece |
| Servicii canalizare apa rece pentru preparare apa calda (mc) | Canalizare pentru apa calda |
| Servicii colectare si transport apa meteorica (mc) | Apa meteorica (apa de ploaie) |

### Factura APA NOVA - Pagina 3 (Anexa - Detaliu consum apa calda per scara)
Contine defalcarea pe scari a consumului de apa rece pentru preparare apa calda:
- **Servicii apa rece potabila pentru preparare apa calda** - per scara (SC.1 si SC.2)
- **Servicii canalizare apa rece pentru preparare apa calda** - per scara (SC.1 si SC.2)

### Facturile TERMOENERGETICA
In sezonul rece, fiecare factura contine doua linii:
- **Energie termica inc** = incalzirea locuintelor (NU se foloseste la distribuire apa)
- **Energie termica acc** = incalzirea apei calde (SE FOLOSESTE la distribuire apa calda)

In sezonul cald (vara), facturile contin doar:
- **Energie termica acc** = incalzirea apei calde

## Contoare Generale

Valorile contoarelor se citesc din BlocManagerNET:

| Contor | Descriere |
|---|---|
| AR - Toata asociatia | Contor general apa rece - intregul bloc |
| AC - Scara A | Contor apa calda Scara A |
| AC - Scara B | Contor apa calda Scara B |

Coloanele din tabelul contoarelor:
- **Consum facturat** = cantitatea de pe factura (contor general)
- **Total apometre** = suma apometrelor individuale ale locatarilor
- **Parti comune** = Consum facturat - Total apometre (diferenta = pierderi/consum parti comune)
- **Consum necontorizat** si **Corectii** = de obicei 0,00

## Procesul de Distribuire - Pas cu Pas

> **IMPORTANT - Format output:** In tabelele de output (rezultatele afisate userului) NU se include coloana **Tarif**.
> Se afiseaza doar coloanele: **Denumire Serviciu | Cantitate | Valoare | Valoare TVA**.
> Tariful se calculeaza in continuare intern (este necesar pentru a obtine Valoarea recalculata, TVA, TMAU si Incalzirea apei conform regulilor de mai jos), dar nu se afiseaza in tabelele finale.

### PASUL 1: Calcul Parti Comune

#### 1.1 Parti Comune APA RECE (pentru intreaga asociatie)
```
Parti comune APA RECE = Consum facturat AR - Total apometre AR
```
Exemplu Decembrie: 368,00 - 286,40 = **81,60 mc**
Exemplu Noiembrie: 310,00 - 310,00 = **0,00 mc**

#### 1.2 Parti Comune APA CALDA (per scara)
```
Parti comune Scara A = Consum facturat AC Scara A - Total apometre Scara A
Parti comune Scara B = Consum facturat AC Scara B - Total apometre Scara B
```
Exemplu Decembrie:
- Scara A: 113,70 - 93,90 = **19,80 mc**
- Scara B: 158,50 - 140,60 = **17,90 mc**

### PASUL 2: Distribuire APA RECE (pentru toti locatarii)

**Dialog:** "Distribuire apa rece"
**Factura selectata:** APA NOVA [ANBxxxxxxxx]
**Distribuire pentru:** Toti locatarii

Se completeaza urmatoarele campuri din datele de pe factura APA NOVA (pagina 2):

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| **Apa rece** | cantitate "Servicii alimentare cu apa potabila" | valoare din factura | TVA din factura |
| **Canalizare apa** | aceeasi cantitate ca apa rece | valoare din factura | TVA din factura |
| **TMAU** | cantitate apa rece + cantitate apa meteorica | valoare calculata | 0,00 |
| **Apa meteorica** | cantitate "Servicii colectare si transport apa meteorica" | valoare din factura | TVA din factura |

**Reguli TMAU:**
- Cantitate TMAU = Cantitate apa rece + Cantitate apa meteorica
- **Tarif TMAU = suma tuturor fazelor TMAU active din factura**
  - Daca exista doar TMAU Faza 2: tarif = 0,07 lei/mc
  - Daca exista TMAU Faza 1 + Faza 2: tarif = 0,09 + 0,07 = **0,16 lei/mc**
  - Verificare: valorile TMAU Faza 1 si Faza 2 se gasesc in sumarul facturii APA NOVA (pagina 1)
- TVA TMAU = 0,00 (TMAU nu are TVA)

**Reguli Apa meteorica:**
- Tariful se calculeaza: Valoare / Cantitate, trunchiat la 4 zecimale

**Exemplu Decembrie (doar TMAU Faza 2):**

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa rece | 368,00 | 2.513,44 | 276,48 |
| Canalizare apa | 368,00 | 1.324,80 | 145,73 |
| TMAU | 376,77 | 26,37 | 0,00 |
| Apa meteorica | 8,77 | 31,57 | 3,47 |

**Exemplu Noiembrie (TMAU Faza 1 + Faza 2):**

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa rece | 310,00 | 2.011,90 | 221,31 |
| Canalizare apa | 310,00 | 1.060,20 | 116,62 |
| TMAU | 316,14 | 50,58 | 0,00 |
| Apa meteorica | 6,14 | 21,00 | 2,31 |

### PASUL 3: Distribuire APA CALDA - Scara A

**Dialog:** "Distribuire apa calda"
**Facturi selectate:**
1. APA NOVA [ANBxxxxxxxx] - factura de apa
2. TERMOENERGETICA BUCURESTI [ET x xxxxxx] - **factura pentru SC.1** (Scara A)

**Distribuire pentru:** O scara -> BL. MY11 [SCARA A]

Se completeaza urmatoarele campuri:

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA | Sursa date |
|---|---|---|---|---|
| **Apa pt. apa calda** | cant. SC.1 din anexa APA NOVA | valoare SC.1 din anexa | TVA SC.1 din anexa | APA NOVA pag.3 |
| **Canalizare apa** | cant. SC.1 din anexa APA NOVA | valoare SC.1 din anexa | TVA SC.1 din anexa | APA NOVA pag.3 |
| **TMAU** | cant. SC.1 (aceeasi) | cant * tarif | 0,00 | Calculat |
| **Incalzirea apei** | cant. SC.1 (mc apa) | recalculat: cant * tarif | TVA: valoare * cota_TVA | TERMOENERGETICA |

**Reguli Incalzirea apei:**
- **Cantitate** = cantitatea de apa calda in mc din anexa APA NOVA (NU cantitatea in MWh din TERMOENERGETICA)
- **Tarif** = Valoare neta "Energie termica acc" din factura TERMOENERGETICA / Cantitate mc apa calda, **trunchiat la 4 zecimale**
- **Valoare** = Cantitate * Tarif (recalculat, poate diferi ±0,01 fata de factura)
- **Valoare TVA** = Valoare_recalculata * Cota TVA din factura TERMOENERGETICA
- **Cota TVA TERMOENERGETICA variaza**: 11% (sezon rece) sau 21% (sezon cald) - se verifica din factura

**IMPORTANT:** Din factura TERMOENERGETICA se foloseste DOAR linia "Energie termica acc" (apa calda), NU "Energie termica inc" (incalzire locuinte).

**Exemplu Decembrie - Scara A (TVA 11%):**
- Factura TERMOENERGETICA: ET 6 265127 (SC.1)
- Energie termica acc: 4,12 MWh, valoare neta = 1.169,05 Lei

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa pt. apa calda | 113,70 | 776,57 | 85,42 |
| Canalizare apa | 113,70 | 409,32 | 45,03 |
| TMAU | 113,70 | 7,96 | 0,00 |
| Incalzirea apei | 113,70 | 1.169,10 | 128,60 |

**Exemplu Noiembrie - Scara A (TVA 21%):**
- Factura TERMOENERGETICA: ET 6 152160 (SC.1)
- Energie termica acc: 1,83 MWh, valoare neta = 519,26 Lei

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa pt. apa calda | 71,90 | 466,63 | 51,33 |
| Canalizare apa | 71,90 | 245,90 | 27,05 |
| TMAU | 71,90 | 11,50 | 0,00 |
| Incalzirea apei | 71,90 | 519,25 | 109,05 |

### PASUL 4: Distribuire APA CALDA - Scara B

**Dialog:** "Distribuire apa calda"
**Facturi selectate:**
1. APA NOVA [ANBxxxxxxxx] - aceeasi factura de apa
2. TERMOENERGETICA BUCURESTI [ET x xxxxxx] - **factura pentru SC.2** (Scara B)

**Distribuire pentru:** O scara -> BL. MY11 [SCARA B]

Se completeaza identic cu Scara A, dar cu datele pentru SC.2.

**Exemplu Decembrie - Scara B (TVA 11%):**
- Factura TERMOENERGETICA: ET 6 265128 (SC.2)
- Energie termica acc: 5,95 MWh, valoare neta = 1.688,31 Lei

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa pt. apa calda | 158,50 | 1.082,55 | 119,09 |
| Canalizare apa | 158,50 | 570,60 | 62,77 |
| TMAU | 158,50 | 11,09 | 0,00 |
| Incalzirea apei | 158,50 | 1.688,31 | 185,71 |

**Exemplu Noiembrie - Scara B (TVA 21%):**
- Factura TERMOENERGETICA: ET 6 152161 (SC.2)
- Energie termica acc: 2,46 MWh, valoare neta = 698,03 Lei

| Denumire Serviciu | Cantitate | Valoare | Valoare TVA |
|---|---|---|---|
| Apa pt. apa calda | 97,70 | 634,07 | 69,75 |
| Canalizare apa | 97,70 | 334,12 | 36,76 |
| TMAU | 97,70 | 15,63 | 0,00 |
| Incalzirea apei | 97,70 | 698,03 | 146,58 |

## Ordinea Distribuirii

1. **Distribuire APA RECE** - pentru toti locatarii (intreaga asociatie)
2. **Distribuire APA CALDA Scara A** - doar pentru Scara A
3. **Distribuire APA CALDA Scara B** - doar pentru Scara B

## Reguli de Calcul BlocManagerNET

### Rotunjire si trunchiere
- **Tarifele se calculeaza cu 4 zecimale** prin trunchiere (NU rotunjire)
  - Exemplu: 334,13 / 97,70 = 3,41995... => **3,4199** (nu 3,4200)
- **Valorile se recalculeaza** = Cantitate * Tarif_trunchiat
  - Pot diferi cu **±0,01 Lei** fata de valorile originale din factura
- **TVA se calculeaza pe valoarea recalculata**, nu pe valoarea din factura
  - TVA = Valoare_recalculata * Cota_TVA

### Tarif TMAU
- **Tarif TMAU = suma tuturor fazelor TMAU active** din factura APA NOVA
- Se verifica in sumarul facturii (pagina 1) ce faze TMAU sunt prezente:
  - TMAU Faza 1 = 0,09 lei/mc (eliminat din septembrie 2025)
  - TMAU Faza 2 = 0,07 lei/mc
  - Daca ambele: tarif = 0,09 + 0,07 = **0,16 lei/mc**
  - Daca doar Faza 2: tarif = **0,07 lei/mc**

### Cota TVA TERMOENERGETICA
- **Variaza in functie de sezon** - se verifica din factura TERMOENERGETICA, campul "Cota TVA"
- TVA 11% in sezonul rece (cu incalzire)
- TVA 21% in sezonul cald (doar apa calda)

## Tarife (variaza in timp - se extrag din factura curenta)

| Tarif | Noiembrie (Iulie 2025) | Decembrie 2025 | Sursa |
|---|---|---|---|
| Apa potabila | 6,49 lei/mc | 6,83 lei/mc | APA NOVA |
| Canalizare | 3,42 lei/mc | 3,60 lei/mc | APA NOVA |
| TMAU total | 0,16 lei/mc (F1+F2) | 0,07 lei/mc (doar F2) | APA NOVA |
| Cota TVA apa | 11% | 11% | |
| Cota TVA TMAU | 0% (scutit) | 0% (scutit) | |
| Cota TVA termoenergetica | 21% | 11% | TERMOENERGETICA |

**IMPORTANT: Tarifele se schimba periodic. Intotdeauna se extrag din factura curenta, nu se folosesc valori memorate.**

## Mapare Scari - Punct Consum

| Scara in BlocManagerNET | Punct consum TERMOENERGETICA | SC. in factura APA NOVA |
|---|---|---|
| SCARA A | BL. MY11 SC. 1 | SC. 1 |
| SCARA B | BL. MY11 SC. 2 | SC. 2 |

## Structura Fisierelor

Facturile se gasesc in directorul: `my11/<Luna>/`
- Fisierele PDF sunt descarcate din BlocManagerNET cu format: `BlocManagerNET_Doc_<hash>.pdf`
- Pentru identificare, se deschide fiecare PDF si se verifica:
  - Daca contine "APA NOVA" => factura apa rece
  - Daca contine "TERMOENERGETICA" => factura incalzire apa
  - Punct consum "SC. 1" => Scara A, "SC. 2" => Scara B

## Formula de Calcul Tarif Incalzire Apa

```
Tarif_incalzire = trunchiere_4_zecimale(Valoare_neta_energie_termica_acc / Cantitate_apa_calda_mc)

Unde:
- Valoare_neta_energie_termica_acc = din factura TERMOENERGETICA, linia "Energie termica acc", coloana "Valoare neta"
- Cantitate_apa_calda_mc = din anexa factura APA NOVA (pag.3), cantitatea in mc pentru scara respectiva

Apoi:
- Valoare_distribuita = Cantitate_apa_calda_mc * Tarif_incalzire
- TVA_distribuita = Valoare_distribuita * Cota_TVA_din_factura_TERMOENERGETICA
```

## Verificari de Consistenta

1. **Consum total apa rece APA NOVA** trebuie sa fie egal cu **Consum facturat AR** din contoare
2. **Cantitate apa calda per scara din APA NOVA (pag.3)** trebuie sa fie egala cu **Consum facturat AC** per scara din contoare
3. **Suma cantitatilor apa calda (SC.1 + SC.2)** trebuie sa fie egala cu **"Servicii apa rece potabila pentru preparare apa calda"** de pe pagina 2
4. **Parti comune = Consum facturat - Total apometre** (nu trebuie sa fie negativ)
5. **Total factura TERMOENERGETICA** = Energie termica inc + Energie termica acc (ambele valori nete) - doar in sezon rece
6. **TMAU total factura** = TMAU_apa_rece + TMAU_apa_calda_scA + TMAU_apa_calda_scB
   - Verificare: (cant_AR + cant_meteo) * tarif_TMAU + cant_AC_A * tarif_TMAU + cant_AC_B * tarif_TMAU = TMAU total din factura

## Note Importante

- TMAU nu are TVA (Valoare TVA = 0,00 intotdeauna)
- Tariful pentru apa meteorica se calculeaza invers (Valoare / Cantitate), trunchiat la 4 zecimale
- La distribuirea apei calde, cantitatea folosita la "Incalzirea apei" este in **mc** (cantitatea de apa), NU in MWh (cantitatea de energie)
- Valorile din BlocManagerNET pot diferi cu **±0,01 Lei** fata de factura originala din cauza trunchierii tarifului la 4 zecimale
- Facturile TERMOENERGETICA sunt separate per scara, dar factura APA NOVA este una singura cu anexa defalcata
- **Tarifele APA NOVA si cota TVA TERMOENERGETICA se schimba periodic** - trebuie extrase din fiecare factura
- Perioada de facturare din facturi poate sa nu corespunda cu luna din BlocManagerNET (ex: factura Iulie distribuita in luna Noiembrie)
- **Coloana Tarif NU se afiseaza in output** - tabelele finale contin doar Denumire Serviciu, Cantitate, Valoare si Valoare TVA. Tariful ramane un calcul intern.
