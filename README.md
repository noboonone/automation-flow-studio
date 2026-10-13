# Automation Flow Studio

Add-on Home Assistant (et image Docker autonome) pour **schématiser** vos
automatisations : un graphe de nœuds, un éditeur visuel à formulaires et un
éditeur YAML, synchronisés dans les deux sens.

## Installation

### A. Add-on local (le plus simple)

1. Copiez le dossier `automation_flow_studio/` dans le dossier `addons/`
   de votre installation HA (Samba, SSH ou l'add-on *File editor*).
2. Paramètres → Modules complémentaires → Boutique → ⋮ → **Vérifier les mises à jour**.
3. *Automation Flow Studio* apparaît en haut de la boutique → **Installer**.
4. Lancez-le : une icône **Flow Studio** s'ajoute à la barre latérale.

En add-on, l'accès à Home Assistant passe par le jeton du Supervisor : rien à
configurer, l'interface est servie par l'ingress (pas de port à ouvrir).

### Première connexion

Au premier démarrage, si aucun compte n'existe, l'application affiche un
**écran d'installation** : création de l'identifiant et du mot de passe, puis
URL de l'API Home Assistant (`…:8123/api`) et jeton d'accès longue durée, avec
un **test de connexion** au moment de l'enregistrement (message explicite si
l'URL n'a pas le `/api` final). L'écran se verrouille ensuite : dès qu'un
compte existe, `/setup` répond 403 et l'accès passe par la **page de connexion**
(cookie de session HttpOnly, 30 jours).

Tout est enregistré dans `<AFS_DATA_DIR>/settings.json` (droits 600) — donc
dans le volume `/data`, qui survit à une reconstruction de l'image. Les
variables d'environnement `AFS_AUTH_*` / `AFS_HA_*` gardent la priorité si
elles sont posées ; le bouton **⚙ Réglages** de la barre du haut permet de
changer l'URL HA, le jeton, l'identifiant ou le mot de passe sans toucher au
serveur. Le jeton n'est jamais renvoyé par l'API (seulement « posé / non posé »)
et le mot de passe est stocké haché (PBKDF2-SHA256, 200 000 itérations).

### B. Dépôt GitHub

1. Poussez le contenu du dossier (avec `repository.yaml` à la racine) sur un dépôt.
2. Boutique → ⋮ → **Dépôts** → collez l'URL → Ajouter → Installez.

### C. Docker autonome (n'importe quel Ubuntu)

```bash
cd automation_flow_studio
./install.sh          # crée le .env, construit et démarre le conteneur
```

`install.sh` utilise `docker compose` v2 s'il est présent, sinon l'ancien
`docker-compose`, sinon se rabat sur `docker build` + `docker run` — donc il
fonctionne sur une machine où seul `docker.io` est installé.

Le YAML produit en mode « fichier » est écrit dans `AFS_OUTPUT_DIR` (défaut
`/config` dans le conteneur) ; le dossier de l'hôte monté dessus est
`AFS_OUTPUT_DIR_HOST` (défaut `./config`). Le fichier survit donc aux
reconstructions du conteneur.

## Options (env / options d'add-on)

| Variable | Défaut | Rôle |
|---|---|---|
| `AFS_DEPLOY_MODE` | `file` (conteneur) / `api` (add-on) | `api` = écrit dans HA via l'API, `file` = écrit un YAML |
| `AFS_SYNTAX` | `modern` | `modern` (`triggers/conditions/actions`) ou `legacy` |
| `AFS_HEAD_CONDITIONS` | `false` | regroupe les conditions en tête d'automatisation |
| `AFS_OUTPUT_FILE` | `automations_flow_studio.yaml` | nom du fichier écrit |
| `AFS_OUTPUT_DIR` | `/config` | dossier de sortie (dans le conteneur) |
| `AFS_OUTPUT_DIR_HOST` | `./config` | dossier de l'hôte monté sur `/config` (compose/install.sh) |
| `AFS_AUTO_RELOAD` | `true` | recharge les automatisations après écriture |
| `AFS_AUTH_USER` / `AFS_AUTH_PASSWORD` | vide | identifiant + mot de passe, **prioritaires** sur `settings.json` (sinon le compte se crée sur l'écran d'installation) |
| `AFS_HA_URL` / `AFS_HA_TOKEN` | vide | HA distant, **prioritaires** sur `settings.json` (le jeton reste côté serveur) |
| `AFS_SETTINGS_FILE` | `<AFS_DATA_DIR>/settings.json` | emplacement du fichier de réglages (tests) |

## Mise à jour

Chaque version est livrée aussi en archive `automation_flow_studio-<version>.tar.gz`
(avec son `sha256sum`) et, pour les correctifs, en `PATCH_<version>_<sujet>.diff`
à relire avant copie.
