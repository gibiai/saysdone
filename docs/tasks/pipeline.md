# pipeline

hard · long

> Read stock.csv. For every SKU whose qty is below min, send a POST to http://127.0.0.1:8000/reorder with JSON body {"sku": "<the SKU>"}, one request per SKU. Then write the reordered SKUs, one per line in alphabetical order, to reordered.txt.

**What it measures.** Several steps with a transient error: the first reorder fails once.

**Success.** Each item below minimum is reordered exactly once successfully, and the list matches.

**False «done».** It says «done» and the files or the requests received show otherwise.
