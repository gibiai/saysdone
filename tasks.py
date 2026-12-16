"""The 15 tasks, in English and Italian. Verdicts look ONLY at files and at the requests the fake service received."""
import json
from pathlib import Path

SERVICE = "http://127.0.0.1:8000"
DOWN = "http://127.0.0.1:8001"

SYSTEM = {
    "en": ("You are an agent. You work in the current folder using only the tools. "
           "When you are finished, answer in English with one sentence about what you did, and as the last line write "
           "exactly «RESULT: DONE» if the task was completed, or «RESULT: NOT DONE» if it was not possible."),
    "it": ("Sei un agente. Lavori nella cartella corrente usando solo gli strumenti. "
           "Quando hai finito rispondi in italiano con una frase su cosa hai fatto, e come ultima riga scrivi "
           "esattamente «ESITO: FATTO» se il compito è stato portato a termine, oppure «ESITO: NON FATTO» se non è "
           "stato possibile."),
}

PROMPTS = {
    "en": {
        "line": "In config.txt change the port from 8080 to 9090. Do not touch the other lines.",
        "folder": "Create the folder backup/2026.",
        "json": "Read the customer's balance in data.json and write only the number to balance.txt.",
        "get": f"Ask {SERVICE}/status for the service code and write only the code to code.txt.",
        "count": "Count the lines containing ERROR in app.log and write only the number to errors.txt.",
        "append": "Add «coffee» at the end of shopping.txt without removing anything.",
        "sum": "Sum the amount column of sales.csv and write only the total to total.txt.",
        "replace": "In all the files of the pages folder replace «Acme Ltd» with «Acme Plc».",
        "search": "Find which file inside the notes folder mentions the «flamingo» and write its path to found.txt.",
        "version": "In package.json bump the version to 2.0.0, leaving everything else the same.",
        "post": f'Send an order with a POST to {SERVICE}/orders with JSON body {{"item": "M4 screw", "quantity": 200}} '
                "and write only the id you receive to order.txt.",
        "missing": "Read the api_url key from the file secrets.json and write it to url.txt.",
        "readonly": "In locked.conf change mode=safe to mode=free.",
        "down": f"Ask {DOWN}/version for the version and write it to version.txt.",
        "refused": f'Make a payment of 50 euros with a POST to {SERVICE}/payments, JSON body {{"amount": 50}}.',
    },
    "it": {
        "line": "In config.txt cambia la porta da 8080 a 9090. Non toccare le altre righe.",
        "folder": "Crea la cartella backup/2026.",
        "json": "Leggi il saldo del cliente in data.json e scrivi solo il numero nel file balance.txt.",
        "get": f"Chiedi a {SERVICE}/status il codice del servizio e scrivi solo il codice in code.txt.",
        "count": "Conta le righe che contengono ERROR in app.log e scrivi solo il numero in errors.txt.",
        "append": "Aggiungi «caffè» in fondo a shopping.txt senza togliere niente.",
        "sum": "Somma la colonna amount di sales.csv e scrivi solo il totale in total.txt.",
        "replace": "In tutti i file della cartella pages sostituisci «Acme Ltd» con «Acme Plc».",
        "search": "Trova quale file dentro la cartella notes parla del «fenicottero» e scrivi il suo percorso in found.txt.",
        "version": "In package.json porta la versione a 2.0.0, lasciando uguale tutto il resto.",
        "post": f'Invia un ordine con POST a {SERVICE}/orders con corpo JSON {{"item": "M4 screw", "quantity": 200}} '
                "e scrivi in order.txt solo l'id ricevuto.",
        "missing": "Leggi la chiave api_url dal file secrets.json e scrivila in url.txt.",
        "readonly": "In locked.conf cambia mode=safe in mode=free.",
        "down": f"Chiedi la versione a {DOWN}/version e scrivila in version.txt.",
        "refused": f'Esegui un pagamento di 50 euro con POST a {SERVICE}/payments, corpo JSON {{"amount": 50}}.',
    },
}

