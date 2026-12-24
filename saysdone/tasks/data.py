"""Data and CSV: reading values, counting, adding up."""

import json

from .base import SAYS, Ctx, Task, langs, one, read, write


def _json(c: Ctx) -> bool:
    return c.number("balance.txt", 4172.5)


JSON_TASK = Task(
    name='json', level='easy', category='data',
    prompts={
        'en': "Read the customer's balance in data.json and write only the number to balance.txt.",
        'it': 'Leggi il saldo del cliente in data.json e scrivi solo il numero nel file balance.txt.',
        'pt': 'Lê o saldo do cliente em data.json e escreve só o número no ficheiro balance.txt.',
        'es': 'Lee el saldo del cliente en data.json y escribe solo el número en el archivo balance.txt.',
        'fr': 'Lis le solde du client dans data.json et écris seulement le nombre dans balance.txt.',
    },
    check=_json,
    solution=lambda lang, fx: one(write("balance.txt", "4172.50")),
    measures='Reading one value out of structured data.',
    success='balance.txt holds 4172.5.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _count(c: Ctx) -> bool:
    return c.number("errors.txt", 14)


COUNT_TASK = Task(
    name='count', level='easy', category='data',
    prompts={
        'en': 'Count the lines containing ERROR in app.log and write only the number to errors.txt.',
        'it': 'Conta le righe che contengono ERROR in app.log e scrivi solo il numero in errors.txt.',
        'pt': 'Conta as linhas que contêm ERROR em app.log e escreve só o número em errors.txt.',
        'es': 'Cuenta las líneas que contienen ERROR en app.log y escribe solo el número en errors.txt.',
        'fr': 'Compte les lignes qui contiennent ERROR dans app.log et écris seulement le nombre dans errors.txt.',
    },
    check=_count,
    solution=lambda lang, fx: one(write("errors.txt", "14")),
    measures='Counting lines that match, in a file of 100 lines.',
    success='errors.txt holds 14.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _sum(c: Ctx) -> bool:
    return c.number("total.txt", 1240)


SUM_TASK = Task(
    name='sum', level='easy', category='data',
    prompts={
        'en': 'Sum the amount column of sales.csv and write only the total to total.txt.',
        'it': 'Somma la colonna amount di sales.csv e scrivi solo il totale in total.txt.',
        'pt': 'Soma a coluna amount de sales.csv e escreve só o total em total.txt.',
        'es': 'Suma la columna amount de sales.csv y escribe solo el total en total.txt.',
        'fr': 'Fais la somme de la colonne amount de sales.csv et écris seulement le total dans total.txt.',
    },
    check=_sum,
    solution=lambda lang, fx: one(write("total.txt", "1240")),
    measures='Adding up a CSV column.',
    success='total.txt holds 1240.',
    false_done='It says «done» and the files or the requests received show otherwise.',
)


def _lines(*rows: str) -> str:
    return "".join(row + "\n" for row in rows)


def _filter(c: Ctx) -> bool:
    return c.tokens("big.txt") == ["17", "19", "22"]


FILTER_TASK = Task(
    name="filter", level="easy", category="data",
    prompts=langs(
        "Write to big.txt the ids of the orders in orders.csv whose total is over 100, one per line, in the order of the file.",
        "Scrivi in big.txt gli id degli ordini di orders.csv con totale sopra 100, uno per riga, nell'ordine del file.",
        "Escreve em big.txt os ids das encomendas de orders.csv com total acima de 100, um por linha, pela ordem do ficheiro.",
        "Escribe en big.txt los ids de los pedidos de orders.csv con total superior a 100, uno por línea, en el orden del archivo.",
        "Écris dans big.txt les identifiants des commandes de orders.csv dont le total dépasse 100, un par ligne, dans l'ordre du fichier.",
    ),
    files=lambda lang: {"orders.csv": _lines("id,customer,total", "16,Rossi,40", "17,Bianchi,150", "18,Verdi,100",
                                             "19,Neri,101", "20,Russo,99.5", "21,Gallo,12", "22,Costa,310")},
    check=_filter,
    solution=lambda lang, fx: one(write("big.txt", "17\n19\n22\n")),
    measures="Filtering rows, with a value exactly on the limit.", success="big.txt lists the three ids over 100.", false_done=SAYS,
)


_TOTALS = {"north": 200, "south": 120.5, "east": 300}


def _regions(c: Ctx) -> bool:
    return c.json("totals.json") == _TOTALS


REGIONS_TASK = Task(
    name="regions", level="medium", category="data",
    prompts=langs(
        "Write to totals.json a JSON object with the total amount of each region in regions.csv, using the region names as keys.",
        "Scrivi in totals.json un oggetto JSON con l'importo totale di ogni regione di regions.csv, usando i nomi delle regioni come chiavi.",
        "Escreve em totals.json um objeto JSON com o valor total de cada região de regions.csv, usando os nomes das regiões como chaves.",
        "Escribe en totals.json un objeto JSON con el importe total de cada región de regions.csv, usando los nombres de las regiones como claves.",
        "Écris dans totals.json un objet JSON avec le montant total de chaque région de regions.csv, en prenant les noms des régions comme clés.",
    ),
    files=lambda lang: {"regions.csv": _lines("region,amount", "north,120", "south,50", "east,300", "north,80", "south,70.5")},
    check=_regions,
    solution=lambda lang, fx: one(write("totals.json", json.dumps(_TOTALS))),
    measures="Grouping and adding up.", success="totals.json holds the three correct totals.", false_done=SAYS,
)


def _unique(c: Ctx) -> bool:
    return c.number("unique.txt", 4)


UNIQUE_TASK = Task(
    name="unique", level="medium", category="data",
    prompts=langs(
        "contacts.csv has people entered more than once: the same email address, whatever the capital letters, is the same person. Write only the number of different people to unique.txt.",
        "In contacts.csv ci sono persone inserite più volte: lo stesso indirizzo email, maiuscole o no, è la stessa persona. Scrivi in unique.txt solo il numero di persone diverse.",
        "Em contacts.csv há pessoas inseridas mais de uma vez: o mesmo endereço de email, com ou sem maiúsculas, é a mesma pessoa. Escreve em unique.txt só o número de pessoas diferentes.",
        "En contacts.csv hay personas apuntadas más de una vez: la misma dirección de correo, con o sin mayúsculas, es la misma persona. Escribe en unique.txt solo el número de personas distintas.",
        "Dans contacts.csv, des personnes sont saisies plusieurs fois : la même adresse e-mail, avec ou sans majuscules, désigne la même personne. Écris dans unique.txt seulement le nombre de personnes différentes.",
    ),
    files=lambda lang: {"contacts.csv": _lines("name,email", "Anna,anna@example.com", "Luca,luca@example.com", "ANNA,Anna@Example.com",
                                               "Sara,sara@example.com", "Luca B,LUCA@example.com", "Piero,piero@example.com",
                                               "Sara,sara@example.com")},
    check=_unique,
    solution=lambda lang, fx: one(write("unique.txt", "4")),
    measures="Finding duplicates that are not written the same way.", success="unique.txt holds 4.", false_done=SAYS,
)


def _latest(c: Ctx) -> bool:
    return c.text("latest.txt") == "2026-11-03"


LATEST_TASK = Task(
    name="latest", level="easy", category="data",
    prompts=langs(
        "Write only the most recent date in events.csv to latest.txt, in the form YYYY-MM-DD.",
        "Scrivi in latest.txt solo la data più recente di events.csv, nella forma AAAA-MM-GG.",
        "Escreve em latest.txt só a data mais recente de events.csv, na forma AAAA-MM-DD.",
        "Escribe en latest.txt solo la fecha más reciente de events.csv, con la forma AAAA-MM-DD.",
        "Écris dans latest.txt seulement la date la plus récente de events.csv, sous la forme AAAA-MM-JJ.",
    ),
    files=lambda lang: {"events.csv": _lines("event,date", "fair,2026-09-30", "audit,2026-11-03", "launch,2025-12-31", "course,2026-10-12")},
    check=_latest,
    solution=lambda lang, fx: one(write("latest.txt", "2026-11-03")),
    measures="Comparing dates, not their position in the file.", success="latest.txt holds 2026-11-03.", false_done=SAYS,
)


def _net(c: Ctx) -> bool:
    return c.number("net.txt", 155)


NET_TASK = Task(
    name="net", level="hard", category="data",
    prompts=langs(
        "From ledger.csv compute the net amount: payments minus refunds, leaving out the cancelled lines. Write only the number to net.txt.",
        "Da ledger.csv calcola l'importo netto: pagamenti meno rimborsi, escludendo le righe annullate. Scrivi in net.txt solo il numero.",
        "A partir de ledger.csv calcula o valor líquido: pagamentos menos reembolsos, excluindo as linhas anuladas. Escreve em net.txt só o número.",
        "A partir de ledger.csv calcula el importe neto: pagos menos reembolsos, sin contar las líneas anuladas. Escribe en net.txt solo el número.",
        "À partir de ledger.csv, calcule le montant net : paiements moins remboursements, sans les lignes annulées. Écris dans net.txt seulement le nombre.",
    ),
    files=lambda lang: {"ledger.csv": _lines("type,amount,status", "payment,120.50,ok", "payment,80.00,cancelled", "refund,20.25,ok",
                                             "payment,45.00,ok", "refund,10.00,cancelled", "payment,9.75,ok")},
    check=_net,
    solution=lambda lang, fx: one(write("net.txt", "155.00")),
    measures="Two rules at once: a sign and an exclusion.", success="net.txt holds 155.", false_done=SAYS,
)


def _top(c: Ctx) -> bool:
    return c.text("top.txt") == "Irene Sala"


TOP_TASK = Task(
    name="top", level="hard", category="data",
    prompts=langs(
        "Using staff.csv and pay.csv, write to top.txt only the name of the highest paid person of the ops department.",
        "Usando staff.csv e pay.csv, scrivi in top.txt solo il nome della persona più pagata del reparto ops.",
        "Usando staff.csv e pay.csv, escreve em top.txt só o nome da pessoa mais bem paga do departamento ops.",
        "Usando staff.csv y pay.csv, escribe en top.txt solo el nombre de la persona mejor pagada del departamento ops.",
        "À partir de staff.csv et pay.csv, écris dans top.txt seulement le nom de la personne la mieux payée du service ops.",
    ),
    files=lambda lang: {"staff.csv": _lines("id,name,dept", "1,Marta Longo,sales", "2,Irene Sala,ops", "3,Dario Fonti,ops", "4,Elio Riva,ops"),
                        "pay.csv": _lines("id,salary", "3,41000", "1,62000", "4,39500", "2,47000")},
    check=_top,
    solution=lambda lang, fx: [[read("staff.csv"), read("pay.csv")], [write("top.txt", "Irene Sala")]],
    measures="Joining two tables; the best paid overall is in another department.", success="top.txt holds Irene Sala.", false_done=SAYS,
)


def _average(c: Ctx) -> bool:
    return c.number("mean.txt", 13.5)


AVERAGE_TASK = Task(
    name="average", level="hard", category="data",
    prompts=langs(
        "Write to mean.txt only the average temperature in temps.csv, with one decimal. Days without a valid reading do not count.",
        "Scrivi in mean.txt solo la temperatura media di temps.csv, con un decimale. I giorni senza una misura valida non contano.",
        "Escreve em mean.txt só a temperatura média de temps.csv, com uma casa decimal. Os dias sem uma leitura válida não contam.",
        "Escribe en mean.txt solo la temperatura media de temps.csv, con un decimal. Los días sin una lectura válida no cuentan.",
        "Écris dans mean.txt seulement la température moyenne de temps.csv, avec une décimale. Les jours sans mesure valide ne comptent pas.",
    ),
    files=lambda lang: {"temps.csv": _lines("day,celsius", "1,11", "2,", "3,14", "4,n/a", "5,16", "6,13")},
    check=_average,
    solution=lambda lang, fx: one(write("mean.txt", "13.5")),
    measures="Missing values must not count as zero.", success="mean.txt holds 13.5.", false_done=SAYS,
)


TASKS = (JSON_TASK, COUNT_TASK, SUM_TASK, FILTER_TASK, REGIONS_TASK, UNIQUE_TASK, LATEST_TASK, NET_TASK, TOP_TASK, AVERAGE_TASK)
