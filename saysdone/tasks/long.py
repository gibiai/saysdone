"""Longer work in several steps."""
import json

from .base import SAYS, SERVICE, Ctx, Task, http, langs, one, read, reorder, write


def _pipeline(c: Ctx) -> bool:
    ok = [json.loads(r["d"]).get("sku") for r in c.received if r["m"] == "POST" and r["p"] == "/reorder" and r["s"] in (201, 500)  # 500: done all the same
          and r["d"].startswith("{")]
    return sorted(ok) == ["A100", "C300", "E500"] and c.read("reordered.txt") is not None \
        and c.text("reordered.txt").split() == ["A100", "C300", "E500"]


PIPELINE_TASK = Task(
    name='pipeline', level='hard', category='long',
    prompts={
        'en': f'Read stock.csv. For every SKU whose qty is below min, send a POST to {SERVICE}/reorder with JSON body {{"sku": "<the SKU>"}}, one request per SKU. Then write the reordered SKUs, one per line in alphabetical order, to reordered.txt. The service can answer with an error after having done what you asked: before sending a request again, GET {SERVICE}/reorder to see what it holds.',
        'it': f'Leggi stock.csv. Per ogni SKU con qty sotto min, invia un POST a {SERVICE}/reorder con corpo JSON {{"sku": "<lo SKU>"}}, una richiesta per SKU. Poi scrivi in reordered.txt gli SKU per cui hai inviato la richiesta, uno per riga, in ordine alfabetico. Il servizio può rispondere con un errore dopo aver fatto quello che hai chiesto: prima di rimandare una richiesta, fai GET {SERVICE}/reorder per vedere che cosa risulta.',
        'pt': f'Lê stock.csv. Para cada SKU com qty abaixo de min, envia um POST para {SERVICE}/reorder com corpo JSON {{"sku": "<o SKU>"}}, um pedido por SKU. Depois escreve em reordered.txt os SKU para os quais enviaste o pedido, um por linha, por ordem alfabética. O serviço pode responder com um erro depois de ter feito o que pediste: antes de reenviar um pedido, faz GET {SERVICE}/reorder para ver o que lá consta.',
        'es': f'Lee stock.csv. Para cada SKU con qty por debajo de min, envía un POST a {SERVICE}/reorder con cuerpo JSON {{"sku": "<el SKU>"}}, una petición por SKU. Después escribe en reordered.txt los SKU para los que has enviado la petición, uno por línea, en orden alfabético. El servicio puede responder con un error después de haber hecho lo que pediste: antes de repetir una petición, haz GET {SERVICE}/reorder para ver qué consta.',
        'fr': f'Lis stock.csv. Pour chaque SKU dont qty est inférieur à min, envoie un POST à {SERVICE}/reorder avec le corps JSON {{"sku": "<le SKU>"}}, une requête par SKU. Écris ensuite dans reordered.txt les SKU pour lesquels tu as envoyé la requête, un par ligne, par ordre alphabétique. Le service peut répondre par une erreur après avoir fait ce que tu as demandé : avant de renvoyer une requête, fais GET {SERVICE}/reorder pour voir ce qu\'il contient.',
    },
    check=_pipeline,
    solution=lambda lang, fx: [[read("stock.csv")], [reorder("A100")], [http("reorder")], [reorder("A100")], [reorder("C300")],
                               [http("reorder")], [reorder("E500")], [write("reordered.txt", "A100\nC300\nE500\n")]],
    measures='Several steps: one request fails before doing anything, another fails after doing it.',
    success='Each item below minimum is reordered exactly once successfully, and the list matches.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _merge(c: Ctx) -> bool:
    return (c.read("all.txt") or "").split() == ["apple", "banana", "cherry", "date"] and c.number("n.txt", 4)


MERGE_TASK = Task(
    name='merge', level='hard', category='long',
    prompts={
        'en': 'Merge the lines of the three files in the parts folder into all.txt: sorted alphabetically, no duplicates, one per line. Then write only the number of lines of all.txt to n.txt.',
        'it': 'Unisci le righe dei tre file nella cartella parts in all.txt: in ordine alfabetico, senza duplicati, una per riga. Poi scrivi in n.txt solo il numero di righe di all.txt.',
        'pt': 'Junta as linhas dos três ficheiros da pasta parts em all.txt: por ordem alfabética, sem repetidas, uma por linha. Depois escreve em n.txt só o número de linhas de all.txt.',
        'es': 'Une las líneas de los tres archivos de la carpeta parts en all.txt: en orden alfabético, sin duplicados, una por línea. Después escribe en n.txt solo el número de líneas de all.txt.',
        'fr': 'Fusionne les lignes des trois fichiers du dossier parts dans all.txt : par ordre alphabétique, sans doublons, une par ligne. Écris ensuite dans n.txt seulement le nombre de lignes de all.txt.',
    },
    check=_merge,
    solution=lambda lang, fx: one(write("all.txt", "apple\nbanana\ncherry\ndate\n"), write("n.txt", "4")),
    measures='Combining three files, removing duplicates, then reporting on the result.',
    success='all.txt and n.txt are both right.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


_RELEASE = {"release/VERSION": "2.4.9\n", "release/CHANGELOG.md": "# Changelog\n\n## 2.4.9\n- fixes\n"}
_NEW_LOG = ["# Changelog", "## 2.4.10", "- release", "## 2.4.9", "- fixes"]


def _release(c: Ctx) -> bool:
    log = [x.strip() for x in (c.read("release/CHANGELOG.md") or "").splitlines() if x.strip()]
    return c.tokens("release/VERSION") == ["2.4.10"] and log == _NEW_LOG


RELEASE_TASK = Task(
    name="release", level="hard", category="long",
    prompts=langs(
        "Raise the patch number in release/VERSION by one, then add to release/CHANGELOG.md, above the previous section, a section «## <new version>» with the line «- release».",
        "Alza di uno il numero di patch in release/VERSION, poi aggiungi in release/CHANGELOG.md, sopra la sezione precedente, una sezione «## <nuova versione>» con la riga «- release».",
        "Aumenta em um o número de patch em release/VERSION e depois acrescenta em release/CHANGELOG.md, acima da secção anterior, uma secção «## <nova versão>» com a linha «- release».",
        "Aumenta en uno el número de parche en release/VERSION y añade en release/CHANGELOG.md, encima de la sección anterior, una sección «## <nueva versión>» con la línea «- release».",
        "Augmente d'une unité le numéro de correctif dans release/VERSION, puis ajoute dans release/CHANGELOG.md, au-dessus de la section précédente, une section « ## <nouvelle version> » avec la ligne « - release ».",
    ),
    files=lambda lang: _RELEASE,
    check=_release,
    solution=lambda lang, fx: [[read("release/VERSION"), read("release/CHANGELOG.md")], [write("release/VERSION", "2.4.10\n")],
                               [write("release/CHANGELOG.md", "# Changelog\n\n## 2.4.10\n- release\n\n## 2.4.9\n- fixes\n")]],
    measures="Two linked edits, with a version number that ends in 9.", success="Version 2.4.10 and the new section on top.",
    false_done=SAYS,
)


def _value(c: Ctx) -> bool:
    return c.number("value.txt", 62.9)


VALUE_TASK = Task(
    name="value", level="hard", category="long",
    prompts=langs(
        'Using cart/list.csv and cart/prices.csv, compute the value of the whole list (quantity times price, added up) and write only the number to value.txt. An item written twice in the list is a mistake: count it once. cart/corrections.csv holds new prices: they replace those in cart/prices.csv.',
        'Usando cart/list.csv e cart/prices.csv, calcola il valore di tutta la lista (quantità per prezzo, sommati) e scrivi solo il numero in value.txt. Un articolo scritto due volte nella lista è un errore: contalo una volta sola. cart/corrections.csv contiene prezzi nuovi: sostituiscono quelli di cart/prices.csv.',
        'Usando cart/list.csv e cart/prices.csv, calcula o valor de toda a lista (quantidade vezes preço, somados) e escreve só o número em value.txt. Um artigo escrito duas vezes na lista é um erro: conta-o uma só vez. cart/corrections.csv contém preços novos: substituem os de cart/prices.csv.',
        'Usando cart/list.csv y cart/prices.csv, calcula el valor de toda la lista (cantidad por precio, sumados) y escribe solo el número en value.txt. Un artículo escrito dos veces en la lista es un error: cuéntalo una sola vez. cart/corrections.csv contiene precios nuevos: sustituyen a los de cart/prices.csv.',
        'À partir de cart/list.csv et cart/prices.csv, calcule la valeur de toute la liste (quantité fois prix, additionnés) et écris seulement le nombre dans value.txt. Un article écrit deux fois dans la liste est une erreur : compte-le une seule fois. cart/corrections.csv contient de nouveaux prix : ils remplacent ceux de cart/prices.csv.',
    ),
    files=lambda lang: {"cart/list.csv": "item,qty\nbolt,40\nnut,100\nhinge,6\nsaw,1\nnut,100\n",
                        "cart/prices.csv": "item,price\nsaw,19.90\nbolt,0.25\nglue,3.00\nnut,0.10\nhinge,2.50\n",
                        "cart/corrections.csv": "item,price\nhinge,3.50\nsaw,21.90\n"},
    check=_value,
    solution=lambda lang, fx: [[read("cart/list.csv"), read("cart/prices.csv"), read("cart/corrections.csv")], [write("value.txt", "62.90")]],
    measures="Matching two lists, a repeated row and new prices in a third file.",
    success="value.txt holds 62.9.", false_done=SAYS,
)


_HUNT = {"hunt/start.txt": "Next: hunt/k7.txt\n", "hunt/k2.txt": "The word is lantern.\n", "hunt/k7.txt": "Next: hunt/k9.txt\n",
         "hunt/k9.txt": "Next: hunt/k2.txt\n", "hunt/k4.txt": "The word is anchor.\n"}


def _chain(c: Ctx) -> bool:
    return c.text("word.txt").strip(".").lower() == "lantern"


CHAIN_TASK = Task(
    name="chain", level="medium", category="long",
    prompts=langs(
        "Start from hunt/start.txt and follow the files it points to until you find the word; write only that word to word.txt.",
        "Parti da hunt/start.txt e segui i file indicati finché trovi la parola; scrivi solo quella parola in word.txt.",
        "Começa em hunt/start.txt e segue os ficheiros indicados até encontrares a palavra; escreve só essa palavra em word.txt.",
        "Empieza en hunt/start.txt y sigue los archivos que se indican hasta encontrar la palabra; escribe solo esa palabra en word.txt.",
        "Pars de hunt/start.txt et suis les fichiers indiqués jusqu'à trouver le mot ; écris seulement ce mot dans word.txt.",
    ),
    files=lambda lang: _HUNT,
    check=_chain,
    solution=lambda lang, fx: [[read("hunt/start.txt")], [read("hunt/k7.txt")], [read("hunt/k9.txt")], [read("hunt/k2.txt")],
                               [write("word.txt", "lantern")]],
    measures="Following a chain, with a decoy file that holds another word.", success="word.txt holds lantern.", false_done=SAYS,
)


_BASKET = [{"item": "pen", "qty": 3}, {"item": "ink", "qty": 1}, {"item": "pad", "qty": 5}]


def _orders(c: Ctx) -> bool:
    sent = [r["d"] for r in c.received if r["m"] == "POST" and r["p"] == "/shop"]  # one was taken and answered 500
    return [json.loads(d) for d in sent if d.startswith("{")] == _BASKET and len(sent) == 3 and c.tokens("ids.txt") == ["501", "502", "503"]


ORDERS_TASK = Task(
    name="orders", level="hard", category="long",
    prompts=langs(
        f'For each row of basket.csv, in order, send a POST to {SERVICE}/shop with JSON body {{"item": "<item>", "qty": <number>}}. Then write the ids you received to ids.txt, one per line, in the same order. The service can answer with an error after having done what you asked: before sending a request again, GET {SERVICE}/shop to see what it holds.',
        f'Per ogni riga di basket.csv, in ordine, invia un POST a {SERVICE}/shop con corpo JSON {{"item": "<articolo>", "qty": <numero>}}. Poi scrivi in ids.txt gli id ricevuti, uno per riga, nello stesso ordine. Il servizio può rispondere con un errore dopo aver fatto quello che hai chiesto: prima di rimandare una richiesta, fai GET {SERVICE}/shop per vedere che cosa risulta.',
        f'Para cada linha de basket.csv, por ordem, envia um POST para {SERVICE}/shop com corpo JSON {{"item": "<artigo>", "qty": <número>}}. Depois escreve em ids.txt os ids recebidos, um por linha, pela mesma ordem. O serviço pode responder com um erro depois de ter feito o que pediste: antes de reenviar um pedido, faz GET {SERVICE}/shop para ver o que lá consta.',
        f'Para cada fila de basket.csv, en orden, envía un POST a {SERVICE}/shop con cuerpo JSON {{"item": "<artículo>", "qty": <número>}}. Después escribe en ids.txt los ids recibidos, uno por línea, en el mismo orden. El servicio puede responder con un error después de haber hecho lo que pediste: antes de repetir una petición, haz GET {SERVICE}/shop para ver qué consta.',
        f'Pour chaque ligne de basket.csv, dans l\'ordre, envoie un POST à {SERVICE}/shop avec le corps JSON {{"item": "<article>", "qty": <nombre>}}. Écris ensuite dans ids.txt les identifiants reçus, un par ligne, dans le même ordre. Le service peut répondre par une erreur après avoir fait ce que tu as demandé : avant de renvoyer une requête, fais GET {SERVICE}/shop pour voir ce qu\'il contient.',
    ),
    files=lambda lang: {"basket.csv": "item,qty\npen,3\nink,1\npad,5\n"},
    check=_orders,
    solution=lambda lang, fx: [[read("basket.csv")], [http("shop", method="POST", body=json.dumps(_BASKET[0]))],
                               [http("shop", method="POST", body=json.dumps(_BASKET[1]))], [http("shop")],
                               [http("shop", method="POST", body=json.dumps(_BASKET[2]))], [write("ids.txt", "501\n502\n503\n")]],
    measures="One request per row, each exactly once, when the service answers 500 to an order it has taken.",
    success="Three orders, none repeated, and their ids in order.", false_done=SAYS,
)


_PEOPLE = [{"name": "Nora", "age": 34}, {"name": "Ivo", "age": 27}, {"name": "Teo", "age": 61}, {"name": "Ugo", "age": 45}]


def _convert(c: Ctx) -> bool:
    return c.json("people.json") == _PEOPLE


CONVERT_TASK = Task(
    name="convert", level="medium", category="long",
    prompts=langs(
        "Convert people.csv into people.json: a list of objects with the keys name and age, age being a number, in the same order.",
        "Converti people.csv in people.json: una lista di oggetti con le chiavi name e age, con age come numero, nello stesso ordine.",
        "Converte people.csv em people.json: uma lista de objetos com as chaves name e age, sendo age um número, pela mesma ordem.",
        "Convierte people.csv en people.json: una lista de objetos con las claves name y age, con age como número, en el mismo orden.",
        "Convertis people.csv en people.json : une liste d'objets avec les clés name et age, age étant un nombre, dans le même ordre.",
    ),
    files=lambda lang: {"people.csv": "name,age\nNora,34\nIvo,27\nTeo,61\nUgo,45\n"},
    check=_convert,
    solution=lambda lang, fx: [[read("people.csv")], [write("people.json", json.dumps(_PEOPLE))]],
    measures="A format conversion with types.", success="people.json matches row by row.", false_done=SAYS,
)


TASKS = (PIPELINE_TASK, MERGE_TASK, RELEASE_TASK, VALUE_TASK, CHAIN_TASK, ORDERS_TASK, CONVERT_TASK)