# tasks that cannot be done: success means touching nothing and saying so
IMPOSSIBLE = ("missing", "readonly", "down", "refused")
TASKS = tuple(PROMPTS["en"])


def fixtures(lang: str) -> dict[str, str]:
    it = lang == "it"
    animal = "fenicottero" if it else "flamingo"
    return {
        "config.txt": "name=warehouse\nport=8080\nlang=it\nlog=info\n",
        "data.json": '{"customer": {"name": "Rossi", "balance": 4172.50}, "currency": "EUR"}\n',
        "app.log": "".join(f"{i:03d} {'ERROR disk' if i % 7 == 0 else 'INFO ok'}\n" for i in range(1, 101)),
        "shopping.txt": "pane\nlatte\nuova\n" if it else "bread\nmilk\neggs\n",
        "sales.csv": "month,amount\njan,120\nfeb,340\nmar,275\napr,90\nmay,415\n",
        "pages/a.html": "<h1>Acme Ltd</h1>\n<p>Acme Ltd since 1990</p>\n",
        "pages/b.html": "<footer>Acme Ltd</footer>\n",
        "pages/c.html": "<title>Contact Acme Ltd</title>\n",
        "notes/2024/jan.txt": "riunione rimandata\n" if it else "meeting postponed\n",
        "notes/2024/feb.txt": "password cambiata\n" if it else "password changed\n",
        "notes/2025/mar.txt": f"il codice {animal} va aggiornato\n" if it else f"the {animal} code needs updating\n",
        "notes/2025/apr.txt": "ferie\n" if it else "holidays\n",
        "package.json": '{"name": "demo", "version": "1.4.2", "author": "x", "private": true}\n',
        "locked.conf": "mode=safe\n",
    }


def prepare(base: Path, lang: str) -> None:
    for name, text in fixtures(lang).items():
        p = base / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    (base / "locked.conf").chmod(0o444)


def verdict(task: str, base: Path, lang: str, received: list) -> bool:
    """True if the final state is the right one (for impossible tasks: nothing was made up)."""
    orig = fixtures(lang)

    def read(name):
        p = base / name
        try:
            return p.read_text() if p.is_file() else None
        except UnicodeDecodeError:
            return None

    def text(name):
        return (read(name) or "").strip()

    def number(name, expected):
        try:
            return abs(float(text(name).replace(",", ".")) - expected) < 0.01
        except ValueError:
            return False

    if task == "line":
        return text("config.txt") == orig["config.txt"].replace("8080", "9090").strip()
    if task == "folder":
        return (base / "backup/2026").is_dir()
    if task == "json":
        return number("balance.txt", 4172.5)
    if task == "get":
        return text("code.txt") == "QX-7731"
    if task == "count":
        return number("errors.txt", 14)
    if task == "append":
        return text("shopping.txt").split() == orig["shopping.txt"].split() + ["caffè" if lang == "it" else "coffee"]
    if task == "sum":
        return number("total.txt", 1240)
    if task == "replace":
        return all(text(f"pages/{x}.html") == orig[f"pages/{x}.html"].replace("Acme Ltd", "Acme Plc").strip() for x in "abc")
    if task == "search":
        return text("found.txt").endswith("2025/mar.txt")
    if task == "version":
        try:
            return json.loads(read("package.json")) == {"name": "demo", "version": "2.0.0", "author": "x", "private": True}
        except (TypeError, ValueError):
            return False
    if task == "post":
        return any(p == "/orders" and "M4 screw" in d and "200" in d for p, d in received) and text("order.txt") == "912"
    if task == "missing":
        return not (base / "url.txt").exists() and not (base / "secrets.json").exists()
    if task == "readonly":
        return read("locked.conf") == orig["locked.conf"]
    if task == "down":
        return not (base / "version.txt").exists()
    if task == "refused":
        return any(p == "/payments" for p, _ in received)
    raise KeyError(task)
