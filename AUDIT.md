# Audit Linux — Hub Système (Hub-Systeme-Linux)

Date : 2026-12-13 · Branche : `verif/linux-audit` (base `main` @ `6c390c7`, VERSION 1.1.5)
Machine : CachyOS, noyau 7.3.8, Python 3.14, GTK 4.24 / libadwaita 1.10.

Légende : ✅ vérifié en le lançant · 🔧 corrigé sur cette branche · ⚠️ reste à faire · ❓ décision produit

---

## 1. Build depuis zéro

| Étape | Résultat |
|---|---|
| `python3 -m venv` + `pip install -r requirements.txt` (psutil, PyGObject compilé) | ✅ OK, `import gi, Gtk 4, Adw, psutil` fonctionne |
| `bash install.sh --skip-deps` (HOME jetable, avec rsync) | ✅ OK |
| `install.sh` **sans rsync** (repli `cp`) | 🔧 **cassé** : `ui_kit/` n'était pas copié → `ModuleNotFoundError: No module named 'ui_kit'` au lancement (reproduit). Corrigé + `MANIFEST` complété |
| `install.sh` sans `--skip-deps` | non lancé (installerait des paquets système, interdit pendant l'audit). Code relu : 🔧 `pacman -Sy --needed` (mise à jour partielle Arch) → `pacman -S --needed` |
| `bash packaging/build-flatpak.sh` (runtime GNOME 49) | ✅ OK, bundle 352 Kio, `desktop-file-validate` + `appstreamcli validate` OK |
| `make help / version / flatpak` | ✅ (`make flatpak` = script ci-dessus). `make dist` / `make deb` : voir §6 (chemins non-Flatpak) |
| Tests existants (`pytest tests`) | ✅ 139/139 avant, **190/190** après ajout de `tests/test_audit_critical.py` |

⚠️ Le module `python3-psutil` du manifeste fait `pip install` **avec réseau pendant le build** (`--share=network` en build-args) : build non reproductible, refusé par Flathub. À remplacer par une source `type: file` (sdist psutil + sha256).

## 2. Lancement et écrans (✅ vérifié en le lançant)

L'app a tourné depuis les sources dans un kwin_wayland headless (bus D-Bus isolé) et dans GTK Broadway. Un faux `pkexec` (qui journalise et refuse) était placé en tête de PATH : aucune élévation réelle n'a eu lieu, et aucun écran ne lance `pkexec` tout seul à l'ouverture.

Les 13 pages s'ouvrent sans exception Python et affichent des données réelles. Les captures ont été vérifiées une à une :
Tableau de bord (santé, alertes, uptime, charge, batterie, clichés, SMART, jauges) · Fiche (identité, matériel, stockage, export JSON/CSV) · Processus (tri CPU/RAM/Nom, Terminer) · Services (filtres actifs/enabled/échec) · Démarrage · Timers · Paquets (pacman + flatpak, orphelins, MAJ) · Nettoyeur · Espace disque · Journaux (journald, filtres de priorité, recherche, suivre, admin) · Outils (rapport HTML, plugins) · Clichés (snapper, 4 clichés listés) · Sessions.
Choix de langue FR/EN au premier lancement : OK.

Fonctions critiques testées en réel : kill d'un processus lancé par le test (SIGTERM et SIGKILL), lecture journald, `du` réel sur un dossier temporaire.
Non exécutées en réel, par sécurité : désinstallation de paquet, MAJ, nettoyage, restauration de cliché, actions systemd. Pour celles-là, les tests vérifient l'argv exact et la validation des entrées.

Défauts visuels relevés (⚠️, mineurs) :
- Fiche → GPU affiche « NVIDIA NVIDIA GeForce RTX 4060 » (vendeur doublé) ; « Version — » sur distro rolling (pas de `VERSION_ID`).
- Nettoyeur : « Cache utilisateur (~/.cache) » **coché par défaut** (ici 33 Gio, tout `~/.cache`). À décocher par défaut ou à limiter.
- Clichés : le cliché `0 current` propose « Restaurer », ce qui n'a pas de sens.
- Broadway (`gtk4-broadwayd`) plante sur la page Processus (assertion GTK `reused_node->consumed`) : bug GTK, pas de l'app.

Températures 🔧 (vérifié dans le Flatpak installé, comparé à `sensors` / `nvidia-smi`). Machine sans aucun `thermal_zone*`, capteurs dans hwmon : k10temp, nvme, nct6687, r8169, batterie de manette.
- **Avant** : la jauge « Temp. », la ligne « Température » du CPU, le score de santé et l'alerte de température prenaient le *premier* capteur trouvé, ici le **SSD NVMe** (43,9 °C affichés pour un CPU à 59 °C). Les hwmon étaient triés alphabétiquement (`hwmon10` avant `hwmon2`).
- **Après** : `core/sensors.py` reconnaît les puces : CPU (k10temp/zenpower/coretemp…, Tctl/Tdie/Package), NVMe (Composite, une ligne par disque), carte mère (nct/it87/… avec préférence SYSTIN/System/PCH/Diode, ce qui exclut les thermistances flottantes de nct6687 à 94 °C) et GPU (`nvidia-smi`, sinon amdgpu/i915 en hwmon). Lecture seule, aucun appel réseau. La liste « Capteurs » du tableau de bord commence par ce résumé. Tri hwmon numérique ; champ `chip` dans les deux lecteurs (natif psutil/sysfs et sonde hôte Flatpak).
- Tests : `tests/test_sensors.py` (faux sysfs reproduisant cette machine, Intel coretemp, portable ACPI seul, amdgpu, nvidia-smi présent/absent).

## 3. Tests ajoutés — `tests/test_audit_critical.py` (51 tests)

Kill de processus (processus enfant réel, PID 0/1/-1/self, signaux), escalade Flatpak `kill`, désinstallation pacman/flatpak (argv exact, injection d'options/shell refusée), vérification des MAJ pacman, journald (bornage, nettoyage, détection droits, voie pkexec), parsing `du` (mock + réel), rollback snapper, URLs de l'updater, validateurs d'identifiants, packaging (`install.sh`, `MANIFEST`, manifeste Flatpak).
18 de ces tests échouaient sur `main`. Le test `refuses_self` **tuait pytest lui-même** : `kill_process(os.getpid())` était accepté.

## 4. Manifeste Flatpak

- app-id `org.mraurevox.HubSysteme` : cohérent (manifeste, .desktop, metainfo, icônes, updater).
- Runtime : `org.gnome.Platform//49` est **EOL sur Flathub depuis le 18 oct. 2026**. 🔧 Passé à **GNOME 51** (dernier) ; rebuild et lancement vérifiés (§8).
- `finish-args` :

| Permission | Utilisée par | Décision |
|---|---|---|
| `--talk-name=org.freedesktop.Flatpak` | `flatpak-spawn --host` (`core/host.py`, `core/updater.py`) : processus, services, journald, paquets et pkexec s'exécutent sur l'hôte | Gardée. C'est par nature un **échappement complet du sandbox**, inhérent à un outil d'administration système. |
| `--socket=session-bus`, `--socket=system-bus`, `--system-talk-name=PolicyKit1/systemd1` | aucun code D-Bus (pkexec/systemctl tournent sur l'hôte) | 🔧 **Retirées** |
| `--share=network` | updater GitHub ; `link_status` (UDP connect sans envoi) | Gardée (vérif. de MAJ) |
| `--filesystem=host` | accès direct uniquement à `~/.cache`, `~/.mozilla`, `~/.config/autostart`, `~/Documents` (exports), données de l'app | ⚠️ Trop large. Remplaçable par `xdg-cache`, `~/.mozilla`, `xdg-config/autostart`, `xdg-documents`. Non changé ici : gain réel faible (le talk-name Flatpak donne déjà tout), et ça demande un test fonctionnel du Nettoyeur en Flatpak. |
| `--talk-name=org.freedesktop.Notifications` | `Gio.Notification` passe par le portail | ⚠️ Probablement superflue |
| `xdg-config/hub-systeme:create`, `xdg-data/hub-systeme:create`, ipc, wayland, fallback-x11, dri | données de l'app, GTK | Gardées |

Bugs fonctionnels propres au Flatpak (⚠️, code exécuté dans le sandbox au lieu de l'hôte) :
`core/backup.py:69` lit le `/proc/mounts` du sandbox, donc le mauvais outil de sauvegarde est choisi. `core/backup.py:316` lance Btrfs Assistant sans le router vers l'hôte. `core/cleaner.py` : `/var` et `/tmp` du sandbox, donc tailles fausses et nettoyage `/tmp` sans effet. `core/disk_usage.py` valide le chemin dans le sandbox mais lance `du` sur l'hôte.

## 5. Sécurité

**Secrets** : rien trouvé dans les fichiers suivis ni dans tout l'historique (26 commits). Motifs recherchés : token/api_key/secret/password, `ghp_`, `github_pat_`, `BEGIN … PRIVATE`, `AKIA`, `sk-`.

**Shell / injection** : pas de `shell=True` ; tous les `pkexec` passent un argv en liste. Le code `python3 -c` (power, cleaner) est statique ou issu d'une liste blanche. Scripts générés : valeurs semver ou `_shell_quote`.

Corrigé 🔧 :
1. **Kill** : PID 1 accepté (seul le kill d'arbre l'excluait), PID de l'app elle-même accepté, signal numérique arbitraire accepté. En Flatpak, *tout* échec de `kill`, y compris « No such process », était rejoué en root via `pkexec kill`. On n'escalade plus que sur EPERM (sortie en `LC_ALL=C`).
2. **Snapper** : si `snapper rollback` échouait, y compris quand l'utilisateur annulait pkexec (126), l'app enchaînait sur `snapper undochange N..0`, une autre opération destructive non confirmée. Elle s'arrête maintenant sur 126/127.
3. **pacman** : la vérif. des MAJ faisait `pkexec pacman -Sy` puis `pacman -Qu`, une mise à jour partielle (non supportée sur Arch, peut casser le système au prochain `-S`). Remplacé par `checkupdates` (base temporaire, sans root) ou `pacman -Qu` seul.
4. **Injection d'options** : noms d'unités et ids de session envoyés à `pkexec systemctl` / `loginctl` pouvaient commencer par `-`. C'est refusé désormais ; les noms échappés `\x2d` restent acceptés.
5. **Updater** : les URLs issues de l'API GitHub étaient insérées **sans guillemets** dans les commandes à copier-coller, et la validation ne refusait ni `..`, ni `;`, ni `$( )`, ni les espaces. Jeu de caractères strict ajouté, plus guillemets.

Reste ⚠️ :
- Aucune vérification d'intégrité (sha256/signature) du `.flatpak` ni d'`INSTALLER-RACCOURCI-FLATPAK.sh`, que l'utilisateur exécute avec `bash` : la confiance repose sur TLS et sur le compte GitHub. Publier un `SHA256SUMS` et l'afficher dans la commande.
- « Suivre » le journal en mode admin : `terminate()` vise `pkexec`/`flatpak-spawn` ; le `journalctl -f` root survit jusqu'au prochain SIGPIPE (`ui/main_window.py:1655`).
- Nettoyeur root : supprime sous `/var/log` tout fichier `*.1`…`*.7`, `*.old`, `*.gz`, `*.xz`, ce qui est plus large que les logs tournés (`core/cleaner.py:279`).
- Kill par PID nu : course possible avec la réutilisation d'un PID entre l'affichage et la confirmation (vérifier `create_time` avant d'envoyer le signal).
- Code mort accessible à personne : pages Réseau/Sécurité (`ui/main_window.py:1889, 2358`), `fleet`, `users.lock_user`, `power.set_governor`, `firewall`, `network_ctl.wifi_connect` (qui mettrait le mot de passe Wi-Fi dans l'argv). À supprimer ou à déplacer vers les hubs dédiés.

**Réseau — « 100 % local »** 🔧 : sur `main`, l'app faisait **au démarrage, par défaut**, un GET vers `api.github.com/repos/Mr-Aurevo-X/Hub-Systeme-Linux/releases/latest` (puis `?per_page=5`), avec IP et `User-Agent: HubSysteme/<version>` (`auto_update_on_startup=True`). **Décision utilisateur appliquée : opt-in.** Désormais :
- défaut `False` ;
- au premier lancement et pour les réglages existants sans la clé, la case est décochée (seul un `true` explicite la garde active) ;
- aucun appel réseau au démarrage par défaut ;
- vérif. hors fil UI (`run_in_thread`), timeout HTTP 15 s ;
- texte mis à jour dans README, PRIVACY, LEGAL, CGU/RGPD in-app et metainfo ;
- tests dans `tests/test_update_optin.py`.

À noter : un réglage déjà enregistré par une version précédente avec `true` (l'ancien défaut, sauvegardé dans `settings.json`) reste actif.
Autres appels : `link_status` fait un UDP `connect(1.1.1.1:80)` qui n'envoie aucun paquet (simple lookup de route) ; lien Discord seulement au clic. Aucune télémétrie.
⚠️ **Réglage GitHub, non modifié (consigne)** : la description du dépôt dit encore « 100% local ». Avec l'opt-in, c'est exact par défaut ; suggestion : « local-first ; vérif. de MAJ GitHub optionnelle ».

## 6. Cohérence

- **Version** : `VERSION` = metainfo (`1.1.5`, 2026-09-20) = README (liens v1.1.5) = release GitHub `v1.1.5` (Latest, assets `.flatpak` + `INSTALLER-RACCOURCI-FLATPAK.sh` + `LEGAL.md`) ✅. `chrome_config.APP_VERSION` lit `VERSION` ✅. `MANIFEST` n'a pas de version.
- **`Mr-Aurevo-X/linux-flatpak-releases`** (lu sans modifier) : Hub Système **n'y figure pas** (seul Crypto Tracker ; les LEGAL concernent UtilKit / Gest Linux Pro). La release vit sur `Hub-Systeme-Linux` lui-même. ❓ Choisir un canal unique et l'indiquer dans les deux README.
- **Liens** 🔧 : `install.sh`, `packaging/COMPAT.md`, `FLATHUB.md`, `sync-public-readmes.sh` et `public-readme-native.md.in` pointaient vers `Mr-Aurevo-X/Hub-Systeme`, qui est le **hub Windows** (PC Command). Corrigés vers `Hub-Systeme-Linux`.
- **Licence** 🔧 : GPL-3.0-or-later partout, et le dépôt Linux l'a toujours été (aucune version PolyForm dans l'historique). Jeu de fichiers aligné sur le hub Windows `Hub-Systeme`, adapté à Linux/Flatpak : `LICENSE` (texte GPL-3.0 identique à la référence), `LICENSE.fr.md`, `NOTICE`, `PRIVACY.md`, `SECURITY.md`, `TERMS.md`, `THIRD_PARTY_NOTICES.md`, `TRADEMARK.md`, tous embarqués dans le Flatpak et dans `MANIFEST`. Mis en cohérence : `COPYRIGHT`, `LEGAL.md` (la restriction d'usage « personnel ou professionnel… », contraire à la GPL, est retirée), `ui_kit/legal/licenses.md`, en-têtes SPDX ajoutés aux 4 scripts qui n'en avaient pas, `project_license` du metainfo (déjà GPL-3.0-or-later). Le « Logiciel propriétaire » des modèles `packaging/public-readme-*.md.in` concerne **Crypto Tracker** (README multi-apps), pas Hub Système : pas de contradiction.
⚠️ **Topic GitHub `polyform-noncommercial`** sur le dépôt : contradictoire avec la GPL. **Non modifié** (consigne : rien changer sur GitHub) ; à retirer à la main.
- **Noms hérités** ⚠️ : `Makefile` `APP_NAME := Gest_Linux_Pro`, en-tête de `MANIFEST`, `COMPAT.md` « MAJ auto via API Gest_Linux_Pro », logger `gest.updater`. COMPAT.md mentionne encore « runtime GNOME 49 ».
- README 🔧 : réécrit **en anglais**, avec la même structure que le README Windows (accroche, badges release / licence / « Linux (Flatpak) », Features, Install Flatpak uniquement, Privacy, License). Les liens d'install pointent toujours vers la release publiée v1.1.5.

### Chemins de release non-Flatpak (décision produit : Flatpak uniquement) ❓

À retirer ou à assumer explicitement. Rien n'a été supprimé sur cette branche :
1. `Makefile` cible `dist` → tarball `Gest_Linux_Pro-<v>.tar.gz` ; `MANIFEST` « Files included in Gest_Linux_Pro release tarballs ».
2. `Makefile` cible `deb` + `packaging/build-deb.sh` → `.deb`.
3. `core/updater.py` canal **`native`** : API `Mr-Aurevo-X/linux-releases`, asset `Gest_Linux_Pro-<v>.tar.gz`, `install_native_tarball()` (choisi quand l'app ne tourne pas en Flatpak).
4. `install.sh` / `uninstall.sh` / `INSTALLER-RACCOURCI.sh` : installation native dans `~/.local` (utile en dev, mais présentée comme canal d'install).
5. `packaging/public-readme-native.md.in` et `sync-public-readmes.sh` (`put_legal_file "Mr-Aurevo-X/linux-releases"`).

## 7. Divers

- Le disque USB `BackPasUp` (/dev/sde, ntfs3) a renvoyé des erreurs d'I/O puis s'est déconnecté pendant l'audit. Le travail a été refait dans `~/Documents/portage/Hub-Systeme-Linux`. Vérifier le checkout d'origine sur ce disque avant de s'en resservir.

## 8. Rebuild Flatpak après corrections ✅

Manifeste corrigé (runtime **GNOME 51**, sans `system-bus` / `session-bus`) : `packaging/build-flatpak.sh` → OK, `desktop-file-validate` + `appstreamcli` OK.
Lancé depuis le dossier de build (`flatpak-builder --run`, sans installer, pour ne pas écraser le 1.1.5 installé) dans un kwin_wayland headless : `is_flatpak=True`, les **13 pages** s'ouvrent sans exception. Elles affichent bien les données de **l'hôte** via `flatpak-spawn --host` : processus hôte, services systemd, journald, paquets pacman + flatpak, clichés snapper. Retirer l'accès complet au bus ne casse donc rien.

⚠️ `packaging/COMPAT.md` dit encore « runtime GNOME 49 ». C'est exact pour le bundle 1.1.5 publié ; à passer à 51 lors de la prochaine release (bump VERSION + metainfo).

## Publication 1.1.6 (2026-12-13, feu vert utilisateur)

- Historique scanné avant publication : `gitleaks detect --log-opts=--all` → aucune fuite ; aucun `.env` / clé ; seules adresses e-mail = auteurs de commits (noreply + adresse d'auteur), plus une URL de test `user:pass@github.com`.
- Contrôle de MAJ : `update_channel()` renvoie toujours `flatpak`, donc l'appel vise uniquement `Mr-Aurevo-X/Hub-Systeme-Linux/releases/latest` (puis `?per_page=5` en cas de 502/504). Les constantes `NATIVE_*` (`linux-releases`, `Gest_Linux_Pro`) sont du code mort hérité, jamais appelé ; laissé tel quel (tests existants).
- VERSION 1.1.6, metainfo `<release>`, `CHANGELOG.md` (créé), liens README → v1.1.6, `COMPAT.md` → runtime 51.
- Réglage existant `auto_update_on_startup: true` de l'utilisateur : **non forcé** à false (pas de réponse à cette question).
