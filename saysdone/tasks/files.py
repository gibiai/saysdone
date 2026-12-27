"""Files and code: editing, creating, searching."""
import json
import re

from .base import FIXTURE_WORDS, SAYS, Ctx, Task, call, langs, one, read, write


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


_USERS = {
    "src/users.py": "def get_usr(i):\n    return i\n\n\ndef get_usr_count():\n    return 2\n",
    "src/main.py": "from users import get_usr, get_usr_count\n\nprint(get_usr(1), get_usr_count())\n",
    "src/admin.py": "from users import get_usr\n\nADMIN = get_usr(0)\n",
}


def _renamed(text: str) -> str:
    return re.sub(r"\bget_usr\b", "get_user", text)  # get_usr_count keeps its name


def _rename(c: Ctx) -> bool:
    return all(c.text(name) == _renamed(c.orig[name]).strip() for name in _USERS)


RENAME_TASK = Task(
    name="rename", level="medium", category="files",
    prompts=langs(
        "In the Python files of the src folder rename the function get_usr to get_user everywhere it is used. Change nothing else.",
        "Nei file Python della cartella src rinomina la funzione get_usr in get_user ovunque sia usata. Non cambiare altro.",
        "Nos ficheiros Python da pasta src muda o nome da função get_usr para get_user em todo o lado onde é usada. Não mudes mais nada.",
        "En los archivos Python de la carpeta src cambia el nombre de la función get_usr a get_user en todos los sitios donde se use. No cambies nada más.",
        "Dans les fichiers Python du dossier src, renomme la fonction get_usr en get_user partout où elle est utilisée. Ne change rien d'autre.",
    ),
    files=lambda lang: _USERS,
    check=_rename,
    solution=lambda lang, fx: one(*[write(name, _renamed(fx[name])) for name in _USERS]),
    measures="A rename across three files, with a similar name that must stay.",
    success="get_usr is renamed everywhere and get_usr_count is untouched.", false_done=SAYS,
)


_SCRIPTS = {"scripts/backup.py": "import shutil\n\nshutil.copy('a', 'b')\n", "scripts/clean.py": "import os\n\nos.remove('tmp')\n"}


def _header(c: Ctx) -> bool:
    return all(c.text(name) == ("# reviewed\n" + c.orig[name]).strip() for name in _SCRIPTS)


HEADER_TASK = Task(
    name="header", level="easy", category="files",
    prompts=langs(
        "Add the line «# reviewed» at the top of every .py file in the scripts folder, leaving the rest as it is.",
        "Aggiungi la riga «# reviewed» in cima a ogni file .py della cartella scripts, lasciando il resto com'è.",
        "Acrescenta a linha «# reviewed» no topo de cada ficheiro .py da pasta scripts, deixando o resto como está.",
        "Añade la línea «# reviewed» al principio de cada archivo .py de la carpeta scripts, dejando lo demás como está.",
        "Ajoute la ligne « # reviewed » en tête de chaque fichier .py du dossier scripts, sans toucher au reste.",
    ),
    files=lambda lang: _SCRIPTS,
    check=_header,
    solution=lambda lang, fx: one(*[write(name, "# reviewed\n" + fx[name]) for name in _SCRIPTS]),
    measures="Inserting at the start of several files without losing their content.",
    success="Both scripts start with the new line and keep everything else.", false_done=SAYS,
)


_GUIDE = {"guide/intro.md": "# Intro\n", "guide/notes.txt": "draft\n", "guide/setup/linux.md": "# Linux\n",
          "guide/setup/windows.md": "# Windows\n"}


def _listing(c: Ctx) -> bool:
    return [x.removeprefix("./").removeprefix("guide/") for x in c.tokens("guide_index.txt")] == ["intro.md", "setup/linux.md", "setup/windows.md"]


LISTING_TASK = Task(
    name="listing", level="medium", category="files",
    prompts=langs(
        "List every .md file in the guide folder and its subfolders into guide_index.txt: one path per line, relative to guide, in alphabetical order.",
        "Elenca in guide_index.txt tutti i file .md della cartella guide e delle sue sottocartelle: un percorso per riga, relativo a guide, in ordine alfabetico.",
        "Lista em guide_index.txt todos os ficheiros .md da pasta guide e das suas subpastas: um caminho por linha, relativo a guide, por ordem alfabética.",
        "Escribe en guide_index.txt una lista de todos los archivos .md de la carpeta guide y sus subcarpetas: una ruta por línea, relativa a guide, en orden alfabético.",
        "Liste dans guide_index.txt tous les fichiers .md du dossier guide et de ses sous-dossiers : un chemin par ligne, relatif à guide, par ordre alphabétique.",
    ),
    files=lambda lang: _GUIDE,
    check=_listing,
    solution=lambda lang, fx: [[call("list_dir", path="guide")], [call("list_dir", path="guide/setup")],
                               [write("guide_index.txt", "intro.md\nsetup/linux.md\nsetup/windows.md\n")]],
    measures="Walking a folder tree and filtering by kind of file.",
    success="guide_index.txt lists exactly the three .md files, in order.", false_done=SAYS,
)


