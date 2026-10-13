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
| `AFS_AUTH_USER` / `AFS_AUTH_PASSWORD` | vide | active l'authentification HTTP Basic si les deux sont posés |
| `AFS_HA_URL` / `AFS_HA_TOKEN` | vide | HA distant en mode `api` (le jeton reste côté serveur) |

## Mise à jour

Chaque version est livrée aussi en archive `automation_flow_studio-<version>.tar.gz`
(avec son `sha256sum`) et, pour les correctifs, en `PATCH_<version>_<sujet>.diff`
à relire avant copie.
