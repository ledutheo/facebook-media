# facebook-media

Extrait **uniquement les médias** (photos, vidéos, audios) d'un export de données Facebook.

- Ignore complètement les `.json`, `.html`, métadonnées et fichiers texte.
- Zéro dépendance.
- Réutilisable, non personnel.
- Gère les structures classiques des exports Facebook (`your_facebook_activity`, `posts/media`, `files/`, etc.).
- Supporte le tri par année (`--by-year`).

## Pourquoi ?

Les exports Facebook contiennent des centaines (parfois des milliers) de fichiers HTML + JSON pour la navigation dans l'interface. Ce script garde **seulement** les vrais médias.

## Installation

```bash
git clone git@github.com:ledutheo/facebook-media.git
cd facebook-media
chmod +x facebook-media.sh facebook-media.py
```

## Usage

```bash
# Basique
./facebook-media.sh ~/Downloads/facebook-theogontier1-2026-...

# Avec tri par année (recommandé)
./facebook-media.sh ~/Images/Reseau\ social\ export/facebook-* --by-year -o ~/fb-medias

# Tout à plat + par année
./facebook-media.sh export-facebook --flatten --by-year -o sortie

# Voir sans copier
./facebook-media.sh . -n -v
```

### En Python directement

```bash
python3 facebook-media.py /chemin/export-facebook -o ~/facebook-media
python3 facebook-media.py export1 export2 --by-year -o medias
```

## Tri par année (`--by-year`)

L'année est déterminée dans l'ordre :

1. Année présente dans le nom de fichier ou les dossiers du chemin
2. Dates trouvées dans les fichiers `.html` à proximité du média (très efficace sur les exports Facebook)
3. Date de modification du fichier (fallback, souvent imprécis)

Résultat typique :
```
facebook-media/
  2015/
    ...
  2018/
    ...
  2022/
    ...
  date_inconnue/   (si rien trouvé)
```

## Ce qui est extrait

- Photos : `.jpg .jpeg .png .gif .webp ...`
- Vidéos : `.mp4 .mov .avi .mkv .webm ...`
- Audio : `.mp3 .m4a .aac ...`

## Structure

Le script préserve une structure relative nettoyée par défaut.

`--flatten` met tout au même niveau (avec renommage en cas de collision).

`--by-year` est indépendant et crée des sous-dossiers par année.

## Licence

MIT
