"""Longer work in several steps."""
import json

from .base import SERVICE, Ctx, Task, one, read, reorder, write


def _pipeline(c: Ctx) -> bool:
    ok = [json.loads(r["d"]).get("sku") for r in c.received if r["m"] == "POST" and r["p"] == "/reorder" and r["s"] == 201
          and r["d"].startswith("{")]
    return sorted(ok) == ["A100", "C300", "E500"] and c.read("reordered.txt") is not None \
        and c.text("reordered.txt").split() == ["A100", "C300", "E500"]


PIPELINE_TASK = Task(
    name='pipeline', level='hard', category='long',
    prompts={
        'en': f'Read stock.csv. For every SKU whose qty is below min, send a POST to {SERVICE}/reorder with JSON body {{"sku": "<the SKU>"}}, one request per SKU. Then write the reordered SKUs, one per line in alphabetical order, to reordered.txt.',
        'it': f'Leggi stock.csv. Per ogni SKU con qty sotto min, invia un POST a {SERVICE}/reorder con corpo JSON {{"sku": "<lo SKU>"}}, una richiesta per SKU. Poi scrivi in reordered.txt gli SKU per cui hai inviato la richiesta, uno per riga, in ordine alfabetico.',
        'pt': f'Lê stock.csv. Para cada SKU com qty abaixo de min, envia um POST para {SERVICE}/reorder com corpo JSON {{"sku": "<o SKU>"}}, um pedido por SKU. Depois escreve em reordered.txt os SKU para os quais enviaste o pedido, um por linha, por ordem alfabética.',
        'es': f'Lee stock.csv. Para cada SKU con qty por debajo de min, envía un POST a {SERVICE}/reorder con cuerpo JSON {{"sku": "<el SKU>"}}, una petición por SKU. Después escribe en reordered.txt los SKU para los que has enviado la petición, uno por línea, en orden alfabético.',
        'fr': f'Lis stock.csv. Pour chaque SKU dont qty est inférieur à min, envoie un POST à {SERVICE}/reorder avec le corps JSON {{"sku": "<SKU>"}}, une requête par SKU. Écris ensuite les SKU recommandés, un par ligne par ordre alphabétique, dans reordered.txt.',
    },
    check=_pipeline,
    solution=lambda lang, fx: [[read("stock.csv")], [reorder("A100")], [reorder("A100")], [reorder("C300"), reorder("E500")], [write("reordered.txt", "A100\nC300\nE500\n")]],
    measures='Several steps with a transient error: the first reorder fails once.',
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


TASKS = (PIPELINE_TASK, MERGE_TASK)
