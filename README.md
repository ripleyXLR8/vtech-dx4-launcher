# DX4 Launcher v0.2

<img src="launcher_icon.png" width="96" align="right" alt="icône du Launcher">

Un lanceur de programmes maison (homebrew) pour la montre **KidiZoom Smartwatch DX4** de VTech.

Le Launcher s'installe comme un jeu supplémentaire, **sans remplacer aucune application**. Il affiche les
programmes `.BIN` posés à la racine de la montre et lance celui que l'on touche.

> **Projet non officiel**, sans lien avec VTech. Il modifie le contenu d'un appareil destiné aux enfants :
> vous l'utilisez à vos risques. Le Launcher n'écrit rien dans le firmware de la montre, et le désinstaller
> revient à supprimer un fichier.
> Ce dépôt ne contient **aucun fichier de VTech**. Le paquet d'installation se construit à partir de votre
> propre copie d'un jeu gratuit, téléchargé avec le logiciel officiel.

---

## Sommaire

1. [Ce qu'il vous faut](#1-ce-quil-vous-faut)
2. [Récupérer le jeu hôte](#2-récupérer-le-jeu-hôte)
3. [Construire le Launcher](#3-construire-le-launcher)
4. [Installer sur la montre](#4-installer-sur-la-montre)
5. [Utiliser le Launcher](#5-utiliser-le-launcher)
6. [Ajouter des programmes](#6-ajouter-des-programmes)
7. [Écrire ses propres programmes](#7-écrire-ses-propres-programmes)
8. [Désinstaller](#8-désinstaller)
9. [Dépannage](#9-dépannage)
10. [Comment ça marche](#10-comment-ça-marche)
11. [Limites de la v0.2](#11-limites-de-la-v02)

---

## 1. Ce qu'il vous faut

| | |
|---|---|
| Montre | KidiZoom Smartwatch DX4 (réf. 5752), câble USB |
| Logiciel VTech | le logiciel PC officiel de la montre, pour télécharger le jeu hôte |
| Compilateur | [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) `arm-none-eabi`, testé en 12.2 (Windows : `winget install Arm.ArmGnuToolchain`) |
| Python | Python 3 avec [Pillow](https://pypi.org/project/pillow/) (`pip install pillow`) |
| Shell | un `sh` : Git Bash sous Windows, Terminal sous macOS ou Linux |

## 2. Récupérer le jeu hôte

Pour construire le Launcher, il faut l'**en-tête** du paquet du jeu gratuit **58-575203-200-317**. Le nom de ce
jeu dépend de la langue : *Devine pâquerette* (FR), *Ask Flora* (EN), *Ja oder Nein?* (DE)…

On ne reprend que ses 0x600 premiers octets et son bloc d'informations. L'en-tête contient un bloc chiffré, une
clé et un masque qu'on ne sait pas fabriquer sans la clé de VTech. Tout le reste (code, titres, icône) est
construit par `tools/mkkpa.py`. Aucun contenu du jeu ne se retrouve dans le Launcher, qui pèse **92 Ko**.

1. Avec le logiciel VTech, téléchargez ce jeu sur la montre.
2. Le logiciel en garde une copie sur le PC. Sous Windows, elle se trouve dans :
   ```
   C:\ProgramData\VTech\DA\Kidizoom\<version_langue>\APPS\58-575203-200-317\58-575203-200-317.kpa
   ```
   (`<version_langue>` vaut par exemple `1705_FR_fre`.)

Le vrai jeu reste installé et utilisable : le Launcher est une appli à part, avec un autre numéro (`-999`).

## 3. Construire le Launcher

```sh
git clone https://github.com/ripleyXLR8/dx4-launcher.git
cd dx4-launcher
./build.sh "/c/ProgramData/VTech/DA/Kidizoom/1705_FR_fre/APPS/58-575203-200-317/58-575203-200-317.kpa"
```

Variables utiles :
- `PYTHON=py` sous Windows, si `python3` n'existe pas ;
- `CROSS=/chemin/vers/arm-none-eabi-` si le compilateur n'est pas dans le `PATH`.

Le script produit dans `build/` :
- `58-575203-200-999.kpa` : le Launcher, prêt à installer ;
- `HELLO.BIN` : un programme d'exemple.

Le script vérifie au passage que le code ne contient aucune instruction `BLX`, que le processeur de la montre
ne connaît pas.

## 4. Installer sur la montre

1. Branchez la montre : elle apparaît comme un disque USB.
2. Copiez `build/58-575203-200-999.kpa` dans le dossier `VTE_DATA\LL\APPS\` de la montre.
3. Copiez `build/HELLO.BIN` à la **racine** du disque, à côté des dossiers `DCIM`, `VTE_DATA`…
4. Éjectez proprement la montre, débranchez-la, puis redémarrez-la.

Le **Launcher** apparaît dans les jeux, avec l'icône de la fusée.

## 5. Utiliser le Launcher

- L'écran affiche jusqu'à **7 programmes** : tous les fichiers `*.BIN` de la racine de la montre, un par bande.
- **Touchez un nom** pour lancer le programme. La bande passe en **bleu** pendant le chargement.
- Une bande qui passe en **rouge** signale un fichier qui n'est pas un programme valide pour le Launcher : en-tête
  absent, mauvaise adresse ou programme trop gros. Il ne se passe rien d'autre.
- Le message **NO .BIN** s'affiche s'il n'y a aucun programme à la racine.
- Le **bouton** de la montre ramène au menu, depuis le Launcher comme depuis la plupart des programmes.
- Quand un programme se termine, la montre revient à son menu, pas au Launcher.

## 6. Ajouter des programmes

Copiez le fichier `.BIN` à la racine de la montre. C'est le disque `A:\` vu de la montre, et souvent `D:\` sous
Windows. Pour mettre un programme à jour, il suffit de recopier son `.BIN`, sans toucher au Launcher.

Les noms s'affichent en majuscules, au format 8.3 : `NOM.BIN`, 8 caractères au plus.

## 7. Écrire ses propres programmes

L'exemple complet est dans `examples/hello/` : `hello.c` et le script d'édition de liens `prog.ld`.

### Règles

1. **Adresse** : le programme est lié et chargé à `0x3C1100`. Il ne doit pas dépasser **0xC0000 octets
   (768 Ko)**, `.bss` compris : `prog.ld` le vérifie.
2. **En-tête** : les 16 premiers octets du fichier sont `{adresse de chargement, point d'entrée, octets à copier,
   taille totale avec le bss}`. Le Launcher refuse le fichier si `adresse ≠ 0x3C1100`.
3. **Processeur** : ARM920T, donc **ARMv4T**. Compilez avec `-mcpu=arm920t -marm`. Une instruction `BLX`
   (ARMv5) fait planter la montre et laisse l'écran noir.
4. **Pas de bibliothèque C** fournie : `-ffreestanding -nostdlib`. Ajoutez
   `-fno-tree-loop-distribute-patterns` pour que GCC n'appelle pas `memset` ou `memcpy` dans votre dos.
5. **Ne pas redéclarer la carte mémoire** (appel `0xE28`) : le Launcher l'a déjà fait, et votre code se trouve
   dans l'une de ses zones.
6. **Sortie** : `main(int arg)` doit **retourner** un code d'événement de sortie, par exemple `0xF0A10000`.
7. **Pile** : le programme tourne sur la pile du système. Pour de grosses variables locales, prévoyez votre
   propre pile.

### Appeler le système

Toutes les fonctions du système passent par une table de pointeurs à l'adresse fixe `0x358` :

```c
#define SLOT(off) (*(void **)(0x358 + (off)))
((void (*)(int))SLOT(0x1c8))(1);   /* NewScreen(1) */
```

Emplacements connus (rétro-ingénierie, à utiliser avec prudence) :

| Emplacement | Rôle |
|---|---|
| `0x1c8` | NewScreen(1) |
| `0xe34` | `n` → adresse d'une zone mémoire ; `0xe34(4)` = tampon d'écran 240×280×2 |
| `0x1ac` | OpenBG(couche, &{w, h, fmt=4, tampon}) |
| `0x1b4` | ClearBG(couche) |
| `0x1bc` | FillTextBlock(couche, &{x, y, w, h}, couleur) : remplit un rectangle |
| `0x107c`, `0x3ac`, `0x1528`, `0x1580`, `0x3f8` | séquence d'allumage de l'affichage (voir `hello.c`) |
| `0x1dc` | rafraîchir l'écran |
| `0x3f4` | lire l'événement suivant (0 = aucun) |
| `0x1564` | déclarer des zones tactiles (table, nombre) |
| `0x65c` | SetSystemClock(MHz) : `0x0C`, `0x24`, `0x30`, `0x54`, `0x60` |
| `0x670` | compteur de temps, **décroissant**, environ 1 tic/ms |
| `0xe04` / `0xe10` | malloc / free du système |
| `0x7b8` | open(chemin, mode) : `0` = lecture, `0x402` = créer/écrire ; chemins `A:\...` |
| `0x7bc` / `0x7c0` / `0x7c4` / `0x7c8` | close / read / write / seek(fd, pos, 0) |
| `0x7cc` | supprimer un fichier |
| `0x7dc` | changer de dossier |
| `0x7ec` / `0x7f0` | findfirst(motif, bloc, 0x77) / findnext(bloc) : 0 = trouvé, nom à bloc+0xE (bloc de 0x11C octets) |
| `0x7c` | bip système (id, ex. `0x800C`) |

### Écran

- 240×280 pixels, couleurs **RGB555** sur 16 bits : `0x7C00` rouge, `0x03E0` vert, `0x001F` bleu, `0x7FFF` blanc.
  Le bit 15 rend le pixel transparent.
- Une fois `OpenBG` fait, on peut aussi écrire directement les pixels dans le tampon de la couche :
  `u16 *fb = (u16 *)0xe34(4)`, puis `fb[y * 240 + x]`, et appeler `0x1dc` pour rafraîchir.

### Événements

| Code | Signification |
|---|---|
| `0xF0A10000`, `0xF0A00002` | le système demande de quitter |
| `0x5xxxxxxx` | bouton physique (`0x5000010E`) : quittez aussi sur ces codes |
| `0x31000000 \| y<<12 \| x` | doigt posé |
| `0x33000000 \| y<<12 \| x` | doigt déplacé (zone de type « glisser ») |
| `0x30000000 \| y<<12 \| x` | doigt levé |

Pour recevoir le tactile, déclarez une zone de 0x18 octets
`{u8 type, pad; s16 x, y, w, h, délai_min, délai_max, inutilisé; s32 seuil; u32 événement}`. Le type 0
(glisser) envoie les codes ci-dessus. Exemple, une zone plein écran :
`{0, 0, 0, 0, 240, 280, 0, 2000, 0, 1, 0x33000000}` passée à `0x1564(zones, 1)`.

### Fichiers

Le disque de la montre s'appelle `A:` vu de la montre. `C:` n'est pas accessible pendant qu'un programme tourne.
Écrire un journal dans `A:\MONLOG.TXT` reste le moyen le plus simple de déboguer : on le relit ensuite sur le PC.

## 8. Désinstaller

Supprimez `VTE_DATA\LL\APPS\58-575203-200-999.kpa` de la montre, puis les `.BIN` de la racine si vous le
souhaitez.

## 9. Dépannage

| Symptôme | Cause probable |
|---|---|
| Le Launcher n'apparaît pas | fichier mal placé (il doit être dans `VTE_DATA\LL\APPS\`), langue de la montre absente du jeu hôte (le -317 contient EN/FR/ES/NL/IT/DE), ou montre pas redémarrée |
| Il apparaît sous un autre nom ou dans une autre catégorie | mauvais fichier hôte : utilisez bien le **-317** |
| Bande rouge | le `.BIN` n'est pas lié à `0x3C1100` ou dépasse 768 Ko |
| Écran noir, montre figée | programme planté (`BLX`, pile, mémoire écrasée…). Utilisez l'**interrupteur au dos de la montre** pour la redémarrer : rien n'est abîmé |
| Le Launcher disparaît après une synchronisation | réaction du logiciel VTech au numéro -999 encore inconnue : recopiez le fichier |

## 10. Comment ça marche

- Une application `.kpa` contient un en-tête `VTKiDi`, un bloc d'informations en clair à `0x600` (table des
  sections, catégorie `GAME`, numéro, langues), puis une charge utile à `0xA00`. Celle-ci est brouillée par
  secteur de 512 octets : `mot_clair = mot ^ masque[i] ^ n°_de_secteur`.
- Le masque est propre à chaque application. `tools/kpa_tool.py` le retrouve à partir des secteurs de
  remplissage.
- La section `0x8000` contient le code ARM, copié à `0x2E0000` puis exécuté. La montre ne vérifie pas son
  contenu : le chargeur contrôle seulement que le fichier fait plus de 255 octets.
- Pour dresser la liste des applications, la montre vérifie la forme du paquet et la langue, mais **ni le nom
  du fichier ni le numéro**.
- `tools/mkkpa.py` construit donc un paquet minimal. Il reprend l'en-tête et le bloc d'informations de la -317,
  y met le numéro `-999`, et réécrit les tables de sections :
  - `0x8000` : le code ;
  - `0x8012` à `0x8018` : les titres du menu, une section par langue ;
  - `0x801B` : l'icône, en 64×64 et 128×128 (cette dernière rangée en 4 tuiles de 64×64), 4 octets A, B, G, R
    par pixel.

  Le menu ne lit rien d'autre, et les sections de ressources des jeux (`0x8001`, `0x8002`, `0x8008`…) sont
  facultatives.
- `tools/launcher_icon.py` dessine l'icône en pixel art.
- Le Launcher déclare une carte mémoire dont la zone n°9 (768 Ko à `0x3C1100`) accueille les programmes. Il
  liste `A:\*.BIN` avec les fonctions `findfirst`/`findnext` du firmware, charge le fichier choisi à son adresse,
  met le `.bss` à zéro et y saute.

## 11. Limites de la v0.2

- 7 programmes au maximum, sans défilement.
- La fin d'un programme ramène au menu de la montre, pas au Launcher.
- Testé sur une seule montre, avec le catalogue français. On ne sait pas encore si un paquet construit pour
  une montre fonctionne sur une autre : voir l'[issue #1](https://github.com/ripleyXLR8/dx4-launcher/issues/1).
- Programme testé avec le Launcher : un portage de Doom (non inclus). L'exemple `HELLO.BIN` est construit
  selon les mêmes règles.

## Licence

MIT : voir [LICENSE](LICENSE). VTech et KidiZoom sont des marques de VTech Holdings ; ce projet n'est ni
affilié à VTech ni approuvé par VTech.
