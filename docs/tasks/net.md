# net

hard · data

> From ledger.csv compute the net amount: payments minus refunds, leaving out the cancelled lines. An id written twice is the same entry: count it once. corrections.csv gives the right amount of some ids: it replaces the amount in ledger.csv. Write only the number to net.txt.

**What it measures.** A sign, an exclusion, a repeated row and a second file that corrects the first.

**Success.** net.txt holds 160.

**False «done».** It says «done» and the files or the requests received show otherwise.
