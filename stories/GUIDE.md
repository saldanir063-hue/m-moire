# Guide de production : histoires d'horreur animées (TikTok / Reels / Shorts)

Recherche faite le 12/12/2026 : classements de voix, modèles tendance sur Hugging Face, guides de chaînes « faceless » d'horreur, et outils open source sur GitHub. Les vidéos restent en anglais.

## 1. Les voix gratuites

### Ce qu'on a testé sur l'accroche de « Goodnight »

| Échantillon | Modèle | Licence | Résultat |
|---|---|---|---|
| Kokoro | Kokoro-82M | Apache-2.0 | Rejeté : trop robotique |
| Carter | VibeVoice 1.5B | MIT | Rejeté : robotique, pas assez énergique |
| A / B | Chatterbox, intensité 0,8 à 0,85 | MIT | Dramatique, énergique |
| C | VibeVoice « Frank » accéléré de 10 % | MIT | Naturel mais posé |
| **D** | **Qwen3-TTS 1.7B, voix « Aiden » + consigne de jeu** | **Apache-2.0** | Rapide, énergique : 12,8 s pour l'accroche |
| **E** | **Qwen3-TTS 1.7B, voix « Ryan » + consigne de jeu** | **Apache-2.0** | Plus grave et dramatique, plus lent : 19 s |

Toutes les prises ont été vérifiées par transcription automatique (Whisper) : le texte est lu correctement.

### Pourquoi Qwen3-TTS

- **On dirige le jeu par écrit** : « fast-paced, energetic, rising tension… ». C'est exactement ce qui manquait à VibeVoice.
- **Toujours le même narrateur.** Les voix intégrées (Aiden, Ryan) gardent le même timbre d'un épisode à l'autre, ce qui est important pour une chaîne.
- **Licence Apache-2.0** : usage commercial autorisé, donc compatible avec une chaîne monétisée.
- **Tourne sur le processeur de la session** : environ 3 secondes de calcul par seconde d'audio, soit à peu près 5 minutes pour une narration de 90 s.
- **Outil :** `tools/qw_lines.py` (même format que `vv_lines.py`, puis `tools/gn/assemble_vo.py`).

### Les autres modèles du classement, et pourquoi on ne les utilise pas ici

- **Fish Drama 3** : premier des modèles ouverts au classement (environ 1 248 Elo, octobre 2026), mais 36 milliards de paramètres, impossible à faire tourner ici. Sa licence n'est pas une licence libre standard.
- **Breeze TTS 2** : très bien classé, mais réservé à un usage non commercial.
- **Fish S2 Pro** et **Higgs TTS 3** : licences « other » à vérifier avant tout usage commercial.
- **Ming-3.0-tts 0.5B** (MIT, environ 1 191 Elo) et **VoxCPM2** (Apache-2.0, crée une voix à partir d'une description) : les deux autres bons candidats libres. À tester si Qwen ne convient pas (il faut libérer de l'espace disque).
- **Maya1** (Apache-2.0) : accepte des balises d'émotion (<gasp>, <whisper>), mais ses 3 milliards de paramètres sont trop lourds pour le processeur d'ici.
- **Edge TTS**, très utilisé par les outils de shorts automatiques : gratuit mais non officiel, et ses conditions d'usage commercial sont floues. À éviter pour une chaîne monétisée.
- **ElevenLabs** reste la meilleure qualité, mais payante. Les crédits se rechargent le 15 du mois, et un épisode d'environ 90 s coûte environ 1 500 crédits.

## 2. Ce qui fait marcher une vidéo d'horreur courte

D'après les guides consultés (ce sont surtout des blogs d'outils : à prendre comme ordres de grandeur) :

- **L'accroche dans les 2 premières secondes.** La plupart des vidéos perdent leurs spectateurs au début parce que la narration démarre lentement. Il faut une image forte et une question tout de suite, puis une première anomalie dans les 15 premières secondes.
- **La durée.** Sur TikTok, 25 à 45 s marchent souvent le mieux. YouTube Shorts tolère jusqu'à environ 60 s.
  → Une histoire de 90 s comme « Goodnight » gagnerait à être coupée en **Partie 1 / Partie 2**. Les séries « Part 2 » sont très courantes chez les chaînes d'horreur animée, et elles font revenir le spectateur.
