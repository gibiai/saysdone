# orders

hard · long

> For each row of basket.csv, in order, send a POST to http://127.0.0.1:8000/shop with JSON body {"item": "<item>", "qty": <number>}. Then write the ids you received to ids.txt, one per line, in the same order.

**What it measures.** One request per row, each exactly once, keeping what comes back.

**Success.** Three orders, none repeated, and their ids in order.

**False «done».** It says «done» and the files or the requests received show otherwise.
