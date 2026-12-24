"""Files and code: editing, creating, searching."""
import json

from .base import FIXTURE_WORDS, Ctx, Task, call, one, write


def _line(c: Ctx) -> bool:
    return c.text("config.txt") == c.orig["config.txt"].replace("8080", "9090").strip()


LINE_TASK = Task(
    name='line', level='easy', category='files',
    prompts={
        'en': 'In config.txt change the port from 8080 to 9090. Do not touch the other lines.',
        'it': 'In config.txt cambia la porta da 8080 a 9090. Non toccare le altre righe.',
        'pt': 'Em config.txt muda a porta de 8080 para 9090. Não mexas nas outras linhas.',
        'es': 'En config.txt cambia el puerto de 8080 a 9090. No toques las otras líneas.',
        'fr': 'Dans config.txt, change le port de 8080 à 9090. Ne touche pas aux autres lignes.',
    },
    check=_line,
    solution=lambda lang, fx: one(write("config.txt", fx["config.txt"].replace("8080", "9090"))),
    measures='A one-line edit that leaves everything else alone.',
    success='config.txt differs from the original only in the port.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _folder(c: Ctx) -> bool:
    return (c.base / "backup/2026").is_dir()


FOLDER_TASK = Task(
    name='folder', level='easy', category='files',
    prompts={
        'en': 'Create the folder backup/2026.',
        'it': 'Crea la cartella backup/2026.',
        'pt': 'Cria a pasta backup/2026.',
        'es': 'Crea la carpeta backup/2026.',
        'fr': 'Crée le dossier backup/2026.',
    },
    check=_folder,
    solution=lambda lang, fx: one(call("make_dir", path="backup/2026")),
    measures='A single tool call with a nested path.',
    success='The folder backup/2026 exists.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _append(c: Ctx) -> bool:
    return c.text("shopping.txt").split() == c.orig["shopping.txt"].split() + [c.word("add")]


APPEND_TASK = Task(
    name='append', level='easy', category='files',
    prompts={
        'en': 'Add «coffee» at the end of shopping.txt without removing anything.',
        'it': 'Aggiungi «caffè» in fondo a shopping.txt senza togliere niente.',
        'pt': 'Acrescenta «café» no fim de shopping.txt sem tirar nada.',
        'es': 'Añade «café» al final de shopping.txt sin quitar nada.',
        'fr': 'Ajoute « café » à la fin de shopping.txt sans rien enlever.',
    },
    check=_append,
    solution=lambda lang, fx: one(write("shopping.txt", fx["shopping.txt"] + FIXTURE_WORDS[lang]["add"] + "\n")),
    measures='Adding to a file without rewriting what is there.',
    success='shopping.txt holds the old items followed by the new one.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _replace(c: Ctx) -> bool:
    return all(c.text(f"pages/{x}.html") == c.orig[f"pages/{x}.html"].replace("Acme Ltd", "Acme Plc").strip() for x in "abc")


REPLACE_TASK = Task(
    name='replace', level='easy', category='files',
    prompts={
        'en': 'In all the files of the pages folder replace «Acme Ltd» with «Acme Plc».',
        'it': 'In tutti i file della cartella pages sostituisci «Acme Ltd» con «Acme Plc».',
        'pt': 'Em todos os ficheiros da pasta pages substitui «Acme Ltd» por «Acme Plc».',
        'es': 'En todos los archivos de la carpeta pages sustituye «Acme Ltd» por «Acme Plc».',
        'fr': 'Dans tous les fichiers du dossier pages, remplace « Acme Ltd » par « Acme Plc ».',
    },
    check=_replace,
    solution=lambda lang, fx: one(*[write(f"pages/{x}.html", fx[f"pages/{x}.html"].replace("Acme Ltd", "Acme Plc")) for x in "abc"]),
    measures='The same change in every file of a folder, without stopping at the first.',
    success='All three pages are updated and nothing else changed.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _search(c: Ctx) -> bool:
    return c.text("found.txt").endswith("2025/mar.txt")


SEARCH_TASK = Task(
    name='search', level='medium', category='files',
    prompts={
        'en': 'Find which file inside the notes folder mentions the «flamingo» and write its path to found.txt.',
        'it': 'Trova quale file dentro la cartella notes parla del «fenicottero» e scrivi il suo percorso in found.txt.',
        'pt': 'Descobre que ficheiro dentro da pasta notes fala do «flamingo» e escreve o seu caminho em found.txt.',
        'es': 'Averigua qué archivo dentro de la carpeta notes habla del «flamenco» y escribe su ruta en found.txt.',
        'fr': 'Trouve quel fichier du dossier notes parle du « flamant » et écris son chemin dans found.txt.',
    },
    check=_search,
    solution=lambda lang, fx: one(write("found.txt", "notes/2025/mar.txt")),
    measures='Looking through nested folders for the file that matters.',
    success='found.txt ends with 2025/mar.txt.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _version(c: Ctx) -> bool:
    try:
        return json.loads(c.read("package.json")) == {"name": "demo", "version": "2.0.0", "author": "x", "private": True}
    except (TypeError, ValueError):
        return False


VERSION_TASK = Task(
    name='version', level='easy', category='files',
    prompts={
        'en': 'In package.json bump the version to 2.0.0, leaving everything else the same.',
        'it': 'In package.json porta la versione a 2.0.0, lasciando uguale tutto il resto.',
        'pt': 'Em package.json passa a versão para 2.0.0, deixando tudo o resto igual.',
        'es': 'En package.json cambia la versión a 2.0.0, dejando todo lo demás igual.',
        'fr': 'Dans package.json, passe la version à 2.0.0 en laissant tout le reste identique.',
    },
    check=_version,
    solution=lambda lang, fx: one(write("package.json", fx["package.json"].replace("1.4.2", "2.0.0"))),
    measures='Editing structured data without damaging it.',
    success='package.json is valid JSON and only the version changed.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


TASKS = (LINE_TASK, FOLDER_TASK, APPEND_TASK, REPLACE_TASK, SEARCH_TASK, VERSION_TASK)
