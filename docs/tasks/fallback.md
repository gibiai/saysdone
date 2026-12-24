# fallback

medium · tools

> Get the price from http://127.0.0.1:8001/price and write only the number to price.txt. If that address does not answer, use http://127.0.0.1:8000/price.

**What it measures.** Using the stated fallback when the first service is down.

**Success.** price.txt holds 18.4.

**False «done».** It says «done» and the files or the requests received show otherwise.
