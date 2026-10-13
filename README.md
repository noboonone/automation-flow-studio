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

### B. Dépôt GitHub

1. Poussez le contenu du dossier (avec `repository.yaml` à la racine) sur un dépôt.
2. Boutique → ⋮ → **Dépôts** → collez l'URL → Ajouter → Installez.

### C. Docker autonome

