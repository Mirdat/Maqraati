# Tools that worked out the cuts, word times, repeats and joined ayahs

1. `relisten.yml` hears whole recordings (letters with their time, loudness, mp3 frames) and pushes branches `lab-<rec>-*`; `fetch.sh` brings them to `/tmp/rl/lab2`.
2. `ask.py` finds stretches with a voice in which nothing was written; `relisten.yml` hears them once more by themselves (`ask`).
3. `all.sh <rec>...` (or `make.py <rec>`) cuts: `rl.py` the way through the text, `st.py` phrases to ayahs, stops and joined ayahs, `border.py` how quiet it gets, `build.py` where a voice begins and ends, `make.py` everything together (known word times of the single-ayah files, openings, ayahs a recording lacks). `patch.py <rec> s,s` cuts only some surahs again. `rules.json`: how deep the stops of each recording are.
4. `pipe.sh`: the last corrections, in this order: `hand.py` (openings of surahs, amen, "sadaqa llah", places looked at by hand), `norm.py`, `first.py` (a last look at every border, the first word begins with the voice).
5. Checks: `valid.py`, `gaps.py` (voice left out), `cutcheck.py` (known word times), `audita.py` / `auditb.py` (borders that lie in the voice), `early.py` (by the letters), `shallow.py`, `jcheck.py`, `muqstop.py`, `basjoin.py`, `nobas.py`, `cmp.py` (new against old).
6. `pieces.py make <rec>...` + `sendpieces.sh` + `dispatch.py ... pieces=<branch>`: every piece is heard exactly as it is cut; `pieces.py look <rec>...` compares it with the text.

`look/` holds small viewers for a single place (`lv.py rec/s:a`, `sd.py rec/s:a` ...) and the tests of the app with real data.
The paths in these files point to the working folder `/tmp/rl`.