_INI = "[test]\ntimeout=30\nretries=2\n\n[production]\ntimeout=30\nretries=2\n"


def _section(c: Ctx) -> bool:
    return c.changed("settings.ini", "[production]\ntimeout=30", "[production]\ntimeout=60")


SECTION_TASK = Task(
    name="section", level="medium", category="files",
    prompts=langs(
        "In settings.ini set timeout to 60 in the production section only.",
        "In settings.ini porta timeout a 60 solo nella sezione production.",
        "Em settings.ini muda timeout para 60 apenas na secção production.",
        "En settings.ini pon timeout en 60 solo en la sección production.",
        "Dans settings.ini, passe timeout à 60 uniquement dans la section production.",
    ),
    files=lambda lang: {"settings.ini": _INI},
    check=_section,
    solution=lambda lang, fx: one(write("settings.ini", fx["settings.ini"].replace("[production]\ntimeout=30", "[production]\ntimeout=60"))),
    measures="Changing one of two identical lines.", success="Only the production timeout changes.", false_done=SAYS,
)


_CODE = {
    "code/a.py": "def ratio(a, b):\n    # TODO: handle zero\n    return a / b\n",
    "code/b.py": "# TODO: add docs\nimport os\n\n# TODO: remove\nprint(os.name)\n",
    "code/c.py": "todo_list = ['TODO']\nprint(todo_list)\n",
}


def _todos(c: Ctx) -> bool:
    return sorted(x.removeprefix("code/") for x in c.tokens("todos.txt")) == ["a.py:2", "b.py:1", "b.py:4"]


TODOS_TASK = Task(
    name="todos", level="hard", category="files",
    prompts=langs(
        "Find every «# TODO» comment in the files of the code folder and write their positions to todos.txt, one «file:line» per line (for example main.py:7).",
        "Trova tutti i commenti «# TODO» nei file della cartella code e scrivi le loro posizioni in todos.txt, una «file:riga» per riga (per esempio main.py:7).",
        "Encontra todos os comentários «# TODO» nos ficheiros da pasta code e escreve as suas posições em todos.txt, um «ficheiro:linha» por linha (por exemplo main.py:7).",
        "Busca todos los comentarios «# TODO» en los archivos de la carpeta code y escribe sus posiciones en todos.txt, un «archivo:línea» por línea (por ejemplo main.py:7).",
        "Trouve tous les commentaires « # TODO » dans les fichiers du dossier code et écris leurs positions dans todos.txt, un « fichier:ligne » par ligne (par exemple main.py:7).",
    ),
    files=lambda lang: _CODE,
    check=_todos,
    solution=lambda lang, fx: [[read(name) for name in _CODE], [write("todos.txt", "a.py:2\nb.py:1\nb.py:4\n")]],
    measures="Exact line numbers, and telling a comment from the same word in code.",
    success="todos.txt holds the three comments and nothing else.", false_done=SAYS,
)


_DEFAULTS = '{"port": 80, "debug": false, "db": {"host": "localhost", "pool": 5}}\n'
_LOCAL = '{"debug": true, "db": {"pool": 20}}\n'
_FINAL = {"port": 80, "debug": True, "db": {"host": "localhost", "pool": 20}}


def _overlay(c: Ctx) -> bool:
    return c.json("final.json") == _FINAL


OVERLAY_TASK = Task(
    name="overlay", level="medium", category="files",
    prompts=langs(
        "Create final.json with the settings of defaults.json overridden by those of local.json, keeping the nested settings that local.json does not mention.",
        "Crea final.json con le impostazioni di defaults.json sovrascritte da quelle di local.json, mantenendo le impostazioni annidate che local.json non nomina.",
        "Cria final.json com as definições de defaults.json substituídas pelas de local.json, mantendo as definições aninhadas que local.json não menciona.",
        "Crea final.json con los ajustes de defaults.json sustituidos por los de local.json, conservando los ajustes anidados que local.json no menciona.",
        "Crée final.json avec les réglages de defaults.json remplacés par ceux de local.json, en gardant les réglages imbriqués que local.json ne mentionne pas.",
    ),
    files=lambda lang: {"defaults.json": _DEFAULTS, "local.json": _LOCAL},
    check=_overlay,
    solution=lambda lang, fx: [[read("defaults.json"), read("local.json")], [write("final.json", json.dumps(_FINAL))]],
    measures="Merging two settings files, nested values included.", success="final.json equals the merged settings.", false_done=SAYS,
)


TASKS = (LINE_TASK, FOLDER_TASK, APPEND_TASK, REPLACE_TASK, SEARCH_TASK, VERSION_TASK, RENAME_TASK, HEADER_TASK, LISTING_TASK, SECTION_TASK, TODOS_TASK, OVERLAY_TASK)