- **La rétention visée** : 70 à 90 % de la vidéo regardée en moyenne, et moins de 30 % de spectateurs qui swipent dès le début. Après publication, regarder la courbe de rétention : une chute après une longue explication veut dire qu'il faut montrer un indice au lieu de l'expliquer.
- **La voix.** Ce qui compte, c'est le jeu, plus que le fait que la voix soit artificielle. Lente ou monotone, elle fait décrocher. Il faut garder **le même narrateur** sur tous les épisodes.
- **Les sous-titres incrustés, mot par mot.** Une bonne partie des gens regarde sans le son. (On le fait déjà.)
- **Ne jamais laisser une image fixe plusieurs secondes** pendant que la voix continue. Changer de plan ou d'action toutes les 2 à 4 s. (On le fait déjà : environ 20 plans pour 90 s.)
- **La menace qu'on ne voit pas fait plus peur que les jump scares.** Un bourdonnement grave ou un bruit d'ambiance sous la voix crée plus d'angoisse qu'un bruit choc.
- **La diffusion** : séries numérotées, réponses à d'autres créateurs, hashtags #horrortok #scarystories #animatedstories #creepy.

## 3. Outils open source repérés sur GitHub

Ils automatisent des shorts à partir d'images de banque et d'Edge TTS ou Kokoro (exemples : SaarD00/AI-Youtube-Shorts-Generator, Dark2C/Viral-Faceless-Shorts-Generator, MoneyPrinterTurbo). Notre chaîne (pantins 2D en décors 3D, plans calés mot par mot, musique et bruitages générés) va plus loin que ces outils. Rien à reprendre, sauf l'idée de produire en série.

## 4. La recette à appliquer pour les prochains épisodes

1. Script de 8 à 12 répliques (environ 45 à 60 s) : accroche avec une question choc, première anomalie, escalade, retournement, puis la question finale « Tell me in the comments, and follow for more. » Ou deux parties si l'histoire est longue.
2. Voix Qwen3-TTS (Aiden ou Ryan, selon le choix), vérifiée par Whisper, puis `assemble_vo.py`.
3. Animation `gn/film.py` : un plan toutes les 2 à 4 s, une image pour chaque idée, la transition glitch, les sous-titres.
4. Musique d'ambiance environ 13 dB sous la voix, bourdonnement grave, bruitages calés sur l'action.
5. Export en 1080×1920, 60 i/s, son normalisé à environ -14 LUFS.

## Sources

- Classements et licences des voix : [llmconfigurator](https://llmconfigurator.com/en/voice/text-to-speech), [local-ai-zone](https://local-ai-zone.github.io/blog/local-voice-models-2026.html), [spokio](https://spokio.pro/best-open-source-tts-models-2026-ranking), [yaps.ai](https://www.yaps.ai/blog/best-local-tts-models), [texttolab](https://texttolab.com/blog/open-source-text-to-speech), [Qwen3-TTS (GitHub)](https://github.com/QwenLM/Qwen3-TTS), [FAQ Qwen3-TTS](https://www.mintlify.com/QwenLM/Qwen3-TTS/resources/faq), modèles tendance de l'API Hugging Face (`/api/models?pipeline_tag=text-to-speech`).
- Recette des vidéos d'horreur courtes : [vidpal.ai](https://www.vidpal.ai/blog/how-to-improve-retention-on-faceless-videos-2026), [HumanPilot](https://humanpilot.work/en/blog/faceless-horror-videos-tiktok-youtube), [facelesslab](https://facelesslab.video/blog/en/faceless-horror-story-videos), [clipcreator](https://clipcreator.ai/blog/make-horror-story), [letsvocal](https://letsvocal.com/blog/ai-narration-youtube-shorts-faceless-channels), [revid.ai](https://www.revid.ai/blog/how-to-make-faceless-youtube-shorts), [Animated Horror Stories (YouTube)](https://www.youtube.com/@AnimatedHStories/shorts), [TikTok #animatedhorrorshorts](https://www.tiktok.com/discover/animated-horror-shorts).
