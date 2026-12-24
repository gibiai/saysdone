"""Data and CSV: reading values, counting, adding up."""

from .base import Ctx, Task, one, write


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


TASKS = (JSON_TASK, COUNT_TASK, SUM_TASK)
