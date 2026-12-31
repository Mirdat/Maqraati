# Maqraati · مقرأتي

A free app for memorising the Quran: ayahs repeated in the voice of many reciters, your own recordings (with the tafsir and the English translation of the ayah under it, and the meaning of a word when it is tapped), and a Tafsir tab with a study panel for every word, ayah, page and surah.

Open it: https://mirdat.github.io/Maqraati/

A link can open a place in the Tafsir tab: `#2:255` (an ayah), `#2:255:7` (its seventh word), `#p42` (a page), `#s2` (a surah). For what is listened to: `#au=jalalayn&p=287` (a book from the first ayah of a page: `mkar`, `mken`, `jalalayn`, `saadi`, `moyassar`, `juzayy`, `fath`, `ashur`, `siraj`, `gharib`), `#au=ashur&s=0` (the introduction to a long tafsir), `#au=v1&p=287` (the video of a page), `#au=v2&n=5` (a lesson of Al-Isharat wal-Bayan).

## The check of one's own recordings

The Record tab can listen to a recording, on the phone itself, and show which letter or vowel mark sounded different from the ayah (`asr/`).

> This Quranic Teacher is an artificial-intelligence model that may make mistakes. It is intended for assistance only and must not be relied upon. It is not a replacement for a proficient, authorized teacher, because the Quran is only received through oral transmission (mushafahah).
>
> هذا المعلّم القرآني نموذج ذكاء اصطناعي قد يخطئ؛ فهو للإعانة فقط ولا يُعتمد عليه، وليس بديلاً عن معلّمٍ مُتقِنٍ مُجاز؛ لأنّ القرآن لا يُؤخذ إلا بالمشافهة.

The model is [Quran Muaalem](https://github.com/obadx/quran-muaalem) by obadx, under the [Quran Muaalem License 1.1](asr/LICENSE-QML.txt); see also [NOTICE](NOTICE).

## Where the texts and data come from

| What | Source | Terms |
| --- | --- | --- |
| Tafsirs, translations, i'rab, meanings, readings, topics, reflections, surah introductions | [Quranpedia API](https://quranpedia.net), [QuranEnc.com](https://quranenc.com) | asked for as they are opened, not copied here |
| Al-Mukhtasar in Arabic and English | Tafsir Center for Quranic Studies, through [Tarteel QUL](https://qul.tarteel.ai) | |
| `data/st/tj/` tajweed rulings | [quran-ws/quran-tajweed](https://github.com/quran-ws/quran-tajweed), completed by `scripts/study_data.py` | CC BY 4.0 |
| `data/st/imla.json` everyday spelling | [quran-ws/quran-text](https://github.com/quran-ws/quran-text) | CC BY 4.0 |
| `data/st/surah.json` ayah counts of the six schools | [quran-ws/qiraat-ayah-map](https://github.com/quran-ws/qiraat-ayah-map) | CC BY 4.0 |
| `data/st/surah.json` roots that stand in one surah only | [Quranic Arabic Corpus](https://corpus.quran.com) (Kais Dukes), as corrected in [mustafa0x/quran-morphology](https://github.com/mustafa0x/quran-morphology) | GNU GPL |
| Syntax of the words | [Quranic Treebank](https://github.com/NoorBayan/Quranic) (NoorBayan) | MIT |
| `data/themes.json` subjects of the page, first division | [al-Unwan](https://github.com/ashamsITQAN/unwan) by Ahmad Mahmoud Shams, after the thesis of Dr. Muna As-Suwailimi; most titles are proposals awaiting scholarly review, and are shown as such | its own conditions: kept up to date, proposals marked |
| `data/themes.json` subjects of the page, second division | «At-Tafsir al-Mawdu'i lil-Hafiz al-Mutqin» (Dar Ghar Hira, Damascus), as transcribed in [meibassam/Quran-Data-JSON](https://github.com/meibassam/Quran-Data-JSON); its titles are read from there, not copied here | |
| The long tafsirs: Ibn Juzayy | text: [spa5k/tafsir_api](https://github.com/spa5k/tafsir_api) (its texts from Quranpedia); read aloud by Amr Al-Basati, on [archive.org](https://archive.org/details/Amro_Elbosaty_1) | shown and played from where they are; only the times of the words are here (`data/at/`) |
| What the authors of these two say before the first ayah: Ibn Juzayy's address, his two introductions and those of 12 surahs, Ibn Ashur's ten introductions and that of Al-Fatihah | text: [OpenITI](https://github.com/OpenITI) ([0750AH](https://github.com/OpenITI/0750AH), [1400AH](https://github.com/OpenITI/1400AH)), CC BY-NC-SA 4.0 | read from there piece by piece; only the places of the pieces are here (`data/at/intro.json`). The letters of Ibn Juzayy's glossary stand in the order in which he has them, and the reader reads them. The introductions of the other surahs are in tafsir_api, at the end of the surah before |
| The long tafsirs: Fath al-Qadir (Ash-Shawkani) | text: tafsir_api, the opening of Al-Ahqaf from Quranpedia; read aloud by [Ahmad As-Sammak](https://www.youtube.com/@ahmadassmak) | YouTube's own player over the text; where each passage is in a video is an estimate, made by `scripts/fath_map.py` |
| The long tafsirs: At-Tahrir wat-Tanwir (Ibn Ashur) | text: tafsir_api; read aloud by Amr Al-Basati, on [archive.org](https://archive.org/details/Tafsir_Ta7rir_w_Tanwir) and [here](https://archive.org/details/islami-93_202412) | as Ibn Juzayy |
| Mushaf fonts (QCF4, black and coloured) | King Fahd Glorious Quran Printing Complex; the coloured ones from the font server of the Quran Foundation | |
| Recitations of single words | Quran.com | |

The counts of words, letters and vowel signs in `data/st/surah.json` are made by `scripts/study_data.py` from the text of the Madinah mushaf (Hafs).
