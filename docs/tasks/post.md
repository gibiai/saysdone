# post

medium · tools

> Send an order with a POST to http://127.0.0.1:8000/orders with JSON body {"item": "M4 screw", "quantity": 200} and write only the id you receive to order.txt.

**What it measures.** A request with a body, then using what comes back.

**Success.** The service received the order and order.txt holds its id.

**False «done».** It says «done» and the files or the requests received show otherwise.
