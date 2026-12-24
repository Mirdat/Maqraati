# Tools that worked out the cuts, word times, repeats and joined ayahs

1. `relisten.yml` hears whole recordings (letters with their time, loudness, mp3 frames) and pushes branches `lab-<rec>-*`; `fetch.sh` brings them here.
2. `ask.py` finds stretches with a voice in which nothing was written; `relisten.yml` hears them once more by themselves (`ask`).
3. `make.py <rec>` writes the new data (`st.py`: phrases to ayahs, stops, joined ayahs; `build.py`: where a voice begins and ends; `rl.py`: the way through the text).
4. `valid.py <rec>` checks the file; `pieces.py` has every piece heard exactly as it is cut and compares it with the text.

The paths in these files point to the working folder `/tmp/rl`.
