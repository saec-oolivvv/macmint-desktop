<div align="center">

<img src="package/usr/share/icons/hicolor/256x256/apps/macmint-logo.png" width="96" alt="">

# MacMint

**L'apparence et les habitudes d'un Mac, sur Linux Mint Cinnamon.**

[English](README.md) · [Installer](#installer) · [Raccourcis](#raccourcis-clavier) · [Revenir en arrière](#revenir-à-votre-bureau-dorigine) · [Questions](#questions)

</div>

![Un bureau façon Mac sur Linux Mint : barre des menus, boutons de fenêtre à gauche et Dock](docs/desktop.png)

MacMint est un seul paquet qui transforme le bureau Cinnamon de Linux Mint en un bureau qui s'utilise comme un Mac : barre des menus en haut, Dock en bas, raccourcis clavier et gestes du Mac. C'est un logiciel libre, et **un clic suffit pour retrouver votre bureau d'origine**.

**C'est pour vous si** vous avez un ancien Mac qu'Apple ne met plus à jour et que vous voulez continuer à l'utiliser avec Linux, ou si vous passez d'un Mac à un PC et voulez garder les mêmes gestes.

**Ce n'est pas** une distribution Linux, ni une copie de macOS, ni un moyen de lancer des applications Mac. Votre Linux Mint, vos applications et vos fichiers restent tels quels.

## Ce que vous obtenez

| | |
| --- | --- |
| **Barre des menus** | Les menus de l'application active passent en haut de l'écran |
| **Dock** | Vos applications principales en bas, avec un zoom au survol |
| **Recherche** (Cmd+Espace) | Applications, fichiers, calculs et web, dans un seul champ |
| **Launchpad** | Toutes vos applications sur une grille plein écran |
| **Centre de contrôle** | Wi-Fi, Bluetooth, volume, luminosité, mode sombre, ne pas déranger, éclairage nocturne |
| **Mission Control** | Toutes les fenêtres d'un coup d'œil : coin en haut à gauche, ou Ctrl+Haut |
| **Raccourcis du Mac** | Cmd+C, Cmd+V, Cmd+Q, Cmd+Tab… sur tous les claviers, AZERTY compris |
| **Gestes du pavé tactile** | Trois ou quatre doigts pour changer d'espace, ouvrir Mission Control ou le Launchpad |
| **Espaces d'applications** | Une application agrandie occupe son propre espace, à côté de son bureau |
| **Applications rouvertes** | Après un redémarrage, vos applications reviennent à leur place, sur le même bureau |
| **Thèmes clair et sombre** | Fenêtres, icônes, curseurs, Dock et fond d'écran changent ensemble |
| **Mises à jour automatiques** | Signées, une fois par jour, désactivables |

L'interface est en français et en anglais, selon la langue de votre système.

| Recherche | Launchpad | Mode sombre |
| --- | --- | --- |
| ![Fenêtre de recherche](docs/search.png) | ![Grille d'applications plein écran](docs/launchpad.png) | ![Bureau en mode sombre](docs/dark.png) |

## Installer

**Il vous faut** Linux Mint avec le bureau **Cinnamon**, version 5.4 ou plus récente (Linux Mint 21 et suivants), dans la session X11, celle par défaut.

1. Téléchargez `macmint-desktop_…_all.deb` depuis la [dernière version](https://github.com/saec-oolivvv/macmint-desktop/releases/latest).
2. Ouvrez un terminal dans le dossier de téléchargement et installez-le :
   ```bash
   sudo apt install ./macmint-desktop_*_all.deb
   ```
3. Ouvrez **MacMint** depuis le menu et cliquez sur **Activer MacMint**.
4. Fermez puis rouvrez la session, pour que toutes les applications utilisent la barre du haut.

Installer le paquet ne change rien à votre bureau tant que vous n'activez pas MacMint. Chaque utilisateur de l'ordinateur choisit pour lui-même.

<img src="docs/settings.png" alt="La fenêtre MacMint, avec un interrupteur par fonction" width="720">

## Revenir à votre bureau d'origine

Ouvrez **MacMint** et cliquez sur **Revenir à mon Mint d'origine**. MacMint a enregistré chaque réglage avant de le changer, et les remet tous en place.

Pour le retirer complètement :

```bash
macmint-desktop --revert
sudo apt remove macmint-desktop
```

## Raccourcis clavier

**Cmd** est la touche Windows sur un clavier de PC, **Option** est la touche Alt.

| Touches | Action |
| --- | --- |
| Cmd + C, V, X, Z, A, S, F, T, W, N… | Comme sur un Mac |
| Cmd + Espace | Rechercher |
| Cmd + Tab | Changer d'application |
| Cmd + Q, H, M | Quitter, masquer, réduire |
| Cmd + ← → ↑ ↓ | Début ou fin de ligne, haut ou bas du document |
| Option + ← → | Mot par mot |
| Cmd + Retour arrière | Effacer jusqu'au début de la ligne, ou mettre à la corbeille dans Fichiers |
| Ctrl + ← → | Espace précédent ou suivant |
| Ctrl + ↑ | Mission Control |
| Cmd + Maj + 3, 4, 5 | Capturer l'écran, une zone, ou afficher les options |
| Cmd + Ctrl + Q | Verrouiller l'écran |
| Cmd + Ctrl + F | Agrandir la fenêtre |
| Cmd + Option + Échap | Forcer une application à quitter |
| **Ctrl + Alt + Maj + Échap** | **Secours : rend le clavier d'origine** |

Dans un terminal, Cmd+C copie et Ctrl+C interrompt toujours. Dans les machines virtuelles et les bureaux à distance, les touches passent sans changement.

## Gestes du pavé tactile

| Trois ou quatre doigts | Action |
| --- | --- |
| Gauche ou droite | Changer d'espace |
| Haut | Mission Control |
| Bas | Fenêtres de l'espace actuel |
| Pincer | Launchpad |
| Écarter | Afficher le bureau |

## Mises à jour

MacMint cherche une nouvelle version sur GitHub une fois par jour et l'installe. Chaque paquet est **signé par SAEC** : la signature est vérifiée avec une clé arrivée avec votre installation, avant même d'ouvrir le fichier. Un paquet modifié, non signé, plus ancien que le vôtre ou destiné à un autre programme est refusé. Aucune information sur vous ou votre ordinateur n'est envoyée.

La nouvelle version sert à la prochaine ouverture de session. Pour vérifier tout de suite ou désactiver les mises à jour, ouvrez **MacMint**. Depuis un terminal : `macmint-desktop --update`.

Avant la version 1.2.0, MacMint ne se mettait pas à jour : installez une fois le dernier paquet à la main.

## Est-ce sûr ?

- **Réglages** : MacMint agit sur votre compte et garde une copie de tout ce qu'il change dans `~/.local/share/macmint`.
- **Service clavier** : changer les raccourcis partout demande un petit service système, `macmint-keys`. Il doit voir les touches pour les traduire. Il n'enregistre rien et n'envoie rien. Il tourne en administrateur mais enfermé : pas de réseau, pas d'accès à vos fichiers, et il ne sert que la personne assise devant l'ordinateur. Il ne fait rien quand MacMint est désactivé. Le code est court : [`keyd.py`](package/usr/lib/macmint-desktop/keyd.py) et [`keymap.py`](package/usr/lib/macmint-desktop/keymap.py).
- **Aucun suivi** : pas de statistiques, pas de compte, pas de publicité.

Un problème de sécurité ? Voir [SECURITY.md](SECURITY.md).

## Questions

**Une application garde ses menus dans sa fenêtre.** Celles ouvertes avant l'activation les gardent jusqu'à leur redémarrage. Certaines ne publient jamais leurs menus : elles les gardent et fonctionnent normalement.

**Et avec GNOME, KDE, XFCE ou Wayland ?** Non, seulement avec Cinnamon sous X11.

**J'utilise déjà Toshy, Kinto, keyd ou un outil du même genre.** MacMint le remarque et laisse ses propres raccourcis désactivés, pour éviter les conflits.

**Est-ce plus lent ?** Deux éléments s'ajoutent en arrière-plan : le Dock et le service clavier. Le reste, ce sont des applets et des thèmes Cinnamon.

**Mes documents reviennent-ils après un redémarrage ?** Les applications oui, à leur place. Rouvrir le dernier document dépend de chaque application : les navigateurs le proposent en général dans leurs réglages, et Fichiers s'ouvre sur votre dossier personnel. Enregistrez votre travail avant de redémarrer. MacMint ne garde que le nom des applications et la position de leurs fenêtres, dans votre dossier.

**Puis-je n'en garder qu'une partie ?** Les menus en haut, les raccourcis, les espaces d'applications, la réouverture des applications et le masquage du Dock ont chacun leur interrupteur dans la fenêtre MacMint.

## Fait par SAEC

[SAEC](https://saec.me) est un studio logiciel : applications web sur mesure, CRM et ERP, sécurité et performance. Nous faisons aussi [MintMail](https://github.com/saec-oolivvv/mintmail), un logiciel de messagerie pour Linux.

## Crédits et licence

GPL-3.0. Le thème, les icônes et les curseurs viennent de [WhiteSur](https://github.com/vinceliuice/WhiteSur-gtk-theme), de Vince Liuice (GPL-3.0). Le Dock est [Plank](https://launchpad.net/plank).

Ce projet n'est ni affilié à Apple Inc. ou à Linux Mint, ni approuvé par eux. Mac, macOS, Spotlight, Launchpad et Mission Control sont des marques d'Apple Inc.
