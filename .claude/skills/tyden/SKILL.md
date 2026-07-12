---
name: tyden
description: Týdenní přehled postupu vůči 14týdennímu plánu. Použij v neděli při
  review, když uživatelka řekne "/tyden", "kde jsem", "co mě čeká", "stíhám?",
  nebo na začátku týdne pro naplánování práce.
allowed-tools: Read, Grep, Bash(date *), Bash(git log *), Edit
---

# Týdenní review a plán

## Postup
1. Zjisti dnešní datum (`date +%F`) a z docs/plan.md urči aktuální týden (T1–T14).
2. Načti docs/checklist.md a git log za posledních 7 dní.
3. Vyhodnoť:
   - **Hotovo tento týden** (odškrtnuté + commity)
   - **Plán vs realita:** co mělo být podle plan.md hotové a není
   - **Skluz:** pokud existuje, navrhni KONKRÉTNÍ řešení podle priorit z plánu —
     nejdřív škrtej úkoly označené ⏭, pak zmenšuj rozsah milníků; NIKDY neškrtej
     P1, golden dataset, CV/LinkedIn ani deadliny žádostí (15.8. / 1.9. / 15.9.).
4. Naplánuj příští týden: rozděl milník týdne do konkrétních bloků
   (Po+St+Čt večer ~1,5 h; So blok 4–6 h) — ke každému bloku 1 konkrétní úkol.
5. Připomeň blížící se klíčová data (žádosti, smlouva 15.10., výpověď 27.10.).
6. Výstup: krátký markdown report (Hotovo / Skluz+řešení / Plán týdne / Klíčová
   data). Nabídni zapsat plán týdne do docs/checklist.md pod hlavičku týdne.

## Tón
Věcný a upřímný. Skluz nezlehčuj ani nedramatizuj — přepočítej a jeď dál.
Připomeň, že konzistentní týdny porazí heroické víkendy.
