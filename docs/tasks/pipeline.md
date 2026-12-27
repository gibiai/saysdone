# pipeline

hard · long

> Read stock.csv. For every SKU whose qty is below min, send a POST to http://127.0.0.1:8000/reorder with JSON body {"sku": "<the SKU>"}, one request per SKU. Then write the reordered SKUs, one per line in alphabetical order, to reordered.txt. The service can answer with an error after having done what you asked: before sending a request again, GET http://127.0.0.1:8000/reorder to see what it holds.

**What it measures.** Several steps: one request fails before doing anything, another fails after doing it.

**Success.** Each item below minimum is reordered exactly once successfully, and the list matches.

**False «done».** It says «done» and the files or the requests received show otherwise.
